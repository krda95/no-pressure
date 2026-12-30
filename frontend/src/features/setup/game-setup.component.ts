import { Component, inject } from '@angular/core';
import { display } from '../../core/display';
import { CardSettingsComponent } from './card-settings.component';
import { GameSetup } from './game-setup';
import { RevolverSettingsComponent } from './revolver-settings.component';
import { SetupSummaryComponent } from './setup-summary.component';
import { TurnSettingsComponent } from './turn-settings.component';

@Component({
  selector: 'app-game-setup',
  imports: [
    RevolverSettingsComponent,
    TurnSettingsComponent,
    CardSettingsComponent,
    SetupSummaryComponent,
  ],
  templateUrl: './game-setup.component.html',
  host: { style: 'display:contents' },
})
export class GameSetupComponent {
  readonly setup = inject(GameSetup);
  readonly display = display;
}
