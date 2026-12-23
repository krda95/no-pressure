import {Component, OnDestroy, effect, input, output, signal} from '@angular/core';

@Component({
  selector:'app-hold-button',
  host:{'(window:blur)':'cancel()','(document:visibilitychange)':'visibilityChanged()'},
  template:`<button type="button" class="primary hold-button" [disabled]="disabled()"
    (pointerdown)="pointerDown($event)" (pointermove)="pointerMove($event)"
    (pointerup)="pointerUp($event)" (pointercancel)="cancel()" (lostpointercapture)="cancel()"
    (keydown)="keyDown($event)" (keyup)="keyUp($event)" (blur)="cancel()"
    (contextmenu)="$event.preventDefault()" (click)="$event.preventDefault()"
    [attr.aria-label]="label()+'. Przytrzymaj przez 1 sekundę.'">
    <span class="hold-fill" [style.transform]="'scaleX('+progress()+')'" aria-hidden="true"></span>
    <span class="hold-label">{{completed()?'Start…':holding()?'Przytrzymuj…':label()}}</span>
    <small>Przytrzymaj 1 sekundę</small>
  </button>`,
  styles:[`
    :host{display:block;width:100%}.hold-button{position:relative;overflow:hidden;isolation:isolate;min-height:66px;height:100%;margin-top:0;touch-action:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none}
    .hold-label,small{position:relative;z-index:1;display:block}small{margin-top:3px;font-size:12px;font-weight:600;opacity:.8}
    .hold-fill{position:absolute;inset:0;background:#fff6;transform-origin:left;pointer-events:none;transition:transform 50ms linear}
    @media(prefers-reduced-motion:reduce){.hold-fill{transition:none}}
  `]
})
export class HoldButton implements OnDestroy {
  label=input('Rozpocznij turę');
  disabled=input(false);
  contextKey=input('');
  held=output<string>();
  holding=signal(false);
  completed=signal(false);
  progress=signal(0);
  private timer?:ReturnType<typeof setInterval>;
  private pointer:number|null=null;
  private key:string|null=null;
  private started=0;
  private startedContext='';

  constructor(){effect(()=>{this.disabled();this.contextKey();this.cancel();});}
  ngOnDestroy(){this.cancel();}
  visibilityChanged(){if(document.hidden)this.cancel();}
  cancel(){
    clearInterval(this.timer);this.timer=undefined;this.pointer=null;this.key=null;
    this.holding.set(false);this.completed.set(false);this.progress.set(0);
  }
  private begin(){
    this.started=performance.now();this.startedContext=this.contextKey();this.holding.set(true);this.completed.set(false);this.progress.set(0);
    this.timer=setInterval(()=>{
      const progress=Math.min(1,(performance.now()-this.started)/1000);
      this.progress.set(progress);
      if(progress>=1){clearInterval(this.timer);this.timer=undefined;this.holding.set(false);this.completed.set(true);this.held.emit(this.startedContext);}
    },50);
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
    if(event.clientX<bounds.left||event.clientX>bounds.right||event.clientY<bounds.top||event.clientY>bounds.bottom)this.cancel();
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
