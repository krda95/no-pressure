# No Pressure — MVP specification

Status: agreed product scope and initial implementation plan, 2026-12-22. Letter Game refinement agreed 2026-12-23. Spy MVP added 2026-12-24; see [SPY_SPECIFICATION.md](SPY_SPECIFICATION.md).
Product name: No Pressure.

## 1. Product goal and delivery strategy

Build a mobile-first multiplayer party-game web application for people on the same local network. Up to 20 participants join a room from their own browsers without creating accounts. One administrator coordinates a sequence of team-based mini-games. AI generates the word cards for every game.

Deliver a complete, manually playable Forbidden Words (Taboo-style) experience, including scoring, summaries and room lifecycle, then extend it with Letter Game. As agreed on 2026-12-23 after informal Taboo play, scenario-based manual acceptance of both games follows the Letter Game implementation. Keep infrastructure, abstractions, and automated tests deliberately minimal. The primary manual test setup is one laptop and one phone (two human players, one per team, with one also serving as administrator). No integration or automated end-to-end tests for MVP.

## 2. Technology and runtime

- Frontend: Angular, TypeScript, mobile-first responsive UI.
- Backend: Python, FastAPI.
- HTTP REST for ordinary operations and WebSocket for live room state, commands and events.
- Redis for active room state, serialized as JSON using ordinary Redis operations; no RedisJSON requirement.
- JSON files for categories, difficulty choices and game defaults; text files for per-game prompt templates.
- Environment variables for API keys, model selection, deployment settings and backend limits.
- OpenAI as the first AI provider, behind a small provider interface; validate generated responses with Pydantic.
- Docker Compose for frontend, backend and Redis. Support host access from phones on the same LAN using the laptop's local IP address. Serve REST/WebSocket through the frontend origin or a reverse proxy so LAN clients do not need a separate backend address. No public deployment in MVP.
- Keep secrets out of frontend, version control and logs; provide a sample environment file without credentials.
- No SQL database, persistent historical archive, account system, global leaderboard, or admin dashboard for the entire application.

A future SQL store (e.g. Supabase/PostgreSQL) can archive completed rooms; this is not implemented now. Use a small room repository boundary so the game engine is not coupled to Redis commands. Avoid unnecessary microservices or generalized infrastructure.

## 3. Room and participants

- Room is a container for players, two teams (Yellow and Red), multiple successive games and aggregate scores.
- The creator selects a room password and automatically becomes its single administrator.
- A generated six-digit Room ID uniquely identifies an active room. Use an invite link or QR code to open the join screen; ask for password and nickname separately.
- The lobby offers a single Zaproś graczy button that opens the shared link/QR popover in the header; do not duplicate the link or QR in the lobby panel. Generate the QR locally from the exact invite URL, including its LAN IP and port; never encode the room password or participant credential. Explain same-Wi-Fi access next to the code.
- A share icon beside the room number also opens a compact link/QR popover, accessible to all participants in every room view and during a running game. Close it on outside click or Escape, restore trigger focus when explicitly closed, and do not keep both share and settings popovers open together. Keep the existing waiting-spectator behavior for mid-game joins clear in the popover.
- Maximum 20 connected/registered room participants, including the administrator. Use a server-generated participant ID and private session credential, not nickname, for identity and reconnect. Do not expose passwords or credentials to others.
- Players select Yellow or Red. Administrator may join either team or remain a neutral non-playing host. Neutral host is not included in the turn order.
- Allow unequal teams. At least one playing member per team is required to start a game, so 1v1 is fully supported.
- A separate Gracze room tab displays participants, team membership, connection state and administrator, both in the lobby and during play.
- Administrator can move participants between teams before a game, remove participants, change the room password, transfer the administrator role to one connected participant and end the room.
- During a game, new participants can join as waiting spectators and participate in the next game; team changes are disabled until the lobby. Players may leave; disconnected players keep their identity and queue position while the room exists.
- Browser refresh and temporary connection loss restore the same participant and current, authorized state. Reconnecting does not create another player. Admin authority must be verified server-side.
- If an active player or administrator disconnects during a running turn, pause it. Admin can resume when appropriate, or skip the player. Skipping before a turn starts gives it to a teammate (connected ones first, then the soonest in the plan), and the skipped player takes over that teammate's later turn. Skipping somebody who is online needs confirmation. Do not automatically elect another administrator.
- Inactivity expiry defaults to 60 minutes, configurable on backend. Meaningful user/game commands refresh activity; background heartbeats and passive viewers do not keep an abandoned room alive forever. Expiry or explicit room closure ends access and deletes the Redis room state. There is no post-expiry history or recovery in MVP.

## 4. Game configuration and game lifecycle

Before each game, administrator selects:
- Game: Forbidden Words (first milestone), later Letter Game.
- Number of rounds (default 5), positive and bounded by backend validation.
- Turn duration (default 60 seconds), bounded by backend validation.
- Category: one predefined category or a custom category, default General.
- Difficulty: Easy, Medium (default), Hard, Mixed.
- Language: Polish (default) or English.
- Guessing mode: Team only (default) or All players.
- Letter Game only: allowed letter, default P.

The lobby single-select game picker currently offers Taboo (Forbidden Words), Gra na P (Letter Game), Szpieg (Spy), Rewolwer (coming soon), and a random-choice option. Random choice shows an animated twelve-sector wheel with alternating yellow/red fields, radial game labels, a gold rim/hub and a fixed gold pointer at the top. Each game appears on three equal sectors, giving equal chances. Choose a sector uniformly and align its center with the pointer; announce the matching game. Respect reduced-motion preferences and prevent overlapping spins. Selecting or drawing any unavailable game shows a coming-soon message; it must not start Taboo under another name or begin AI generation. Taboo and Letter Game proceed to the shared setup; Szpieg opens its round/role setup; Rewolwer remains unavailable. The picker/draw is local to the administrator's screen.

A round consists of exactly one turn per team. Teams alternate, beginning with a randomly selected team. Shuffle player order separately within each team, rotate through that order, and wrap around when exhausted. The administrator can change future turn order, preserving equal planned turns for each team. A neutral administrator is never selected.

Game flow:
1. Choose configuration; generate and validate first card batch.
2. Show ready state; optionally allow administrator to preview generated cards.
3. Display next player and team; that scheduled player or the administrator starts the turn by holding the start button for at least one second, with a visible progress fill. Support touch, mouse, Space and Enter; cancel on early release, pointer exit (with a 12-pixel tolerance), blur, hidden page, tab change, disconnect or a changed turn. Server independently verifies the starter, exact planned turn ID and both the scheduled player's and administrator's connection. Reject stale or duplicate starts without consuming another card.
4. Server starts authoritative timer and reveals first card to active player.
5. Correct/skip/violation resolves current card and immediately advances to next card.
6. Timer expiry ends turn automatically; administrator can also end a turn early or pause/resume.
7. Display review with attempted cards, editable outcomes and scoring team. Administrator confirms.
8. Proceed to next turn; repeat until rounds complete.
9. Display game summary; administrator returns to lobby and can start the next game in the same room.
10. Show cumulative room score and scores of completed mini-games. Do not reset aggregate score between games.

Early finish: in READY or BETWEEN_TURNS, administrator may choose Zakończ grę from the gear menu. Show a confirmation dialog with current scores and completed/planned turn counts. Acceptance archives the existing completed turns as an early-ended game and immediately returns everyone to the lobby. Keep cumulative scores and target exclusions, cancel background refill, and release waiting spectators for the next game. Unplayed turns do not create attempts or points. Reject unauthorized, stale game/next-turn requests and early-finish requests in other states. Results show the early-ended status and completed turn count.

Suggested game states: CONFIGURING, GENERATING, READY, BETWEEN_TURNS, TURN_ACTIVE, TURN_PAUSED, TURN_REVIEW, GAME_FINISHED. Room states can be LOBBY, IN_GAME and CLOSED. States and actions are enforced by the backend, not UI visibility.

### Spy (third game, 2026-12-24)

The supplied [Spy MVP requirements](SPY_SPECIFICATION.md) define simultaneous rounds for 4–20 active participants, with no timer. Reuse rooms, teams, administrator permissions, Redis persistence and cumulative scores; keep Taboo and Letter Game rules unchanged. Configure rounds, spies per team, administrator participation and content language. Each team needs a regular player, with at least one spy overall (zero in one team is allowed). Capture the playing roster at setup, including temporarily disconnected players and excluding waiting players and a non-playing administrator.

Generate all unique locations and 20 universal questions before play using the existing structured provider. Draw locations at random from a larger generated pool and exclude those used by earlier games in the room. Generate questions independently of locations; keep both pools server-side, returning questions only to the current administrator. No refill during play. Use GENERATING → READY → ROUND_ACTIVE → ROUND_SUMMARY → ROUND_ACTIVE, with GAME_FINISHED after the last round. Each round draws new roles per team and resets eliminated status. Reconnect preserves roles and scores. The administrator may undo the last score change, correct the latest round from its summary, and end the game early (a round in progress is closed and its points kept). The administrator manually adjusts team scores, eliminates/restores participants and ends the round after verbal adjudication; these actions never automatically resolve accusations or end rounds. All Spy mutations validate administrator, game ID, round ID and state within the room lock.

Snapshots expose only the recipient's active private card (regular: location; spy: role only). The card is covered until held and must look identical for both roles. Eliminated participants and spectators receive no card. No administrator preview, full role map or future locations during active rounds. Round summaries reveal the location, all roles, elimination status and per-round scores. Game summaries reuse room results and totals, adding round count and round breakdown. No event history or individual points. End-of-game lobby return archives the summary once and releases waiting players.

## 5. Rules and scoring

### Shared rules
- Correct: +1. Skip: -1. Violation: -1. Unresolved card at timeout or early turn end: 0.
- Team only: only the describing player's team guesses and receives correct-answer points.
- All players: either team guesses; the active player or administrator explicitly selects the team that guessed correctly.
- Skip and violation always penalize the describing player's team regardless of guessing mode.
- Team totals may be negative; no score floor.
- Game and room scores are the sum of all per-card points, never a count of won rounds. Five correct answers against three means 5:3 before penalties. Show the provisional current-turn total live and during review; confirming moves it to history without counting it twice.
- Both active player and administrator may mark correct or skip/violation. Other participants cannot.
- Resolve each card exactly once, including when two clients act at the same time. Server rejects stale turn/card IDs and duplicate resolution. Only one next card is issued.
- Admin may correct any outcome (-1, 0, +1) and credited team at turn review. Keep an audit of score changes within the active room. Corrections update provisional totals immediately; review confirmation finalizes the turn without double counting.
- Pause freezes server time and hides the active card (including any revealed admin copy). Resume restores remaining time and the same card. Timer belongs to backend; clients display a synchronized countdown.
- All players see team scores, active player/team, remaining time and round/turn progress, not the secret card.
- Administrator sees secret card only after an explicit reveal request, unless they are the active player. Reveal resets on each new card. Card payload is not included in unauthorized WebSocket messages, room snapshots or client stores. Pre-game card preview is optional, hidden by default; admin knowingly sacrifices surprise by opening it.
- Label the administrator's reveal action Podejrzyj kartę. The active player sees an eye icon with accessible text while their card is explicitly revealed to the administrator. Expose only a boolean indicator to other players, never the card contents. Reset it on a new card, pause, turn end or administrator transfer.

### Forbidden Words (Taboo-style)
The active player describes a single-word target without saying it or the three generated forbidden words. Other eligible players guess verbally; no typed answers or automatic speech evaluation. Mark violations manually. Exactly three forbidden words per card.

### Letter Game (second milestone)
The active player describes a single-word target using only spoken words that begin with the configured letter (default P), without saying the target itself. Other eligible players guess verbally, with no restriction on their guesses. Mark violations manually. Share the game engine, turn lifecycle and scoring with Forbidden Words.

Refinement (2026-12-23): the selected letter is fixed for the entire game. Accept one Latin or Polish letter, normalize it to uppercase, and keep diacritics distinct. Every spoken description word, including conjunctions and prepositions, must begin with this letter. Do not say the target, its inflections or obvious derivatives; do not use gestures or imitated sounds. Targets may begin with any letter. Show only the target and a letter reminder on the card. Include the game name and letter in completed-game results. Generation requests diverse targets without receiving the description letter; the independent language/quality review does not evaluate describability and generates no hints.

## 6. AI card generation

- Generate all cards with AI, not a static fallback word list. Card targets must be single words, appropriate to selected language, category and difficulty.
- All targets and forbidden clues must use the selected language; genuine proper names are allowed. Prefer official Polish titles in Polish games. Reject untranslated common words, spelling mistakes and truncated multiword titles. An independent AI review must accept each structurally valid candidate before it enters the queue; incomplete review responses fail closed. Semantic language review is probabilistic and cannot guarantee perfect classification.
- Forbidden Words response: JSON object with cards array; each card has word and forbidden_words (exactly three distinct, relevant, nonempty entries, different from target).
- Letter Game response: JSON object with cards array; each card has word. The generation prompt does not receive the description letter; request a natural mix of initial letters without restricting the targets.
- Provider API returns structured data; the game module supplies prompt template, variables and response schema. API secret is server-only.
- Target 30 unused cards; replenish in background when the unused queue falls below 15. Both thresholds are configurable. If bounded attempts produce at least 15 initial cards (the smaller of batch size and refill threshold, minimum 1), allow start and top up during play. A partial refill with valid cards permits play without a blocking incomplete-batch banner. Only one refill may run per game at once; each refill requests the number needed to reach the target, rather than always 30 additional cards.
- Normalize target words (Unicode normalization, case-insensitive comparison and whitespace trim); reject multiword/empty targets and duplicates within a batch or across the entire room, including previously generated but unused cards. Keep a room-level registry until expiry.
- Include previously generated words (or relevant bounded exclusions) in next prompt; backend deduplication remains authoritative. Never trust prompts alone.
- Game-specific validation and relevance instructions; bounded retries for malformed responses, insufficient valid cards, network failures or provider errors. Do not block the entire server during AI requests.
- Both game prompts require semantically varied returned order: do not place closely related targets (e.g. kot then pies), synonyms, opposites or related characters next to each other. Interleave subtopics and separate close concepts by several cards; narrow categories alternate internal subgroups while respecting the category. This is prompt guidance for newly generated batches; it does not add a semantic validator or reorder existing queues.
- Generate surplus candidates (normally up to 45 per attempt, up to 90 when many targets are already used or few proposals are accepted), broaden subtopics within the chosen category, and exclude rejected proposals from further attempts. Quality attempts are bounded by AI_RETRIES + 3; API errors have a separate AI_RETRIES budget. Back off transient rate limits/server/connection errors; stop immediately on invalid credentials, permanent request errors or exhausted API quota.
- Split each attempt into parallel requests of at most 15 cards, each generated and reviewed independently; a failed chunk does not discard the others. Publish accepted cards per chunk: the game becomes ready at the initial minimum (15 by default) while the rest of the batch arrives in the background.
- No new turn until the initial minimum of cards is ready. Initial failure shows recoverable error and retry to administrator.
- Refill failure: continue with remaining cards; retry with sensible bounds. If queue empties mid-turn, pause without consuming turn time, show waiting status, and allow admin to resume after cards arrive. No penalty for provider failure.
- Unseen cards left after a game are kept in the room and used first by the next game with the same type, category, difficulty and language; with enough of them it starts without waiting. Cards previewed by the administrator are not reused. All targets remain excluded from generation within the room, including close forms of the same word (aktor/aktorka).
- Admin may optionally inspect generated cards (including forbidden words) before starting; do not make previews visible to regular participants.

## 7. Data model and state storage

Use compact JSON room state in Redis for MVP. Conceptual entities (not SQL tables):
- Room: ID, status, password hash, administrator ID, activity/expiry metadata, teams, games, room-level normalized generated target registry.
- Player: ID, nickname, team or neutral role, connection status, reconnect credential reference.
- Game: ID/type, configuration, state, planned turns, card queue, score totals.
- Turn: ID, player/team, round, state, authoritative time/deadline, remaining duration when paused, chronological card attempts.
- Card: ID, word, game-specific private data.
- CardAttempt: card ID, outcome, points, credited team, resolver and correction history.
- ScoreEvent: resolved attempt or correction delta linked to a turn/game.

Compute consistent game and room totals from the score ledger (or maintain totals atomically with the ledger). Use a per-room serialized mutation/atomic Redis operation so concurrent actions cannot lose updates. Keep Redis TTL and related keys consistent. Room expiry must remove all sensitive room data. There is no external archival write in MVP.

## 8. Frontend screens

- Landing: create room / join room.
- Create/join: password, nickname, team choice as appropriate; clear error feedback.
- Lobby: two teams, neutral host, invite link/QR, admin actions, cumulative scores.
- Room navigation uses Lobby / Gracze / Wyniki tabs (Gra / Gracze / Wyniki during an active game), with keyboard navigation and linked tab panels. Results and the participant roster each replace the activity view in their own tab, rather than being appended beneath the game. Keep player/team management in Gracze with existing permissions. Preserve the setup draft and wheel result when switching tabs. Rare administrator-only room settings live under a discreet gear button beside the tabs, separate from the next-game picker. Keep the end-room action inside this menu with its existing confirmation, including during an active game; do not show it as a separate footer action. Zakończ grę lives there too: enabled between turns, otherwise disabled with an explanation. The hold-to-start button spans the full width, with Pomiń gracza below it. Close settings on outside click, Escape or tab change; clear the password draft when closing. Routine game-state broadcasts must not close an open settings menu.
- Game setup and initial card generation state.
- Use one horizontal footer pattern: neutral tertiary Anuluj (setup choices are kept, so it is not destructive) at the far left, secondary Wstecz next, primary Dalej (final step: Rozpocznij grę) on the right, including narrow screens. Create/join forms also place secondary Wstecz below the fields beside the main action. Tertiary actions are underlined; mouse hover removes the underline. Share/settings/close/reorder icons share 44-pixel controls, and administrator/player menus use common secondary and tertiary variants. Preserve visible keyboard focus and 16-pixel form text. Do not expose AI generation as the primary action label. No separate header cancel button.
- Display predefined categories, difficulties, card outcomes and connection labels in Polish. Preserve stable internal values in API payloads and keep custom categories as entered. Pause copy reads Timer zatrzymany.
- Running game: active-player secret view; other-player guessing/score/timer view; administrator controls. Show the selected category below the game title. The scheduled/active player sees a prominent Teraz Twoja tura! banner and team-colored frame before starting. During play and pause only the team-colored frame remains, so the word, timer and scoring controls fit one phone screen: compact score cards, a single player/timer row, and scoring buttons that stick to the bottom edge. Explain point values in the turn review. A visible and accessible indicator on Gra persists while browsing another tab. Do not show personal highlighting to other players or during review/finished states. Label the top score cards Wynik.
- Turn review: per-card outcomes, corrections, confirm. In turn review, game summary and room results, use a subtle green background for positive per-card points and subtle red for negative points; zero keeps the original background. Base the tint on current points, including corrections.
- Game summary: Yellow and Red scores, winner or draw, round/turn breakdown and cumulative room score. Admin can return to lobby/new game.
- Room results: cumulative winner or draw, per-game results, participant list, revealed played cards as appropriate after each game; available only while room exists. End room action must be explicit, with confirmation explaining that all data will be lost.
- Connection recovery, expired-room and provider-error states.

Mobile-first layout with large touch targets, responsive desktop display, visible timer, team colors plus text labels, no unnecessary animation or decoration.

## 9. Implementation milestones (order is intentional)

### Milestone A — fully playable Forbidden Words, manually verified
1. Project setup: Angular + FastAPI + Redis + Compose, LAN connectivity, minimal quality tooling.
2. Room management and participant identity: create/join/auth/expiry, lobby, admin and teams, invite sharing.
3. WebSocket and state synchronization: role-filtered state, reconnect, authoritative commands, disconnect handling.
4. Core game engine: turn order, configuration, state transitions, server timer, pause/resume.
5. AI integration: typed responses, prompt templates, batch queue, deduplication, failure/retry behavior.
6. Forbidden Words UI and rules, active/guessing/admin views, card resolution, scoring and correction.
7. Turn review, complete game summary, aggregate room scores, start another game.
8. Minimal targeted unit tests (write alongside features); manually verify full 1v1 flow using laptop and phone. Scenario-based manual acceptance is deferred until after Letter Game by the 2026-12-23 sequencing update.

### Milestone B — extend proven engine

Sequencing update agreed 2026-12-23: implement Letter Game after informal Taboo play; defer scenario-based manual acceptance of both games until after this implementation. Existing manual checklists remain pending.

9. Implement Letter Game using the shared engine, provider and card queue.
10. Add only targeted unit coverage for letter-specific validation/rules and manually verify both game types can run sequentially in the same room, with cumulative scoring intact.
11. Final MVP polish only where necessary for reliable play. Public deployment/history remain future work.

## 10. Testing policy and acceptance

No integration tests, no automated E2E suite, no coverage percentage target, no elaborate test harness. Use Pytest for a small number of high-value pure tests, and Angular unit tests only if a critical pure frontend behavior genuinely warrants one. Prefer testing core behavior rather than implementation details.

Suggested minimal automated coverage: turn ordering (including unequal team sizes), outcome/team score and correction deltas, duplicate/stale card resolution, timer state transitions, and AI schema/room-level duplicate validation. Add focused regression tests only for important defects.

Manual Milestone A checklist (laptop + phone):
- Open LAN URL from phone and create/join a password-protected room; one player per team, one player admin.
- Select 2-3 short rounds and start Forbidden Words. Both participants receive live state; only active player sees card unless admin explicitly reveals it.
- Complete turns alternating teams, test correct/skip/timeout and a correction; verify score on both devices.
- Try both guessing modes; verify negative points always penalize describing team.
- Pause/resume; refresh/reconnect a device and verify it keeps identity and current turn.
- Confirm game summary winner/draw, turn breakdown and cumulative room score; start another game and verify cumulative score persists.
- Manually test a failed initial AI request/retry and expiry with a short development timeout if practical; verify room data cannot be recovered after expiry.
- Record any untested scenarios separately (e.g. 20 real devices, multiple concurrent rooms, neutral host plus two players). Two-device testing cannot establish full capacity or large-group reliability.

Milestone B checklist: play Letter Game with default P and another letter, confirm rules and summary, then switch between game types in one room without resetting scores or repeating prior generated targets.

## 11. Deferred functionality

Persistent history, user accounts, rankings, analytics, additional mini-games, public deployment, multi-instance scalability and automated integration/E2E testing. Revisit based on usage instead of building speculative features.

## 12. Implementation defaults to review only if needed

The specification uses a randomly selected starting team, a 30/15 batch policy, and 60-minute inactivity expiry as adjustable defaults. A nickname is a display label; use distinct participant IDs. A skipped turn is recorded at zero only when it was already running or no teammate can take it, preserving the planned equal number of team turns. Correct guesses in All players mode require explicit team selection. No overall tie-breaker in MVP: equal totals are a draw.
