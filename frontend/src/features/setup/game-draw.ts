import { Injectable, inject, signal } from '@angular/core';
import { GameChoice, GameOption } from '../../core/models';
import { RoomState } from '../../core/room-state';
@Injectable({ providedIn: 'root' })
export class GameDraw {
  private readonly state = inject(RoomState);

  readonly games: GameOption[] = [
    { id: 'taboo', name: 'Taboo', available: true },
    { id: 'letter', name: 'Gra na P', available: true },
    { id: 'spy', name: 'Szpieg', available: true },
    { id: 'revolver', name: 'Rewolwer', available: true },
    { id: 'ten_seconds', name: '10 sekund', available: true },
  ];

  readonly wheelSectors = Array.from({ length: this.games.length * 3 }, (_, index) =>
    this.makeWheelSector(index),
  );

  selectedGame: GameChoice = 'taboo';

  drawnGame = signal<GameOption | null>(null);

  spinning = signal(false);

  landedSector = signal<number | null>(null);

  wheelAngle = 0;

  spinDuration = 4200;

  private spinTimer?: ReturnType<typeof setTimeout>;

  chosenGame() {
    return this.selectedGame === 'random'
      ? this.drawnGame()
      : (this.games.find((game) => game.id === this.selectedGame) ?? null);
  }

  changeGame(choice: GameChoice) {
    clearTimeout(this.spinTimer);
    this.spinning.set(false);
    this.selectedGame = choice;
    this.drawnGame.set(null);
    this.landedSector.set(null);
  }

  private makeWheelSector(index: number) {
    const size = 360 / (this.games.length * 3);
    const angle = index * size + size / 2;
    const point = (degrees: number) => this.wheelPoint(degrees);
    const labelRotation = angle > 180 ? ' rotate(180)' : '';
    return {
      index,
      game: this.games[index % this.games.length],
      angle,
      path: `M160,160 L${point(index * size)} A146,146 0 0,1 ${point((index + 1) * size)} Z`,
      labelTransform: `translate(160,160) rotate(${angle - 90}) translate(99,0)${labelRotation}`,
    };
  }

  private wheelPoint(degrees: number) {
    const radians = ((degrees - 90) * Math.PI) / 180;
    const x = (160 + 146 * Math.cos(radians)).toFixed(3);
    const y = (160 + 146 * Math.sin(radians)).toFixed(3);
    return `${x},${y}`;
  }

  spinGame() {
    if (this.spinning() || !this.state.admin() || this.selectedGame !== 'random') return;
    const sector = this.wheelSectors[Math.floor(Math.random() * this.wheelSectors.length)];
    this.drawnGame.set(null);
    this.landedSector.set(null);
    this.spinning.set(true);
    this.spinDuration = matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 4200;
    // Align the selected sector's center with the fixed pointer at 12 o'clock.
    const target = (360 - sector.angle) % 360;
    this.wheelAngle = Math.floor(this.wheelAngle / 360) * 360 + 1800 + target;
    this.spinTimer = setTimeout(() => {
      this.drawnGame.set(sector.game);
      this.landedSector.set(sector.index);
      this.spinning.set(false);
    }, this.spinDuration);
  }

  destroy() {
    clearTimeout(this.spinTimer);
  }
}
