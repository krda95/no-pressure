# Swipe previews

Captured on 2026-12-26 from the production Angular build in Chrome at a 390 × 844 CSS-pixel viewport, device scale 2, using example room state and a local WebSocket mock. These show a drag in progress, before release and scoring.

- `taboo-prawo.png`: right drag, correct +1.
- `taboo-lewo.png`: left drag, violation −1.

Browser checks covered both outcomes in Taboo/Letter team mode, release-only scoring, pending/repeat protection, short/vertical/diagonal/returned drags, pause/disconnect/card/turn/tab changes, blur/pointer cancellation/multiple pointers, disabled gestures in all mode and other games, player/admin permissions, the separate reveal button, and native touch scrolling and horizontal swiping. No live AI or backend scoring was exercised by these browser checks; gestures use the existing resolve command and backend scoring path.
