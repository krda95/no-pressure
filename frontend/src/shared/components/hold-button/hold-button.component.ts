import { Component, OnDestroy, effect, input, output, signal } from '@angular/core';

// Forgive small finger drift, and the button shrinking under the finger while pressed.
const EXIT_SLOP = 12;

@Component({
  selector: 'app-hold-button',
  host: { '(window:blur)': 'cancel()', '(document:visibilitychange)': 'visibilityChanged()' },
  templateUrl: './hold-button.component.html',
  styleUrl: './hold-button.component.css',
})
export class HoldButton implements OnDestroy {
  label = input('Rozpocznij turę');
  disabled = input(false);
  // A small, muted variant for rare actions that cannot be undone.
  quiet = input(false);
  doneLabel = input('Start…');
  contextKey = input('');
  held = output<string>();
  holding = signal(false);
  completed = signal(false);
  progress = signal(0);
  private frame = 0;
  private pointer: number | null = null;
  private key: string | null = null;
  private started = 0;
  private startedContext = '';

  constructor() {
    effect(() => {
      this.disabled();
      this.contextKey();
      this.cancel();
    });
  }

  ngOnDestroy() {
    this.cancel();
  }

  visibilityChanged() {
    if (document.hidden) this.cancel();
  }

  cancel() {
    cancelAnimationFrame(this.frame);
    this.pointer = null;
    this.key = null;
    this.holding.set(false);
    this.completed.set(false);
    this.progress.set(0);
  }

  private begin() {
    this.started = performance.now();
    this.startedContext = this.contextKey();
    this.holding.set(true);
    this.completed.set(false);
    this.progress.set(0);
    const tick = () => {
      const progress = Math.min(1, (performance.now() - this.started) / 1000);
      this.progress.set(progress);
      if (progress < 1) {
        this.frame = requestAnimationFrame(tick);
        return;
      }
      this.holding.set(false);
      this.completed.set(true);
      navigator.vibrate?.(15);
      this.held.emit(this.startedContext);
    };
    this.frame = requestAnimationFrame(tick);
  }

  pointerDown(event: PointerEvent) {
    if (this.disabled() || this.hasActiveInput()) return;
    if (!event.isPrimary || event.button !== 0) return;
    event.preventDefault();
    const button = event.currentTarget as HTMLButtonElement;
    button.focus();
    button.setPointerCapture(event.pointerId);
    this.pointer = event.pointerId;
    this.begin();
  }

  pointerMove(event: PointerEvent) {
    if (this.pointer !== event.pointerId) return;
    const bounds = (event.currentTarget as HTMLButtonElement).getBoundingClientRect();
    const outsideX =
      event.clientX < bounds.left - EXIT_SLOP || event.clientX > bounds.right + EXIT_SLOP;
    const outsideY =
      event.clientY < bounds.top - EXIT_SLOP || event.clientY > bounds.bottom + EXIT_SLOP;
    if (outsideX || outsideY) this.cancel();
  }

  pointerUp(event: PointerEvent) {
    if (this.pointer === event.pointerId) this.cancel();
  }

  keyDown(event: KeyboardEvent) {
    if (event.key !== ' ' && event.key !== 'Enter') return;
    event.preventDefault();
    if (event.repeat || this.disabled() || this.hasActiveInput()) return;
    this.key = event.key;
    this.begin();
  }

  keyUp(event: KeyboardEvent) {
    if (event.key === this.key) {
      event.preventDefault();
      this.cancel();
    }
  }

  private hasActiveInput() {
    return this.pointer !== null || this.key !== null;
  }
}
