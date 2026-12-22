import json
import logging
import os
import unicodedata
from pathlib import Path
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from .engine import uid

CONFIG = Path(__file__).resolve().parents[1] / "config"
logger = logging.getLogger("uvicorn.error")
OPTIONS = json.loads((CONFIG / "options.json").read_text())


def normalize(word):
    return unicodedata.normalize("NFKC", word).strip().casefold()


class Card(BaseModel):
    model_config = ConfigDict(extra="forbid")
    word: str
    forbidden_words: list[str] = Field(min_length=3, max_length=3)


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cards: list[Card]


def validate_cards(raw, excluded):
    seen = set(excluded)
    valid = []
    for item in raw:
        try:
            card = Card.model_validate(item)
        except ValidationError:
            continue
        target = normalize(card.word)
        forbidden = [normalize(w) for w in card.forbidden_words]
        if not target or any(c.isspace() for c in target) or not any(c.isalpha() for c in target):
            continue
        if target in seen or target in forbidden or not all(forbidden) or len(set(forbidden)) != 3:
            continue
        seen.add(target)
        valid.append({"id": uid(), "word": card.word.strip(), "forbidden_words": [w.strip() for w in card.forbidden_words]})
    return valid


class Provider(Protocol):
    async def generate(self, prompt: str) -> list[dict]: ...


class OpenAIProvider:
    async def generate(self, prompt):
        from openai import AsyncOpenAI
        async with AsyncOpenAI(timeout=45, max_retries=0) as client:
            response = await client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_schema", "json_schema": {"name": "cards", "strict": True,
                    "schema": Batch.model_json_schema()}},
            )
            return json.loads(response.choices[0].message.content)["cards"]


class IncompleteBatch(RuntimeError):
    def __init__(self, cards, last_error=None):
        super().__init__("Could not generate enough unique cards")
        self.cards = cards
        self.last_error = last_error


async def generate_batch(provider, config, excluded, count, retries):
    collected = []
    reserved = set(excluded)
    last_error = None
    for attempt in range(1, retries + 1):
        prompt = (CONFIG / "forbidden_words.txt").read_text().format(
            count=count-len(collected), language=config["language"], category=json.dumps(config["category"]),
            difficulty=config["difficulty"], excluded=json.dumps(sorted(reserved), ensure_ascii=False))
        try:
            raw = await provider.generate(prompt)
            cards = validate_cards(raw, reserved)
        except Exception as exc:
            last_error = type(exc).__name__
            # Do not log exception text: provider errors can contain API keys.
            logger.warning("Card generation attempt %d/%d failed: %s (HTTP %s)",
                           attempt, retries, last_error, getattr(exc, "status_code", None))
            continue
        logger.info("Card generation attempt %d/%d: requested=%d returned=%d valid=%d collected=%d/%d",
                    attempt, retries, count-len(collected), len(raw), len(cards), len(collected), count)
        for card in cards:
            collected.append(card)
            reserved.add(normalize(card["word"]))
            if len(collected) == count:
                return collected
    logger.warning("Card generation incomplete: collected=%d/%d; last_error=%s",
                   len(collected), count, last_error)
    raise IncompleteBatch(collected, last_error)
