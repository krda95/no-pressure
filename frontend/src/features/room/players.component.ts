import { Component, inject } from '@angular/core';
import { display } from '../../core/display';
import { RoomState } from '../../core/room-state';
import { MemberComponent } from './member.component';

@Component({
  selector: 'app-players',
  imports: [MemberComponent],
  templateUrl: './players.component.html',
  host: { style: 'display:contents' },
})
export class PlayersComponent {
  readonly state = inject(RoomState);
  readonly display = display;
}
