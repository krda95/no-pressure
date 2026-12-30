import { Injectable, inject, signal } from '@angular/core';
import { display } from '../../core/display';
import { Config, GameId, Team } from '../../core/models';
import { RoomConnection } from '../../core/room-connection';
import { RoomState } from '../../core/room-state';
import { RoomUi } from '../room/room-ui';
import { GameDraw } from './game-draw';
import {
  countParticipants,
  countRevolverPlayers,
  isIntegerInRange,
  revolverSetupProblem,
  spySetupProblem,
} from './setup-validation';

@Injectable({ providedIn: 'root' })
export class GameSetup {
  private readonly draw = inject(GameDraw);
  private readonly connection = inject(RoomConnection);
  private readonly state = inject(RoomState);
  private readonly ui = inject(RoomUi);

  categories = [
    'General',
    'Animals',
    'Food',
    'Travel',
    'Movies',
    'Sports',
    'Science',
    'Music',
    'Everyday life',
  ];

  difficulties = ['Easy', 'Medium', 'Hard', 'Mixed'];

  config: Config = {
    game_type: 'taboo',
    allowed_letter: 'P',
    rounds: 5,
    duration: 60,
    category: 'General',
    difficulty: 'Medium',
    language: 'pl',
    mode: 'team',
  };

  category = 'General';
  customCategory = '';
  showSetup = signal(false);

  step = 0;
  stepDir: 'fwd' | 'back' = 'fwd';

  submit() {
    if (!this.draw.chosenGame()?.available || this.draw.spinning() || !this.configValid()) return;
    this.config.allowed_letter = this.config.game_type === 'letter' ? this.normalizedLetter() : 'P';
    if (this.config.game_type === 'ten_seconds') this.config.mode = 'team';
    this.connection.send('setup', {
      config: {
        ...this.config,
        category: this.category === 'custom' ? this.customCategory.trim() : this.category,
      },
    });
    this.showSetup.set(false);
  }

  openSetup() {
    const choice = this.draw.chosenGame();
    if (!choice?.available || this.draw.spinning()) return;
    this.applyGameDefaults(choice.id);
    this.ui.selectRoomTab('main');
    this.step = 0;
    this.stepDir = 'fwd';
    this.showSetup.set(true);
  }

  private applyGameDefaults(gameId: GameId) {
    this.updateDefaultDuration(gameId);
    this.config.game_type = gameId;
    this.config.allowed_letter ??= 'P';
    this.config.word_count ??= 20;
    this.config.max_attempts ??= 5;
    this.config.ai_team ??= null;
    this.config.yellow_spies ??= 1;
    this.config.red_spies ??= 1;
    this.config.admin_playing ??= this.state.myTeam() !== 'neutral';
  }

  private updateDefaultDuration(gameId: GameId) {
    if (gameId === this.config.game_type) return;
    if (gameId === 'ten_seconds') this.config.duration = 10;
    else if (this.config.game_type === 'ten_seconds') this.config.duration = 60;
  }

  go(direction: number) {
    this.stepDir = direction > 0 ? 'fwd' : 'back';
    this.step = Math.min(2, Math.max(0, this.step + direction));
  }

  stepValid() {
    if (this.step === 0 && this.config.game_type === 'revolver') return !this.revolverProblem();
    if (this.step === 0) return this.turnConfigValid() && this.letterValid();
    if (this.step === 1) return this.categoryValid();
    return true;
  }

  turnConfigValid() {
    return (
      isIntegerInRange(this.config.rounds, 1, 20) && isIntegerInRange(this.config.duration, 5, 300)
    );
  }

  categoryValid() {
    return this.category !== 'custom' || !!this.customCategory.trim();
  }

  configValid() {
    if (this.config.game_type === 'revolver')
      return !this.revolverProblem() && this.categoryValid();
    if (this.config.game_type === 'spy') return this.spyConfigValid();
    return this.turnConfigValid() && this.categoryValid() && this.letterValid();
  }

  normalizedLetter() {
    return (this.config.allowed_letter ?? '').trim().normalize('NFC').toUpperCase();
  }

  letterValid() {
    return this.config.game_type !== 'letter' || /^[A-ZĄĆĘŁŃÓŚŹŻ]$/.test(this.normalizedLetter());
  }

  participantCount(team: Team) {
    return countParticipants(this.config, this.state.room(), team);
  }

  // Names the first thing to fix, or returns an empty string when the setup is valid.
  spyProblem() {
    return spySetupProblem(this.config, this.state.room());
  }

  revolverProblem() {
    return revolverSetupProblem(this.config, this.state.room());
  }

  revolverCount(team: Team) {
    return countRevolverPlayers(this.config, this.state.room(), team);
  }

  revolverFields() {
    const field = (
      key: 'word_count' | 'max_attempts',
      label: string,
      hint: string,
      max: number,
      fallback: number,
    ) => {
      const value = this.config[key] ?? fallback,
        clamp = (next: number) => Math.min(max, Math.max(1, next));
      return {
        key,
        label,
        hint,
        value,
        min: 1,
        max,
        less: clamp(value - 1),
        more: clamp(value + 1),
      };
    };
    return [
      field('word_count', 'Liczba haseł', 'Od 1 do 100.', 100, 20),
      field('max_attempts', 'Próby na drużynę', 'Przy każdym haśle.', 20, 5),
    ];
  }

  spyConfigValid() {
    return !this.spyProblem();
  }

  spyFields() {
    return [
      {
        key: 'rounds' as const,
        label: 'Liczba rund',
        hint: 'Każda runda to inna lokalizacja i nowe role.',
        min: 1,
        max: 20,
      },
      ...this.state.teams.map((team) => ({
        key: team === 'yellow' ? ('yellow_spies' as const) : ('red_spies' as const),
        label: `Szpiedzy · ${display.label(team)}`,
        hint: `Gracze: ${this.participantCount(team)}`,
        min: 0,
        max: Math.max(0, this.participantCount(team) - 1),
      })),
    ];
  }

  spyStep(key: 'rounds' | 'yellow_spies' | 'red_spies', value: number) {
    this.config[key] = value;
  }
}
