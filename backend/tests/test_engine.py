import pytest
from app import engine as e
from app.cards import validate_cards


def member(pid, team):
    return {"id": pid, "team": team, "nickname": pid, "waiting": False, "connected": True}


def card(pid="one"):
    return {"id": pid, "word": "Cat", "forbidden_words": ["Dog", "Meow", "Fur"]}


def game(mode="team"):
    room = {"players": [member("a", "yellow"), member("b", "red")]}
    game = e.new_game(room, {"rounds": 2, "duration": 60, "mode": mode})
    game.update(state="READY", queue=[card("one"), card("two")])
    e.start_turn(game, 100)
    return game


def test_plan_balances_unequal_teams_and_rotates():
    players = [member("a", "yellow"), member("b", "yellow"), member("c", "red"), member("d", "neutral")]
    plan = e.plan(players, 5)
    assert len(plan) == 10
    assert all(a["team"] != b["team"] for a, b in zip(plan, plan[1:]))
    yellow = [t["player"] for t in plan if t["team"] == "yellow"]
    assert yellow[0] != yellow[1] and yellow[0] == yellow[2]
    assert [t["player"] for t in plan if t["team"] == "red"] == ["c"] * 5


def test_resolve_stale_card_and_correction():
    g = game("all")
    t = g["turn"]
    other = "red" if t["team"] == "yellow" else "yellow"
    e.resolve(g, t["player"], t["id"], "one", "correct", other, 105)
    with pytest.raises(e.RuleError):
        e.resolve(g, t["player"], t["id"], "one", "correct", other, 105)
    e.resolve(g, t["player"], t["id"], "two", "skip", other, 106)
    assert g["state"] == "TURN_PAUSED"
    assert t["attempts"][1]["team"] == t["team"]
    e.end_turn(g)
    e.correct(g, "admin", "two", 0, t["team"])
    e.confirm(g)
    assert e.scores(g["turns"]) == {other: 1, t["team"]: 0}
    assert len(g["turns"][0]["attempts"][1]["corrections"]) == 1
    with pytest.raises(e.RuleError):
        e.confirm(g)


def test_pause_and_timeout():
    g = game()
    e.pause(g, 110)
    assert g["turn"]["remaining"] == 50
    assert not e.tick(g, 999)
    e.resume(g, 200)
    assert g["turn"]["card"]["id"] == "one"
    assert not e.tick(g, 249)
    assert e.tick(g, 250)
    assert g["turn"]["attempts"][0]["points"] == 0
    assert g["state"] == "TURN_REVIEW"


def test_private_card_visibility():
    g = game()
    t = g["turn"]
    spectator = "a" if t["player"] == "b" else "b"
    room = {"id":"123456","admin":spectator,"players":[member("a","yellow"),member("b","red")], "games":[], "game":g}
    assert "card" not in e.snapshot(room, spectator, 105)["game"]["turn"]
    assert e.snapshot(room, t["player"], 105)["game"]["turn"]["card"]["id"] == "one"
    t["revealed"] = True
    assert "card" in e.snapshot(room, spectator, 105)["game"]["turn"]
    e.pause(g, 106)
    assert "card" not in e.snapshot(room, t["player"], 106)["game"]["turn"]
    assert "card" not in e.snapshot(room, spectator, 106)["game"]["turn"]


def test_ai_validation():
    def raw(word, forbidden=["x","y","z"]):
        return {"word":word,"forbidden_words":forbidden}
    valid=validate_cards([raw(" Café "),raw("CAFÉ"),raw("two words"),raw("Dog",["DOG","x","y"]),
                          raw("Pies",["A","a","b"]),raw("Bird"),raw("Fish",["a","b"])], ["café"])
    assert [c["word"] for c in valid] == ["Bird"]


def test_game_summary_and_room_totals_across_games():
    g = game()
    t = g["turn"]
    e.resolve(g, t["player"], t["id"], "one", "correct", t["team"], 101)
    e.end_turn(g)
    e.confirm(g)
    room = {"games": [g], "game": game()}
    assert e.total_scores(room)[t["team"]] == 1
    assert e.summary(g)["turns"][0]["attempts"][0]["card"]["word"] == "Cat"


def test_skip_disconnected_player_records_zero():
    g = game()
    t = g["turn"]
    e.resolve(g, t["player"], t["id"], "one", "correct", t["team"], 101)
    e.pause(g, 102)
    players = [member("a", "yellow"), member("b", "red")]
    next(p for p in players if p["id"] == t["player"])["connected"] = False
    e.skip_player({"players": players, "admin":"admin"}, g, t["player"])
    e.confirm(g)
    assert e.scores(g["turns"]) == {"yellow":0,"red":0}


def test_scores_sum_every_card_and_include_current_turn_without_double_counting():
    room = {"id": "room", "admin": "r", "games": [], "players": [member("r", "red"), member("y", "yellow")]}
    g = e.new_game(room, {"rounds": 1, "duration": 60, "mode": "team"})
    room["game"] = g
    g["plan"].sort(key=lambda slot: slot["team"] != "red")
    g.update(state="READY", queue=[card(str(i)) for i in range(20)])

    for correct_count in (5, 3):
        e.start_turn(g, 100)
        turn = g["turn"]
        for i in range(correct_count):
            e.resolve(g, turn["player"], turn["id"], turn["card"]["id"], "correct", None, 101+i)
        e.end_turn(g)
        before = e.snapshot(room, "r")
        assert before["game"]["turn"]["scores"][turn["team"]] == correct_count
        e.confirm(g)
        after = e.snapshot(room, "r")
        assert before["scores"] == after["scores"]
        assert before["game"]["scores"] == after["game"]["scores"]

    assert e.summary(g)["scores"] == {"red": 5, "yellow": 3}
    assert e.total_scores(room) == {"red": 5, "yellow": 3}


def test_three_correct_two_violations_sum_to_one_and_review_correction_updates_totals():
    g = game()
    g["queue"].extend(card(str(i)) for i in range(10))
    turn = g["turn"]
    room = {"game": g, "games": []}
    for i, outcome in enumerate(["correct"] * 3 + ["violation"] * 2):
        e.resolve(g, turn["player"], turn["id"], turn["card"]["id"], outcome, None, 101+i)
    assert e.total_scores(room)[turn["team"]] == 1
    e.end_turn(g)
    e.correct(g, "admin", turn["attempts"][3]["card"]["id"], 1, turn["team"])
    assert e.total_scores(room)[turn["team"]] == 3
    e.confirm(g)
    assert e.total_scores(room)[turn["team"]] == 3


def skip_game(*yellow, rounds=4):
    players = [member(pid, "yellow") for pid in yellow] + [member("r1", "red")]
    slots = [dict(id=f"{team}{i}", player=pid, playerName=pid, team=team, round=i + 1)
             for i in range(rounds) for team, pid in (("yellow", yellow[i % len(yellow)]), ("red", "r1"))]
    game = dict(config=dict(rounds=rounds, duration=60), state="BETWEEN_TURNS", plan=slots, index=0, turns=[], turn=None)
    return dict(players=players, admin="r1"), game


def yellow_order(game):
    return [slot["player"] for slot in game["plan"] if slot["team"] == "yellow"]


def test_skipping_an_online_player_swaps_turns_within_the_team():
    r, g = skip_game("a", "b", "c", rounds=3)
    e.skip_player(r, g, "a")
    assert yellow_order(g) == ["b", "a", "c"] and g["state"] == "BETWEEN_TURNS"
    with pytest.raises(e.RuleError, match="Stale"):
        e.skip_player(r, g, "a")  # A repeated tap must not skip the substitute.
    e.skip_player(r, g, "b")  # The first absent player must not come straight back.
    assert yellow_order(g) == ["c", "a", "b"]
    e.skip_player(r, g, "c")
    assert g["state"] == "TURN_REVIEW" and g["turn"]["attempts"] == []


def test_substitute_prefers_connected_and_ignores_people_who_left_or_wait():
    r, g = skip_game("a", "b", "c", "d", "w")
    r["players"][1]["connected"] = False
    r["players"][2]["left"] = True
    r["players"][4]["waiting"] = True
    e.skip_player(r, g, "a")
    assert yellow_order(g) == ["d", "b", "c", "a"]
    e.skip_player(r, g, "d")
    assert g["plan"][0]["player"] == "b"  # Offline, but still better than losing the turn.


def test_last_turn_goes_to_a_teammate_without_a_later_slot():
    r, g = skip_game("a", "b", rounds=1)
    e.skip_player(r, g, "a")
    assert yellow_order(g) == ["b"] and g["state"] == "BETWEEN_TURNS"
