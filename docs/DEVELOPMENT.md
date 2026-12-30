# No Pressure — development guide

Technical notes for running, testing and changing the app. For rules and screenshots see the [README](../README.md); product scope is in [SPECIFICATION.md](../SPECIFICATION.md), [SPY_SPECIFICATION.md](../SPY_SPECIFICATION.md), [REVOLVER_SPECIFICATION.md](../REVOLVER_SPECIFICATION.md) and [TEN_SECONDS_SPECIFICATION.md](../TEN_SECONDS_SPECIFICATION.md).

Mobile-first, two-team party games: Taboo (Forbidden Words), Gra na P (Letter Game), Szpieg (Spy), Rewolwer (Revolver) and 10 sekund (Ten Seconds). Angular 22, FastAPI, Redis, Docker Compose. Taboo, Letter Game and Ten Seconds share a turn lifecycle; Spy uses simultaneous, manually moderated rounds. All games share rooms and cumulative team scores.

## Run locally

Prerequisite: Docker Desktop running. Copy the environment template and enter your OpenAI API key in the local backend environment file:
```sh
cp .env.example .env
# Edit .env and set OPENAI_API_KEY
./start.sh
```
Open http://localhost:8080 on the laptop. `./start.sh` detects the host's LAN IP on macOS/Linux and uses it in room invite links, even when the laptop opens the app through localhost. Phones must use the same Wi-Fi. Restart with `./start.sh` after changing networks. Allow incoming connections to Docker in the local firewall if needed.

You can override detection with `LAN_IP=192.168.1.10 ./start.sh`, or set `PUBLIC_ORIGIN=http://192.168.1.10:8080` in `.env` for a fixed invite address (also works with plain `docker compose up --build`). The script respects `PORT` from `.env`; a fixed `PUBLIC_ORIGIN` must include the matching port. Without either setting or the startup script, invite links use the browser's current address. For background mode use `./start.sh -d`; stop with `docker compose down`.

On macOS, `./macos/install.sh [folder]` builds a double-clickable `No Pressure.app` (Desktop by default). It is a small AppleScript launcher, not a standalone bundle: it stores this checkout's path and runs `macos/launcher.sh`, which starts Docker Desktop if needed, calls `./start.sh -d`, waits for the backend and opens the browser. Quitting it runs `docker compose stop`, which drops all rooms. State and the startup log are in `~/Library/Application Support/No Pressure`. The app is signed ad hoc, so build it on each Mac instead of sending it to others.

Create a room, choose a team as admin, then use the invite link/room ID and password from the second device. Start Forbidden Words with e.g. 2 rounds, 15 seconds per turn, then confirm each review. AI generation requires an API key with access to the configured model; there is no static fallback.

## Testing

```sh
docker compose run --rm backend python -m pytest -q
```

Backend unit tests cover turn ordering, score correction, stale card resolution, pause/timeout, card privacy and AI card validation. The existing suite is preserved.

Frontend browser regression tests run against the production Angular build:

```sh
cd frontend
npm ci
npx playwright install chromium
npm test
```

To use an installed Google Chrome instead of downloading Chromium, run `PLAYWRIGHT_CHANNEL=chrome npm test`. After building, `npm run test:ui` reruns just the browser tests. Playwright starts a local static server on port 4173; HTTP options and WebSocket room snapshots are mocked, so these checks need no API key or running backend. They cover room creation/join errors, sharing and keyboard navigation, player management, configuration of all five games, card privacy, swipe/hold gestures, scoring, stale actions and state transitions. They do not replace acceptance with real phones and live AI generation.

Use `npm run format` to format frontend source, tests and configuration, and `npm run format:check` to verify formatting. Prettier uses a 100-character target; long copy is split into string fragments without changing the displayed text.

To diagnose card generation, run `docker compose logs -f --tail 100 backend` and click **Ponów** in the game. Logs show requested, returned and valid card counts for each attempt, plus API exception types and HTTP status codes. Provider exception text is omitted because it can contain credentials. Accepted cards are preserved when a batch is incomplete; retry generates only the remaining cards.

### Manual acceptance

Manual acceptance still required:
- 1v1 create/join including incorrect password; verify invite and refresh/reconnect.
- Start 2 rounds; inspect role-specific views, correct/skip/violation/timeout; correct an outcome at review.
- Both guessing modes, score penalties, pause/reconnect, admin reveal and reveal reset.
- Game summary and cumulative score after starting a second game.
- Invalid AI key/retry, refill failure, inactivity expiry (set a short TTL in .env and restart).
- Admin transfer, neutral host, removal, waiting spectators, and room closure.
- More than two devices and concurrent rooms are not yet manually verified.

## Room and navigation

In the lobby, **Zaproś graczy** opens the share popover with a **Kopiuj** button and a locally generated QR code for the same LAN invitation. Scan it with a phone camera on the same Wi-Fi, then enter the room password and nickname. The QR contains only the invitation URL, without passwords or session credentials.

The share icon beside the room number opens a compact popover with a copyable invite link and QR in every room view, including during a game. It closes on outside click or Escape and is mutually exclusive with room settings. People joining during a game wait as spectators until the next game. In the setup wizard, neutral tertiary **Anuluj** is the leftmost action, followed by secondary **Wstecz** and primary **Dalej** (final step: **Rozpocznij grę**). The footer stays horizontal, including on phones. Create/join forms use the same footer with secondary **Wstecz** below the fields. Tertiary actions are underlined; hovering with a mouse removes the underline. Categories, difficulties, outcomes and connection labels are displayed in Polish while internal API values stay unchanged.

Use the **Lobby / Gracze / Wyniki** tabs to switch between room activity, participant management and completed-game results. The participant roster lives only in **Gracze**, including during a game; before play the administrator can move/remove players there. During a game the first tab becomes **Gra**. Arrow keys, Home and End move between tabs. When play moves on (new game, turn, round, summary, or resume after a pause), everyone viewing another tab is returned to **Gra**; score changes, roster changes and pausing do not switch tabs. The administrator's rarely used room settings are tucked into the gear button beside the tabs; the password form and **Zakończ pokój** are grouped there, apart from the next-game setup. Settings remain accessible during a game; closing the room still requires confirmation. The menu closes on outside click or Escape.

The administrator chooses a game from a single-select dropdown: **Taboo**, **Gra na P**, **Szpieg**, **Rewolwer**, **10 sekund**, or **Losuj grę**. Random selection opens a wheel with fifteen red/yellow sectors, radial labels, a gold rim and hub, and a top pointer. Each game occupies three sectors, preserving equal chances; the selected sector stops under the pointer. Taboo, Gra na P, Rewolwer and 10 sekund open the shared three-step setup wizard. Szpieg opens its own round/role configuration. All five games are available directly and on the wheel. Reduced-motion preferences disable the spin animation. Game choice and the draw are local to the administrator's screen, so the lobby shows everyone the rules of all five games. After setup, the chosen game's rules stay visible until play starts. The text lives in `frontend/src/shared/rules/game-rules.ts`.

## Card generation

Cards pass structural checks and an independent AI language/quality review before use. Polish games require Polish targets and clues, allowing genuine proper names and established Polish movie titles. Generation requests surplus candidates and excludes rejected suggestions on subsequent bounded attempts. Both generation prompts ask for semantically varied card order: separate closely related targets such as kot/pies with several different subtopics, and alternate subgroups within narrow categories. This is prompt guidance for newly generated cards; existing queues are preserved, and it is not a deterministic semantic-adjacency filter. The language reviewer is probabilistic; occasional classification mistakes remain possible. This extra review uses an additional API call per candidate batch.

The queue targets 30 cards by default and may start with at least 15 accepted cards after bounded attempts. Partial refills preserve progress and play continues with available cards. Existing unused cards from before the language-review update are discarded on reconnect; scores, history and the current active card are preserved.

Each attempt is split into parallel requests of at most 15 cards, generated and reviewed independently. Accepted cards are published per chunk, so the game becomes ready at the initial minimum while the rest arrives in the background. Request size grows (up to 90 cards) when many targets are already used in the room or few proposals are accepted. Reviewed surplus is kept.

Unseen cards left after a game are stored in the room and used first by the next game with the same type, category, difficulty and language; at least 15 of them start it without waiting. Cards the administrator previewed are discarded. Close forms of a used word (aktor/aktorka) count as repeats, using a simple shared-prefix rule.

## Turns and scoring

The turn plan is fixed at setup and rotates through every non-waiting team member, including anyone temporarily disconnected (for example with a locked phone). An unavailable player's turn waits for them, or the administrator skips it. Players who explicitly leave during a game are removed when everyone returns to the lobby.

Scores sum every card: correct +1, skip/violation −1, unresolved 0. Five correct against three gives 5:3 before penalties. Current-turn points appear live in both game and room totals, can be corrected during review, and are not counted twice on confirmation.

The scheduled player or administrator can start a turn by holding the start button for at least one second (mouse, touch, Space or Enter). Releasing early or moving more than 12 pixels outside the button, hiding the page, switching room tabs, losing connection or changing the scheduled turn cancels the hold. The server checks permissions and the planned turn ID, rejects duplicate starts, and requires the scheduled player and administrator to be connected. Other administrator controls remain restricted.

**Podejrzyj kartę** reveals the active card to the administrator. The describing player sees an eye icon while that card is revealed; it resets on a new card, pause, turn end or administrator transfer. Other players receive only the reveal indicator, never the secret card.

Between turns (including before the first turn), the administrator can choose **Zakończ grę** in the gear menu; during a turn it is disabled. A confirmation dialog shows the current game score and number of completed turns. Confirming saves the summary once, keeps cumulative points, cancels background refill, admits waiting spectators to the lobby and returns everyone there. **Wyniki** marks the game as ended early and lists only completed turns; unplayed turns add no points. Only the administrator can finish, and stale game/turn requests or attempts during an active, paused or unreviewed turn are rejected.

The scheduled player sees a prominent **Teraz Twoja tura!** banner and team-colored game frame before starting. During play and pause only the frame remains, and the layout becomes compact with sticky scoring buttons so the word stays on screen. A dot on **Gra** also indicates their turn while viewing another tab. Other participants do not see this personal highlight. The game category remains visible below the game title, including custom categories; the top score cards simply say **Wynik**.

In all five games, each participant sees **Twoja drużyna: Żółci/Czerwoni** directly above their card during play (also during pause in the timed games). The card uses a subtle tint and border in that participant's team color, including the hidden-word view; this identity is independent of the describing team's turn indicator. A neutral administrator sees **Prowadzisz grę · bez drużyny** and neutral styling. The shared label template and inherited color variables also theme Spy/Revolver hold-to-reveal cards: covered cards have a dark team tint, revealed cards a light tint, and both have the same team border. Spy roles within a team always share the same covered surface, size and label. In `all` mode, scoring asks **Kto odgadł hasło?**, with equally sized **Zgadli Żółci · +1** and **Zgadli Czerwoni · +1** buttons; only the participant's own team gets the **Twoja drużyna** caption. Rules in the setup summary and pre-game view describe the selected guessing mode, who awards points, and that skips/violations penalize the describing team. Lobby rules explain both modes. These UI changes do not change scoring or add confirmation messages.

In Taboo and Letter Game **team mode only**, the describer or administrator may drag the card right for `correct` (+1) or left for `violation` (−1). Existing buttons remain available, including the separate skip action. The pointer directive in `frontend/src/shared/directives/swipe-card.directive.ts` shows the outcome while dragging and commits only on release past a threshold of 28% of card width, clamped to 72–120 CSS pixels. Short drags return to center; vertical gestures remain page scrolling. Pointer cancellation, a second pointer, window blur, page hiding, switching room tabs, disconnection, pause, timeout or a changed game/turn/card cancels the gesture. The captured context is checked again before calling the existing `resolve()` path, preserving its pending lock and server-side authorization/stale-card checks. Swipes are disabled in `all` mode, Spy, Revolver and guessing-only views. The team-mode rules and a small hint below the card explain the directions. No confirmation step or new scoring endpoint is added.

## Gra na P (Letter Game)

Select **Gra na P** directly or draw it on the wheel. The shared wizard adds a description letter (default **P**, editable for the whole game). Accept one Latin or Polish letter, normalize lowercase to uppercase, and keep Polish diacritics distinct (Ł differs from L). Cards show only the target and a letter reminder; guesses have no letter restriction. Every word in the description, including conjunctions and prepositions, must begin with the chosen letter. Do not say the target, its inflections or obvious derivatives; gestures and imitated sounds are prohibited. Players judge violations manually using the existing controls.

AI generation requests diverse single-word targets without receiving the description letter, so targets may begin with any letter. Unused Letter Game cards from the previous generation policy are replaced on reconnect, preserving the active card and scores. The existing independent review checks language and target correctness only; it does not assess describability. There are no generated hints or forbidden words. Both games share room-level target exclusions, retries/refills, private views, pause/reconnect, review corrections and cumulative scores. Completed-game results include the game name and Letter Game letter. Existing room records without a game type are treated as Taboo.

Manual acceptance remains pending: play with P and another letter, verify private/admin views, pause/reconnect and review, then play Taboo and Gra na P sequentially in one room and check cumulative scores and target exclusions.

## Szpieg (Spy)

Implemented on 2026-12-24 from the supplied [MVP requirements](../SPY_SPECIFICATION.md). Choose **Szpieg** directly or draw it on the wheel. Configure 1–20 rounds, spies per team (default one each), administrator participation and Polish/English content. Setup counts all non-waiting team members, excluding the non-playing administrator. Require 4–20 participants, at least one regular player per team and at least one spy overall; zero spies in one team is allowed. A playing administrator must belong to a team.

AI proposes a pool of about 40 locations, from which one unique location per round is drawn at random; locations used by earlier games in the room are excluded. It also prepares a shared pool of 20 universal questions before play, using the existing structured provider. Location names can contain multiple words. Questions are generated in a separate, parallel request that receives no locations. Generation has bounded retries, preserves accepted content on retry, and never runs during rounds. Text language and question universality rely on prompt instructions; this path does not use the Taboo card reviewer.

The administrator starts each round. Roles are drawn afresh per team and remain unchanged on reconnect, regardless of connection status after setup. Private cards are covered by default and look identical for every role; hold the card to reveal the location or **Jesteś szpiegiem**. Players also see their participation status and the team scores. Eliminated players wait for the next round and automatically return then. Waiting spectators participate in the next game. No timer, digital accusations, answer input or voting.

The administrator sees their own card when playing, a roster without roles, elimination/restore buttons, −1/+2/+3 scoring controls with **Cofnij** for the last change, a collapsible list of all questions, and **Zakończ rundę** fixed at the bottom. Scoring ignores an accidental double tap. The latest round can still be corrected from its summary, and **Zakończ grę** in room settings ends the game early while keeping its points; both are administrator-only. Award points and resolve accusations/guesses verbally. Scoring and elimination never end a round automatically: the administrator ends it after a correct location guess, elimination of all spies or their own decision. End-round confirmation reveals the location, roles, eliminated players and round points to everyone. **Następna runda** resets eliminations and draws roles again. Ending the last round shows the winner and completed round count; returning to the lobby archives results and keeps room totals. Existing administration transfer remains available; it changes moderation permissions without redrawing roles.

Spy mutations use the existing room lock, authorization, Redis persistence and inactivity expiry, with game/round IDs to reject stale controls. Snapshots omit future locations and other active roles, including for a playing administrator. There is no secret-preview action for Spy.

Validation: 89 backend unit cases passed (including existing games and the added Spy cases), and both Docker builds passed. A five-player game was also played in headless Chrome at a phone viewport with live Polish content. Manual acceptance remains pending: use at least four players, check both administrator modes, privacy on separate devices, scoring/corrections, elimination/restore, reconnect, all round summaries and a subsequent Taboo/Letter game in the same room. Live AI generation in Polish and English still needs manual acceptance.

## Rewolwer (Revolver)

Implemented from [the MVP requirements](../REVOLVER_SPECIFICATION.md). Configure 1–100 words, 1–20 attempts per team (default 5), category, difficulty, language and administrator participation. Require 2 players per team and 4–20 overall, excluding waiting players, explicit leavers and the non-playing administrator. Connection status does not remove a participant from rotation. The roster is checked again before starting in case someone left during generation.

The existing word-only AI generator and independent quality review prepare the entire deck before play; partial batches remain in GENERATING even above the normal streaming threshold. Retry preserves accepted words and requests only the missing count. All reviewed words, including surplus, are reserved in the shared room exclusions. No refill runs once the deck is ready, including on reconnect. Unplayed Revolver cards are not reused as spares.

The backend stores fixed team queues, independent continuing clue cursors, per-word guessers and attempts, scores and a revision in the existing Redis room JSON. Each word rotates guessers in fixed order and alternates the starting team; even-sized teams shift by one after each full cycle, otherwise the two alternations lock step and half of the team never answers. Each word also resets attempts. Clue selection skips the current guesser and continues its cursor across words. Wrong answers consume an attempt and pass to the other team; exhaustion, skip and correct answers advance automatically. Correct answers award exactly +1; the moderator may adjust either team by ±1. The moderator can finish from READY or during play, preserving scores and opening the existing game-summary flow; only fully resolved/skipped/exhausted words count as completed. Returning to the lobby archives the summary once and keeps room totals.

Player screens show team, role, the active clue giver and guesser, both guessers, both remaining attempt counts, word progress, this game's score and cumulative room scores. The turn block uses the active team's color and is filled only for the person who must act now. Clue givers hold their card to reveal the word, so a guesser sitting nearby cannot read it. The moderator controls scoring and progression. Clue givers receive the current word; guessers and waiting spectators never receive it in snapshots. A non-playing moderator can explicitly reveal the current word, with reveal reset on each word and bound to that administrator. A moderator who is guessing cannot reveal the word, preserving the specification's server-side guesser privacy requirement. Optional pre-game preview is moderator-only. Future words are never sent during play.

Every Revolver mutation requires the game ID and exact state revision. The administrator controls all actions except entering the current human speaker's text. Revision advances once per accepted action, rejecting retries and concurrent duplicate scoring even when the next word has already started. Skipping a word requires a one-second hold because it cannot be undone. The UI also blocks moderator taps for 600 ms to prevent a double tap using a freshly received revision. Legacy turn and Spy controls are rejected for this mode. Refresh/disconnect does not redraw roles or reset cursors; there is no timer or AI answer verification.

Optional text-only AI player (2026-12-28): `ai_team` is null (default), `yellow` or `red`. Setup creates one game-scoped bot with no login credentials; it occupies an ordinary queue position and appears in room snapshots only while that game exists. The four-player minimum and twenty-player maximum include the bot, and it needs a human teammate. Three humans can therefore play two versus a human and AI. Other games keep their existing rosters and rules.

With a bot, each attempt has exactly one public clue followed by one public guess. The current human speaker or moderator enters text; only the moderator can request the bot's next utterance or judge the answer. Correct/wrong controls require both entries; skipping and finishing remain available if an AI request fails. One-word clues and text length are validated server-side; players still judge semantic rule violations. The shared transcript covers only the current word, including both teams. Refresh preserves it; each new word clears it.

`revolver.ai_context` constructs an allowlisted model input with role, bot team, language and the current word's public transcript. It includes the target only for a clue giver. A guessing bot never receives the target, category, deck, generated-word exclusions, other players' private snapshots or a previous model conversation. `revolver_ai.respond` reuses the configured structured provider, rejects obvious target fragments/close forms and repeated AI clues, and returns a single utterance. Translations and semantic rule compliance remain probabilistic and moderator-reviewed. API work runs outside the room lock in a separate task, with one active request per room. Publication rechecks game ID, word ID and request ID so skipped words, finished games and replaced requests cannot receive stale output. Failures expose a generic retry message without provider details. No microphone, speech generation or automatic judging is used.

With a bot, the sticky action bar shows only the current step: the text field, the AI request, or judging. The turn banner follows `word.speaker`, and the transcript lists one row per attempt, newest first. Refused text is reported next to the field. Letter case is dropped from the transcript sent to the AI and from its repeated-clue check; players still see text as typed.

Validation for the AI player: all 198 backend unit cases pass in a rebuilt Docker image, including bot roster/rotation, both teams, human departure before start, input permissions, exact revisions, context privacy, transcript sequencing, request deduplication, provider validation, retry and stale responses. The production Angular build and `git diff --check` pass. Responses were mocked in tests; live model quality, latency and play on separate phones remain unverified.

Validation: all 179 backend unit cases and the production Angular build pass. Unit coverage includes team sizes, unequal rotations, continuing clue cursors, team alternation, attempts, scores, skip/completion, summary/room score preservation, private snapshots, moderator transfer, reconnect serialization, stale/duplicate actions, partial generation/retry and no in-game refill. Manual acceptance with separate phones and live AI generation remains pending; no integration tests were added.

## 10 sekund (Ten Seconds)

Implemented from [the agreed refinement](../TEN_SECONDS_SPECIFICATION.md). The shared timed-turn engine alternates teams and rotates players. Setup accepts 1–20 rounds, a whole-number duration of 5–300 seconds (default 10), category, difficulty and language. The administrator plays through normal team membership or hosts as a neutral participant.

The existing structured provider generates complete prompts in word-only card envelopes, using dedicated generation and independent review prompts. Multiword questions are allowed, limited to 100 characters, and checked against room exclusions. Review asks for clear, varied categories with at least eight plausible answers. Semantic quality remains probabilistic. The full pool of two questions per configured round is prepared and shuffled before READY; partial generation supports retry without losing accepted questions. There is no refill during play, spare-card reuse or pre-game preview for this mode.

A held start reveals one question to everyone and starts the server timer. The question stays fixed for the turn. Only the administrator can award +1, including during their own turn. Each deliberate click has a unique action ID; repeated transmission of that action is rejected, while rapid distinct clicks are accepted. Score commands require the game ID, current turn ID and exact scoring phase. Late active-turn clicks cannot become review corrections. Pause hides the question and blocks scoring; reconnect preserves timer, question, score and deduplication state.

A single aggregate attempt per question reuses existing turn/room totals and results. Timer expiry opens review, where the administrator can adjust by ±1 with a floor of zero. Confirmation finalizes that turn without counting it twice. Previous confirmed turns cannot be edited. Existing between-turn early finish and return-to-lobby behavior preserve cumulative scores. Legacy card resolution and correction controls cannot alter naming-game scores.

Validation: 216 backend unit cases pass, including the new game's timer boundary, score permissions, action deduplication, corrections/floor, phase and turn IDs, rotation, reconnect serialization, public question/private future pool and partial generation/retry. Production Angular build and both Docker builds pass without warnings. A browser smoke check with mocked room snapshots verified mobile admin/player views, rapid +1 clicks, pause, review correction/floor/confirmation, hidden questions before start and configurable setup. The current version runs locally through Docker Compose. Live AI quality and play on separate phones still require manual acceptance.

## Interface conventions

Use yellow primary buttons for the next/main action, neutral secondary buttons for back and supporting controls, and underlined tertiary buttons for auxiliary actions. Destructive tertiary actions use red text. Keep cancel/exit at the left of horizontal action footers, then back/skip, with the primary action on the right. Administrator and player menus share these button variants. Share, settings, close and reorder icons use a common 44-pixel control with visible keyboard focus. Preserve the green correct-answer and team-colored scoring controls. Form controls keep 16-pixel text to avoid focus zoom on phones.

## Frontend structure

`frontend/src/main.ts` only bootstraps the application. `app.component.ts` and its template compose room views and own the application lifecycle.

| Directory | Responsibility |
| --- | --- |
| `src/core/` | Typed server models, shared room signals, display helpers, session restoration and WebSocket transport. `RoomSession` coordinates incoming snapshots and delegates game-specific synchronization. |
| `src/features/entry/` | Create/join forms and the landing page. |
| `src/features/room/` | Header, sharing/settings, tabs, players and archived results. `RoomUi` holds signals shared by these views. |
| `src/features/lobby/` | Game selection and lobby rules. |
| `src/features/setup/` | Wizard steps, game draw and configuration validation. Validation functions are separate from forms and transport. |
| `src/features/timed/` | Taboo, Letter and Ten Seconds: separate ready, active, review and summary views; `TimedGame` handles commands and optimistic scoring. |
| `src/features/spy/` | Spy rounds, scoring and moderation. |
| `src/features/revolver/` | Revolver view, transcript and action bar; its controller owns text submissions, AI wait state and pending actions. |
| `src/shared/` | Reusable hold/secret-card controls, swipe directive, rules and summary components. |
| `src/styles/` | Named global CSS sections imported in cascade order by `styles.css`. Control-specific styles live beside their component. |
| `tests/` | Browser regression scenarios, room fixtures and a static server used only by tests. |

Keep server commands and transient action locks in the corresponding game controller. The transport only authenticates, sends/receives messages and reconnects. UI state read across components uses signals so opening a popover or changing a tab updates every view that reads it. View hosts use `display: contents` to preserve the existing grid/flex layout when introducing component boundaries. Global CSS import order is intentional because later rules override shared defaults.

## Implementation notes

Single FastAPI process: per-room asyncio lock serializes mutations, Redis stores compact JSON with TTL, and a background server clock ends turns. Browser sessions are scoped to a tab and survive refresh via sessionStorage. Room state is ephemeral; Redis persistence is disabled. LAN-only HTTP deployment — do not expose it to the public internet. Backend access is proxied through the frontend origin. The OpenAI API key never reaches the frontend. UI is Polish; card language configurable Polish or English.

For local frontend editing, install dependencies in `frontend` with `npm install`. Docker installs its own dependencies inside the build image; it does not create local `node_modules`. Without the local install, the editor reports missing Angular imports and consequent type errors even when the Docker build passes. Verify locally with `npx tsc --noEmit -p tsconfig.json` and `npm run build` from `frontend`.

Manual acceptance with explicit scenarios for both games is deferred until after the Letter Game implementation, as agreed on 2026-12-23. Taboo was played informally on 2026-12-22; that does not complete the acceptance checklist.

## Verification status (development)

- Fifty-three pytest cases passed inside the backend container after the Letter Game implementation, including letter validation, word-only cards, generation independent of the description letter, review schema, privacy/pause behavior and cumulative scores/corrections across both games, early-finish summaries, score preservation, authorization and stale-state rejection, plus the existing Taboo checks.
- Docker builds and the local production Angular build passed. Local TypeScript checks passed.
- Early-finish confirmation logic was checked: cancellation sends nothing, acceptance sends the captured game/next-turn IDs, and active-turn/non-admin attempts are blocked. Native browser and phone interaction still needs manual acceptance.
- Hold-button timing was rechecked at 999/1000 ms, including one emission, captured turn context and reset after early release. Existing cancellation on pointer exit, keyboard auto-repeat, disable/context changes, hidden page and destruction remains in place. Native phone interaction still needs manual acceptance.
- The QR SVG returned through the frontend proxy was decoded with macOS Vision and matched the LAN invite URL. A component-logic smoke check covered both wheel results, pointer alignment, preventing overlapping draws, coming-soon guards, cancellation and reduced motion. Browser visual verification was unavailable in the agent environment.
- Compose configuration parsed successfully and the containers started. The options endpoint through the frontend proxy returned the detected LAN invite address.
- Live API checks accepted Polish words/proper names and rejected untranslated titles, truncated names and English clues. A 30-card Polish Movies batch completed with 143 prior target exclusions (four bounded attempts, approximately 86 seconds); this is a single diagnostic run, not a latency or reliability guarantee.
- Multiplayer from separate devices still requires manual verification.
