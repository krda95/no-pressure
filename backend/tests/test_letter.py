import asyncio
import json

import pytest
from pydantic import ValidationError

from app import engine as e
from app.cards import LetterBatch, OpenAIProvider, Review, generate_batch, validate_cards
from app.main import Config, command


CONFIG = dict(rounds=1, duration=60, category="General", difficulty="Medium", language="pl", mode="all")


def test_letter_config_defaults_normalization_and_legacy_taboo():
    assert Config(**CONFIG).game_type == "taboo"
    assert Config(**CONFIG, game_type="letter").allowed_letter == "P"
    assert Config(**CONFIG, game_type="letter", allowed_letter=" ł ").allowed_letter == "Ł"
    assert Config(**CONFIG, game_type="letter", allowed_letter="z\u0307").allowed_letter == "Ż"


@pytest.mark.parametrize("letter", ["", "PP", "1", "!", "ß"])
def test_invalid_letters_are_rejected(letter):
    with pytest.raises(ValidationError):
        Config(**CONFIG, game_type="letter", allowed_letter=letter)


def test_unavailable_game_cannot_be_started():
    with pytest.raises(ValidationError):
        Config(**CONFIG, game_type="revolver")


def test_letter_cards_have_only_targets_and_share_room_exclusions():
    raw = [{"word": word} for word in [" KOT ", "Pies", "PIES", "dwa słowa", "", "123", "Łódź"]]
    raw.append({"word": "ptak", "forbidden_words": ["x", "y", "z"]})
    cards = validate_cards(raw, ["kot"], game_type="letter")
    assert [c["word"] for c in cards] == ["Pies", "Łódź"]
    assert all(set(c) == {"id", "word"} for c in cards)
    assert not validate_cards([{"word": "Pies"}], [])  # Taboo still requires three clues.


@pytest.mark.parametrize("letter", ["P", "Ł"])
def test_letter_generation_does_not_restrict_target_initials_and_excludes_prior_game_targets(letter):
    class Provider:
        async def generate(self, prompt):
            assert "There is NO required starting letter for targets" in prompt
            assert "Allowed description letter" not in prompt
            assert "kot" in prompt
            return [{"word": "kot"}, {"word": "Pies"}, {"word": "Łódź"}]

        async def review(self, cards, config):
            assert [c["word"] for c in cards] == ["Pies", "Łódź"]
            return [{"index": i, "accepted": True, "reason": "ok"} for i in range(len(cards))]

    config = dict(CONFIG, game_type="letter", allowed_letter=letter)
    cards = asyncio.run(generate_batch(Provider(), config, ["kot"], 2, 1))
    assert [c["word"] for c in cards] == ["Pies", "Łódź"]


def test_changing_description_letter_does_not_change_generation_prompt():
    class Provider:
        prompts = []

        async def generate(self, prompt):
            self.prompts.append(prompt)
            return [{"word": "kot"}]

        async def review(self, cards, config):
            return [{"index": 0, "accepted": True, "reason": "ok"}]

    provider = Provider()
    for letter in ("P", "Ł"):
        asyncio.run(generate_batch(provider, dict(CONFIG, game_type="letter", allowed_letter=letter), [], 1, 1))
    assert provider.prompts[0] == provider.prompts[1]


def test_new_letter_policy_replaces_old_queue_policy_without_invalidating_taboo():
    assert e.card_policy({"game_type": "letter"}) != 2
    assert e.card_policy({"game_type": "taboo"}) == 2
    assert e.card_policy({}) == 2


def test_letter_provider_uses_word_only_schema_and_language_only_review():
    class Provider(OpenAIProvider):
        async def structured(self, instructions, data, schema):
            if schema is LetterBatch:
                return LetterBatch(cards=[{"word": "kot"}])
            assert schema is Review
            assert "Nie oceniaj możliwości" in instructions
            assert json.loads(data)["cards"] == [{"index": 0, "word": "kot"}]
            return Review(decisions=[{"index": 0, "accepted": True, "reason": "ok"}])

    provider = Provider("letter")
    cards = asyncio.run(provider.generate("prompt"))
    assert cards == [{"word": "kot"}]
    assert asyncio.run(provider.review(cards, dict(CONFIG, game_type="letter")))[0]["accepted"]


def test_taboo_then_letter_preserve_totals_privacy_and_review_corrections():
    players = [{"id": pid, "nickname": pid, "team": team, "waiting": False, "connected": True}
               for pid, team in [("host", "neutral"), ("red", "red"), ("yellow", "yellow")]]
    room = dict(id="room", admin="host", players=players, game=None, games=[], generated=[])
    expected = dict(red=0, yellow=0)
    for game_type in ("taboo", "letter"):
        command(room, "host", {"action": "setup", "config": dict(CONFIG, game_type=game_type, allowed_letter="p")})
        g = room["game"]
        g.update(state="READY", refilling=False)
        for i in range(2):
            card = {"id": f"{game_type}{i}", "word": "kot"}
            if game_type == "taboo":
                card["forbidden_words"] = ["mysz", "sierść", "miauczenie"]
            g["queue"] = [card]
            e.start_turn(g, 100)
            t = g["turn"]
            other = "red" if t["team"] == "yellow" else "yellow"
            assert "card" not in e.snapshot(room, "host", 101)["game"]["turn"]
            assert "card" not in e.snapshot(room, other, 101)["game"]["turn"]
            assert e.snapshot(room, t["player"], 101)["game"]["turn"]["card"] == card
            e.pause(g, 101)
            assert "card" not in e.snapshot(room, t["player"], 101)["game"]["turn"]
            e.resume(g, 102)
            assert t["card"] == card
            e.resolve(g, t["player"], t["id"], card["id"], "correct", other, 103)
            e.end_turn(g)
            e.correct(g, "host", card["id"], 1, t["team"])
            expected[t["team"]] += 1
            assert e.total_scores(room) == expected
            e.confirm(g)
            assert e.total_scores(room) == expected
        assert g["state"] == "GAME_FINISHED"
        command(room, "host", {"action": "lobby"})
    snapshot = e.snapshot(room, "host")
    assert snapshot["scores"] == {"red": 2, "yellow": 2}
    assert [g["config"]["game_type"] for g in snapshot["games"]] == ["taboo", "letter"]
    assert snapshot["games"][1]["config"]["allowed_letter"] == "P"
