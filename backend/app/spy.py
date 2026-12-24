"""Simultaneous, manually moderated Spy rounds. Secrets stay in server state."""
import copy
import random

from . import engine as e


def is_spy(game):
    return bool(game and game["config"].get("game_type") == "spy")


def participants(room, config):
    players = [p for p in room["players"] if p["connected"] and not p["waiting"]
               and p["team"] in e.TEAMS and (config["admin_playing"] or p["id"] != room["admin"])]
    e.require(not config["admin_playing"] or any(p["id"] == room["admin"] for p in players),
              "Grający administrator musi być połączony i należeć do drużyny")
    e.require(4 <= len(players) <= 20, "Szpieg wymaga od 4 do 20 aktywnych graczy")
    e.require(config["yellow_spies"] + config["red_spies"] > 0, "W grze musi uczestniczyć przynajmniej jeden szpieg")
    for team in e.TEAMS:
        count = config[f"{team}_spies"]
        e.require(0 <= count < sum(p["team"] == team for p in players),
                  "Każda drużyna musi mieć przynajmniej jednego zwykłego gracza")
    return [{k: p[k] for k in ("id", "nickname", "team")} for p in players]


def new_game(room, config):
    return {"id": e.uid(), "config": config, "state": "GENERATING", "error": None,
            "refilling": True, "participants": participants(room, config), "locations": [],
            "questions": [], "round": None, "rounds": [], "index": 0,
            "turn": None, "preview": False}


def game_scores(game):
    rounds = game["rounds"] + ([game["round"]] if game["state"] == "ROUND_ACTIVE" else [])
    return {t: sum(r["scores"][t] for r in rounds) for t in e.TEAMS}


def start_round(game):
    e.require(game["state"] in ("READY", "ROUND_SUMMARY"), "Nie można teraz rozpocząć rundy")
    index = len(game["rounds"])
    e.require(index < game["config"]["rounds"] and len(game["locations"]) > index,
              "Brak kolejnej rundy lub lokalizacji")
    roles = {p["id"]: "regular" for p in game["participants"]}
    for team in e.TEAMS:
        candidates = [p["id"] for p in game["participants"] if p["team"] == team]
        for pid in random.sample(candidates, game["config"][f"{team}_spies"]):
            roles[pid] = "spy"
    game["round"] = {"id": e.uid(), "round": index + 1, "location": game["locations"][index],
                     "roles": roles, "eliminated": [], "scores": dict.fromkeys(e.TEAMS, 0)}
    game.update(state="ROUND_ACTIVE", index=index)


def end_round(game):
    e.require(game["state"] == "ROUND_ACTIVE", "Runda nie jest aktywna")
    game["rounds"].append(copy.deepcopy(game["round"]))
    game["state"] = "GAME_FINISHED" if len(game["rounds"]) == game["config"]["rounds"] else "ROUND_SUMMARY"


def finish_game(game):
    """Administrator ends the game early; a round in progress still counts."""
    e.require(game["state"] in ("READY", "ROUND_ACTIVE", "ROUND_SUMMARY"), "Nie można teraz zakończyć gry")
    if game["state"] == "ROUND_ACTIVE":
        end_round(game)
    game.update(state="GAME_FINISHED", ended_early=len(game["rounds"]) < game["config"]["rounds"])


def adjust_score(game, team, delta):
    game["round"]["scores"][team] += delta
    if game["state"] != "ROUND_ACTIVE":
        # A finished round is stored as a separate copy in the history.
        game["rounds"][-1]["scores"][team] += delta


def command(room, pid, msg):
    game = room["game"]
    e.require(pid == room["admin"], "Administrator only")
    e.require(game["id"] == msg.get("gameId"), "Stale game")
    current = game["round"]
    e.require(msg.get("roundId") == (current["id"] if current else None), "Stale round")
    action = msg.get("action")
    if action == "spyNext":
        start_round(game)
        return
    if action == "spyFinish":
        finish_game(game)
        return
    if action in ("spyScore", "spyUndo"):
        # Mistakes often surface in the summary, so the latest round stays correctable.
        e.require(current and game["state"] in ("ROUND_ACTIVE", "ROUND_SUMMARY", "GAME_FINISHED"),
                  "Brak rundy do punktowania")
    else:
        e.require(game["state"] == "ROUND_ACTIVE", "Runda nie jest aktywna")
    if action == "spyScore":
        team, delta = msg.get("team"), msg.get("delta")
        e.require(team in e.TEAMS and type(delta) is int and -100 <= delta <= 100 and delta != 0,
                  "Podaj całkowitą korektę punktów od −100 do 100")
        adjust_score(game, team, delta)
        current["last_score"] = {"team": team, "delta": delta}
    elif action == "spyUndo":
        last = current.get("last_score")
        e.require(last, "Nie ma czego cofnąć")
        adjust_score(game, last["team"], -last["delta"])
        current["last_score"] = None
    elif action == "spyPlayer":
        target, eliminated = msg.get("player"), msg.get("eliminated")
        e.require(target in current["roles"] and type(eliminated) is bool, "Invalid participant status")
        if eliminated and target not in current["eliminated"]:
            current["eliminated"].append(target)
        elif not eliminated and target in current["eliminated"]:
            current["eliminated"].remove(target)
    elif action == "spyEnd":
        end_round(game)
    else:
        raise e.RuleError("Unknown Spy command")


def public_round(game, current):
    return {k: copy.deepcopy(current[k]) for k in ("id", "round", "location", "scores")} | {
        "players": [dict(p, role=current["roles"][p["id"]], eliminated=p["id"] in current["eliminated"])
                    for p in game["participants"]]}


def summary(game):
    return {"id": game["id"], "config": game["config"], "scores": game_scores(game), "turns": [],
            "spyRounds": [public_round(game, r) for r in game["rounds"]],
            "completedRounds": len(game["rounds"]), "endedEarly": game.get("ended_early", False)}


def snapshot(game, pid, admin):
    data = {k: copy.deepcopy(game[k]) for k in ("id", "config", "state", "error", "refilling", "index")}
    data.update(scores=game_scores(game), plan=[], turn=None, next=None, cardsRemaining=0,
                roundNumber=game["round"]["round"] if game["round"] else 1,
                roundId=game["round"]["id"] if game["round"] else None)
    if game["state"] == "ROUND_ACTIVE":
        current = game["round"]
        role = current["roles"].get(pid)
        eliminated = pid in current["eliminated"]
        data["participation"] = "eliminated" if eliminated else "active" if role else "spectator"
        if role and not eliminated:
            data["privateCard"] = {"role": role}
            if role == "regular":
                data["privateCard"]["location"] = current["location"]
        if admin:
            data["participants"] = [dict(p, eliminated=p["id"] in current["eliminated"])
                                    for p in game["participants"]]
    if admin and game["state"] in ("READY", "ROUND_ACTIVE"):
        data["questions"] = list(game["questions"])
    if admin and game["round"]:
        data["lastScore"] = game["round"].get("last_score")
    if game["round"] and game["state"] in ("ROUND_SUMMARY", "GAME_FINISHED"):
        data["roundSummary"] = public_round(game, game["round"])
    if game["state"] == "GAME_FINISHED":
        data["summary"] = summary(game)
    return data
