import { Injectable, inject, signal } from '@angular/core';
import { Team } from '../../core/models';
import { RoomConnection } from '../../core/room-connection';
import { RoomState } from '../../core/room-state';
import { RoomUi } from '../room/room-ui';

@Injectable({ providedIn: 'root' })
export class SpyGame {
  private readonly state = inject(RoomState);
  private readonly connection = inject(RoomConnection);
  private readonly ui = inject(RoomUi);

  locked = signal(false);
  questionLocked = signal(false);

  private lockTimer?: ReturnType<typeof setTimeout>;
  private questionLockTimer?: ReturnType<typeof setTimeout>;

  act(action: string, fields: Record<string, unknown> = {}) {
    const game = this.state.game();
    if (!game || !this.state.connected()) return;
    if (
      !this.state.admin() &&
      !(action === 'spyQuestion' && game.questioner === this.state.room()?.me)
    )
      return;
    this.connection.send(action, { ...fields, gameId: game.id, roundId: game.roundId ?? null });
  }

  nextQuestion() {
    // A double tap must not skip the next person in the queue.
    if (this.questionLocked()) return;
    this.questionLocked.set(true);
    this.questionLockTimer = setTimeout(() => this.questionLocked.set(false), 600);
    this.act('spyQuestion', { questionId: this.state.game()?.questionId });
  }

  reveal() {
    const game = this.state.game();
    if (!game) return;
    const spoilsOwnRound = !game.revealedRound && game.participation === 'active';
    if (
      spoilsOwnRound &&
      !confirm('Podejrzeć role i miejsce?\n\nGrasz w tej rundzie, więc poznasz wszystkie sekrety.')
    )
      return;
    this.act('spyReveal', { revealed: !game.revealedRound });
  }

  score(team: Team, delta: number) {
    // A double tap must not award the points twice.
    if (this.locked()) return;
    this.locked.set(true);
    this.lockTimer = setTimeout(() => this.locked.set(false), 600);
    navigator.vibrate?.(delta > 0 ? 12 : 8);
    this.act('spyScore', { team, delta });
  }

  finish() {
    const game = this.state.game();
    if (!game || !this.state.canFinishSpy()) return;
    const roundWarning =
      game.state === 'ROUND_ACTIVE'
        ? 'Bieżąca runda skończy się teraz, a lokalizacja i role zostaną ujawnione. '
        : '';
    const message =
      'Zakończyć grę przed czasem?\n\n' + roundWarning + 'Zdobyte punkty zostaną zachowane.';
    if (confirm(message)) {
      this.ui.closeRoomSettings();
      this.act('spyFinish');
    }
  }

  endRound() {
    if (confirm('Zakończyć rundę i ujawnić lokalizację oraz role wszystkich graczy?'))
      this.act('spyEnd');
  }

  destroy() {
    clearTimeout(this.lockTimer);
    clearTimeout(this.questionLockTimer);
  }
}
