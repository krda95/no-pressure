import asyncio

import pytest

from app.cards import IncompleteBatch, generate_batch


CONFIG = {"language": "pl", "category": "Movies", "difficulty": "Medium"}


def test_generation_retries_rejected_cards_and_keeps_progress():
    class Provider:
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
    assert "Generate 1 distinct" in provider.prompts[1]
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
