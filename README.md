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

In the lobby, **Pokaż QR** displays a locally generated code for the same LAN invitation as **Kopiuj**. Scan it with a phone camera on the same Wi-Fi, then enter the room password and nickname. The QR contains only the invitation URL, without passwords or session credentials.

The share icon beside the room number opens a compact popover with a copyable invite link and QR in every room view, including during a game. It closes on outside click or Escape and is mutually exclusive with room settings. People joining during a game wait as spectators until the next game. In the setup wizard, **Anuluj** is a secondary footer action beside the primary **Dalej** button; later steps retain a separate **Wstecz** action below.

Use the **Lobby / Wyniki** tabs to switch between room activity and completed-game results. During a game the first tab becomes **Gra**. Arrow keys, Home and End move between tabs. The administrator's rarely used room settings are tucked into the gear button beside the tabs; the password form and **Zakończ pokój** are grouped there, apart from the next-game setup. Settings remain accessible during a game; closing the room still requires confirmation. The menu closes on outside click or Escape.

The administrator chooses a game from a single-select dropdown: **Taboo**, **Gra na P · wkrótce**, **Szpieg · wkrótce**, **Rewolwer · wkrótce**, or **Losuj grę**. Random selection opens a wheel with twelve alternating red/yellow sectors, radial labels, a gold rim and hub, and a top pointer. Each game occupies three sectors, preserving equal chances; the selected sector stops under the pointer. Taboo opens the existing setup wizard; Gra na P, Szpieg and Rewolwer display their unavailable status and cannot start. They remain in the draw, so the administrator can choose Taboo or spin again. Reduced-motion preferences disable the spin animation. Game choice and the draw are local to the administrator's screen.

Cards pass structural checks and an independent AI language/quality review before use. Polish games require Polish targets and clues, allowing genuine proper names and established Polish movie titles. Generation requests surplus candidates and excludes rejected suggestions on subsequent bounded attempts. The language reviewer is probabilistic; occasional classification mistakes remain possible. This extra review uses an additional API call per candidate batch.

The queue targets 30 cards by default and may start with at least 15 accepted cards after bounded attempts. Partial refills preserve progress and play continues with available cards. Existing unused cards from before the language-review update are discarded on reconnect; scores, history and the current active card are preserved.

Scores sum every card: correct +1, skip/violation −1, unresolved 0. Five correct against three gives 5:3 before penalties. Current-turn points appear live in both game and room totals, can be corrected during review, and are not counted twice on confirmation.

The scheduled player or administrator can start a turn by holding the start button for at least two seconds (mouse, touch, Space or Enter). Releasing early or leaving the button, hiding the page, switching room tabs, losing connection or changing the scheduled turn cancels the hold. The server checks permissions and the planned turn ID, rejects duplicate starts, and requires the scheduled player and administrator to be connected. Other administrator controls remain restricted.

**Podejrzyj kartę** reveals the active card to the administrator. The describing player sees an eye icon while that card is revealed; it resets on a new card, pause, turn end or administrator transfer. Other players receive only the reveal indicator, never the secret card.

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

- Twenty-eight pytest tests passed inside the backend container, including start permissions, stale/duplicate starts, next-turn starts, reveal privacy/reset, language-review enforcement, bounded retries, partial refills and live score sums.
- Docker builds passed for the backend and production Angular frontend.
- Hold-button component logic was checked at 1999/2000 ms, including one emission, captured turn context, early release, pointer exit, keyboard auto-repeat, disable/context changes, hidden-page cancellation and destruction cleanup. Native phone interaction still needs manual acceptance.
- The QR SVG returned through the frontend proxy was decoded with macOS Vision and matched the LAN invite URL. A component-logic smoke check covered both wheel results, pointer alignment, preventing overlapping draws, coming-soon guards, cancellation and reduced motion. Browser visual verification was unavailable in the agent environment.
- Compose configuration parsed successfully and the containers started. The options endpoint through the frontend proxy returned the detected LAN invite address.
- Live API checks accepted Polish words/proper names and rejected untranslated titles, truncated names and English clues. A 30-card Polish Movies batch completed with 143 prior target exclusions (four bounded attempts, approximately 86 seconds); this is a single diagnostic run, not a latency or reliability guarantee.
- Multiplayer from separate devices still requires manual verification.
