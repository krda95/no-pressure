import pytest

from app import engine as e
from app.main import command

WORDS = dict(rounds=4, duration=60, category="General", difficulty="Medium", language="pl", mode="team")


def make_room(*names, admin="krystian"):
    players = [{"id": n, "nickname": n, "team": t, "connected": True, "waiting": False} for n, t in names]
    return dict(id="room", admin=admin, players=players, game=None, games=[], generated=[])


@pytest.mark.parametrize("game_type", ["taboo", "letter"])
def test_player_with_a_locked_phone_during_setup_still_gets_every_other_turn(game_type):
    r = make_room(("krystian", "yellow"), ("kama", "yellow"), ("gruszka", "red"))
    e.player(r, "kama")["connected"] = False
    command(r, "krystian", {"action": "setup", "config": dict(WORDS, game_type=game_type)})
    yellow = [s["player"] for s in r["game"]["plan"] if s["team"] == "yellow"]
    assert yellow in (["krystian", "kama"] * 2, ["kama", "krystian"] * 2)
    assert [s["player"] for s in r["game"]["plan"] if s["team"] == "red"] == ["gruszka"] * 4


def test_temporarily_disconnected_player_takes_part_in_spy():
    r = make_room(("krystian", "yellow"), ("kama", "yellow"), ("gruszka", "red"), ("ola", "red"))
    e.player(r, "kama")["connected"] = False
    command(r, "krystian", {"action": "setup", "config": dict(game_type="spy", rounds=1)})
    assert {p["id"] for p in r["game"]["participants"]} == {"krystian", "kama", "gruszka", "ola"}


@pytest.mark.parametrize("ending", ["finishGame", "lobby"])
def test_player_who_left_during_a_game_is_not_planned_for_the_next_one(ending):
    r = make_room(("krystian", "yellow"), ("kama", "yellow"), ("gruszka", "red"))
    command(r, "krystian", {"action": "setup", "config": WORDS})
    g = r["game"]
    g["state"] = "READY"
    command(r, "kama", {"action": "leave"})
    if ending == "lobby":
        g["state"] = "GAME_FINISHED"
    command(r, "krystian", {"action": ending, "gameId": g["id"], "turnId": g["plan"][0]["id"]})
    assert [p["id"] for p in r["players"]] == ["krystian", "gruszka"]
    command(r, "krystian", {"action": "setup", "config": WORDS})
    assert "kama" not in {s["player"] for s in r["game"]["plan"]}
