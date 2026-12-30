import { Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { display } from '../../core/display';
import { RoomConnection } from '../../core/room-connection';
import { RoomState } from '../../core/room-state';
import { TimedGame } from './timed-game';

@Component({
  selector: 'app-turn-review',
  imports: [FormsModule],
  templateUrl: './turn-review.component.html',
  host: { style: 'display:contents' },
})
export class TurnReviewComponent {
  readonly state = inject(RoomState);
  readonly timed = inject(TimedGame);
  readonly connection = inject(RoomConnection);
  readonly display = display;
}
