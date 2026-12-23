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


@pytest.mark.parametrize("game_type", ["taboo", "letter"])
def test_finish_between_turns_preserves_summary_and_returns_everyone_to_lobby(room, game_type, monkeypatch):
    from app import main

    class Refill:
        cancelled = False

        def done(self):
            return False

        def cancel(self):
            self.cancelled = True

    refill = Refill()
    monkeypatch.setitem(main.tasks, room["id"], refill)
    room["generated"] = ["kot"]
    room["players"].append(dict(id="waiting", nickname="waiting", team="red", waiting=True, connected=True))
    g = room["game"]
    g["config"]["game_type"] = game_type
    if game_type == "letter":
        for card in g["queue"]:
            card.pop("forbidden_words")
    e.start_turn(g, 100)
    t = g["turn"]
    e.resolve(g, t["player"], t["id"], t["card"]["id"], "correct", None, 101)
    e.end_turn(g)
    e.confirm(g)
    before = e.total_scores(room)
    message = {"action": "finishGame", "gameId": g["id"], "turnId": g["plan"][g["index"]]["id"]}
    command(room, "host", message)
    assert room["game"] is None
    assert room["games"] == [g]
    assert refill.cancelled
    assert room["id"] not in main.tasks
    assert all(not p["waiting"] for p in room["players"])
    assert room["generated"] == ["kot"]
    assert e.total_scores(room) == before
    assert before[t["team"]] == 1
    summary = e.snapshot(room, "waiting")["games"][0]
    assert summary["endedEarly"]
    assert len(summary["turns"]) == 1
    assert summary["scores"] == before
    with pytest.raises(e.RuleError):
        command(room, "host", message)
    assert len(room["games"]) == 1
    assert e.total_scores(room) == before


def test_finish_before_first_turn_saves_zero_score_summary(room):
    g = room["game"]
    command(room, "host", {"action": "finishGame", "gameId": g["id"], "turnId": g["plan"][0]["id"]})
    assert room["game"] is None
    summary = e.summary(room["games"][0])
    assert summary["endedEarly"] and summary["turns"] == []
    assert summary["scores"] == {"red": 0, "yellow": 0}


@pytest.mark.parametrize("state", ["TURN_ACTIVE", "TURN_PAUSED", "TURN_REVIEW", "GENERATING", "GAME_FINISHED"])
def test_finish_game_rejects_states_with_unreviewed_or_unavailable_turns(room, state):
    g = room["game"]
    g["state"] = state
    with pytest.raises(e.RuleError, match="między turami"):
        command(room, "host", {"action": "finishGame", "gameId": g["id"], "turnId": g["plan"][0]["id"]})
    assert room["game"] is g and room["games"] == []
    assert g["state"] == state


@pytest.mark.parametrize("invalid", ["player", "game", "turn"])
def test_finish_game_rejects_unauthorized_and_stale_requests(room, invalid):
    g = room["game"]
    message = {"action": "finishGame", "gameId": g["id"], "turnId": g["plan"][0]["id"]}
    if invalid == "game":
        message["gameId"] = "old-game"
    if invalid == "turn":
        message["turnId"] = "old-turn"
    with pytest.raises(e.RuleError):
        command(room, "red" if invalid == "player" else "host", message)
    assert room["game"] is g and room["games"] == []
    assert g["state"] == "READY"
