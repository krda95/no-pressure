import { Component, inject } from '@angular/core';
import { display } from '../../core/display';
import { RoomConnection } from '../../core/room-connection';
import { RoomState } from '../../core/room-state';

@Component({
  selector: 'app-turn-summary',
  imports: [],
  templateUrl: './turn-summary.component.html',
  host: { style: 'display:contents' },
})
export class TurnSummaryComponent {
  readonly state = inject(RoomState);
  readonly connection = inject(RoomConnection);
  readonly display = display;
}
