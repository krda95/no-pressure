import { Injectable, inject, signal } from '@angular/core';
import { display } from '../../core/display';
import { Attempt, Game, Team } from '../../core/models';
import { RoomConnection } from '../../core/room-connection';
import { RoomState } from '../../core/room-state';
import { CardSwipe } from '../../shared/directives/swipe-card.directive';
import { RoomUi } from '../room/room-ui';

@Injectable({ providedIn: 'root' })
export class TimedGame {
  private readonly state = inject(RoomState);
  private readonly ui = inject(RoomUi);
  private readonly connection = inject(RoomConnection);

  // Turn score the admin has tapped in but the server has not confirmed yet.
  tenTarget = signal<number | null>(null);

  private tenTargetTimer?: ReturnType<typeof setTimeout>;

  // A late +1 tap must not land on the review buttons that take its place.
  reviewLocked = signal(false);

  private reviewLockTimer?: ReturnType<typeof setTimeout>;

  // The scoring buttons appear where the start button was held a moment ago, and the
  // second tap of a double tap must not resolve the card that has just arrived.
  scoringLocked = signal(false);

  private scoringLockTimer?: ReturnType<typeof setTimeout>;

  // The card that was on screen when the current press began.
  private pressedContext: string | null = null;

  pending = signal<{ cardId: string; outcome: string } | null>(null);

  private pendingTimer?: ReturnType<typeof setTimeout>;

  startTurn(contextKey: string) {
    const game = this.state.game();
    const room = this.state.room();
    if (!game || !room || !this.canStartTurn(game)) return;
    if (!this.state.admin() && game.next?.player !== room.me) return;
    const currentContext = `${game.id}:${game.next?.id}:${game.next?.player}`;
    if (contextKey !== currentContext) return;
    this.connection.send('start', { turnId: game.next?.id });
  }

  private canStartTurn(game: Game) {
    return (
      ['READY', 'BETWEEN_TURNS'].includes(game.state) &&
      !!game.cardsRemaining &&
      this.canInteractWithGame()
    );
  }

  private canInteractWithGame() {
    return this.state.connected() && this.ui.roomTab() === 'main';
  }

  canSwipe() {
    const game = this.state.game();
    if (!game || !this.canInteractWithGame() || this.pending()) return false;
    if (!['taboo', 'letter'].includes(game.config.game_type ?? 'taboo')) return false;
    if (game.config.mode !== 'team' || game.state !== 'TURN_ACTIVE') return false;
    const canResolveCard = !!game.turn?.cardId && (this.state.active() || this.state.admin());
    return canResolveCard && this.state.remaining() > 0;
  }

  swipeContext() {
    const game = this.state.game();
    return [game?.id, game?.turn?.id, game?.turn?.cardId].join(':');
  }

  swipeResolve(event: CardSwipe) {
    if (this.canSwipe() && event.context === this.swipeContext()) this.resolve(event.outcome);
  }

  scoringPressed() {
    this.pressedContext = this.scoringLocked() ? null : this.swipeContext();
  }

  // Releasing the finger that held the start button also clicks whatever is now underneath,
  // so a click counts only if its press began on this card. Keyboard clicks have no press.
  isDeliberate(event: MouseEvent) {
    if (this.scoringLocked()) return false;
    return event.detail === 0 || this.pressedContext === this.swipeContext();
  }

  resolve(outcome: string, team?: Team) {
    const turn = this.state.game()?.turn;
    if (!turn?.cardId || this.pending() || !this.state.connected()) return;
    this.pending.set({ cardId: turn.cardId, outcome });
    navigator.vibrate?.(outcome === 'correct' ? 12 : outcome === 'violation' ? [20, 40, 20] : 8);
    this.connection.send('resolve', { turnId: turn.id, cardId: turn.cardId, outcome, team });
    clearTimeout(this.pendingTimer);
    this.pendingTimer = setTimeout(() => this.clearPending(), 3000);
  }

  clearPending() {
    clearTimeout(this.pendingTimer);
    this.pending.set(null);
  }

  private serverTurnPoints() {
    const turn = this.state.game()?.turn;
    return turn?.scores?.[turn.team] ?? 0;
  }

  turnPoints() {
    return this.tenTarget() ?? this.serverTurnPoints();
  }

  clearScoreTarget() {
    clearTimeout(this.tenTargetTimer);
    this.tenTarget.set(null);
  }

  tenScore(delta: number) {
    const game = this.state.game();
    if (!game?.turn || !this.state.admin() || !this.state.connected()) return;
    if (game.state === 'TURN_ACTIVE' && (delta !== 1 || this.state.remaining() === 0)) return;
    if (this.reviewLocked() || this.turnPoints() + delta < 0) return;
    const actionId = Array.from(crypto.getRandomValues(new Uint32Array(4)), (n) =>
      n.toString(16),
    ).join('-');
    this.connection.send('tenScore', {
      gameId: game.id,
      turnId: game.turn.id,
      state: game.state,
      actionId,
      delta,
    });
    this.tenTarget.set(this.turnPoints() + delta);
    clearTimeout(this.tenTargetTimer);
    this.tenTargetTimer = setTimeout(() => this.clearScoreTarget(), 3000);
    navigator.vibrate?.(12);
  }

  correct(attempt: Attempt, points: number, team: Team) {
    this.connection.send('correct', {
      turnId: this.state.game()?.turn?.id,
      cardId: attempt.card.id,
      points,
      team,
    });
  }

  skipPlayer() {
    const game = this.state.game();
    if (!game || !this.state.admin() || !this.state.connected()) return;
    const paused = game.state === 'TURN_PAUSED';
    const player = paused ? game.turn?.player : game.next?.player;
    if (!player) return;
    const consequence = paused
      ? 'Trwająca tura skończy się z wynikiem 0.'
      : 'Zagra ktoś inny z tej samej drużyny, a ta osoba przejmie jego późniejszą turę. ' +
        'Jeśli nie ma zastępstwa, tura przepadnie.';
    if (this.ui.confirmSkip(player, consequence)) this.connection.send('skipPlayer', { player });
  }

  preview() {
    if (
      this.state.game()?.preview ||
      confirm('Podgląd zdradzi hasła przed rozpoczęciem gry. Kontynuować?')
    )
      this.connection.send('preview');
  }

  finishGame() {
    const game = this.state.game();
    if (!this.state.canFinishGame() || !game?.next) return;
    const message = this.finishConfirmation(game);
    if (confirm(message)) {
      this.ui.closeRoomSettings();
      this.connection.send('finishGame', { gameId: game.id, turnId: game.next.id });
    }
  }

  private finishConfirmation(game: Game) {
    return [
      'Zakończyć grę i wrócić do lobby?',
      '',
      display.gameName(game.config),
      `Żółci: ${display.num(game.scores.yellow)} · Czerwoni: ${display.num(game.scores.red)}`,
      display.winner(game.scores),
      `Rozegrane tury: ${game.index} z ${game.plan.length}`,
      '',
      'Zapiszemy podsumowanie w Wynikach. Dotychczasowe punkty pozostaną w wyniku pokoju. ' +
        'Pozostałe tury nie zostaną rozegrane.',
    ].join('\n');
  }

  move(index: number, direction: number) {
    const slots = this.state.future();
    // Slots alternate teams; moving two places preserves that order.
    const other = index + direction * 2;
    if (other < 0 || other >= slots.length) return;
    const ids = slots.map((s) => s.player);
    [ids[index], ids[other]] = [ids[other], ids[index]];
    this.connection.send('reorder', { players: ids });
  }

  onRoomUpdate(previous: Game | null, next: Game | null) {
    if (
      next?.config.game_type === 'ten_seconds' &&
      next.state === 'TURN_REVIEW' &&
      previous?.state === 'TURN_ACTIVE'
    )
      this.lockReview();
    if (previous && next?.state === 'TURN_ACTIVE') {
      if (previous.turn?.id !== next.turn?.id) this.lockScoring(1000);
      else if (previous.turn?.cardId !== next.turn?.cardId) this.lockScoring(400);
    }
    const phaseChanged = previous?.turn?.id !== next?.turn?.id || previous?.state !== next?.state;
    if (phaseChanged || this.tenTarget() === this.serverTurnPoints()) this.clearScoreTarget();
    if (this.pending() && next?.turn?.cardId !== this.pending()?.cardId) this.clearPending();
  }

  private lockScoring(duration: number) {
    this.pressedContext = null;
    this.scoringLocked.set(true);
    clearTimeout(this.scoringLockTimer);
    this.scoringLockTimer = setTimeout(() => this.scoringLocked.set(false), duration);
  }

  private lockReview() {
    this.reviewLocked.set(true);
    clearTimeout(this.reviewLockTimer);
    this.reviewLockTimer = setTimeout(() => this.reviewLocked.set(false), 500);
  }

  clearUnconfirmedActions() {
    this.clearPending();
    this.clearScoreTarget();
  }

  destroy() {
    clearTimeout(this.tenTargetTimer);
    clearTimeout(this.reviewLockTimer);
    clearTimeout(this.scoringLockTimer);
    clearTimeout(this.pendingTimer);
  }
}
