import { Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { display } from '../../core/display';
import { RoomSession } from '../../core/room-session';
import { RoomState } from '../../core/room-state';

@Component({
  selector: 'app-entry',
  imports: [FormsModule],
  templateUrl: './entry.component.html',
  host: { style: 'display:contents' },
})
export class EntryComponent {
  readonly state = inject(RoomState);
  readonly session = inject(RoomSession);
  readonly display = display;
}
