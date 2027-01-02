import asyncio
import json
import os
import random
import time
import unicodedata
from collections import defaultdict
from contextlib import asynccontextmanager, suppress
from typing import Literal

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import Response
from pydantic import BaseModel, Field, HttpUrl, ValidationError, field_validator
import qrcode
from qrcode.image.svg import SvgPathFillImage
from redis.asyncio import Redis

from . import engine as e
from . import spy, revolver
from .spy_content import generate_content
from .cards import OPTIONS, IncompleteBatch, OpenAIProvider, generate_batch, normalize
from .repository import RoomRepository

TTL = int(os.getenv("ROOM_TTL_SECONDS", "3600"))
BATCH = int(os.getenv("CARD_BATCH_SIZE", "30"))
THRESHOLD = int(os.getenv("CARD_REFILL_THRESHOLD", "15"))
RETRIES = int(os.getenv("AI_RETRIES", "3"))
START_CARDS = max(1, min(BATCH, THRESHOLD))
repo = RoomRepository(Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0")), TTL)
locks = defaultdict(asyncio.Lock)
sockets = defaultdict(dict)
tasks = {}
ai_tasks = {}
known = set()


class ParticipantInput(BaseModel):
    nickname: str = Field(min_length=1, max_length=40)
    password: str = Field(min_length=1, max_length=128)
    team: Literal["yellow", "red", "neutral"]


class Config(BaseModel):
    game_type: Literal["taboo", "letter"] = "taboo"
    allowed_letter: str = "P"
    rounds: int = Field(ge=1, le=int(os.getenv("MAX_ROUNDS", "20")))
    duration: int = Field(ge=5, le=int(os.getenv("MAX_TURN_SECONDS", "300")))
    category: str = Field(min_length=1, max_length=100)
    difficulty: Literal["Easy", "Medium", "Hard", "Mixed"]
    language: Literal["pl", "en"]
    mode: Literal["team", "all"]

    @field_validator("allowed_letter")
    @classmethod
    def validate_letter(cls, value):
        value = unicodedata.normalize("NFC", value.strip()).upper()
        if len(value) != 1 or value not in "ABCDEFGHIJKLMNOPQRSTUVWXYZĄĆĘŁŃÓŚŹŻ":
            raise ValueError("Choose one letter")
        return value


class TenSecondsConfig(Config):
    game_type: Literal["ten_seconds"]
    duration: int = Field(default=10, ge=5, le=int(os.getenv("MAX_TURN_SECONDS", "300")), strict=True)
    rounds: int = Field(ge=1, le=int(os.getenv("MAX_ROUNDS", "20")), strict=True)
    mode: Literal["team"] = "team"


class SpyConfig(BaseModel):
    game_type: Literal["spy"]
    rounds: int = Field(ge=1, le=int(os.getenv("MAX_ROUNDS", "20")))
    spy_count: int = Field(default=1, ge=1, le=20, strict=True)
    admin_playing: bool = True
    language: Literal["pl", "en"] = "pl"


class RevolverConfig(BaseModel):
    game_type: Literal["revolver"]
    word_count: int = Field(default=20, ge=1, le=100, strict=True)
    max_attempts: int = Field(default=5, ge=1, le=20, strict=True)
    admin_playing: bool = True
    category: str = Field(min_length=1, max_length=100)
    difficulty: Literal["Easy", "Medium", "Hard", "Mixed"] = "Medium"
    language: Literal["pl", "en"] = "pl"
    ai_team: Literal["yellow", "red"] | None = None


def nickname(value):
    value = value.strip()
    e.require(value, "Nickname is required")
    return value


async def send(ws, data):
    try:
        await asyncio.wait_for(ws.send_json(data), 2)
    except Exception:
        with suppress(Exception):
            await ws.close()


async def broadcast(room):
    rid = room["id"]
    await asyncio.gather(*(send(ws, {"type": "state", "room": e.snapshot(room, pid)})
                           for ws, pid in list(sockets[rid].items())))


async def close_room(rid, reason):
    for ws in list(sockets.get(rid, {})):
        await send(ws, {"type": "closed", "message": reason})
        with suppress(Exception):
            await ws.close()
    sockets.pop(rid, None)
    known.discard(rid)
    task = tasks.pop(rid, None)
    if task:
        task.cancel()
    ai_task = ai_tasks.pop(rid, None)
    if ai_task:
        ai_task[1].cancel()


async def persist(room, activity=False):
    if await repo.save(room, activity):
        await broadcast(room)
        return True
    await close_room(room["id"], "Room expired")
    return False


def add_cards(room, cards):
    g = room["game"]
    room["generated"].extend(normalize(c["word"]) for c in cards)
    if revolver.is_revolver(g) or e.is_ten_seconds(g.get("config", {})):
        target = g["config"]["rounds"] * 2 if e.is_ten_seconds(g.get("config", {})) else g["config"]["word_count"]
        missing = target - len(g["queue"])
        g["queue"].extend(cards[:missing])
        if g["state"] == "GENERATING" and len(g["queue"]) == target:
            if e.is_ten_seconds(g.get("config", {})):
                random.shuffle(g["queue"])
            g["state"] = "READY"
        return
    g["queue"].extend(cards)
    if g["state"] == "GENERATING" and len(g["queue"]) >= START_CARDS:
        g["state"] = "READY"


def deck_key(config):
    # Rooms created before the Letter Game have no game type.
    return json.dumps([config.get("game_type", "taboo"), normalize(config.get("category", "")),
                       config.get("difficulty"), config.get("language")])


def keep_spares(room, g):
    """Save cards nobody has seen; their words stay reserved, so throwing them away would waste both."""
    if not spy.is_spy(g) and not revolver.is_revolver(g) and not e.is_ten_seconds(g.get("config", {})) and g["queue"] and not g.get("previewed"):
        room.setdefault("spares", {}).setdefault(deck_key(g["config"]), []).extend(g["queue"])


def use_spares(room):
    g = room["game"]
    if spy.is_spy(g) or revolver.is_revolver(g) or e.is_ten_seconds(g.get("config", {})):
        return
    g["queue"] = room.get("spares", {}).pop(deck_key(g["config"]), [])
    if len(g["queue"]) >= START_CARDS:
        g.update(state="READY", refilling=False)


async def generation(rid, gid, config, excluded, count):
    published = 0

    async def publish(cards):
        # Let the game start on the first usable cards; the rest arrive in the background.
        nonlocal published
        async with locks[rid]:
            room = await repo.get(rid)
            if room and room["game"] and room["game"]["id"] == gid:
                add_cards(room, cards)
                published += len(cards)
                await persist(room)

    try:
        cards = await generate_batch(OpenAIProvider(config.get("game_type", "taboo")), config, excluded, count, RETRIES, publish)
        error = None
    except IncompleteBatch as exc:
        cards = exc.cards
        error = f"Wygenerowano {len(cards)} z {count} brakujących kart. Zapisano postęp — kliknij Ponów, aby uzupełnić karty."
        if exc.last_error:
            error += f" Błąd API: {exc.last_error}. Szczegóły w logach backendu."
    except Exception:
        cards = []
        error = "Card generation failed. Check the API key/model or retry."
    async with locks[rid]:
        room = await repo.get(rid)
        if not room or not room["game"] or room["game"]["id"] != gid:
            return
        g = room["game"]
        g["refilling"] = False
        g["error"] = error
        add_cards(room, cards[published:])
        # A partial refill with usable cards is progress, not a blocking failure.
        # Subsequent game commands top up the queue again when necessary.
        if cards and g["state"] != "GENERATING":
            g["error"] = None
        # Provider failure is recoverable via retry, with no automatic unbounded loop.
        await persist(room)


async def spy_generation(rid, gid, config, locations, questions, used):
    locations, questions, error = await generate_content(OpenAIProvider(), config, locations, questions, RETRIES, used)
    async with locks[rid]:
        room = await repo.get(rid)
        if not room or not room["game"] or room["game"]["id"] != gid:
            return
        g = room["game"]
        g.update(locations=locations, questions=questions, refilling=False, error=error)
        if not error:
            g["state"] = "READY"
            # Later games in this room must not repeat a location.
            room.setdefault("spy_locations", []).extend(locations)
        await persist(room)


async def revolver_ai(rid, gid, wid, request_id, context):
    from .revolver_ai import respond
    try:
        text = await respond(OpenAIProvider(), context)
        error = None
    except Exception:
        text = None
        error = "AI nie odpowiedziało. Prowadzący może ponowić próbę lub pominąć hasło."
    async with locks[rid]:
        room = await repo.get(rid)
        g = room and room.get("game")
        w = g and g.get("word")
        if not (g and g["id"] == gid and w and w["id"] == wid and w.get("ai_request") == request_id):
            return
        if error:
            w.update(ai_request=None, ai_error=error)
        else:
            kind, actor = revolver.expected_speaker(g)
            revolver.record_text(g, kind, actor, text)
        g["revision"] += 1
        await persist(room)


def launch_ai(room):
    rid, g = room["id"], room["game"]
    w = g and g.get("word")
    request_id = w.get("ai_request") if revolver.is_revolver(g) and w else None
    previous = ai_tasks.get(rid)
    if previous and previous[0] == request_id and not previous[1].done():
        return
    if previous:
        previous[1].cancel()
        ai_tasks.pop(rid, None)
    if request_id:
        ai_tasks[rid] = (request_id, asyncio.create_task(
            revolver_ai(rid, g["id"], w["id"], request_id, revolver.ai_context(g))))


def launch(room, force=False):
    launch_ai(room)
    rid, g = room["id"], room["game"]
    if spy.is_spy(g):
        if g["state"] == "GENERATING" and g["refilling"] and (rid not in tasks or tasks[rid].done()):
            tasks[rid] = asyncio.create_task(spy_generation(rid, g["id"], g["config"],
                                                        list(g["locations"]), list(g["questions"]),
                                                        list(room.get("spy_locations", []))))
        return
    if not g or g["state"] == "GAME_FINISHED" or (rid in tasks and not tasks[rid].done()):
        return
    if revolver.is_revolver(g) or e.is_ten_seconds(g.get("config", {})):
        if g["state"] == "GENERATING" and (g["refilling"] or force):
            g.update(refilling=True, error=None)
            target = g["config"]["rounds"] * 2 if e.is_ten_seconds(g.get("config", {})) else g["config"]["word_count"]
            count = target - len(g["queue"])
            tasks[rid] = asyncio.create_task(generation(rid, g["id"], g["config"], list(room["generated"]), count))
        return
    if g["refilling"] or (not g["error"] and len(g["queue"]) < THRESHOLD) or force:
        g["refilling"] = True
        g["error"] = None
        count = max(0, BATCH - len(g["queue"]))
        tasks[rid] = asyncio.create_task(generation(rid, g["id"], g["config"], list(room["generated"]), count))


async def ticker():
    while True:
        await asyncio.sleep(.2)
        for rid in list(known):
            async with locks[rid]:
                room = await repo.get(rid)
                if not room:
                    await close_room(rid, "Room expired")
                elif e.tick(room["game"], time.time()):
                    await persist(room)


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(ticker())
    yield
    task.cancel()
    for t in tasks.values():
        t.cancel()
    for _, t in ai_tasks.values():
        t.cancel()
    await repo.client.aclose()


app = FastAPI(lifespan=lifespan)


@app.get("/api/options")
async def options():
    origin = os.getenv("PUBLIC_ORIGIN", "").strip().rstrip("/")
    host = os.getenv("LAN_IP", "").strip()
    if not origin and host:
        origin = f"http://{host}:{os.getenv('PUBLIC_PORT', '8080')}"
    return {**OPTIONS, "inviteOrigin": origin}


@app.get("/api/invite-qr")
def invite_qr(url: HttpUrl):
    # Encode locally: the invitation is never sent to an external QR service.
    if len(str(url)) > 1024:
        raise HTTPException(422, "Invite URL is too long")
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=4)
    qr.add_data(str(url))
    qr.make(fit=True)
    svg = qr.make_image(image_factory=SvgPathFillImage).to_string()
    return Response(content=svg, media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


@app.post("/api/rooms")
async def create(data: ParticipantInput):
    try:
        p, token = e.new_player(nickname(data.nickname), data.team)
    except e.RuleError as err:
        raise HTTPException(400, str(err))
    for _ in range(50):
        rid = str(random.randint(100000, 999999))
        room = {"id": rid, "password": e.password_hash(data.password), "admin": p["id"],
                "players": [p], "game": None, "games": [], "generated": []}
        if await repo.create(room):
            known.add(rid)
            return {"roomId": rid, "token": token}
    raise HTTPException(503, "Unable to allocate room")


@app.post("/api/rooms/{rid}/join")
async def join(rid: str, data: ParticipantInput):
    async with locks[rid]:
        room = await repo.get(rid)
        if not room:
            raise HTTPException(404, "Room expired or not found")
        if not e.password_ok(data.password, room["password"]):
            raise HTTPException(403, "Incorrect password")
        if len(room["players"]) >= 20:
            raise HTTPException(409, "Room is full")
        if data.team == "neutral":
            raise HTTPException(400, "Select a team")
        try:
            p, token = e.new_player(nickname(data.nickname), data.team, bool(room["game"]))
        except e.RuleError as err:
            raise HTTPException(400, str(err))
        room["players"].append(p)
        if not await persist(room, True):
            raise HTTPException(410, "Room expired")
        known.add(rid)
        return {"roomId": rid, "token": token}


def command(room, pid, msg):
    action = msg.get("action")
    g = room["game"]
    admin = pid == room["admin"]
    p = e.player(room, pid)
    now = time.time()
    if action == "leave":
        e.require(not admin, "Transfer administration or close room first")
        if g:
            if g["state"] == "TURN_ACTIVE" and g["turn"]["player"] == pid:
                e.pause(g, now)
            p.update(connected=False, left=True)
            if spy.is_spy(g):
                spy.player_left(room, pid)
        else:
            room["players"].remove(p)
        return "leave"
    if revolver.is_revolver(g) and isinstance(action, str) and action.startswith("revolver"):
        revolver.command(room, pid, msg)
        return
    if revolver.is_revolver(g):
        e.require(action in ("close", "password", "transfer", "retry", "cancel", "lobby", "preview"),
                  "Ta akcja nie jest dostępna w grze Rewolwer")
    if spy.is_spy(g) and isinstance(action, str) and action.startswith("spy"):
        spy.command(room, pid, msg)
        return
    if spy.is_spy(g):
        e.require(action in ("close", "password", "transfer", "retry", "cancel", "lobby"),
                  "Ta akcja nie jest dostępna w grze Szpieg")
    if g and e.is_ten_seconds(g.get("config", {})) and action == "tenScore":
        e.require(admin, "Administrator only")
        e.ten_score(g, pid, msg, now)
        return
    if action == "resolve":
        e.require(g and g["turn"] and (admin or g["turn"]["player"] == pid), "Not authorized")
        e.resolve(g, pid, msg.get("turnId"), msg.get("cardId"), msg.get("outcome"), msg.get("team"), now)
        return
    if action == "start":
        e.require(g and g["state"] in ("READY", "BETWEEN_TURNS"), "Not ready for next turn")
        e.require(g["index"] < len(g["plan"]), "Game finished")
        next_turn = g["plan"][g["index"]]
        e.require(admin or next_turn["player"] == pid, "Only the next player or administrator can start")
        e.require(msg.get("turnId") == next_turn["id"], "Stale turn")
        e.require(e.player(room, next_turn["player"])["connected"], "Player unavailable")
        e.require(e.player(room, room["admin"])["connected"], "Administrator unavailable")
        e.start_turn(g, now)
        return
    e.require(admin, "Administrator only")
    if action == "close":
        return "close"
    if action == "password":
        password = msg.get("password")
        e.require(isinstance(password, str) and 1 <= len(password) <= 128, "Invalid password")
        room["password"] = e.password_hash(password)
    elif action == "transfer":
        target = e.player(room, msg.get("player"))
        e.require(target["connected"] and target["id"] != pid, "Select a connected participant")
        room["admin"] = target["id"]
        if g and g["turn"]:
            g["turn"]["revealed"] = False
        if g:
            g["preview"] = False
        if spy.is_spy(g) and g["round"]:
            g["round"]["revealed_to"] = None
    elif action in ("team", "remove"):
        e.require(not g, "Lobby only")
        target = e.player(room, msg.get("player"))
        if action == "remove":
            e.require(target["id"] != pid, "Cannot remove administrator")
            room["players"].remove(target)
            return ("remove", target["id"])
        team = msg.get("team")
        e.require(team in e.TEAMS or team == "neutral" and target["id"] == pid, "Invalid team")
        target["team"] = team
    elif action == "setup":
        e.require(not g, "Game already exists")
        try:
            raw = msg.get("config")
            schema = {"spy": SpyConfig, "revolver": RevolverConfig, "ten_seconds": TenSecondsConfig}.get(raw.get("game_type"), Config) if isinstance(raw, dict) else Config
            config = schema.model_validate(raw).model_dump()
        except ValidationError:
            raise e.RuleError("Invalid game configuration")
        room["game"] = e.new_game(room, config)
        use_spares(room)
    else:
        e.require(g, "No game")
        if action == "retry":
            e.require(g["error"] and not g["refilling"], "No retry needed")
            g["refilling"] = True
            g["error"] = None
        elif action == "cancel":
            e.require(g["state"] == "GENERATING" and not g["refilling"], "Cannot cancel now")
            keep_spares(room, g)
            room["game"] = None
        elif action == "preview":
            e.require(not e.is_ten_seconds(g.get("config", {})), "Questions stay hidden until the turn starts")
            e.require(g["state"] == "READY", "Preview is only available before play")
            g["preview"] = not g["preview"]
            g["previewed"] = True
        elif action == "reveal":
            e.require(g["state"] == "TURN_ACTIVE" and g["turn"]["card"], "No active card")
            e.require(g["turn"]["id"] == msg.get("turnId") and g["turn"]["card"]["id"] == msg.get("cardId"), "Stale card or turn")
            g["turn"]["revealed"] = True
        elif action == "pause":
            e.pause(g, now)
        elif action == "resume":
            e.require(g["turn"] and e.player(room, g["turn"]["player"])["connected"], "Active player unavailable")
            e.resume(g, now)
        elif action == "end":
            e.end_turn(g)
        elif action == "skipPlayer":
            e.skip_player(room, g, msg.get("player"))
        elif action == "correct":
            e.require(g["turn"] and g["turn"]["id"] == msg.get("turnId"), "Stale turn")
            e.correct(g, pid, msg.get("cardId"), msg.get("points"), msg.get("team"))
        elif action == "confirm":
            e.require(g["turn"] and g["turn"]["id"] == msg.get("turnId"), "Stale turn")
            e.confirm(g)
        elif action == "reorder":
            e.reorder(room, g, msg.get("players"))
        elif action in ("lobby", "finishGame"):
            if action == "finishGame":
                e.finish_game(g, msg.get("gameId"), msg.get("turnId"))
            else:
                e.require(g["state"] == "GAME_FINISHED", "Game not finished")
            task = tasks.pop(room["id"], None)
            if task and not task.done():
                task.cancel()
            keep_spares(room, g)
            room["games"].append(g)
            room["game"] = None
            # Unlike a lost connection, leaving is final: free the place before the next game.
            room["players"] = [member for member in room["players"] if not member.get("left")]
            for member in room["players"]:
                member["waiting"] = False
        else:
            raise e.RuleError("Unknown command")


@app.websocket("/ws/{rid}")
async def websocket(ws: WebSocket, rid: str):
    await ws.accept()
    pid = None
    try:
        auth = await asyncio.wait_for(ws.receive_json(), 10)
        async with locks[rid]:
            room = await repo.get(rid)
            token = auth.get("token") if isinstance(auth, dict) else None
            pid = e.authenticate(room, token) if room and isinstance(token, str) else None
            if not pid:
                await send(ws, {"type": "closed", "message": "Room expired or session invalid"})
                return
            # One live connection per participant; a refresh replaces the old socket.
            for old, old_pid in list(sockets[rid].items()):
                if old_pid == pid:
                    sockets[rid].pop(old)
                    with suppress(Exception):
                        await old.close()
            # Recover connection flags after backend restart.
            sockets[rid][ws] = pid
            live = set(sockets[rid].values())
            for p in room["players"]:
                p["connected"] = p["id"] in live
            g = room["game"]
            e.tick(g, time.time())
            if g and g["state"] == "TURN_ACTIVE" and not {g["turn"]["player"], room["admin"]}.issubset(live):
                e.pause(g, time.time())
            known.add(rid)
            # Replace unused cards from older generation policies, preserving
            # the active card, attempts and scores on reconnect.
            if g and not spy.is_spy(g) and not revolver.is_revolver(g) and g["state"] != "GAME_FINISHED" and g.get("card_policy") != e.card_policy(g["config"]):
                g.update(queue=[], card_policy=e.card_policy(g["config"]), error=None, refilling=True)
                if g["state"] == "READY":
                    g["state"] = "GENERATING"
            launch(room)
            await persist(room)
        while True:
            msg = await ws.receive_json()
            async with locks[rid]:
                room = await repo.get(rid)
                if not room:
                    await close_room(rid, "Room expired")
                    return
                if sockets[rid].get(ws) != pid or not any(p["id"] == pid for p in room["players"]):
                    return
                if e.tick(room["game"], time.time()):
                    await persist(room)
                try:
                    e.require(isinstance(msg, dict), "Invalid command")
                    result = command(room, pid, msg)
                except e.RuleError as err:
                    await send(ws, {"type": "error", "message": str(err)})
                    continue
                if result == "close":
                    await repo.delete(rid)
                    await close_room(rid, "Administrator closed the room")
                    return
                if result == "leave" or isinstance(result, tuple):
                    leaving = pid if result == "leave" else result[1]
                    for client, member in list(sockets[rid].items()):
                        if member == leaving:
                            sockets[rid].pop(client)
                            await send(client, {"type": "closed", "message": "You left the room" if result == "leave" else "Removed by administrator"})
                            with suppress(Exception):
                                await client.close()
                launch(room)
                await persist(room, True)
                if result == "leave":
                    return
    except (WebSocketDisconnect, asyncio.TimeoutError, ValueError):
        pass
    finally:
        async with locks[rid]:
            if sockets[rid].pop(ws, None):
                room = await repo.get(rid)
                if room:
                    p = next((p for p in room["players"] if p["id"] == pid), None)
                    if p:
                        p["connected"] = False
                    g = room["game"]
                    if g and g["state"] == "TURN_ACTIVE" and pid in (room["admin"], g["turn"]["player"]):
                        if not e.tick(g, time.time()):
                            e.pause(g, time.time())
                    await persist(room)
        with suppress(Exception):
            await ws.close()
