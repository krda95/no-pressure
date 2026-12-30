import { Component, inject } from '@angular/core';
import { display } from '../../core/display';
import { RoomConnection } from '../../core/room-connection';
import { RoomState } from '../../core/room-state';
import { GameRulesComponent } from '../../shared/components/game-rules/game-rules.component';
import { MyTeamLabelComponent } from '../../shared/components/my-team-label/my-team-label.component';
import { SecretCard } from '../../shared/components/secret-card/secret-card.component';
import { TimedGame } from '../timed/timed-game';
import { RevolverActionsComponent } from './revolver-actions.component';
import { RevolverConversationComponent } from './revolver-conversation.component';
import { RevolverGame } from './revolver-game';

@Component({
  selector: 'app-revolver-game',
  imports: [
    RevolverActionsComponent,
    RevolverConversationComponent,
    MyTeamLabelComponent,
    SecretCard,
    GameRulesComponent,
  ],
  templateUrl: './revolver-game.component.html',
  host: { style: 'display:contents' },
})
export class RevolverGameComponent {
  readonly state = inject(RoomState);
  readonly timed = inject(TimedGame);
  readonly revolver = inject(RevolverGame);
  readonly connection = inject(RoomConnection);
  readonly display = display;
}
