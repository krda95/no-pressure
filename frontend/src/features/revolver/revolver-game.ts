import { Injectable, computed, inject, signal } from '@angular/core';
import { display } from '../../core/display';
import { Game, Team } from '../../core/models';
import { RoomConnection } from '../../core/room-connection';
import { RoomState } from '../../core/room-state';
import { RoomUi } from '../room/room-ui';

@Injectable({ providedIn: 'root' })
export class RevolverGame {
  private readonly state = inject(RoomState);
  private readonly connection = inject(RoomConnection);
  private readonly ui = inject(RoomUi);

  draft = '';

  // Revision of the utterance on its way to the server; blocks a second submit.
  sendingRevision = signal<number | null>(null);

  textError = signal('');

  // When this phone first saw the AI thinking, to reassure during a long wait.
  private aiSince = signal<number | null>(null);

  aiSlow = computed(() => {
    const since = this.aiSince();
    return since !== null && this.state.now() - since > 10;
  });

  locked = signal(false);

  pending = signal<{ wordId: string; outcome: 'correct' | 'skip' } | null>(null);

  private pendingTimer?: ReturnType<typeof setTimeout>;

  private lockTimer?: ReturnType<typeof setTimeout>;

  speakerIsBot() {
    return !!this.state
      .room()
      ?.players.find((player) => player.id === this.state.game()?.word?.speaker)?.bot;
  }

  canWrite() {
    const word = this.state.game()?.word;
    return (
      !!word?.speaker &&
      !this.speakerIsBot() &&
      (this.state.admin() || this.state.room()?.me === word.speaker)
    );
  }

  // With AI the turn belongs to whoever speaks now; otherwise both partners play it aloud.
  isMyTurn() {
    const game = this.state.game();
    const word = game?.word;
    const playerId = this.state.room()?.me;
    if (!game || !word) return false;
    if (game.bot) return word.speaker === playerId;
    if (game.role === 'guesser') return word.guessers[word.team] === playerId;
    return word.clueGiver === playerId;
  }

  turnTitle() {
    const game = this.state.game(),
      word = game?.word;
    if (!game || !word) return '';
    if (game.bot && !word.speaker)
      return this.state.admin() ? 'Oceń odpowiedź' : 'Prowadzący ocenia odpowiedź';
    if (this.isMyTurn())
      return game.role === 'guesser' ? 'Twoja kolej na odpowiedź!' : 'Twoja kolej na podpowiedź!';
    return 'Kolej drużyny: ' + display.label(word.team);
  }

  // One row per attempt, newest first, so the latest words need no scrolling.
  conversationRows() {
    const rows: {
      n: number;
      team: Team;
      from: string;
      clue: string;
      to?: string;
      guess?: string;
    }[] = [];
    for (const entry of this.state.game()?.word?.history ?? []) {
      const last = rows[rows.length - 1];
      if (entry.kind === 'guess' && last)
        Object.assign(last, { to: entry.player, guess: entry.text });
      else rows.push({ n: rows.length, team: entry.team, from: entry.player, clue: entry.text });
    }
    return rows.reverse();
  }

  lastEntry() {
    const history = this.state.game()?.word?.history;
    return history?.[history.length - 1];
  }

  draftProblem() {
    const text = this.draft.trim();
    if (!text || this.state.game()?.word?.speechKind !== 'clue') return '';
    if (/\s/.test(text)) return 'Wpisz tylko jedno słowo.';
    return /\p{L}/u.test(text) ? '' : 'Podpowiedź musi zawierać litery.';
  }

  submitText() {
    const game = this.state.game();
    const word = game?.word;
    if (!game || !word || !this.canSubmitText()) return;
    this.textError.set('');
    this.sendingRevision.set(game.revision ?? 0);
    this.connection.send('revolverText', {
      gameId: game.id,
      revision: game.revision,
      wordId: word.id,
      text: this.draft,
    });
  }

  canSubmitText() {
    if (!this.state.connected() || !this.canWrite()) return false;
    if (this.sendingRevision() !== null) return false;
    return !!this.draft.trim() && !this.draftProblem();
  }

  act(action: string, fields: Record<string, unknown> = {}) {
    const game = this.state.game();
    if (!game || !this.state.admin() || !this.state.connected() || this.locked()) return;
    this.locked.set(true);
    this.lockTimer = setTimeout(() => this.locked.set(false), 600);
    const outcome =
      action === 'revolverCorrect' ? 'correct' : action === 'revolverSkip' ? 'skip' : null;
    if (outcome && game.word) {
      this.pending.set({ wordId: game.word.id, outcome });
      clearTimeout(this.pendingTimer);
      this.pendingTimer = setTimeout(() => this.clearPending(), 3000);
    }
    if (outcome === 'correct' || action === 'revolverWrong')
      navigator.vibrate?.(outcome === 'correct' ? 12 : 8);
    this.connection.send(action, { ...fields, gameId: game.id, revision: game.revision });
  }

  skipPlayer() {
    const word = this.state.game()?.word;
    if (!word?.canSkipPlayer) return;
    const consequence = 'Podpowie ktoś inny z tej samej drużyny. Hasło i próby się nie zmienią.';
    if (this.ui.confirmSkip(word.clueGiver, consequence)) this.act('revolverSkipPlayer');
  }

  clearPending() {
    clearTimeout(this.pendingTimer);
    this.pending.set(null);
  }

  finish() {
    if (confirm('Zakończyć grę? Zdobyte punkty zostaną zachowane.')) this.act('revolverFinish');
  }

  onRoomUpdate(previous: Game | null, next: Game | null) {
    const oldWord = previous?.word,
      newWord = next?.word;
    const conversationChanged =
      oldWord?.id !== newWord?.id ||
      oldWord?.speaker !== newWord?.speaker ||
      oldWord?.history?.length !== newWord?.history?.length;
    if (conversationChanged) {
      this.draft = '';
      this.textError.set('');
    }
    if (next?.id !== previous?.id || next?.revision !== this.sendingRevision())
      this.sendingRevision.set(null);
    this.updateAiWait(oldWord?.aiPending, newWord?.aiPending);
    if (this.pending() && newWord?.id !== this.pending()?.wordId) this.clearPending();
  }

  private updateAiWait(wasPending?: boolean, isPending?: boolean) {
    if (!isPending) {
      this.aiSince.set(null);
      return;
    }
    if (!wasPending || this.aiSince() === null) this.aiSince.set(Date.now() / 1000);
  }

  handleError(message: string) {
    if (this.sendingRevision() === null) return false;
    this.sendingRevision.set(null);
    this.textError.set(message);
    return true;
  }

  destroy() {
    clearTimeout(this.lockTimer);
    clearTimeout(this.pendingTimer);
  }
}
