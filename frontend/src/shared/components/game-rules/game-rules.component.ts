import { Component, input } from '@angular/core';
import { display } from '../../../core/display';

@Component({
  selector: 'app-game-rules',
  imports: [],
  templateUrl: './game-rules.component.html',
  host: { style: 'display:contents' },
})
export class GameRulesComponent {
  readonly display = display;
  readonly gameId = input.required<string>();
  readonly mode = input<string>();
}
