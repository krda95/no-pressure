import { Component, inject } from '@angular/core';
import { display } from '../../core/display';
import { RoomConnection } from '../../core/room-connection';
import { RoomState } from '../../core/room-state';
import { GameRulesComponent } from '../../shared/components/game-rules/game-rules.component';
import { TimedGame } from './timed-game';
import { TurnActiveComponent } from './turn-active.component';
import { TurnGeneratingComponent } from './turn-generating.component';
import { TurnReadyComponent } from './turn-ready.component';
import { TurnReviewComponent } from './turn-review.component';
import { TurnSummaryComponent } from './turn-summary.component';

@Component({
  selector: 'app-timed-game',
  imports: [
    TurnGeneratingComponent,
    TurnReadyComponent,
    TurnActiveComponent,
    TurnReviewComponent,
    TurnSummaryComponent,
    GameRulesComponent,
  ],
  templateUrl: './timed-game.component.html',
  host: { style: 'display:contents' },
})
export class TimedGameComponent {
  readonly state = inject(RoomState);
  readonly timed = inject(TimedGame);
  readonly connection = inject(RoomConnection);
  readonly display = display;
}
