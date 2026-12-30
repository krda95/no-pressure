import { Component, input } from '@angular/core';
import { display } from '../../../core/display';
import { SpyRound } from '../../../core/models';

@Component({
  selector: 'app-spy-round-summary',
  imports: [],
  templateUrl: './spy-round-summary.component.html',
  host: { style: 'display:contents' },
})
export class SpyRoundSummaryComponent {
  readonly display = display;
  readonly summary = input.required<SpyRound>();
}
