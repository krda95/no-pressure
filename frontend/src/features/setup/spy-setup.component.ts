import { Component, inject } from '@angular/core';
import { RoomState } from '../../core/room-state';
import { GameSetup } from './game-setup';

@Component({
  selector: 'app-spy-setup',
  imports: [],
  templateUrl: './spy-setup.component.html',
  host: { style: 'display:contents' },
})
export class SpySetupComponent {
  readonly state = inject(RoomState);
  readonly setup = inject(GameSetup);
}
