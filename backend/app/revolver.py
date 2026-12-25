"""Untimed verbal team game. Only the moderator changes the server-side state."""
from . import engine as e


def is_revolver(game):
    return bool(game and game.get("config", {}).get("game_type") == "revolver")


def new_game(room, config):
    players = [p for p in room["players"] if not p["waiting"] and not p.get("left")
               and p["team"] in e.TEAMS and (config["admin_playing"] or p["id"] != room["admin"])]
    e.require(not config["admin_playing"] or any(p["id"] == room["admin"] for p in players),
              "Grający administrator musi należeć do drużyny")
    e.require(4 <= len(players) <= 20, "Rewolwer wymaga od 4 do 20 aktywnych graczy")
    queues = {t: [p["id"] for p in players if p["team"] == t] for t in e.TEAMS}
    e.require(all(len(q) >= 2 for q in queues.values()), "Każda drużyna musi mieć co najmniej 2 aktywnych graczy")
    return dict(id=e.uid(), config=config, state="GENERATING", error=None, refilling=True,
                queue=[], queues=queues, clue_cursors=dict.fromkeys(e.TEAMS, 0),
                index=0, word=None, turn=None, preview=False, revision=0,
                scores=dict.fromkeys(e.TEAMS, 0))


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
    while queue[cursor % len(queue)] == game["word"]["guessers"][team]:
        cursor += 1
    return cursor


def next_clue(game, team):
    queue = game["queues"][team]
    cursor = clue_cursor(game, team)
    game["word"]["clueGiver"] = queue[cursor % len(queue)]
    game["clue_cursors"][team] = cursor + 1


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
    e.require(pid == room["admin"], "Administrator only")
    e.require(game["id"] == msg.get("gameId"), "Stale game")
    e.require(type(msg.get("revision")) is int and msg["revision"] == game["revision"], "Stale action")
    action = msg.get("action")
    if action == "revolverStart":
        e.require(game["state"] == "READY" and len(game["queue"]) == game["config"]["word_count"],
                  "Wszystkie hasła muszą być gotowe przed startem")
        # A participant may explicitly leave while content is being generated.
        # Locked/disconnected phones keep their place, just as in the other games.
        queues = {t: [member for member in q if not e.player(room, member).get("left")]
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
        if action == "revolverCorrect":
            game["scores"][team] += 1
            advance(game)
        elif action == "revolverSkip":
            advance(game)
        elif action == "revolverWrong":
            following = team_after_wrong(game)
            word["attempts"][team] += 1
            if following is None:
                advance(game)
            else:
                word["team"] = following
                next_clue(game, following)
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


def summary(game):
    return dict(id=game["id"], config=game["config"], scores=dict(game["scores"]), turns=[],
                completedWords=game["index"], endedEarly=game.get("ended_early", False))


def snapshot(game, pid, admin):
    data = {k: game[k] for k in ("id", "config", "state", "error", "refilling", "index", "revision")}
    data.update(scores=dict(game["scores"]), turn=None, next=None, plan=[], cardsRemaining=len(game["queue"]))
    word = game["word"]
    if word:
        participant = any(pid in q for q in game["queues"].values())
        guesser = pid in word["guessers"].values()
        data["role"] = "guesser" if guesser else "clue" if participant else "spectator"
        data["word"] = {k: word[k] for k in ("id", "team", "guessers", "clueGiver")}
        data["word"]["upcoming"] = upcoming(game)
        data["word"]["remaining"] = {t: game["config"]["max_attempts"] - a for t, a in word["attempts"].items()}
        if not guesser and (participant or admin and word["revealed_to"] == pid):
            data["word"]["card"] = dict(word["card"])
    if admin and game["preview"] and game["state"] == "READY":
        data["preview"] = [dict(c) for c in game["queue"]]
    if game["state"] == "GAME_FINISHED":
        data["summary"] = summary(game)
    return data
