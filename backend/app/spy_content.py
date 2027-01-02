"""One pre-game pool, using the existing structured AI provider and bounded retries."""
import asyncio
import json
import random

from pydantic import BaseModel, ConfigDict

from .cards import CONFIG, logger, normalize


class Locations(BaseModel):
    model_config = ConfigDict(extra="forbid")
    locations: list[str]


class Questions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    questions: list[str]


def unique_text(values):
    result, seen = [], set()
    for text in values:
        value = normalize(text)
        if value and any(c.isalpha() for c in value) and len(text.strip()) <= 200 and value not in seen:
            result.append(text.strip())
            seen.add(value)
    return result


# The model always lists the same obvious places first, so draw from a larger pool.
LOCATION_POOL = 40
QUESTIONS = 10
# One request for a long game could exceed the provider timeout and lose everything.
QUESTION_BATCH = 30


async def fill(provider, config, existing, target, requested, schema, filename, field, retries, excluded=()):
    """Top up existing in place to target; return whether it is complete."""
    blocked = {normalize(x) for x in excluded}
    for attempt in range(max(1, retries)):
        if len(existing) >= target:
            break
        try:
            response = await provider.structured((CONFIG / filename).read_text(),
                json.dumps({"language": config["language"], "count": requested - len(existing),
                            "excluded": [*excluded, *existing]}, ensure_ascii=False), schema)
            known = blocked | {normalize(x) for x in existing}
            fresh = [x[0].upper() + x[1:] for x in unique_text(getattr(response, field)) if normalize(x) not in known]
            existing.extend(random.sample(fresh, min(len(fresh), target - len(existing))))
        except Exception as exc:
            logger.warning("Spy %s generation attempt %d failed: %s (HTTP %s)",
                           field, attempt + 1, type(exc).__name__, getattr(exc, "status_code", None))
            if getattr(exc, "status_code", None) in (400, 401, 403, 404) or getattr(exc, "code", None) == "insufficient_quota":
                break
    return len(existing) >= target


async def fill_questions(provider, config, questions, target, retries):
    """Fill in small batches, each with its own retries, keeping every finished batch."""
    while len(questions) < target:
        goal = min(len(questions) + QUESTION_BATCH, target)
        if not await fill(provider, config, questions, goal, goal,
                          Questions, "spy_questions.txt", "questions", retries):
            return False
    return True


async def generate_content(provider, config, locations, questions, retries, used=()):
    """Prepare locations not yet used in the room, and questions generated without knowing them."""
    rounds = config["rounds"]
    complete = await asyncio.gather(
        fill(provider, config, locations, rounds, max(LOCATION_POOL, rounds * 2),
             Locations, "spy_locations.txt", "locations", retries, used),
        fill_questions(provider, config, questions, QUESTIONS * rounds, retries))
    if not all(complete):
        return locations, questions, "Nie udało się przygotować pełnego zestawu lokalizacji i pytań. Zapisano postęp — wybierz Ponów."
    return locations, questions, None
