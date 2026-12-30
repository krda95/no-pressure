import { Component, OnInit, OnDestroy, signal, computed } from '@angular/core';
import { bootstrapApplication } from '@angular/platform-browser';
import { FormsModule } from '@angular/forms';
import { NgTemplateOutlet } from '@angular/common';
import { HoldButton } from './hold-button';
import { SecretCard } from './secret-card';
import { SwipeCard, CardSwipe } from './swipe-card';
import { RULES, GUESSING_RULES } from './rules';

type Team = 'yellow' | 'red';
type RoomTab = 'main' | 'players' | 'results';
type GameId = 'taboo' | 'letter' | 'spy' | 'revolver' | 'ten_seconds';
type GameChoice = GameId | 'random';
interface GameOption { id:GameId; name:string; available:boolean }
interface Player { id:string; nickname:string; team:Team|'neutral'; connected:boolean; waiting:boolean; bot?:boolean }
interface Card { id:string; word:string; forbidden_words?:string[] }
interface Attempt { card:Card; outcome:string; points:number; team:Team; corrections:unknown[] }
interface Slot { id:string; player:string; playerName:string; team:Team; round:number }
interface Turn extends Slot { remaining:number; deadline:number|null; waiting:boolean; adminRevealed:boolean; scores?:Record<Team,number>; card?:Card; cardId?:string; attempts?:Attempt[] }
interface Config { ai_team?:Team|null; game_type?:GameId; word_count?:number; max_attempts?:number; yellow_spies?:number; red_spies?:number; admin_playing?:boolean; allowed_letter?:string; rounds:number; duration:number; category:string; difficulty:string; language:string; mode:string }
interface SpyPlayer { id:string; nickname:string; team:Team; eliminated:boolean; role?:'spy'|'regular' }
interface SpyRound { id:string; round:number; location:string; scores:Record<Team,number>; players:SpyPlayer[] }
interface RevolverWord { id:string; team:Team; guessers:Record<Team,string>; clueGiver:string; upcoming?:{team:Team;clueGiver:string}|null; remaining:Record<Team,number>; card?:Card; history?:{kind:'clue'|'guess';player:string;team:Team;text:string}[]; speaker?:string|null; speechKind?:'clue'|'guess'|null; aiPending?:boolean; aiError?:string|null; answerReady?:boolean }
interface Summary { completedWords?:number; spyRounds?:SpyRound[]; completedRounds?:number; id:string; config:Config; scores:Record<Team,number>; turns:Turn[]; endedEarly?:boolean }
interface Game { bot?:Player; revision?:number; role?:'guesser'|'clue'|'spectator'; word?:RevolverWord; roundNumber?:number; roundId?:string|null; participation?:'active'|'eliminated'|'spectator'; privateCard?:{role:'spy'|'regular';location?:string}; participants?:SpyPlayer[]; questions?:string[]; lastScore?:{team:Team;delta:number}|null; roundSummary?:SpyRound; id:string; config:Config; state:string; plan:Slot[]; index:number; error:string|null; refilling:boolean; cardsRemaining:number; scores:Record<Team,number>; turn:Turn|null; next:Slot|null; preview?:Card[]; summary?:Summary }
interface Room { id:string; me:string; admin:string; players:Player[]; scores:Record<Team,number>; games:Summary[]; game:Game|null; serverTime:number }
interface Session { roomId:string; token:string }

@Component({
  selector:'app-root', imports:[FormsModule,NgTemplateOutlet,HoldButton,SecretCard,SwipeCard], templateUrl:'./app.html',
  host:{'(document:click)':'dismissRoomPopovers($event)','(document:keydown.escape)':'closeRoomPopovers()'}
})
class App implements OnInit, OnDestroy {
  revolverDraft='';
  // Revision of the utterance on its way to the server; blocks a second submit.
  revolverSending=signal<number|null>(null);
  revolverTextError=signal('');
  // When this phone first saw the AI thinking, to reassure during a long wait.
  private aiSince=signal<number|null>(null);
  aiSlow=computed(()=>{const since=this.aiSince();return since!==null&&this.now()-since>10;});
  room=signal<Room|null>(null);
  game=computed(()=>this.room()?.game ?? null);
  admin=computed(()=>this.room()?.me===this.room()?.admin && !!this.room());
  connected=signal(false);
  error=signal('');
  busy=signal(false);
  session=signal<Session|null>(null);
  now=signal(Date.now()/1000);
  offset=0;
  remaining=computed(()=>{const t=this.game()?.turn; return Math.max(0,Math.ceil(t?.deadline!=null?t.deadline-this.now()-this.offset:t?.remaining??0));});
  progress=computed(()=>{const g=this.game(),t=g?.turn;if(!g||!t)return 0;const left=t.deadline!=null?t.deadline-this.now()-this.offset:t.remaining;return Math.min(1,Math.max(0,left/(g.config.duration||1)));});
  // The last 30% of a short turn, at most ten seconds, so the warning colour still means something.
  urgent=computed(()=>this.remaining()<=Math.min(10,(this.game()?.config.duration??60)*.3));
  // Turn score the admin has tapped in but the server has not confirmed yet.
  tenTarget=signal<number|null>(null);
  private tenTargetTimer?:ReturnType<typeof setTimeout>;
  // A late +1 tap must not land on the review buttons that take its place.
  reviewLocked=signal(false);
  private reviewLockTimer?:ReturnType<typeof setTimeout>;
  active=computed(()=>this.game()?.turn?.player===this.room()?.me);
  myTurn=computed(()=>{
    const g=this.game(),me=this.room()?.me;
    if(!g||!me)return false;
    if(['READY','BETWEEN_TURNS'].includes(g.state))return g.next?.player===me;
    return ['TURN_ACTIVE','TURN_PAUSED'].includes(g.state)&&g.turn?.player===me;
  });
  nextOffline=computed(()=>this.room()?.players.find(p=>p.id===this.game()?.next?.player)?.connected===false);
  playing=computed(()=>['TURN_ACTIVE','TURN_PAUSED'].includes(this.game()?.state??''));
  // Live rounds use the slim header so the card and controls fit on a phone.
  compact=computed(()=>this.playing()||['ROUND_ACTIVE','WORD_ACTIVE'].includes(this.game()?.state??''));
  canFinishSpy=computed(()=>this.admin()&&this.connected()&&this.game()?.config.game_type==='spy'&&['READY','ROUND_ACTIVE','ROUND_SUMMARY'].includes(this.game()?.state??''));
  canFinishGame=computed(()=>{const g=this.game();return this.admin()&&this.connected()&&!!g?.next&&['READY','BETWEEN_TURNS'].includes(g.state);});
  teams:Team[]=['yellow','red'];
  categories=['General','Animals','Food','Travel','Movies','Sports','Science','Music','Everyday life'];
  difficulties=['Easy','Medium','Hard','Mixed'];
  config:Config={game_type:'taboo',allowed_letter:'P',rounds:5,duration:60,category:'General',difficulty:'Medium',language:'pl',mode:'team'};
  category='General'; customCategory='';
  revolverLocked=signal(false);
  revolverPending=signal<{wordId:string;outcome:'correct'|'skip'}|null>(null);
  private revolverPendingTimer?:ReturnType<typeof setTimeout>;
  private revolverLockTimer?:ReturnType<typeof setTimeout>;
  spyLocked=signal(false);
  private spyLockTimer?:ReturnType<typeof setTimeout>;
  joinId=new URLSearchParams(location.search).get('room')??'';
  page:'landing'|'create'|'join'=this.joinId?'join':'landing';
  nickname=''; password=''; team:Team|'neutral'='yellow';
  newPassword=''; showSetup=false; showOrder=false;
  roomTab:RoomTab='main';
  roomSettingsOpen=false;
  shareOpen=false;
  shareQrError=false;
  private shareTrigger='room-share-button';
  step=0; stepDir:'fwd'|'back'='fwd'; openPlayer:string|null=null;
  inviteCopied=signal(false);
  inviteOrigin=signal(location.origin);
  readonly games:GameOption[]=[
    {id:'taboo',name:'Taboo',available:true},
    {id:'letter',name:'Gra na P',available:true},
    {id:'spy',name:'Szpieg',available:true},
    {id:'revolver',name:'Rewolwer',available:true},
    {id:'ten_seconds',name:'10 sekund',available:true}
  ];
  readonly wheelSectors=Array.from({length:this.games.length*3},(_,index)=>this.makeWheelSector(index));
  selectedGame:GameChoice='taboo';
  drawnGame=signal<GameOption|null>(null);
  spinning=signal(false);
  landedSector=signal<number|null>(null);
  wheelAngle=0;
  spinDuration=4200;
  private spinTimer?:ReturnType<typeof setTimeout>;
  pending=signal<{cardId:string;outcome:string}|null>(null);
  private pendingTimer?:ReturnType<typeof setTimeout>;
  private ws?:WebSocket;
  private refresh?:ReturnType<typeof setInterval>;
  private reconnect?:ReturnType<typeof setTimeout>;
  private destroyed=false;
  ngOnInit(){
    this.refresh=setInterval(()=>this.now.set(Date.now()/1000),200);
    fetch('/api/options').then(r=>{if(!r.ok)throw Error();return r.json();}).then(o=>{this.categories=o.categories;this.difficulties=o.difficulties;this.config=o.defaults;if(o.inviteOrigin)this.inviteOrigin.set(o.inviteOrigin);}).catch(()=>{});
    try{
      const cached=JSON.parse(sessionStorage.getItem('party-session')??'null') as Session|null;
      if(cached && (!this.joinId || this.joinId===cached.roomId)){this.session.set(cached);this.connect();}
    }catch{sessionStorage.removeItem('party-session');}
  }
  ngOnDestroy(){this.destroyed=true;clearTimeout(this.tenTargetTimer);clearTimeout(this.reviewLockTimer);clearInterval(this.refresh);clearTimeout(this.pendingTimer);clearTimeout(this.spyLockTimer);clearTimeout(this.revolverLockTimer);clearTimeout(this.revolverPendingTimer);clearTimeout(this.reconnect);clearTimeout(this.spinTimer);this.ws?.close();}
  async enter(){
    this.error.set('');this.busy.set(true);
    try{
      const url=this.page==='create'?'/api/rooms':'/api/rooms/'+encodeURIComponent(this.joinId.trim())+'/join';
      const response=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({nickname:this.nickname,password:this.password,team:this.team})});
      const data=await response.json();
      if(!response.ok) throw Error(typeof data.detail==='string'?data.detail:'Sprawdź dane formularza.');
      this.session.set(data);sessionStorage.setItem('party-session',JSON.stringify(data));
      this.password='';this.connect();
    }catch(e){this.error.set(e instanceof Error?e.message:'Nie udało się połączyć.');}
    finally{this.busy.set(false);}
  }
  connect(){
    const s=this.session();if(!s||this.destroyed)return;
    const ws=new WebSocket((location.protocol==='https:'?'wss:':'ws:')+'//'+location.host+'/ws/'+s.roomId);
    this.ws=ws;
    ws.onopen=()=>ws.send(JSON.stringify({token:s.token}));
    ws.onmessage=event=>{
      if(this.ws!==ws)return;
      const msg=JSON.parse(event.data);
      if(msg.type==='state'){
        this.offset=msg.room.serverTime-Date.now()/1000;this.now.set(Date.now()/1000);
        const previousGameId=this.room()?.game?.id;
        const stage=this.gameStage(msg.room.game);
        // Bring everyone back when play moves on: it may be their turn or a new secret card.
        if(stage&&stage!==this.gameStage(this.game())&&this.roomTab!=='main'){this.roomTab='main';scrollTo(0,0);}
        const oldWord=this.game()?.word,newWord=msg.room.game?.word;
        if(oldWord?.id!==newWord?.id||oldWord?.speaker!==newWord?.speaker||oldWord?.history?.length!==newWord?.history?.length){this.revolverDraft='';this.revolverTextError.set('');}
        if(msg.room.game?.id!==previousGameId||msg.room.game?.revision!==this.revolverSending())this.revolverSending.set(null);
        if(!newWord?.aiPending)this.aiSince.set(null);else if(!oldWord?.aiPending||this.aiSince()===null)this.aiSince.set(Date.now()/1000);
        const oldGame=this.game(),newGame=msg.room.game;
        if(newGame?.config.game_type==='ten_seconds'&&newGame.state==='TURN_REVIEW'&&oldGame?.state==='TURN_ACTIVE'){
          this.reviewLocked.set(true);clearTimeout(this.reviewLockTimer);this.reviewLockTimer=setTimeout(()=>this.reviewLocked.set(false),500);
        }
        const phaseChanged=oldGame?.turn?.id!==newGame?.turn?.id||oldGame?.state!==newGame?.state;
        this.room.set(msg.room);this.connected.set(true);
        if(phaseChanged||this.tenTarget()===this.serverTurnPoints())this.clearTenTarget();
        if(msg.room.game?.id!==previousGameId||msg.room.admin!==msg.room.me)this.closeRoomSettings();
        if(this.pending()&&msg.room.game?.turn?.cardId!==this.pending()?.cardId)this.clearPending();
        if(this.revolverPending()&&msg.room.game?.word?.id!==this.revolverPending()?.wordId)this.clearRevolverPending();
      }else if(msg.type==='error'){
        this.clearPending();this.clearRevolverPending();this.clearTenTarget();
        const message=String(msg.message).startsWith('Stale')?'Gra poszła już dalej. Sprawdź, czyja jest kolej.':msg.message;
        // An utterance is refused next to its field, not at the top of the page.
        if(this.revolverSending()!==null){this.revolverSending.set(null);this.revolverTextError.set(message);}else this.error.set(message);
      }
      else if(msg.type==='closed'){this.reset(msg.message);}
    };
    ws.onclose=()=>{
      if(this.ws!==ws)return;
      this.connected.set(false);this.revolverSending.set(null);this.clearTenTarget();
      if(this.session()&&!this.destroyed)this.reconnect=setTimeout(()=>this.connect(),1200);
    };
  }
  // Identifies the current step of play. Scores, players and pauses do not change it.
  private gameStage(g:Game|null){
    if(!g||g.state==='TURN_PAUSED')return '';
    const between=['READY','BETWEEN_TURNS'].includes(g.state);
    return [g.id,g.state,between?g.next?.id+':'+g.next?.player:g.turn?.id,g.roundId,g.word?.id].join('|');
  }
  reset(message=''){
    const ws=this.ws;this.ws=undefined;ws?.close();clearTimeout(this.reconnect);
    this.room.set(null);this.session.set(null);this.connected.set(false);
    sessionStorage.removeItem('party-session');this.page='landing';this.showSetup=false;this.roomTab='main';this.closeRoomSettings();this.error.set(message);
    this.closeShare();this.changeGame('taboo');
  }
  send(action:string, fields:Record<string,unknown>={}){
    this.error.set('');
    if(this.ws?.readyState!==WebSocket.OPEN||!this.connected()){this.error.set('Brak połączenia.');return;}
    this.ws.send(JSON.stringify({action,...fields}));
  }
  startTurn(contextKey:string){
    const g=this.game(),r=this.room();
    if(!g||!r||!['READY','BETWEEN_TURNS'].includes(g.state)||!g.cardsRemaining||!this.connected()||this.roomTab!=='main')return;
    if(!this.admin()&&g.next?.player!==r.me)return;
    if(contextKey!==g.id+':'+g.next?.id+':'+g.next?.player)return;
    this.send('start',{turnId:g.next?.id});
  }
  selectRoomTab(tab:RoomTab){this.roomTab=tab;this.closeRoomSettings();this.closeShare();}
  onRoomTabKey(event:KeyboardEvent){
    const tabs:RoomTab[]=['main','players','results'];
    let tab:RoomTab;
    if(event.key==='ArrowRight'||event.key==='ArrowLeft')tab=tabs[(tabs.indexOf(this.roomTab)+(event.key==='ArrowRight'?1:-1)+tabs.length)%tabs.length];
    else if(event.key==='Home')tab='main';
    else if(event.key==='End')tab='results';
    else return;
    event.preventDefault();this.selectRoomTab(tab);document.getElementById('room-'+tab+'-tab')?.focus();
  }
  closeRoomSettings(focus=false){
    const wasOpen=this.roomSettingsOpen;this.roomSettingsOpen=false;this.newPassword='';
    if(focus&&wasOpen)document.getElementById('room-settings-button')?.focus();
  }
  toggleRoomSettings(){this.closeShare();this.roomSettingsOpen=!this.roomSettingsOpen;this.newPassword='';}
  toggleShare(){this.closeRoomSettings();this.shareTrigger='room-share-button';this.shareOpen=!this.shareOpen;this.shareQrError=false;}
  openShareFromLobby(event:MouseEvent){
    // The outside-click handler would otherwise close the popover this click opens.
    event.stopPropagation();
    this.closeRoomSettings();this.shareTrigger='lobby-invite-button';this.shareOpen=true;this.shareQrError=false;
    setTimeout(()=>document.getElementById('room-share-copy')?.focus());
  }
  closeShare(focus=false){
    const wasOpen=this.shareOpen;this.shareOpen=false;
    if(focus&&wasOpen)document.getElementById(this.shareTrigger)?.focus();
  }
  closeRoomPopovers(){this.closeRoomSettings(true);this.closeShare(true);}
  dismissRoomPopovers(event:MouseEvent){
    if(this.roomSettingsOpen&&(!(event.target instanceof Element)||!event.target.closest('.room-settings')))this.closeRoomSettings();
    if(this.shareOpen&&(!(event.target instanceof Element)||!event.target.closest('.room-share')))this.closeShare();
  }
  setup(){
    if(!this.chosenGame()?.available||this.spinning()||!this.configValid())return;
    this.config.allowed_letter=this.config.game_type==='letter'?this.normalizedLetter():'P';
    if(this.config.game_type==='ten_seconds')this.config.mode='team';
    this.send('setup',{config:{...this.config,category:this.category==='custom'?this.customCategory.trim():this.category}});
    this.showSetup=false;
  }
  openSetup(){if(!this.chosenGame()?.available||this.spinning())return;const next=this.chosenGame()!.id;if(next!==this.config.game_type){if(next==='ten_seconds')this.config.duration=10;else if(this.config.game_type==='ten_seconds')this.config.duration=60;}this.config.game_type=next;this.config.allowed_letter??='P';this.config.word_count??=20;this.config.max_attempts??=5;this.config.ai_team??=null;this.config.yellow_spies??=1;this.config.red_spies??=1;this.config.admin_playing??=this.room()?.players.find(p=>p.id===this.room()?.me)?.team!=='neutral';this.selectRoomTab('main');this.step=0;this.stepDir='fwd';this.showSetup=true;}
  chosenGame(){return this.selectedGame==='random'?this.drawnGame():this.games.find(g=>g.id===this.selectedGame)??null;}
  changeGame(choice:GameChoice){clearTimeout(this.spinTimer);this.spinning.set(false);this.selectedGame=choice;this.drawnGame.set(null);this.landedSector.set(null);}
  private makeWheelSector(index:number){
    const size=360/(this.games.length*3),angle=index*size+size/2;
    const point=(degrees:number)=>{const radians=(degrees-90)*Math.PI/180;return `${(160+146*Math.cos(radians)).toFixed(3)},${(160+146*Math.sin(radians)).toFixed(3)}`;};
    return {index,game:this.games[index%this.games.length],angle,
      path:`M160,160 L${point(index*size)} A146,146 0 0,1 ${point((index+1)*size)} Z`,
      labelTransform:`translate(160,160) rotate(${angle-90}) translate(99,0)${angle>180?' rotate(180)':''}`};
  }
  spinGame(){
    if(this.spinning()||!this.admin()||this.selectedGame!=='random')return;
    const sector=this.wheelSectors[Math.floor(Math.random()*this.wheelSectors.length)];
    this.drawnGame.set(null);this.landedSector.set(null);this.spinning.set(true);
    this.spinDuration=matchMedia('(prefers-reduced-motion: reduce)').matches?0:4200;
    // Align the selected sector's center with the fixed pointer at 12 o'clock.
    const target=(360-sector.angle)%360;
    this.wheelAngle=Math.floor(this.wheelAngle/360)*360+1800+target;
    this.spinTimer=setTimeout(()=>{this.drawnGame.set(sector.game);this.landedSector.set(sector.index);this.spinning.set(false);},this.spinDuration);
  }
  go(d:number){this.stepDir=d>0?'fwd':'back';this.step=Math.min(2,Math.max(0,this.step+d));}
  stepValid(){
    if(this.step===0&&this.config.game_type==='revolver')return !this.revolverProblem();
    if(this.step===0)return this.turnConfigValid()&&this.letterValid();
    if(this.step===1)return this.categoryValid();
    return true;
  }
  turnConfigValid(){const c=this.config;return Number.isInteger(c.rounds)&&c.rounds>=1&&c.rounds<=20&&Number.isInteger(c.duration)&&c.duration>=5&&c.duration<=300;}
  categoryValid(){return this.category!=='custom'||!!this.customCategory.trim();}
  configValid(){if(this.config.game_type==='revolver')return !this.revolverProblem()&&this.categoryValid();if(this.config.game_type==='spy')return this.spyConfigValid();return this.turnConfigValid()&&this.categoryValid()&&this.letterValid();}
  normalizedLetter(){return (this.config.allowed_letter??'').trim().normalize('NFC').toUpperCase();}
  letterValid(){return this.config.game_type!=='letter'||/^[A-ZĄĆĘŁŃÓŚŹŻ]$/.test(this.normalizedLetter());}
  categoryLabel(value:string){return ({General:'Ogólne',Animals:'Zwierzęta',Food:'Jedzenie',Travel:'Podróże',Movies:'Filmy',Sports:'Sport',Science:'Nauka',Music:'Muzyka','Everyday life':'Życie codzienne'} as Record<string,string>)[value]??value;}
  difficultyLabel(value:string){return ({Easy:'Łatwy',Medium:'Średni',Hard:'Trudny',Mixed:'Mieszany'} as Record<string,string>)[value]??value;}
  outcomeLabel(value:string){return ({correct:'Zgadnięte',skip:'Pominięte',violation:'Naruszenie',unresolved:'Nierozstrzygnięte',corrected:'Skorygowane',counted:'Zaliczone odpowiedzi'} as Record<string,string>)[value]??'Nieznany wynik';}
  gameName(config:Config){return config.game_type==='ten_seconds'?'10 sekund':config.game_type==='revolver'?'Rewolwer':config.game_type==='spy'?'Szpieg':config.game_type==='letter'?'Gra na P':'Taboo';}
  myTeam(){return this.room()?.players.find(p=>p.id===this.room()?.me)?.team??'neutral';}
  participantCount(team:Team){return this.room()?.players.filter(p=>p.team===team&&!p.waiting&&(this.config.admin_playing||p.id!==this.room()?.admin)).length??0;}
  // Names the first thing to fix, or returns an empty string when the setup is valid.
  spyProblem(){
    const c=this.config,count={yellow:this.participantCount('yellow'),red:this.participantCount('red')},total=count.yellow+count.red;
    const host=this.room()?.players.find(p=>p.id===this.room()?.admin);
    if(!Number.isInteger(c.rounds)||c.rounds<1||c.rounds>20)return 'Ustaw od 1 do 20 rund.';
    if(c.admin_playing&&host?.team==='neutral')return 'Aby grać, przejdź do drużyny w zakładce Gracze albo wybierz „Tylko prowadzę”.';
    if(total<4)return `Potrzeba co najmniej 4 graczy. Teraz: ${total}.`;
    if(total>20)return `Może grać najwyżej 20 osób. Teraz: ${total}.`;
    for(const [team,spies] of [['yellow',c.yellow_spies??0],['red',c.red_spies??0]] as [Team,number][]){
      if(!count[team])return `${this.label(team)} nie mają żadnego gracza.`;
      if(spies>=count[team])return `${this.label(team)}: szpiegów może być najwyżej ${count[team]-1}, bo potrzebny jest też zwykły gracz.`;
    }
    if(!c.yellow_spies&&!c.red_spies)return 'Wybierz co najmniej jednego szpiega.';
    return '';
  }
  revolverProblem(){
    const c=this.config, words=c.word_count??0, attempts=c.max_attempts??0;
    if(!Number.isInteger(words)||words<1||words>100)return 'Ustaw od 1 do 100 haseł.';
    if(!Number.isInteger(attempts)||attempts<1||attempts>20)return 'Ustaw od 1 do 20 prób na drużynę.';
    if(c.admin_playing&&this.room()?.players.find(p=>p.id===this.room()?.admin)?.team==='neutral')return 'Wybierz drużynę w zakładce Gracze albo „Tylko prowadzę”.';
    const total=this.teams.reduce((sum,t)=>sum+this.revolverCount(t),0);
    if(total>20)return 'Może grać najwyżej 20 graczy, wliczając AI.';
    for(const t of this.teams)if(this.revolverCount(t)<2)return `${this.label(t)} potrzebują co najmniej 2 aktywnych graczy. Teraz: ${this.revolverCount(t)}.`;
    return '';
  }
  revolverCount(team:Team){return this.participantCount(team)+(this.config.ai_team===team?1:0);}
  revolverSpeakerIsBot(){return !!this.room()?.players.find(p=>p.id===this.game()?.word?.speaker)?.bot;}
  canWriteRevolver(){const w=this.game()?.word;return !!w?.speaker&&!this.revolverSpeakerIsBot()&&(this.admin()||this.room()?.me===w.speaker);}
  // With AI the turn belongs to whoever speaks now; otherwise both partners play it aloud.
  myRevolverTurn(){
    const g=this.game(),w=g?.word,me=this.room()?.me;if(!g||!w)return false;
    return g.bot?w.speaker===me:g.role==='guesser'?w.guessers[w.team]===me:w.clueGiver===me;
  }
  revolverTurnTitle(){
    const g=this.game(),w=g?.word;if(!g||!w)return '';
    if(g.bot&&!w.speaker)return this.admin()?'Oceń odpowiedź':'Prowadzący ocenia odpowiedź';
    if(this.myRevolverTurn())return g.role==='guesser'?'Twoja kolej na odpowiedź!':'Twoja kolej na podpowiedź!';
    return 'Kolej drużyny: '+this.label(w.team);
  }
  // One row per attempt, newest first, so the latest words need no scrolling.
  revolverRows(){
    const rows:{n:number;team:Team;from:string;clue:string;to?:string;guess?:string}[]=[];
    for(const entry of this.game()?.word?.history??[]){
      const last=rows[rows.length-1];
      if(entry.kind==='guess'&&last)Object.assign(last,{to:entry.player,guess:entry.text});
      else rows.push({n:rows.length,team:entry.team,from:entry.player,clue:entry.text});
    }
    return rows.reverse();
  }
  lastRevolverEntry(){const h=this.game()?.word?.history;return h?.[h.length-1];}
  revolverDraftProblem(){
    const text=this.revolverDraft.trim();
    if(!text||this.game()?.word?.speechKind!=='clue')return '';
    if(/\s/.test(text))return 'Wpisz tylko jedno słowo.';
    return /\p{L}/u.test(text)?'':'Podpowiedź musi zawierać litery.';
  }
  submitRevolverText(){
    const g=this.game(),w=g?.word;if(!g||!w||!this.connected()||!this.canWriteRevolver()||this.revolverSending()!==null||!this.revolverDraft.trim()||this.revolverDraftProblem())return;
    this.revolverTextError.set('');this.revolverSending.set(g.revision??0);
    this.send('revolverText',{gameId:g.id,revision:g.revision,wordId:w.id,text:this.revolverDraft});
  }
  revolverAction(action:string,fields:Record<string,unknown>={}){
    const g=this.game();if(!g||!this.admin()||!this.connected()||this.revolverLocked())return;
    this.revolverLocked.set(true);this.revolverLockTimer=setTimeout(()=>this.revolverLocked.set(false),600);
    const outcome=action==='revolverCorrect'?'correct':action==='revolverSkip'?'skip':null;
    if(outcome&&g.word){
      this.revolverPending.set({wordId:g.word.id,outcome});
      clearTimeout(this.revolverPendingTimer);this.revolverPendingTimer=setTimeout(()=>this.clearRevolverPending(),3000);
    }
    if(outcome==='correct'||action==='revolverWrong')navigator.vibrate?.(outcome==='correct'?12:8);
    this.send(action,{...fields,gameId:g.id,revision:g.revision});
  }
  clearRevolverPending(){clearTimeout(this.revolverPendingTimer);this.revolverPending.set(null);}
  ruleFor(id:string,mode?:string){
    const rule=RULES[id as GameId]??RULES.taboo;
    if(id!=='taboo'&&id!=='letter')return rule;
    return {...rule,points:[...rule.points,...GUESSING_RULES[mode==='all'?'all':mode==='team'?'team':'choice']]};
  }
  revolverFields(){
    const field=(key:'word_count'|'max_attempts',label:string,hint:string,max:number,fallback:number)=>{
      const value=this.config[key]??fallback,clamp=(next:number)=>Math.min(max,Math.max(1,next));
      return {key,label,hint,value,min:1,max,less:clamp(value-1),more:clamp(value+1)};
    };
    return [field('word_count','Liczba haseł','Od 1 do 100.',100,20),field('max_attempts','Próby na drużynę','Przy każdym haśle.',20,5)];
  }
  revolverFinish(){if(confirm('Zakończyć grę? Zdobyte punkty zostaną zachowane.'))this.revolverAction('revolverFinish');}
  spyConfigValid(){return !this.spyProblem();}
  spyFields(){return [
    {key:'rounds' as const,label:'Liczba rund',hint:'Każda runda to inna lokalizacja i nowe role.',min:1,max:20},
    ...this.teams.map(team=>({key:team==='yellow'?'yellow_spies' as const:'red_spies' as const,label:`Szpiedzy · ${this.label(team)}`,
      hint:`Gracze: ${this.participantCount(team)}`,min:0,max:Math.max(0,this.participantCount(team)-1)}))
  ];}
  spyStep(key:'rounds'|'yellow_spies'|'red_spies',value:number){this.config[key]=value;}
  spyAction(action:string,fields:Record<string,unknown>={}){
    const g=this.game();if(!g||!this.admin()||!this.connected())return;
    this.send(action,{...fields,gameId:g.id,roundId:g.roundId??null});
  }
  spyScore(team:Team,delta:number){
    // A double tap must not award the points twice.
    if(this.spyLocked())return;
    this.spyLocked.set(true);this.spyLockTimer=setTimeout(()=>this.spyLocked.set(false),600);
    navigator.vibrate?.(delta>0?12:8);
    this.spyAction('spyScore',{team,delta});
  }
  spyFinish(){
    const g=this.game();if(!g||!this.canFinishSpy())return;
    const active=g.state==='ROUND_ACTIVE';
    if(confirm(`Zakończyć grę przed czasem?\n\n${active?'Bieżąca runda skończy się teraz, a lokalizacja i role zostaną ujawnione. ':''}Zdobyte punkty zostaną zachowane.`)){this.closeRoomSettings();this.spyAction('spyFinish');}
  }
  spyEnd(){if(confirm('Zakończyć rundę i ujawnić lokalizację oraz role wszystkich graczy?'))this.spyAction('spyEnd');}
  moves(p:Player):(Team|'neutral')[]{return (['yellow','red','neutral'] as const).filter(t=>t!==p.team&&(t!=='neutral'||p.id===this.room()?.admin));}
  name(id:string){return this.room()?.players.find(p=>p.id===id)?.nickname??'Gracz';}
  label(team:string){return team==='yellow'?'Żółci':team==='red'?'Czerwoni':'Prowadzący';}
  players(team:string){return this.room()?.players.filter(p=>p.team===team)??[];}
  invite(){const url=new URL(this.inviteOrigin());url.searchParams.set('room',this.room()?.id??'');return url.toString();}
  inviteQr(){return '/api/invite-qr?url='+encodeURIComponent(this.invite());}
  async copyInvite(){
    try{if(navigator.clipboard)await navigator.clipboard.writeText(this.invite());else{const el=document.createElement('textarea');el.value=this.invite();document.body.appendChild(el);el.select();if(!document.execCommand('copy'))throw Error();el.remove();}this.inviteCopied.set(true);setTimeout(()=>this.inviteCopied.set(false),1800);}catch{this.error.set('Skopiuj link ręcznie.');}
  }
  canSwipe(){
    const g=this.game();
    return !!g&&['taboo','letter'].includes(g.config.game_type??'taboo')&&g.config.mode==='team'
      &&g.state==='TURN_ACTIVE'&&!!g.turn?.cardId&&(this.active()||this.admin())
      &&this.connected()&&!this.pending()&&this.roomTab==='main'&&this.remaining()>0;
  }
  swipeContext(){const g=this.game();return [g?.id,g?.turn?.id,g?.turn?.cardId].join(':');}
  swipeResolve(event:CardSwipe){
    if(this.canSwipe()&&event.context===this.swipeContext())this.resolve(event.outcome);
  }
  resolve(outcome:string,team?:Team){
    const t=this.game()?.turn;if(!t?.cardId||this.pending()||!this.connected())return;
    this.pending.set({cardId:t.cardId,outcome});
    navigator.vibrate?.(outcome==='correct'?12:outcome==='violation'?[20,40,20]:8);
    this.send('resolve',{turnId:t.id,cardId:t.cardId,outcome,team});
    clearTimeout(this.pendingTimer);this.pendingTimer=setTimeout(()=>this.clearPending(),3000);
  }
  clearPending(){clearTimeout(this.pendingTimer);this.pending.set(null);}
  private serverTurnPoints(){const t=this.game()?.turn;return t?.scores?.[t.team]??0;}
  turnPoints(){return this.tenTarget()??this.serverTurnPoints();}
  private clearTenTarget(){clearTimeout(this.tenTargetTimer);this.tenTarget.set(null);}
  tenScore(delta:number){
    const g=this.game();if(!g?.turn||!this.admin()||!this.connected())return;
    if(g.state==='TURN_ACTIVE'&&(delta!==1||this.remaining()===0))return;
    if(this.reviewLocked()||this.turnPoints()+delta<0)return;
    const actionId=Array.from(crypto.getRandomValues(new Uint32Array(4)),n=>n.toString(16)).join('-');
    this.send('tenScore',{gameId:g.id,turnId:g.turn.id,state:g.state,actionId,delta});
    this.tenTarget.set(this.turnPoints()+delta);
    clearTimeout(this.tenTargetTimer);this.tenTargetTimer=setTimeout(()=>this.clearTenTarget(),3000);
    navigator.vibrate?.(12);
  }
  correct(a:Attempt,points:number,team:Team){this.send('correct',{turnId:this.game()?.turn?.id,cardId:a.card.id,points,team});}
  num(value:number){return String(value).replace('-','−');}
  signed(value:number){return (value>0?'+':'')+this.num(value);}
  winner(s:Record<Team,number>){return s.yellow===s.red?'Remis':this.label(s.yellow>s.red?'yellow':'red')+' wygrywają';}
  preview(){if(this.game()?.preview||confirm("Podgląd zdradzi hasła przed rozpoczęciem gry. Kontynuować?"))this.send("preview");}
  finishGame(){
    const g=this.game();
    if(!this.canFinishGame()||!g?.next)return;
    const message=`Zakończyć grę i wrócić do lobby?\n\n${this.gameName(g.config)}\nŻółci: ${this.num(g.scores.yellow)} · Czerwoni: ${this.num(g.scores.red)}\n${this.winner(g.scores)}\nRozegrane tury: ${g.index} z ${g.plan.length}\n\nZapiszemy podsumowanie w Wynikach. Dotychczasowe punkty pozostaną w wyniku pokoju. Pozostałe tury nie zostaną rozegrane.`;
    if(confirm(message)){this.closeRoomSettings();this.send('finishGame',{gameId:g.id,turnId:g.next.id});}
  }
  close(){if(confirm('Zakończyć pokój? Wszystkie dane zostaną bezpowrotnie usunięte.'))this.send('close');}
  remove(p:Player){if(confirm('Usunąć '+p.nickname+'?'))this.send('remove',{player:p.id});}
  transfer(p:Player){if(confirm('Przekazać rolę administratora: '+p.nickname+'?'))this.send('transfer',{player:p.id});}
  future(){const g=this.game();return g?g.plan.slice(g.index+(g.turn?1:0)):[];}
  move(i:number,dir:number){
    const slots=this.future();const other=i+dir*2;if(other<0||other>=slots.length)return;
    const ids=slots.map(s=>s.player);[ids[i],ids[other]]=[ids[other],ids[i]];this.send('reorder',{players:ids});
  }
}
bootstrapApplication(App).catch(console.error);
