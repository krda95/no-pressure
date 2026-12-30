import { Component, inject } from '@angular/core';
import { display } from '../../core/display';
import { RoomConnection } from '../../core/room-connection';
import { RoomState } from '../../core/room-state';
import { GameRulesComponent } from '../../shared/components/game-rules/game-rules.component';
import { MyTeamLabelComponent } from '../../shared/components/my-team-label/my-team-label.component';
import { SecretCard } from '../../shared/components/secret-card/secret-card.component';
import { SpyRoundSummaryComponent } from '../../shared/components/spy-round-summary/spy-round-summary.component';
import { SpyGame } from './spy-game';
import { SpyScoringComponent } from './spy-scoring.component';

@Component({
  selector: 'app-spy-game',
  imports: [
    MyTeamLabelComponent,
    SecretCard,
    SpyScoringComponent,
    SpyRoundSummaryComponent,
    GameRulesComponent,
  ],
  templateUrl: './spy-game.component.html',
  host: { style: 'display:contents' },
})
export class SpyGameComponent {
  readonly state = inject(RoomState);
  readonly spy = inject(SpyGame);
  readonly connection = inject(RoomConnection);
  readonly display = display;
}
