import { Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { GameSetup } from './game-setup';

@Component({
  selector: 'app-turn-settings',
  imports: [FormsModule],
  templateUrl: './turn-settings.component.html',
  host: { style: 'display:contents' },
})
export class TurnSettingsComponent {
  readonly setup = inject(GameSetup);
}
