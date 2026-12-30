import { Component, inject, input } from '@angular/core';
import { display } from '../../core/display';
import { Player } from '../../core/models';
import { RoomConnection } from '../../core/room-connection';
import { RoomState } from '../../core/room-state';
import { RoomUi } from './room-ui';

@Component({
  selector: 'app-member',
  imports: [],
  templateUrl: './member.component.html',
  host: { style: 'display:contents' },
})
export class MemberComponent {
  readonly state = inject(RoomState);
  readonly ui = inject(RoomUi);
  readonly connection = inject(RoomConnection);
  readonly display = display;
  readonly player = input.required<Player>();
  readonly inLobby = input.required<boolean>();
}
