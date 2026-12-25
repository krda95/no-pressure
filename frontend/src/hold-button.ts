import {Component, OnDestroy, effect, input, output, signal} from '@angular/core';

// Forgive small finger drift, and the button shrinking under the finger while pressed.
const EXIT_SLOP=12;

@Component({
  selector:'app-hold-button',
  host:{'(window:blur)':'cancel()','(document:visibilitychange)':'visibilityChanged()'},
  template:`<button type="button" class="hold-button" [class.primary]="!quiet()" [class.quiet]="quiet()" [class.holding]="holding()" [disabled]="disabled()"
    (pointerdown)="pointerDown($event)" (pointermove)="pointerMove($event)"
    (pointerup)="pointerUp($event)" (pointercancel)="cancel()" (lostpointercapture)="cancel()"
    (keydown)="keyDown($event)" (keyup)="keyUp($event)" (blur)="cancel()"
    (contextmenu)="$event.preventDefault()" (click)="$event.preventDefault()"
    [attr.aria-label]="label()+'. Przytrzymaj przez 1 sekundę.'">
    <span class="hold-fill" [style.transform]="'scaleX('+progress()+')'" aria-hidden="true"></span>
    <span class="hold-label">{{completed()?doneLabel():holding()&&!quiet()?'Przytrzymuj…':label()}}</span>
    <small>{{quiet()?'Przytrzymaj':'Przytrzymaj 1 sekundę'}}</small>
  </button>`,
  styles:[`
    :host{display:block;width:100%}.hold-button{position:relative;overflow:hidden;isolation:isolate;min-height:66px;height:100%;margin-top:0;touch-action:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none}
    .hold-label,small{position:relative;z-index:1;display:block}small{margin-top:3px;font-size:.75rem;font-weight:600;opacity:.8}
    .hold-fill{position:absolute;inset:0;background:#fff6;transform-origin:left;pointer-events:none;transition:transform .2s ease-out}.holding .hold-fill{transition:none}
    .quiet{width:100%;min-height:48px;padding:6px 2px;white-space:nowrap;background:transparent;color:var(--muted);border:1px solid var(--line);font-size:.8125rem;line-height:1.25}.quiet small{margin-top:1px;font-size:.6875rem;opacity:1}.quiet .hold-fill{background:#ffffff2e}
    @media(prefers-reduced-motion:reduce){.hold-fill{transition:none}}
  `]
})
export class HoldButton implements OnDestroy {
  label=input('Rozpocznij turę');
  disabled=input(false);
  // A small, muted variant for rare actions that cannot be undone.
  quiet=input(false);
  doneLabel=input('Start…');
  contextKey=input('');
  held=output<string>();
  holding=signal(false);
  completed=signal(false);
  progress=signal(0);
  private frame=0;
  private pointer:number|null=null;
  private key:string|null=null;
  private started=0;
  private startedContext='';

  constructor(){effect(()=>{this.disabled();this.contextKey();this.cancel();});}
  ngOnDestroy(){this.cancel();}
  visibilityChanged(){if(document.hidden)this.cancel();}
  cancel(){
    cancelAnimationFrame(this.frame);this.pointer=null;this.key=null;
    this.holding.set(false);this.completed.set(false);this.progress.set(0);
  }
  private begin(){
    this.started=performance.now();this.startedContext=this.contextKey();this.holding.set(true);this.completed.set(false);this.progress.set(0);
    const tick=()=>{
      const progress=Math.min(1,(performance.now()-this.started)/1000);
      this.progress.set(progress);
      if(progress<1){this.frame=requestAnimationFrame(tick);return;}
      this.holding.set(false);this.completed.set(true);
      navigator.vibrate?.(15);
      this.held.emit(this.startedContext);
    };
    this.frame=requestAnimationFrame(tick);
  }
  pointerDown(event:PointerEvent){
    if(this.disabled()||this.pointer!==null||this.key!==null||!event.isPrimary||event.button!==0)return;
    event.preventDefault();
    const button=event.currentTarget as HTMLButtonElement;
    button.focus();button.setPointerCapture(event.pointerId);
    this.pointer=event.pointerId;this.begin();
  }
  pointerMove(event:PointerEvent){
    if(this.pointer!==event.pointerId)return;
    const bounds=(event.currentTarget as HTMLButtonElement).getBoundingClientRect();
    if(event.clientX<bounds.left-EXIT_SLOP||event.clientX>bounds.right+EXIT_SLOP||event.clientY<bounds.top-EXIT_SLOP||event.clientY>bounds.bottom+EXIT_SLOP)this.cancel();
  }
  pointerUp(event:PointerEvent){if(this.pointer===event.pointerId)this.cancel();}
  keyDown(event:KeyboardEvent){
    if(event.key!==' '&&event.key!=='Enter')return;
    event.preventDefault();
    if(event.repeat||this.disabled()||this.pointer!==null||this.key!==null)return;
    this.key=event.key;this.begin();
  }
  keyUp(event:KeyboardEvent){if(event.key===this.key){event.preventDefault();this.cancel();}}
}
