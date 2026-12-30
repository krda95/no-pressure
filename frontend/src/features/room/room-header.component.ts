import { Component, inject } from '@angular/core';
import { RoomState } from '../../core/room-state';
import { RoomUi } from './room-ui';

@Component({
  selector: 'app-room-header',
  imports: [],
  templateUrl: './room-header.component.html',
  host: { style: 'display:contents' },
})
export class RoomHeaderComponent {
  readonly state = inject(RoomState);
  readonly ui = inject(RoomUi);
}
