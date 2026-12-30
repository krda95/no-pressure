import { Component, OnDestroy, effect, input, signal } from '@angular/core';

// Long enough for a scroll that starts on the card to cancel before anything is shown.
const REVEAL_DELAY = 120;

// Every role gets the same surface, size and wording rhythm: only the text may differ,
// and it exists on the page only while the card is held.
@Component({
  selector: 'app-secret-card',
  host: { '(window:blur)': 'hide()', '(document:visibilitychange)': 'hide()' },
  templateUrl: './secret-card.component.html',
  styleUrl: './secret-card.component.css',
})
export class SecretCard implements OnDestroy {
  title = input.required<string>();
  hint = input('');
  contextKey = input('');
  held = signal(false);
  revealed = signal(false);
  private timer?: ReturnType<typeof setTimeout>;

  constructor() {
    effect(() => {
      this.contextKey();
      this.hide();
    });
  }

  ngOnDestroy() {
    clearTimeout(this.timer);
  }

  hide() {
    clearTimeout(this.timer);
    this.held.set(false);
    this.revealed.set(false);
  }

  pointerDown(event: PointerEvent) {
    if (!event.isPrimary || event.button !== 0) return;
    (event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
    this.held.set(true);
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.revealed.set(true), REVEAL_DELAY);
  }

  // Once revealed, small finger drift must not turn into a scroll and hide the card.
  touchMove(event: TouchEvent) {
    if (this.revealed() && event.cancelable) event.preventDefault();
  }

  keyDown(event: KeyboardEvent) {
    if (event.key !== ' ' && event.key !== 'Enter') return;
    event.preventDefault();
    this.held.set(true);
    this.revealed.set(true);
  }

  keyUp(event: KeyboardEvent) {
    if (event.key === ' ' || event.key === 'Enter') {
      event.preventDefault();
      this.hide();
    }
  }

  // Screen readers send a click without a pointer or key: let it toggle the card.
  click(event: MouseEvent) {
    if (event.detail === 0) this.revealed.update((value) => !value);
  }
}
