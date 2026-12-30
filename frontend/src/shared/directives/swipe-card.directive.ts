import {
  Directive,
  ElementRef,
  OnDestroy,
  effect,
  inject,
  input,
  output,
  signal,
} from '@angular/core';

export interface CardSwipe {
  context: string;
  outcome: 'correct' | 'violation';
}

// Vertical movement belongs to page scrolling. Only a deliberate horizontal
// drag released beyond the threshold resolves the captured card.
@Directive({
  selector: '[appSwipeCard]',
  host: {
    '[class.swipe-enabled]': 'swipeEnabled()',
    '[class.swipe-dragging]': 'dragging()',
    '[class.swipe-correct]': 'offset()>0',
    '[class.swipe-violation]': 'offset()<0',
    '[style.--swipe-x]': 'offset()+"px"',
    '[style.--swipe-angle]': 'offset()/25+"deg"',
    '[style.--swipe-opacity]': 'feedback()',
    '[attr.data-swipe-label]': 'offset()>0?"Zgadnięte +1":offset()<0?"Naruszenie −1":null',
    '(pointerdown)': 'pointerDown($event)',
    '(pointermove)': 'pointerMove($event)',
    '(pointerup)': 'pointerUp($event)',
    '(pointercancel)': 'pointerCancelled($event)',
    '(lostpointercapture)': 'pointerCancelled($event)',
    '(window:blur)': 'cancel()',
    '(document:visibilitychange)': 'visibilityChanged()',
    '(contextmenu)': 'contextMenu($event)',
  },
})
export class SwipeCard implements OnDestroy {
  swipeEnabled = input(false);
  swipeContext = input('');
  swiped = output<CardSwipe>();
  offset = signal(0);
  dragging = signal(false);
  private element = inject(ElementRef<HTMLElement>).nativeElement;
  private pointer: number | null = null;
  private startX = 0;
  private startY = 0;
  private context = '';
  private threshold = 80;

  constructor() {
    effect(() => {
      this.swipeEnabled();
      this.swipeContext();
      this.cancel();
    });
  }

  ngOnDestroy() {
    this.cancel();
  }

  feedback() {
    return Math.min(1, Math.abs(this.offset()) / this.threshold);
  }

  visibilityChanged() {
    if (document.hidden) this.cancel();
  }

  contextMenu(event: Event) {
    if (this.swipeEnabled()) event.preventDefault();
  }

  cancel() {
    const pointer = this.pointer;
    this.pointer = null;
    this.offset.set(0);
    this.dragging.set(false);
    if (pointer !== null && this.element.hasPointerCapture(pointer))
      this.element.releasePointerCapture(pointer);
  }

  pointerCancelled(event: PointerEvent) {
    if (event.pointerId === this.pointer) this.cancel();
  }

  pointerDown(event: PointerEvent) {
    if (!event.isPrimary) {
      this.cancel();
      return;
    }
    if (!this.swipeEnabled() || this.pointer !== null || event.button !== 0) return;
    if (
      event.target instanceof Element &&
      event.target.closest('button,a,input,select,textarea,[role="button"]')
    )
      return;
    this.pointer = event.pointerId;
    this.startX = event.clientX;
    this.startY = event.clientY;
    this.context = this.swipeContext();
    this.threshold = Math.min(120, Math.max(72, this.element.getBoundingClientRect().width * 0.28));
    this.element.setPointerCapture(event.pointerId);
  }

  pointerMove(event: PointerEvent) {
    if (event.pointerId !== this.pointer) return;
    if (!this.swipeEnabled() || this.context !== this.swipeContext()) {
      this.cancel();
      return;
    }
    const dx = event.clientX - this.startX,
      dy = event.clientY - this.startY;
    if (!this.dragging()) {
      if (Math.max(Math.abs(dx), Math.abs(dy)) < 10) return;
      if (Math.abs(dy) >= Math.abs(dx)) {
        this.cancel();
        return;
      }
      if (Math.abs(dx) < Math.abs(dy) * 1.3) return;
      this.dragging.set(true);
    }
    if (event.cancelable) event.preventDefault();
    this.offset.set(Math.max(-200, Math.min(200, dx)));
  }

  pointerUp(event: PointerEvent) {
    if (event.pointerId !== this.pointer) return;
    const dx = event.clientX - this.startX,
      dy = event.clientY - this.startY;
    const context = this.context;
    const resolve =
      this.dragging() &&
      this.swipeEnabled() &&
      context === this.swipeContext() &&
      Math.abs(dx) >= this.threshold &&
      Math.abs(dx) > Math.abs(dy) * 1.3;
    this.cancel();
    if (resolve) this.swiped.emit({ context, outcome: dx > 0 ? 'correct' : 'violation' });
  }
}
