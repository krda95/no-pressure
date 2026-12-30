import { Component, inject, input } from '@angular/core';
import { display } from '../../core/display';
import { RoomState } from '../../core/room-state';
import { SpyGame } from './spy-game';

@Component({
  selector: 'app-spy-scoring',
  imports: [],
  templateUrl: './spy-scoring.component.html',
  host: { style: 'display:contents' },
})
export class SpyScoringComponent {
  readonly state = inject(RoomState);
  readonly spy = inject(SpyGame);
  readonly display = display;
  readonly deltas = input.required<number[]>();
}
