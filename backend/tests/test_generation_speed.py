import asyncio
import re

import pytest

from app import main
from app.cards import IncompleteBatch, generate_batch

CONFIG = {"language": "pl", "category": "Movies", "difficulty": "Medium", "game_type": "letter"}


def word(n):
    # Differ from the first letters on, so no two count as forms of one word.
    return "".join(chr(97 + int(d)) for d in f"{n:04d}"[::-1]) + "hasło"


class Provider:
    """Returns unique words; subclasses override one stage to simulate slow or broken calls."""

    def __init__(self):
        self.calls = self.words = 0

    async def generate(self, prompt):
        self.calls += 1
        count = int(re.search(r"Generate (\d+)", prompt)[1])
        start, self.words = self.words, self.words + count
        return [{"word": word(n)} for n in range(start, start + count)]

    async def review(self, cards, config):
        return [{"index": i, "accepted": True, "reason": "ok"} for i in range(len(cards))]


def test_large_batch_is_requested_in_parallel():
    class Parallel(Provider):
        async def generate(self, prompt):
            cards = await super().generate(prompt)
            if self.calls == 3:
                self.all_started.set()
            await asyncio.wait_for(self.all_started.wait(), 1)
            return cards

    async def run():
        provider = Parallel()
        provider.all_started = asyncio.Event()
        cards = await generate_batch(provider, CONFIG, [], 30, 1)
        assert len({c["word"] for c in cards}) == 30
        assert provider.calls == 3

    asyncio.run(run())


def test_one_invalid_review_does_not_discard_other_chunks():
    class OneBadReview(Provider):
        reviews = 0

        async def review(self, cards, config):
            self.reviews += 1
            return [] if self.reviews == 1 else await super().review(cards, config)

    provider = OneBadReview()
    cards = asyncio.run(generate_batch(provider, CONFIG, [], 30, 1))
    assert len(cards) == 30
    assert provider.calls == 3  # Two valid chunks of 15 are enough; no retry.


def test_duplicates_between_parallel_chunks_are_removed_before_use():
    class Same(Provider):
        async def generate(self, prompt):
            self.words = 0
            return await super().generate(prompt)

    with pytest.raises(IncompleteBatch) as caught:
        asyncio.run(generate_batch(Same(), CONFIG, [], 30, 1))
    words = [c["word"] for c in caught.value.cards]
    assert len(words) == len(set(words)) == 15


def test_cancelling_generation_cancels_provider_calls():
    class Hanging(Provider):
        cancelled = 0

        async def generate(self, prompt):
            try:
                await asyncio.sleep(60)
            except asyncio.CancelledError:
                self.cancelled += 1
                raise

    async def run():
        provider = Hanging()
        task = asyncio.create_task(generate_batch(provider, CONFIG, [], 30, 1))
        await asyncio.sleep(.01)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        await asyncio.sleep(0)
        assert provider.cancelled == 3

    asyncio.run(run())


def test_game_is_ready_before_the_whole_batch_finishes(monkeypatch):
    room = {"id": "room", "generated": [], "game": {
        "id": "game", "state": "GENERATING", "queue": [], "refilling": True, "error": None}}
    states = []

    class SlowLastChunk(Provider):
        async def generate(self, prompt):
            cards = await super().generate(prompt)
            if self.calls > 1:
                while room["game"]["state"] != "READY":
                    await asyncio.sleep(0)
            return cards

    async def get(rid):
        return room

    async def persist(room):
        g = room["game"]
        states.append((g["state"], len(g["queue"]), g["refilling"]))
        return True

    monkeypatch.setattr(main, "START_CARDS", 15)
    monkeypatch.setattr(main, "OpenAIProvider", lambda game_type: SlowLastChunk())
    monkeypatch.setattr(main.repo, "get", get)
    monkeypatch.setattr(main, "persist", persist)
    asyncio.run(asyncio.wait_for(main.generation("room", "game", CONFIG, [], 30), 2))
    assert states[0] == ("READY", 15, True)
    assert states[-1] == ("READY", 30, False)
    words = [c["word"] for c in room["game"]["queue"]]
    assert len(set(words)) == 30 and sorted(words) == sorted(room["generated"])


def test_low_success_rate_makes_the_next_attempt_larger():
    class MostlyRepeats(Provider):
        requested = []

        async def generate(self, prompt):
            self.requested.append(int(re.search(r"Generate (\d+)", prompt)[1]))
            cards = await super().generate(prompt)
            return cards[:3] + [{"word": "dwa słowa"}] * (len(cards) - 3)

    provider = MostlyRepeats()
    cards = asyncio.run(generate_batch(provider, CONFIG, [], 20, 3))
    assert len(cards) >= 20
    first, second = provider.requested[:2], provider.requested[2:]
    assert sum(first) == 30 and sum(second) > 45
    assert max(provider.requested) <= 15


def test_rooms_with_many_used_words_start_with_a_larger_request():
    provider = Provider()
    used = [f"{chr(97 + i % 26)}{chr(97 + i // 26)}użyte" for i in range(120)]
    assert len(asyncio.run(generate_batch(provider, CONFIG, used, 30, 1))) >= 30
    assert provider.words > 45
