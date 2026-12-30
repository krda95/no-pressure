import { Component, inject } from '@angular/core';
import { display } from '../../core/display';
import { RoomConnection } from '../../core/room-connection';
import { RoomState } from '../../core/room-state';
import { HoldButton } from '../../shared/components/hold-button/hold-button.component';
import { RoomUi } from '../room/room-ui';
import { TimedGame } from './timed-game';

@Component({
  selector: 'app-turn-ready',
  imports: [HoldButton],
  templateUrl: './turn-ready.component.html',
  host: { style: 'display:contents' },
})
export class TurnReadyComponent {
  readonly state = inject(RoomState);
  readonly ui = inject(RoomUi);
  readonly timed = inject(TimedGame);
  readonly connection = inject(RoomConnection);
  readonly display = display;
}
