import { Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { display } from '../../core/display';
import { RoomState } from '../../core/room-state';
import { GameSetup } from './game-setup';

@Component({
  selector: 'app-revolver-settings',
  imports: [FormsModule],
  templateUrl: './revolver-settings.component.html',
  host: { style: 'display:contents' },
})
export class RevolverSettingsComponent {
  readonly state = inject(RoomState);
  readonly setup = inject(GameSetup);
  readonly display = display;
}
