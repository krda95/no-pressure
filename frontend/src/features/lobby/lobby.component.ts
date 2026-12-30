import { Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RoomState } from '../../core/room-state';
import { GameRulesComponent } from '../../shared/components/game-rules/game-rules.component';
import { RoomUi } from '../room/room-ui';
import { GameDraw } from '../setup/game-draw';
import { GameSetup } from '../setup/game-setup';

@Component({
  selector: 'app-lobby',
  imports: [GameRulesComponent, FormsModule],
  templateUrl: './lobby.component.html',
  host: { style: 'display:contents' },
})
export class LobbyComponent {
  readonly draw = inject(GameDraw);
  readonly state = inject(RoomState);
  readonly setup = inject(GameSetup);
  readonly ui = inject(RoomUi);
}
