# No Pressure — Milestone A

Mobile-first, two-team Forbidden Words party game. Angular 22, FastAPI, Redis, Docker Compose. Letter Game intentionally deferred until the first game is manually validated.

## Run locally

Prerequisite: Docker Desktop running. Copy the environment template and enter your OpenAI API key in the local backend environment file:
```sh
cp .env.example .env
# Edit .env and set OPENAI_API_KEY
./start.sh
```
Open http://localhost:8080 on the laptop. `./start.sh` detects the host's LAN IP on macOS/Linux and uses it in room invite links, even when the laptop opens the app through localhost. Phones must use the same Wi-Fi. Restart with `./start.sh` after changing networks. Allow incoming connections to Docker in the local firewall if needed.

You can override detection with `LAN_IP=192.168.1.10 ./start.sh`, or set `PUBLIC_ORIGIN=http://192.168.1.10:8080` in `.env` for a fixed invite address (also works with plain `docker compose up --build`). The script respects `PORT` from `.env`; a fixed `PUBLIC_ORIGIN` must include the matching port. Without either setting or the startup script, invite links use the browser's current address. For background mode use `./start.sh -d`; stop with `docker compose down`.

Create a room, choose a team as admin, then use the invite link/room ID and password from the second device. Start Forbidden Words with e.g. 2 rounds, 15 seconds per turn, then confirm each review. AI generation requires an API key with access to the configured model; there is no static fallback.

Cards pass structural checks and an independent AI language/quality review before use. Polish games require Polish targets and clues, allowing genuine proper names and established Polish movie titles. Generation requests surplus candidates and excludes rejected suggestions on subsequent bounded attempts. The language reviewer is probabilistic; occasional classification mistakes remain possible. This extra review uses an additional API call per candidate batch.

The queue targets 30 cards by default and may start with at least 15 accepted cards after bounded attempts. Partial refills preserve progress and play continues with available cards. Existing unused cards from before the language-review update are discarded on reconnect; scores, history and the current active card are preserved.

Scores sum every card: correct +1, skip/violation −1, unresolved 0. Five correct against three gives 5:3 before penalties. Current-turn points appear live in both game and room totals, can be corrected during review, and are not counted twice on confirmation.

## Testing

To diagnose card generation, run `docker compose logs -f --tail 100 backend` and click **Ponów** in the game. Logs show requested, returned and valid card counts for each attempt, plus API exception types and HTTP status codes. Provider exception text is omitted because it can contain credentials. Accepted cards are preserved when a batch is incomplete; retry generates only the remaining cards.

```sh
docker compose run --rm backend python -m pytest -q
```

Pure unit tests cover turn ordering, score correction, stale card resolution, pause/timeout, card privacy and AI card validation. No integration or automated E2E tests.

Manual acceptance still required:
- 1v1 create/join including incorrect password; verify invite and refresh/reconnect.
- Start 2 rounds; inspect role-specific views, correct/skip/violation/timeout; correct an outcome at review.
- Both guessing modes, score penalties, pause/reconnect, admin reveal and reveal reset.
- Game summary and cumulative score after starting a second game.
- Invalid AI key/retry, refill failure, inactivity expiry (set a short TTL in .env and restart).
- Admin transfer, neutral host, removal, waiting spectators, and room closure.
- More than two devices and concurrent rooms are not yet manually verified.

## Implementation notes

Single FastAPI process: per-room asyncio lock serializes mutations, Redis stores compact JSON with TTL, and a background server clock ends turns. Browser sessions are scoped to a tab and survive refresh via sessionStorage. Room state is ephemeral; Redis persistence is disabled. LAN-only HTTP deployment — do not expose it to the public internet. Backend access is proxied through the frontend origin. The OpenAI API key never reaches the frontend. UI is Polish; card language configurable Polish or English.

Run both a clean Docker build and manual acceptance before calling Milestone A finished. Do not start Letter Game until these checks pass.

## Verification status (development)

- Twenty-one pytest tests passed inside the backend container, including language-review enforcement, bounded retries, partial refills, live score sums, corrections and no double counting on confirmation.
- Docker builds passed for the backend and production Angular frontend.
- Compose configuration parsed successfully and the containers started. The options endpoint through the frontend proxy returned the detected LAN invite address.
- Live API checks accepted Polish words/proper names and rejected untranslated titles, truncated names and English clues. A 30-card Polish Movies batch completed with 143 prior target exclusions (four bounded attempts, approximately 86 seconds); this is a single diagnostic run, not a latency or reliability guarantee.
- Multiplayer from separate devices still requires manual verification.
