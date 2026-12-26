import {Component, OnDestroy, effect, input, signal} from '@angular/core';

// Long enough for a scroll that starts on the card to cancel before anything is shown.
const REVEAL_DELAY=120;

// Every role gets the same surface, size and wording rhythm: only the text may differ,
// and it exists on the page only while the card is held.
@Component({
  selector:'app-secret-card',
  host:{'(window:blur)':'hide()','(document:visibilitychange)':'hide()'},
  template:`<button type="button" class="peek" [class.held]="held()" [class.revealed]="revealed()" [attr.aria-pressed]="revealed()"
    (pointerdown)="pointerDown($event)" (pointerup)="hide()" (pointercancel)="hide()" (lostpointercapture)="hide()"
    (touchmove)="touchMove($event)" (keydown)="keyDown($event)" (keyup)="keyUp($event)" (blur)="hide()"
    (contextmenu)="$event.preventDefault()" (click)="click($event)">
    <span class="caption">Twoja prywatna karta</span>
    <span class="body" aria-live="polite">@if(revealed()){<strong>{{title()}}</strong><span>{{hint()}}</span>}@else{<strong>Karta zakryta</strong><span>Przytrzymaj, aby odsłonić. Uważaj, kto patrzy.</span>}</span>
  </button>`,
  styles:[`
    :host{display:block}.peek{display:grid;grid-template-rows:auto 1fr;width:100%;min-height:var(--peek-height,200px);padding:var(--peek-padding,20px) 16px;border-radius:20px;border:var(--own-border-width,1px) solid var(--own-frame,#34343a);background:var(--own-covered,#1d1d20);color:#f5f2ee;text-align:center;touch-action:pan-y;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none;transition:transform .1s ease-out,background-color .14s ease,color .14s ease}
    .peek.held{transform:scale(.98)}.peek.revealed{background:var(--own-tint,#f6f1e6);color:#242830}
    .caption{font-size:.75rem;font-weight:700;opacity:.75}.body{display:grid;gap:8px;align-content:center;min-width:0}
    strong{font-size:clamp(1.625rem,7vw,2.5rem);line-height:1.12;letter-spacing:-.03em;overflow-wrap:anywhere}.body span{font-size:.875rem;font-weight:500;line-height:1.45;opacity:.8}
    @media(prefers-reduced-motion:reduce){.peek.held{transform:none}}
  `]
})
export class SecretCard implements OnDestroy {
  title=input.required<string>();
  hint=input('');
  contextKey=input('');
  held=signal(false);
  revealed=signal(false);
  private timer?:ReturnType<typeof setTimeout>;

  constructor(){effect(()=>{this.contextKey();this.hide();});}
  ngOnDestroy(){clearTimeout(this.timer);}
  hide(){clearTimeout(this.timer);this.held.set(false);this.revealed.set(false);}
  pointerDown(event:PointerEvent){
    if(!event.isPrimary||event.button!==0)return;
    (event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
    this.held.set(true);
    clearTimeout(this.timer);this.timer=setTimeout(()=>this.revealed.set(true),REVEAL_DELAY);
  }
  // Once revealed, small finger drift must not turn into a scroll and hide the card.
  touchMove(event:TouchEvent){if(this.revealed()&&event.cancelable)event.preventDefault();}
  keyDown(event:KeyboardEvent){
    if(event.key!==' '&&event.key!=='Enter')return;
    event.preventDefault();this.held.set(true);this.revealed.set(true);
  }
  keyUp(event:KeyboardEvent){if(event.key===' '||event.key==='Enter'){event.preventDefault();this.hide();}}
  // Screen readers send a click without a pointer or key: let it toggle the card.
  click(event:MouseEvent){if(event.detail===0)this.revealed.update(value=>!value);}
}
