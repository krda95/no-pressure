import { Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { display } from '../../core/display';
import { GameSetup } from './game-setup';

@Component({
  selector: 'app-card-settings',
  imports: [FormsModule],
  templateUrl: './card-settings.component.html',
  host: { style: 'display:contents' },
})
export class CardSettingsComponent {
  readonly setup = inject(GameSetup);
  readonly display = display;
}
