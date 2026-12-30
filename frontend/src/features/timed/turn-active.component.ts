import { Component, inject } from '@angular/core';
import { display } from '../../core/display';
import { RoomConnection } from '../../core/room-connection';
import { RoomState } from '../../core/room-state';
import { MyTeamLabelComponent } from '../../shared/components/my-team-label/my-team-label.component';
import { SwipeCard } from '../../shared/directives/swipe-card.directive';
import { TimedGame } from './timed-game';

@Component({
  selector: 'app-turn-active',
  imports: [MyTeamLabelComponent, SwipeCard],
  templateUrl: './turn-active.component.html',
  host: { style: 'display:contents' },
})
export class TurnActiveComponent {
  readonly state = inject(RoomState);
  readonly timed = inject(TimedGame);
  readonly connection = inject(RoomConnection);
  readonly display = display;
}
