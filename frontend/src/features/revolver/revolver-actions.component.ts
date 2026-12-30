import { Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { display } from '../../core/display';
import { RoomState } from '../../core/room-state';
import { HoldButton } from '../../shared/components/hold-button/hold-button.component';
import { RevolverGame } from './revolver-game';
@Component({
  selector: 'app-revolver-actions',
  imports: [FormsModule, HoldButton],
  templateUrl: './revolver-actions.component.html',
  host: { style: 'display:contents' },
})
export class RevolverActionsComponent {
  readonly state = inject(RoomState);
  readonly revolver = inject(RevolverGame);
  readonly display = display;
}
