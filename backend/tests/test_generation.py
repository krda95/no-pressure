import asyncio

import pytest

from app.cards import IncompleteBatch, generate_batch


CONFIG = {"language": "pl", "category": "Movies", "difficulty": "Medium"}


class AcceptingReview:
    async def review(self, cards, config):
        return [{"index": i, "accepted": True, "reason": "ok"} for i in range(len(cards))]


def test_generation_retries_rejected_cards_and_keeps_progress():
    class Provider(AcceptingReview):
        def __init__(self):
            self.prompts = []

        async def generate(self, prompt):
            self.prompts.append(prompt)
            word = "Batman" if len(self.prompts) == 1 else "Shrek"
            return [{"word": word, "forbidden_words": ["film", "bohater", "kino"]},
                    {"word": "Dwa słowa", "forbidden_words": ["a", "b", "c"]}]

    provider = Provider()
    cards = asyncio.run(generate_batch(provider, CONFIG, [], 2, 3))
    assert [c["word"] for c in cards] == ["Batman", "Shrek"]
    assert "Generate 6 fresh" in provider.prompts[1]
    assert "batman" in provider.prompts[1]


def test_incomplete_batch_preserves_cards_and_logs_safe_error(caplog):
    class Provider:
        async def generate(self, prompt):
            raise RuntimeError("secret-api-key")

    with pytest.raises(IncompleteBatch) as caught:
        asyncio.run(generate_batch(Provider(), CONFIG, [], 1, 2))
    assert caught.value.cards == []
    assert caught.value.last_error == "RuntimeError"
    assert "RuntimeError" in caplog.text
    assert "secret-api-key" not in caplog.text


def test_language_review_excludes_foreign_words_but_keeps_proper_names():
    class Provider:
        async def generate(self, prompt):
            return [{"word": word, "forbidden_words": ["film", "bohater", "kino"]}
                    for word in ["Inception", "Jurassic", "Dream", "Batman", "Incepcja"]]

        async def review(self, cards, config):
            assert config["language"] == "pl"
            return [{"index": i, "accepted": c["word"] in ("Batman", "Incepcja"), "reason": "language"}
                    for i, c in enumerate(cards)]

    cards = asyncio.run(generate_batch(Provider(), CONFIG, [], 2, 3))
    assert [c["word"] for c in cards] == ["Batman", "Incepcja"]


def test_missing_review_decisions_never_allow_unchecked_cards():
    class Provider:
        async def generate(self, prompt):
            return [{"word": "Dream", "forbidden_words": ["sen", "noc", "marzenie"]}]

        async def review(self, cards, config):
            return []

    with pytest.raises(IncompleteBatch) as caught:
        asyncio.run(generate_batch(Provider(), CONFIG, [], 1, 1))
    assert not caught.value.cards
    assert caught.value.last_error == "ValueError"


def test_quality_retries_are_bounded_and_exclude_rejected_proposals():
    class Provider(AcceptingReview):
        def __init__(self):
            self.prompts = []

        async def generate(self, prompt):
            self.prompts.append(prompt)
            return [{"word": "dwa słowa", "forbidden_words": ["a", "b", "c"]}]

    provider = Provider()
    with pytest.raises(IncompleteBatch):
        asyncio.run(generate_batch(provider, CONFIG, [], 2, 3))
    assert 6 <= len(provider.prompts) <= 12
    assert "dwa słowa" in provider.prompts[1]


def test_invalid_api_credentials_are_not_retried():
    class AuthError(Exception):
        status_code = 401

    class Provider:
        calls = 0

        async def generate(self, prompt):
            self.calls += 1
            raise AuthError()

    provider = Provider()
    with pytest.raises(IncompleteBatch):
        asyncio.run(generate_batch(provider, CONFIG, [], 1, 3))
    assert provider.calls == 1


@pytest.mark.parametrize("state,amount,expected_state,has_error", [
    ("GENERATING", 16, "READY", False),
    ("GENERATING", 4, "GENERATING", True),
    ("BETWEEN_TURNS", 5, "BETWEEN_TURNS", False),
])
def test_partial_batches_can_be_used_without_blocking_play(monkeypatch, state, amount, expected_state, has_error):
    from app import main

    room = {"id": "room", "generated": [], "game": {
        "id": "game", "state": state, "queue": [], "refilling": True}}

    async def generate(*args):
        raise IncompleteBatch([{"word": f"karta{i}"} for i in range(amount)])

    async def get(rid):
        return room

    async def persist(room):
        return True

    monkeypatch.setattr(main, "START_CARDS", 15)
    monkeypatch.setattr(main, "generate_batch", generate)
    monkeypatch.setattr(main.repo, "get", get)
    monkeypatch.setattr(main, "persist", persist)
    asyncio.run(main.generation("room", "game", CONFIG, [], 30))
    assert room["game"]["state"] == expected_state
    assert bool(room["game"]["error"]) == has_error
    assert len(room["game"]["queue"]) == amount
    assert not room["game"]["refilling"]
