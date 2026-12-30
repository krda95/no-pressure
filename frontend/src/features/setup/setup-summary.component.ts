import { Component, inject } from '@angular/core';
import { display } from '../../core/display';
import { GameRulesComponent } from '../../shared/components/game-rules/game-rules.component';
import { GameSetup } from './game-setup';

@Component({
  selector: 'app-setup-summary',
  imports: [GameRulesComponent],
  templateUrl: './setup-summary.component.html',
  host: { style: 'display:contents' },
})
export class SetupSummaryComponent {
  readonly setup = inject(GameSetup);
  readonly display = display;
}
