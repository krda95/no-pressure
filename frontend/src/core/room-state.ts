import { Injectable, computed, signal } from '@angular/core';
import { Player, Room, Session, Team } from './models';

@Injectable({ providedIn: 'root' })
export class RoomState {
  room = signal<Room | null>(null);

  game = computed(() => this.room()?.game ?? null);

  admin = computed(() => this.room()?.me === this.room()?.admin && !!this.room());

  connected = signal(false);

  error = signal('');

  busy = signal(false);

  session = signal<Session | null>(null);

  now = signal(Date.now() / 1000);

  offset = 0;

  remaining = computed(() => Math.max(0, Math.ceil(this.turnSecondsLeft())));

  progress = computed(() => {
    const game = this.game();
    if (!game?.turn) return 0;
    return Math.min(1, Math.max(0, this.turnSecondsLeft() / (game.config.duration || 1)));
  });

  // The last 30% of a short turn, at most ten seconds, so the warning colour still means something.
  urgent = computed(
    () => this.remaining() <= Math.min(10, (this.game()?.config.duration ?? 60) * 0.3),
  );

  active = computed(() => this.game()?.turn?.player === this.room()?.me);

  myTurn = computed(() => {
    const game = this.game();
    const playerId = this.room()?.me;
    if (!game || !playerId) return false;
    if (['READY', 'BETWEEN_TURNS'].includes(game.state)) return game.next?.player === playerId;
    return ['TURN_ACTIVE', 'TURN_PAUSED'].includes(game.state) && game.turn?.player === playerId;
  });

  nextOffline = computed(
    () =>
      this.room()?.players.find((player) => player.id === this.game()?.next?.player)?.connected ===
      false,
  );

  playing = computed(() => ['TURN_ACTIVE', 'TURN_PAUSED'].includes(this.game()?.state ?? ''));

  // Live rounds use the slim header so the card and controls fit on a phone.
  compact = computed(
    () => this.playing() || ['ROUND_ACTIVE', 'WORD_ACTIVE'].includes(this.game()?.state ?? ''),
  );

  canFinishSpy = computed(
    () =>
      this.admin() &&
      this.connected() &&
      this.game()?.config.game_type === 'spy' &&
      ['READY', 'ROUND_ACTIVE', 'ROUND_SUMMARY'].includes(this.game()?.state ?? ''),
  );

  canFinishGame = computed(() => {
    const game = this.game();
    return (
      this.admin() &&
      this.connected() &&
      !!game?.next &&
      ['READY', 'BETWEEN_TURNS'].includes(game.state)
    );
  });

  teams: Team[] = ['yellow', 'red'];

  myTeam() {
    return this.room()?.players.find((player) => player.id === this.room()?.me)?.team ?? 'neutral';
  }

  moves(player: Player): (Team | 'neutral')[] {
    return (['yellow', 'red', 'neutral'] as const).filter(
      (team) => team !== player.team && (team !== 'neutral' || player.id === this.room()?.admin),
    );
  }

  name(id: string | null | undefined) {
    return this.room()?.players.find((player) => player.id === id)?.nickname ?? 'Gracz';
  }

  players(team: string) {
    return this.room()?.players.filter((player) => player.team === team) ?? [];
  }

  future() {
    const game = this.game();
    return game ? game.plan.slice(game.index + (game.turn ? 1 : 0)) : [];
  }

  private turnSecondsLeft() {
    const turn = this.game()?.turn;
    if (!turn) return 0;
    return turn.deadline != null ? turn.deadline - this.now() - this.offset : turn.remaining;
  }
}
