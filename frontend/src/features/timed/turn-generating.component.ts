import { Component, inject } from '@angular/core';
import { RoomConnection } from '../../core/room-connection';
import { RoomState } from '../../core/room-state';

@Component({
  selector: 'app-turn-generating',
  imports: [],
  templateUrl: './turn-generating.component.html',
  host: { style: 'display:contents' },
})
export class TurnGeneratingComponent {
  readonly state = inject(RoomState);
  readonly connection = inject(RoomConnection);
}
