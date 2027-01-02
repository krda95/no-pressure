"""Pure state transitions for the single-process MVP."""
import hashlib
import hmac
import random
import secrets
import time
import uuid
from collections import Counter

from . import spy, revolver

TEAMS = ("yellow", "red")
CARD_POLICY = 2
LETTER_CARD_POLICY = 3
TEN_SECONDS_CARD_POLICY = 4


def card_policy(config):
    return TEN_SECONDS_CARD_POLICY if is_ten_seconds(config) else LETTER_CARD_POLICY if config.get("game_type") == "letter" else CARD_POLICY


def is_ten_seconds(config):
    return config.get("game_type") == "ten_seconds"


class RuleError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise RuleError(message)


def uid():
    return uuid.uuid4().hex


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + ":" + hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 120_000).hex()


def password_ok(password, hashed):
    return hmac.compare_digest(password_hash(password, hashed.split(":")[0]), hashed)


def new_player(nickname, team, waiting=False):
    token = secrets.token_urlsafe(32)
    return {"id": uid(), "nickname": nickname, "team": team, "credential": hashlib.sha256(token.encode()).hexdigest(),
            "connected": False, "waiting": waiting}, token


def authenticate(room, token):
    digest = hashlib.sha256(token.encode()).hexdigest()
    return next((p["id"] for p in room["players"] if hmac.compare_digest(p["credential"], digest)), None)


def player(room, pid):
    p = next((p for p in room["players"] if p["id"] == pid), None)
    require(p is not None, "Player not found")
    return p


def plan(players, rounds):
    # A locked phone looks disconnected, so connection status must not cost anyone their turns.
    queues = {t: [p["id"] for p in players if p["team"] == t and not p["waiting"]] for t in TEAMS}
    require(all(queues.values()), "Każda drużyna musi mieć przynajmniej jednego gracza")
    for q in queues.values():
        random.shuffle(q)
    teams = list(TEAMS)
    random.shuffle(teams)
    names = {p["id"]: p["nickname"] for p in players}
    return [{"id": uid(), "player": queues[t][i % len(queues[t])], "playerName": names[queues[t][i % len(queues[t])]], "team": t, "round": i+1}
            for i in range(rounds) for t in teams]


def new_game(room, config):
    if config.get("game_type") == "revolver":
        return revolver.new_game(room, config)
    if config.get("game_type") == "spy":
        return spy.new_game(room, config)
    return {"id": uid(), "config": config, "card_policy": card_policy(config), "state": "GENERATING", "error": None, "refilling": True,
            "queue": [], "plan": plan(room["players"], config["rounds"]), "index": 0,
            "turns": [], "turn": None, "preview": False}


def scores(turns):
    result = dict.fromkeys(TEAMS, 0)
    for turn in turns:
        for attempt in turn["attempts"]:
            result[attempt["team"]] += attempt["points"]
    return result


def game_scores(game):
    if revolver.is_revolver(game):
        return dict(game["scores"])
    if spy.is_spy(game):
        return spy.game_scores(game)
    # Current attempts are provisional until review; confirm moves the same
    # turn to history, so it must never be counted twice.
    return scores(game["turns"] + ([game["turn"]] if game["turn"] else []))


def total_scores(room):
    result = dict.fromkeys(TEAMS, 0)
    for game in room["games"] + ([room["game"]] if room["game"] else []):
        for team, count in game_scores(game).items():
            result[team] += count
    return result


def issue(game, now):
    turn = game["turn"]
    turn["revealed"] = False
    if not game["queue"]:
        pause(game, now)
        turn["waiting"] = True
        return
    turn["card"] = game["queue"].pop(0)
    turn["waiting"] = False


def start_turn(game, now):
    require(game["state"] in ("READY", "BETWEEN_TURNS"), "Not ready for next turn")
    require(game["queue"], "Waiting for cards")
    turn = dict(game["plan"][game["index"]], attempts=[], card=None, revealed=False, waiting=False,
                deadline=now+game["config"]["duration"], remaining=game["config"]["duration"])
    game["turn"] = turn
    game["preview"] = False
    game["state"] = "TURN_ACTIVE"
    issue(game, now)
    if is_ten_seconds(game["config"]):
        turn["attempts"].append(attempt(turn, "unresolved", turn["team"], "server"))
        turn["scoreActions"] = []


def pause(game, now):
    require(game["state"] == "TURN_ACTIVE", "Turn is not active")
    turn = game["turn"]
    turn["remaining"] = max(0, turn["deadline"]-now)
    turn["deadline"] = None
    turn["revealed"] = False
    game["state"] = "TURN_PAUSED"


def resume(game, now):
    require(game["state"] == "TURN_PAUSED", "Turn is not paused")
    turn = game["turn"]
    require(turn["card"] or game["queue"], "Waiting for cards")
    turn["deadline"] = now+turn["remaining"]
    game["state"] = "TURN_ACTIVE"
    if not turn["card"]:
        issue(game, now)


def attempt(turn, outcome, team, resolver):
    return {"card": turn["card"], "outcome": outcome, "points": {"correct": 1, "skip": -1, "violation": -1, "unresolved": 0}[outcome],
            "team": team, "resolver": resolver, "corrections": []}


def end_turn(game):
    require(game["state"] in ("TURN_ACTIVE", "TURN_PAUSED"), "No running turn")
    turn = game["turn"]
    if turn["card"] and not is_ten_seconds(game["config"]):
        turn["attempts"].append(attempt(turn, "unresolved", turn["team"], "server"))
    turn.update(card=None, revealed=False, deadline=None, waiting=False, remaining=0)
    game["state"] = "TURN_REVIEW"


def tick(game, now):
    if game and game["state"] == "TURN_ACTIVE" and now >= game["turn"]["deadline"]:
        end_turn(game)
        return True
    return False


def resolve(game, pid, turn_id, card_id, outcome, team, now):
    require(not is_ten_seconds(game["config"]), "Use the answer counter")
    require(game["state"] == "TURN_ACTIVE", "Turn is not active")
    turn = game["turn"]
    require(now < turn["deadline"], "Turn has ended")
    require(turn["id"] == turn_id and turn["card"] and turn["card"]["id"] == card_id, "Stale card or turn")
    require(outcome in ("correct", "skip", "violation"), "Invalid outcome")
    if outcome == "correct" and game["config"]["mode"] == "all":
        require(team in TEAMS, "Select guessing team")
    else:
        team = turn["team"]
    turn["attempts"].append(attempt(turn, outcome, team, pid))
    turn["card"] = None
    issue(game, now)


def correct(game, pid, card_id, points, team):
    require(not is_ten_seconds(game["config"]), "Use the turn score correction")
    require(game["state"] == "TURN_REVIEW", "Review is not active")
    require(type(points) is int and points in (-1, 0, 1) and team in TEAMS, "Invalid correction")
    a = next((a for a in game["turn"]["attempts"] if a["card"]["id"] == card_id), None)
    require(a is not None, "Attempt not found")
    a["corrections"].append({"by": pid, "from": {"points": a["points"], "team": a["team"]},
                             "to": {"points": points, "team": team}})
    a.update(points=points, team=team, outcome="corrected")


def ten_score(game, pid, msg, now):
    require(is_ten_seconds(game["config"]), "Wrong game")
    require(game["id"] == msg.get("gameId"), "Stale game")
    turn = game["turn"]
    require(turn and turn["id"] == msg.get("turnId"), "Stale turn")
    require(game["state"] in ("TURN_ACTIVE", "TURN_REVIEW"), "Scoring is not available")
    require(msg.get("state") == game["state"], "Stale scoring phase")
    delta = msg.get("delta")
    require(type(delta) is int and delta in (-1, 1), "Invalid score change")
    if game["state"] == "TURN_ACTIVE":
        require(delta == 1 and now < turn["deadline"], "Turn has ended or invalid correction")
    action_id = msg.get("actionId")
    require(isinstance(action_id, str) and 1 <= len(action_id) <= 100, "Invalid action ID")
    require(action_id not in turn.get("scoreActions", []), "Score action already applied")
    require(turn["attempts"], "No question was played")
    a = turn["attempts"][0]
    require(a["points"] + delta >= 0, "Turn score cannot be negative")
    turn.setdefault("scoreActions", []).append(action_id)
    if game["state"] == "TURN_REVIEW":
        a["corrections"].append({"by": pid, "from": a["points"], "to": a["points"] + delta})
    a["points"] += delta
    a["outcome"] = "counted"


def confirm(game):
    require(game["state"] == "TURN_REVIEW", "Review is not active")
    game["turns"].append(game["turn"])
    game["turn"] = None
    game["index"] += 1
    game["state"] = "GAME_FINISHED" if game["index"] == len(game["plan"]) else "BETWEEN_TURNS"


def finish_game(game, game_id, next_turn_id):
    require(game["id"] == game_id, "Stale game")
    require(game["state"] in ("READY", "BETWEEN_TURNS"), "Grę można zakończyć tylko między turami")
    require(game["plan"][game["index"]]["id"] == next_turn_id, "Stale turn")
    game.update(state="GAME_FINISHED", ended_early=True, refilling=False, error=None, preview=False)


def substitute(room, game):
    """Give the next turn to a teammate; return False when nobody is left to take it.

    The skipped player takes over the teammate's later turn, so nobody loses one.
    """
    planned = game["plan"][game["index"]]
    planned.setdefault("skipped", []).append(planned["player"])
    later = [slot for slot in game["plan"][game["index"] + 1:] if slot["team"] == planned["team"]]
    order = [slot["player"] for slot in later]
    available = [p for p in room["players"] if p["team"] == planned["team"] and not p["waiting"]
                 and not p.get("left") and p["id"] not in planned["skipped"]]
    if not available:
        return False
    # Prefer somebody reachable, then whoever plays soonest. A locked phone also looks disconnected.
    chosen = min(available, key=lambda p: (not p["connected"],
                                           order.index(p["id"]) if p["id"] in order else len(order)))
    if chosen["id"] in order:
        later[order.index(chosen["id"])].update(player=planned["player"], playerName=planned["playerName"])
    planned.update(player=chosen["id"], playerName=chosen["nickname"])
    return True


def skip_player(room, game, pid):
    require(game["state"] in ("READY", "BETWEEN_TURNS", "TURN_PAUSED"), "Cannot skip now")
    planned = game["plan"][game["index"]]
    require(planned["player"] == pid, "Stale player")
    if game["state"] != "TURN_PAUSED" and substitute(room, game):
        return
    if game["state"] == "TURN_PAUSED":
        end_turn(game)
        for a in game["turn"]["attempts"]:
            if a["points"] != 0:
                if is_ten_seconds(game["config"]):
                    a["corrections"].append({"by": room["admin"], "from": a["points"], "to": 0})
                    a["points"] = 0
                else:
                    correct(game, room["admin"], a["card"]["id"], 0, a["team"])
    else:
        game["turn"] = dict(planned, attempts=[], card=None, remaining=0, deadline=None, waiting=False)
        game["state"] = "TURN_REVIEW"


def reorder(room, game, ids):
    require(game["state"] in ("READY", "BETWEEN_TURNS", "TURN_ACTIVE", "TURN_PAUSED", "TURN_REVIEW"), "Cannot reorder now")
    offset = game["index"] + (1 if game["turn"] else 0)
    future = game["plan"][offset:]
    require(isinstance(ids, list) and all(isinstance(i, str) for i in ids) and len(ids) == len(future), "Invalid order")
    require(Counter(ids) == Counter(p["player"] for p in future), "Must preserve planned players")
    for slot, pid in zip(future, ids):
        require(player(room, pid)["team"] == slot["team"], "Must preserve team alternation")
    for slot, pid in zip(future, ids):
        slot["player"] = pid
        slot["playerName"] = player(room, pid)["nickname"]


def public_turn(turn, reveal=False, review=False, now=None):
    if not turn:
        return None
    data = {k: turn[k] for k in ("id", "player", "playerName", "team", "round", "remaining", "deadline", "waiting")}
    data["adminRevealed"] = bool(turn.get("revealed") and turn.get("card") and turn["deadline"] is not None)
    if turn["deadline"] is not None:
        data["remaining"] = max(0, turn["deadline"]-(now if now is not None else time.time()))
    if turn["deadline"] is not None and turn["card"]:
        data["cardId"] = turn["card"]["id"]
    if reveal and turn["card"]:
        data["card"] = turn["card"]
    if review:
        data["attempts"] = turn["attempts"]
        data["scores"] = scores([turn])
    return data


def summary(game):
    if revolver.is_revolver(game):
        return revolver.summary(game)
    if spy.is_spy(game):
        return spy.summary(game)
    return {"id": game["id"], "config": game["config"], "scores": scores(game["turns"]),
            "endedEarly": game.get("ended_early", False),
            "turns": [public_turn(t, review=True) for t in game["turns"]]}


def snapshot(room, pid, now=None):
    admin = pid == room["admin"]
    g = room["game"]
    data = {"id": room["id"], "me": pid, "admin": room["admin"],
            "players": [{k: p[k] for k in ("id", "nickname", "team", "connected", "waiting")} for p in room["players"]],
            "scores": total_scores(room), "games": [summary(x) for x in room["games"]], "game": None,
            "serverTime": now if now is not None else time.time()}
    if revolver.is_revolver(g):
        data["game"] = revolver.snapshot(g, pid, admin)
        if g.get("bot"):
            data["players"].append(dict(g["bot"]))
        return data
    if spy.is_spy(g):
        data["game"] = spy.snapshot(g, pid, admin)
        return data
    if g:
        t = g["turn"]
        reveal = bool(t and g["state"] == "TURN_ACTIVE" and (is_ten_seconds(g["config"]) or t["player"] == pid or admin and t["revealed"]))
        game = {k: g[k] for k in ("id", "config", "state", "plan", "index", "error", "refilling")}
        game["scores"] = game_scores(g)
        game["cardsRemaining"] = len(g["queue"])
        game["turn"] = public_turn(t, reveal, g["state"] == "TURN_REVIEW", now)
        if t and is_ten_seconds(g["config"]):
            game["turn"]["scores"] = scores([t])
        game["next"] = g["plan"][g["index"]] if g["index"] < len(g["plan"]) else None
        if admin and g["preview"] and g["state"] == "READY":
            game["preview"] = g["queue"]
        if g["state"] == "GAME_FINISHED":
            game["summary"] = summary(g)
        data["game"] = game
    return data
