"""Untimed team game, optionally with one text-only AI participant."""
from . import engine as e


def is_revolver(game):
    return bool(game and game.get("config", {}).get("game_type") == "revolver")


def new_game(room, config):
    players = [p for p in room["players"] if not p["waiting"] and not p.get("left")
               and p["team"] in e.TEAMS and (config["admin_playing"] or p["id"] != room["admin"])]
    e.require(not config["admin_playing"] or any(p["id"] == room["admin"] for p in players),
              "Grający administrator musi należeć do drużyny")
    bot = None
    if config.get("ai_team"):
        e.require(any(p["team"] == config["ai_team"] for p in players), "AI potrzebuje partnera w drużynie")
        bot = dict(id=e.uid(), nickname="AI", team=config["ai_team"], connected=True, waiting=False, bot=True)
        players = [*players, bot]
    e.require(4 <= len(players) <= 20, "Rewolwer wymaga od 4 do 20 aktywnych graczy")
    queues = {t: [p["id"] for p in players if p["team"] == t] for t in e.TEAMS}
    e.require(all(len(q) >= 2 for q in queues.values()), "Każda drużyna musi mieć co najmniej 2 aktywnych graczy")
    return dict(id=e.uid(), config=config, state="GENERATING", error=None, refilling=True,
                queue=[], queues=queues, clue_cursors=dict.fromkeys(e.TEAMS, 0),
                index=0, word=None, turn=None, preview=False, revision=0,
                scores=dict.fromkeys(e.TEAMS, 0), bot=bot)


def guesser(queue, index):
    """Rotate every word, shifting even queues by one after each full cycle.

    Starting teams alternate, so without the shift an even team would always
    start with the same half of its players and the rest might never answer.
    """
    size = len(queue)
    return queue[(index + (index // size if size % 2 == 0 else 0)) % size]


def clue_cursor(game, team):
    queue = game["queues"][team]
    cursor = game["clue_cursors"][team]
    # Bound the search and select only an eligible partner, also for stored games.
    for offset in range(len(queue)):
        candidate = cursor + offset
        if queue[candidate % len(queue)] != game["word"]["guessers"][team]:
            return candidate
    raise e.RuleError("Brak podpowiadającego innego niż zgadujący")


def next_clue(game, team):
    queue = game["queues"][team]
    cursor = clue_cursor(game, team)
    clue_giver = queue[cursor % len(queue)]
    validate_pair(game, team, clue_giver)
    game["word"]["clueGiver"] = clue_giver
    game["clue_cursors"][team] = cursor + 1
    game["word"].update(exchange=[], ai_request=None, ai_error=None)


def can_skip_clue_giver(game):
    """Only a human who has not given the clue yet, with another teammate besides the guesser."""
    word = game["word"]
    return (len(game["queues"][word["team"]]) > 2 and not word.get("exchange")
            and word["clueGiver"] != (game.get("bot") or {}).get("id"))


def team_after_wrong(game):
    """The team that plays if the current answer is wrong, or None when attempts run out."""
    word, limit = game["word"], game["config"]["max_attempts"]
    team = word["team"]
    other = e.TEAMS[1 - e.TEAMS.index(team)]
    if word["attempts"][other] < limit:
        return other
    return team if word["attempts"][team] + 1 < limit else None


def upcoming(game):
    team = team_after_wrong(game)
    if team is None:
        return None
    queue = game["queues"][team]
    return dict(team=team, clueGiver=queue[clue_cursor(game, team) % len(queue)])


def start_word(game):
    index = game["index"]
    team = e.TEAMS[index % 2]
    game["word"] = dict(id=e.uid(), team=team, card=game["queue"].pop(0),
                        guessers={t: guesser(q, index) for t, q in game["queues"].items()},
                        attempts=dict.fromkeys(e.TEAMS, 0), revealed_to=None)
    game["word"]["history"] = []
    game.update(state="WORD_ACTIVE", preview=False)
    next_clue(game, team)


def advance(game):
    game["index"] += 1
    if game["index"] == game["config"]["word_count"]:
        game.update(state="GAME_FINISHED", word=None)
    else:
        start_word(game)


def command(room, pid, msg):
    game = room["game"]
    action = msg.get("action")
    if action != "revolverText":
        e.require(pid == room["admin"], "Administrator only")
    e.require(game["id"] == msg.get("gameId"), "Stale game")
    e.require(type(msg.get("revision")) is int and msg["revision"] == game["revision"], "Stale action")
    if action == "revolverStart":
        e.require(game["state"] == "READY" and len(game["queue"]) == game["config"]["word_count"],
                  "Wszystkie hasła muszą być gotowe przed startem")
        # A participant may explicitly leave while content is being generated.
        # Locked/disconnected phones keep their place, just as in the other games.
        queues = {t: [member for member in q if member == (game.get("bot") or {}).get("id")
                     or not e.player(room, member).get("left")]
                  for t, q in game["queues"].items()}
        e.require(all(len(q) >= 2 for q in queues.values()),
                  "Każda drużyna musi mieć co najmniej 2 aktywnych graczy")
        game["queues"] = queues
        start_word(game)
    elif action == "revolverFinish":
        e.require(game["state"] in ("READY", "WORD_ACTIVE"), "Gra nie jest aktywna")
        game.update(state="GAME_FINISHED", word=None, preview=False, ended_early=True)
    else:
        e.require(game["state"] == "WORD_ACTIVE", "Hasło nie jest aktywne")
        word = game["word"]
        team = word["team"]
        if action in ("revolverText", "revolverAI"):
            e.require(game.get("bot"), "AI nie uczestniczy w tej grze")
            e.require(msg.get("wordId") == word["id"], "Stale word")
            kind, actor = expected_speaker(game)
            e.require(actor, "Prowadzący musi ocenić odpowiedź")
            if action == "revolverText":
                e.require(actor != game["bot"]["id"], "Teraz kolej AI")
                e.require(pid == room["admin"] or pid == actor, "Teraz kolej innego gracza")
                text = validate_text(msg.get("text"), kind)
                record_text(game, kind, actor, text)
            else:
                e.require(actor == game["bot"]["id"], "Teraz kolej człowieka")
                e.require(not word.get("ai_request"), "AI już odpowiada")
                word.update(ai_request=e.uid(), ai_error=None)
        elif action == "revolverCorrect":
            require_answer(game)
            game["scores"][team] += 1
            advance(game)
        elif action == "revolverSkip":
            advance(game)
        elif action == "revolverWrong":
            require_answer(game)
            following = team_after_wrong(game)
            word["attempts"][team] += 1
            if following is None:
                advance(game)
            else:
                word["team"] = following
                next_clue(game, following)
        elif action == "revolverSkipPlayer":
            e.require(can_skip_clue_giver(game), "Nie ma kto zastąpić podpowiadającego")
            next_clue(game, team)
        elif action == "revolverReveal":
            e.require(pid not in word["guessers"].values(), "Zgadujący nie może zobaczyć hasła")
            word["revealed_to"] = pid
        elif action == "revolverScore":
            target, delta = msg.get("team"), msg.get("delta")
            e.require(target in e.TEAMS and type(delta) is int and delta in (-1, 1), "Invalid correction")
            game["scores"][target] += delta
        else:
            raise e.RuleError("Unknown command")
    game["revision"] += 1


def expected_speaker(game):
    word = game["word"]
    count = len(word.get("exchange", []))
    if count == 0:
        return "clue", word["clueGiver"]
    if count == 1:
        return "guess", word["guessers"][word["team"]]
    return None, None


def require_answer(game):
    if game.get("bot"):
        e.require(len(game["word"].get("exchange", [])) == 2, "Najpierw zapisz podpowiedź i odpowiedź")


def validate_text(text, kind):
    e.require(isinstance(text, str), "Wpisz wypowiedź")
    text = " ".join(text.split())
    e.require(0 < len(text) <= 100, "Wpisz od 1 do 100 znaków")
    if kind == "clue":
        e.require(len(text.split()) == 1 and any(c.isalpha() for c in text), "Podpowiedź musi być jednym słowem")
    return text


def record_text(game, kind, actor, text):
    word = game["word"]
    entry = dict(kind=kind, player=actor, team=word["team"], text=text)
    word["history"].append(entry)
    word["exchange"].append(entry)
    word.update(ai_request=None, ai_error=None)


def ai_context(game):
    """Allowlist the current player's knowledge; a guessing AI never receives the card.

    Phones capitalize at random, so letter case is dropped from what the AI reads.
    """
    kind, actor = expected_speaker(game)
    e.require(game.get("bot") and actor == game["bot"]["id"], "Teraz kolej człowieka")
    data = dict(role=kind, team=game["bot"]["team"], language=game["config"]["language"],
                history=[dict(item, text=item["text"].lower()) for item in game["word"]["history"]])
    if kind == "clue":
        data["target"] = game["word"]["card"]["word"]
    return data


def summary(game):
    return dict(id=game["id"], config=game["config"], scores=dict(game["scores"]), turns=[],
                completedWords=game["index"], endedEarly=game.get("ended_early", False))


def validate_pair(game, team, clue_giver):
    e.require(clue_giver in game["queues"][team]
              and clue_giver != game["word"]["guessers"][team],
              "Podpowiadający i zgadujący muszą być różnymi graczami")


def snapshot(game, pid, admin):
    data = {k: game[k] for k in ("id", "config", "state", "error", "refilling", "index", "revision")}
    data.update(scores=dict(game["scores"]), turn=None, next=None, plan=[], cardsRemaining=len(game["queue"]))
    if game.get("bot"):
        data["bot"] = dict(game["bot"])
    word = game["word"]
    if word:
        validate_pair(game, word["team"], word["clueGiver"])
        participant = any(pid in q for q in game["queues"].values())
        guesser = pid in word["guessers"].values()
        data["role"] = "guesser" if guesser else "clue" if participant else "spectator"
        data["word"] = {k: word[k] for k in ("id", "team", "guessers", "clueGiver")}
        data["word"]["upcoming"] = upcoming(game)
        data["word"]["canSkipPlayer"] = can_skip_clue_giver(game)
        data["word"]["remaining"] = {t: game["config"]["max_attempts"] - a for t, a in word["attempts"].items()}
        if game.get("bot"):
            kind, actor = expected_speaker(game)
            data["word"].update(history=[dict(item) for item in word["history"]],
                                 speaker=actor, speechKind=kind, aiPending=bool(word.get("ai_request")),
                                 aiError=word.get("ai_error"), answerReady=actor is None)
        if not guesser and (participant or admin and word["revealed_to"] == pid):
            data["word"]["card"] = dict(word["card"])
    if admin and game["preview"] and game["state"] == "READY":
        data["preview"] = [dict(c) for c in game["queue"]]
    if game["state"] == "GAME_FINISHED":
        data["summary"] = summary(game)
    return data
