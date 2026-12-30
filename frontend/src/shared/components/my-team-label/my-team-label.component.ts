import { Component, inject } from '@angular/core';
import { display } from '../../../core/display';
import { RoomState } from '../../../core/room-state';

@Component({
  selector: 'app-my-team-label',
  imports: [],
  templateUrl: './my-team-label.component.html',
  host: { style: 'display:contents' },
})
export class MyTeamLabelComponent {
  readonly state = inject(RoomState);
  readonly display = display;
}
