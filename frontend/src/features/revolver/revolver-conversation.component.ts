import { Component, inject } from '@angular/core';

import { display } from '../../core/display';
import { RoomState } from '../../core/room-state';
import { RevolverGame } from './revolver-game';
@Component({
  selector: 'app-revolver-conversation',
  imports: [],
  templateUrl: './revolver-conversation.component.html',
  host: { style: 'display:contents' },
})
export class RevolverConversationComponent {
  readonly state = inject(RoomState);
  readonly revolver = inject(RevolverGame);
  readonly display = display;
}
