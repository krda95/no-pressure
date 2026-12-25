import json

import pytest

from app import engine as e, main
from app.cards import validate_cards
from app.main import command

CONFIG = dict(game_type="taboo", rounds=1, duration=60, category="Animals", difficulty="Medium", language="pl", mode="team")


@pytest.fixture
def room(monkeypatch):
    monkeypatch.setattr(main, "START_CARDS", 15)
    players = [{"id": n, "nickname": n, "team": t, "connected": True, "waiting": False} for n, t in (("host", "yellow"), ("red", "red"))]
    return dict(id="room", admin="host", players=players, game=None, games=[], generated=[])


def setup(room, **changes):
    command(room, "host", {"action": "setup", "config": CONFIG | changes})
    return room["game"]


def deal(room, count):
    main.add_cards(room, [{"id": f"c{i}", "word": f"słowo{i}", "forbidden_words": ["a", "b", "c"]} for i in range(count)])


def finish(room):
    g = room["game"]
    command(room, "host", {"action": "finishGame", "gameId": g["id"], "turnId": g["plan"][0]["id"]})


def test_unplayed_cards_start_the_next_matching_game_immediately(room):
    g = setup(room)
    deal(room, 30)
    e.start_turn(g, 100)
    seen = g["turn"]["card"]["word"]
    e.end_turn(g)
    e.confirm(g)
    g["state"] = "GAME_FINISHED"
    command(room, "host", {"action": "lobby"})
    assert "słowo5" not in json.dumps(e.snapshot(room, "host"))
    g = setup(room, category=" animals ")
    assert g["state"] == "READY" and not g["refilling"]
    assert len(g["queue"]) == 29 and seen not in {c["word"] for c in g["queue"]}
    assert room["generated"].count("słowo5") == 1


@pytest.mark.parametrize("changes", [{"game_type": "letter"}, {"category": "Food"}, {"difficulty": "Hard"}, {"language": "en"}])
def test_cards_wait_for_a_game_with_the_same_settings(room, changes):
    setup(room)
    deal(room, 20)
    finish(room)
    g = setup(room, **changes)
    assert g["queue"] == [] and g["state"] == "GENERATING" and g["refilling"]
    command(room, "host", {"action": "retry"}) if g["error"] else None
    g["state"] = "READY"
    finish(room)
    assert len(setup(room)["queue"]) == 20


def test_too_few_spare_cards_are_topped_up_before_start(room):
    setup(room)
    deal(room, 5)
    room["game"]["state"] = "READY"
    finish(room)
    g = setup(room)
    assert len(g["queue"]) == 5 and g["state"] == "GENERATING" and g["refilling"]


def test_cards_previewed_by_the_administrator_are_not_reused(room):
    setup(room)
    deal(room, 20)
    command(room, "host", {"action": "preview"})
    command(room, "host", {"action": "preview"})
    finish(room)
    assert setup(room)["queue"] == []


@pytest.mark.parametrize("word,used", [("scenariusze", "scenariusz"), ("aktorka", "aktor"), ("dźwiękowcy", "dźwiękowiec")])
def test_other_forms_of_used_words_are_duplicates(word, used):
    assert not validate_cards([{"word": word}], [used], game_type="letter")
    assert not validate_cards([{"word": used}], [word], game_type="letter")


@pytest.mark.parametrize("word,used", [("kamerzysta", "kamera"), ("przepaść", "przepis"), ("kotlet", "kot"), ("telegram", "telefon")])
def test_different_words_with_a_common_beginning_are_allowed(word, used):
    assert validate_cards([{"word": word}], [used], game_type="letter")
