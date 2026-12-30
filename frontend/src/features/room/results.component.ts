import { Component, inject } from '@angular/core';
import { display } from '../../core/display';
import { RoomState } from '../../core/room-state';
import { SpyRoundSummaryComponent } from '../../shared/components/spy-round-summary/spy-round-summary.component';

@Component({
  selector: 'app-results',
  imports: [SpyRoundSummaryComponent],
  templateUrl: './results.component.html',
  host: { style: 'display:contents' },
})
export class ResultsComponent {
  readonly state = inject(RoomState);
  readonly display = display;
}
