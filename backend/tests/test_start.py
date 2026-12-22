import pytest

from app import engine as e
from app.main import command


@pytest.fixture
def room():
    players = [{"id": pid, "nickname": pid, "team": team, "waiting": False, "connected": True}
               for pid, team in [("host", "neutral"), ("red", "red"), ("yellow", "yellow")]]
    room = {"id": "room", "admin": "host", "players": players, "games": []}
    room["game"] = e.new_game(room, {"rounds": 1, "duration": 60, "mode": "team"})
    room["game"].update(state="READY", queue=[
        {"id": str(i), "word": "kot", "forbidden_words": ["sierść", "miauczenie", "mysz"]} for i in range(3)])
    return room


@pytest.mark.parametrize("starter", ["host", "next"])
def test_admin_and_scheduled_player_can_start(room, starter):
    g = room["game"]
    planned = g["plan"][0]
    pid = planned["player"] if starter == "next" else starter
    command(room, pid, {"action": "start", "turnId": planned["id"]})
    assert g["state"] == "TURN_ACTIVE"
    assert g["turn"]["player"] == planned["player"]
    assert len(g["queue"]) == 2
    with pytest.raises(e.RuleError):
        command(room, pid, {"action": "start", "turnId": planned["id"]})
    assert len(g["queue"]) == 2
    e.end_turn(g)
    e.confirm(g)
    next_turn = g["plan"][g["index"]]
    command(room, next_turn["player"], {"action": "start", "turnId": next_turn["id"]})
    assert g["state"] == "TURN_ACTIVE"
    assert g["turn"]["player"] == next_turn["player"]


def test_other_player_cannot_start_someone_elses_turn(room):
    planned = room["game"]["plan"][0]
    other = "red" if planned["player"] == "yellow" else "yellow"
    with pytest.raises(e.RuleError, match="Only the next player"):
        command(room, other, {"action": "start", "turnId": planned["id"]})
    assert room["game"]["state"] == "READY"


@pytest.mark.parametrize("turn_id", [None, "old-turn"])
def test_start_rejects_missing_or_stale_turn_id(room, turn_id):
    with pytest.raises(e.RuleError, match="Stale turn"):
        command(room, "host", {"action": "start", "turnId": turn_id})
    assert room["game"]["state"] == "READY"


def test_player_cannot_start_while_admin_is_disconnected(room):
    e.player(room, "host")["connected"] = False
    planned = room["game"]["plan"][0]
    with pytest.raises(e.RuleError, match="Administrator unavailable"):
        command(room, planned["player"], {"action": "start", "turnId": planned["id"]})


def test_reveal_indicator_does_not_expose_cards_and_resets_on_next_card(room):
    g = room["game"]
    command(room, "host", {"action": "start", "turnId": g["plan"][0]["id"]})
    t = g["turn"]
    other = "red" if t["player"] == "yellow" else "yellow"
    reveal = {"action": "reveal", "turnId": t["id"], "cardId": t["card"]["id"]}
    assert not e.snapshot(room, t["player"])["game"]["turn"]["adminRevealed"]
    with pytest.raises(e.RuleError, match="Administrator only"):
        command(room, other, reveal)
    command(room, "host", reveal)
    assert e.snapshot(room, t["player"])["game"]["turn"]["adminRevealed"]
    spectator = e.snapshot(room, other)["game"]["turn"]
    assert spectator["adminRevealed"]
    assert "card" not in spectator
    command(room, t["player"], {"action": "resolve", "turnId": t["id"], "cardId": t["card"]["id"], "outcome": "correct"})
    assert not e.snapshot(room, t["player"])["game"]["turn"]["adminRevealed"]
    assert "card" not in e.snapshot(room, "host")["game"]["turn"]
    command(room, "host", {"action": "reveal", "turnId": t["id"], "cardId": t["card"]["id"]})
    command(room, "host", {"action": "pause"})
    assert not e.snapshot(room, t["player"])["game"]["turn"]["adminRevealed"]
