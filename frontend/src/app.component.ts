import { Component, inject, OnDestroy, OnInit } from '@angular/core';
import { display } from './core/display';
import { RoomConnection } from './core/room-connection';
import { RoomSession } from './core/room-session';
import { RoomState } from './core/room-state';
import { EntryComponent } from './features/entry/entry.component';
import { LobbyComponent } from './features/lobby/lobby.component';
import { RevolverGameComponent } from './features/revolver/revolver-game.component';
import { PlayersComponent } from './features/room/players.component';
import { ResultsComponent } from './features/room/results.component';
import { RoomHeaderComponent } from './features/room/room-header.component';
import { RoomNavigationComponent } from './features/room/room-navigation.component';
import { RoomUi } from './features/room/room-ui';
import { GameSetup } from './features/setup/game-setup';
import { GameSetupComponent } from './features/setup/game-setup.component';
import { SpySetupComponent } from './features/setup/spy-setup.component';
import { SpyGameComponent } from './features/spy/spy-game.component';
import { TimedGameComponent } from './features/timed/timed-game.component';

@Component({
  selector: 'app-root',
  imports: [
    RoomHeaderComponent,
    EntryComponent,
    RoomNavigationComponent,
    SpySetupComponent,
    GameSetupComponent,
    LobbyComponent,
    SpyGameComponent,
    RevolverGameComponent,
    TimedGameComponent,
    PlayersComponent,
    ResultsComponent,
  ],
  templateUrl: './app.component.html',
  host: {
    '(document:click)': 'ui.dismissRoomPopovers($event)',
    '(document:keydown.escape)': 'ui.closeRoomPopovers()',
  },
})
export class AppComponent implements OnInit, OnDestroy {
  readonly state = inject(RoomState);
  readonly setup = inject(GameSetup);
  readonly ui = inject(RoomUi);
  readonly connection = inject(RoomConnection);
  readonly session = inject(RoomSession);
  readonly display = display;

  ngOnInit() {
    this.session.initialize();
  }

  ngOnDestroy() {
    this.session.destroy();
  }
}
