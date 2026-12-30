import { Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RoomConnection } from '../../core/room-connection';
import { RoomState } from '../../core/room-state';
import { RevolverGame } from '../revolver/revolver-game';
import { SpyGame } from '../spy/spy-game';
import { TimedGame } from '../timed/timed-game';
import { RoomUi } from './room-ui';

@Component({
  selector: 'app-room-navigation',
  imports: [FormsModule],
  templateUrl: './room-navigation.component.html',
  host: { style: 'display:contents' },
})
export class RoomNavigationComponent {
  readonly state = inject(RoomState);
  readonly ui = inject(RoomUi);
  readonly timed = inject(TimedGame);
  readonly revolver = inject(RevolverGame);
  readonly spy = inject(SpyGame);
  readonly connection = inject(RoomConnection);
}
