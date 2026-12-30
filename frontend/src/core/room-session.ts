import { Injectable, inject } from '@angular/core';
import { RevolverGame } from '../features/revolver/revolver-game';
import { RoomUi } from '../features/room/room-ui';
import { GameDraw } from '../features/setup/game-draw';
import { GameSetup } from '../features/setup/game-setup';
import { SpyGame } from '../features/spy/spy-game';
import { TimedGame } from '../features/timed/timed-game';
import { Game, Room, Session, Team } from './models';
import { RoomConnection } from './room-connection';
import { RoomState } from './room-state';

@Injectable({ providedIn: 'root' })
export class RoomSession {
  private readonly draw = inject(GameDraw);
  private readonly setup = inject(GameSetup);
  private readonly state = inject(RoomState);
  private readonly ui = inject(RoomUi);
  private readonly timed = inject(TimedGame);
  private readonly revolver = inject(RevolverGame);
  private readonly spy = inject(SpyGame);
  private readonly connection = inject(RoomConnection);

  joinId = new URLSearchParams(location.search).get('room') ?? '';

  page: 'landing' | 'create' | 'join' = this.joinId ? 'join' : 'landing';

  nickname = '';
  password = '';
  team: Team | 'neutral' = 'yellow';

  private refresh?: ReturnType<typeof setInterval>;

  initialize() {
    this.connection.listen({
      state: (room) => this.acceptRoom(room),
      error: (message) => this.handleError(message),
      closed: (message) => this.reset(message),
      disconnected: () => this.clearDisconnectedActions(),
    });
    this.refresh = setInterval(() => this.state.now.set(Date.now() / 1000), 200);
    void this.loadOptions();
    this.restoreSession();
  }

  private async loadOptions() {
    try {
      const response = await fetch('/api/options');
      if (!response.ok) return;
      const options = await response.json();
      this.setup.categories = options.categories;
      this.setup.difficulties = options.difficulties;
      this.setup.config = options.defaults;
      if (options.inviteOrigin) this.ui.inviteOrigin.set(options.inviteOrigin);
    } catch {
      /* Defaults keep the entry form usable while the server is unavailable. */
    }
  }

  private restoreSession() {
    try {
      const cached = JSON.parse(
        sessionStorage.getItem('party-session') ?? 'null',
      ) as Session | null;
      if (cached && (!this.joinId || this.joinId === cached.roomId)) {
        this.state.session.set(cached);
        this.connection.connect();
      }
    } catch {
      sessionStorage.removeItem('party-session');
    }
  }

  async enter() {
    this.state.error.set('');
    this.state.busy.set(true);
    try {
      const url =
        this.page === 'create'
          ? '/api/rooms'
          : '/api/rooms/' + encodeURIComponent(this.joinId.trim()) + '/join';
      const response = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ nickname: this.nickname, password: this.password, team: this.team }),
      });
      const data = await response.json();
      if (!response.ok)
        throw Error(typeof data.detail === 'string' ? data.detail : 'Sprawdź dane formularza.');
      this.state.session.set(data);
      sessionStorage.setItem('party-session', JSON.stringify(data));
      this.password = '';
      this.connection.connect();
    } catch (e) {
      this.state.error.set(e instanceof Error ? e.message : 'Nie udało się połączyć.');
    } finally {
      this.state.busy.set(false);
    }
  }

  private acceptRoom(room: Room) {
    const previous = this.state.game();
    this.state.offset = room.serverTime - Date.now() / 1000;
    this.state.now.set(Date.now() / 1000);
    this.returnToGameIfStageChanged(previous, room.game);
    this.revolver.onRoomUpdate(previous, room.game);
    this.state.room.set(room);
    this.state.connected.set(true);
    this.timed.onRoomUpdate(previous, room.game);
    if (room.game?.id !== previous?.id || room.admin !== room.me) this.ui.closeRoomSettings();
  }

  private returnToGameIfStageChanged(previous: Game | null, next: Game | null) {
    const stage = this.gameStage(next);
    if (!stage || stage === this.gameStage(previous) || this.ui.roomTab() === 'main') return;
    this.ui.roomTab.set('main');
    scrollTo(0, 0);
  }

  // Identifies the current step of play. Scores, players and pauses do not change it.
  private gameStage(game: Game | null) {
    if (!game || game.state === 'TURN_PAUSED') return '';
    const between = ['READY', 'BETWEEN_TURNS'].includes(game.state);
    return [
      game.id,
      game.state,
      between ? game.next?.id + ':' + game.next?.player : game.turn?.id,
      game.roundId,
      game.word?.id,
    ].join('|');
  }

  private handleError(rawMessage: string) {
    this.timed.clearUnconfirmedActions();
    this.revolver.clearPending();
    const message = rawMessage.startsWith('Stale')
      ? 'Gra poszła już dalej. Sprawdź, czyja jest kolej.'
      : rawMessage;
    if (!this.revolver.handleError(message)) this.state.error.set(message);
  }

  private clearDisconnectedActions() {
    this.revolver.sendingRevision.set(null);
    this.timed.clearScoreTarget();
  }

  reset(message = '') {
    this.connection.disconnect();
    this.state.room.set(null);
    this.state.session.set(null);
    this.state.connected.set(false);
    sessionStorage.removeItem('party-session');
    this.page = 'landing';
    this.setup.showSetup.set(false);
    this.ui.roomTab.set('main');
    this.ui.closeRoomSettings();
    this.state.error.set(message);
    this.ui.closeShare();
    this.draw.changeGame('taboo');
  }

  destroy() {
    clearInterval(this.refresh);
    this.connection.destroy();
    this.timed.destroy();
    this.spy.destroy();
    this.revolver.destroy();
    this.draw.destroy();
  }
}
