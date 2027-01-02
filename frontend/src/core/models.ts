export type Team = 'yellow' | 'red';
export type RoomTab = 'main' | 'players' | 'results';
export type GameId = 'taboo' | 'letter' | 'spy' | 'revolver' | 'ten_seconds';
export type GameChoice = GameId | 'random';
export interface GameOption {
  id: GameId;
  name: string;
  available: boolean;
}
export interface Player {
  id: string;
  nickname: string;
  team: Team | 'neutral';
  connected: boolean;
  waiting: boolean;
  bot?: boolean;
}
export interface Card {
  id: string;
  word: string;
  forbidden_words?: string[];
}
export interface Attempt {
  card: Card;
  outcome: string;
  points: number;
  team: Team;
  corrections: unknown[];
}
export interface Slot {
  id: string;
  player: string;
  playerName: string;
  team: Team;
  round: number;
}
export interface Turn extends Slot {
  remaining: number;
  deadline: number | null;
  waiting: boolean;
  adminRevealed: boolean;
  scores?: Record<Team, number>;
  card?: Card;
  cardId?: string;
  attempts?: Attempt[];
}
export interface Config {
  ai_team?: Team | null;
  game_type?: GameId;
  word_count?: number;
  max_attempts?: number;
  spy_count?: number;
  admin_playing?: boolean;
  allowed_letter?: string;
  rounds: number;
  duration: number;
  category: string;
  difficulty: string;
  language: string;
  mode: string;
}
export interface SpyPlayer {
  id: string;
  nickname: string;
  team: Team;
  eliminated: boolean;
  role?: 'spy' | 'regular';
}
export interface SpyRound {
  id: string;
  round: number;
  location: string;
  scores: Record<Team, number>;
  players: SpyPlayer[];
}
export interface RevolverWord {
  id: string;
  team: Team;
  guessers: Record<Team, string>;
  clueGiver: string;
  canSkipPlayer?: boolean;
  upcoming?: { team: Team; clueGiver: string } | null;
  remaining: Record<Team, number>;
  card?: Card;
  history?: { kind: 'clue' | 'guess'; player: string; team: Team; text: string }[];
  speaker?: string | null;
  speechKind?: 'clue' | 'guess' | null;
  aiPending?: boolean;
  aiError?: string | null;
  answerReady?: boolean;
}
export interface Summary {
  completedWords?: number;
  spyRounds?: SpyRound[];
  completedRounds?: number;
  id: string;
  config: Config;
  scores: Record<Team, number>;
  turns: Turn[];
  endedEarly?: boolean;
}
export interface Game {
  bot?: Player;
  revision?: number;
  role?: 'guesser' | 'clue' | 'spectator';
  word?: RevolverWord;
  roundNumber?: number;
  roundId?: string | null;
  participation?: 'active' | 'eliminated' | 'spectator';
  privateCard?: { role: 'spy' | 'regular'; location?: string };
  participants?: SpyPlayer[];
  questions?: string[];
  questioner?: string | null;
  questionId?: string;
  revealedRound?: SpyRound;
  lastScore?: { team: Team; delta: number } | null;
  roundSummary?: SpyRound;
  id: string;
  config: Config;
  state: string;
  plan: Slot[];
  index: number;
  error: string | null;
  refilling: boolean;
  cardsRemaining: number;
  scores: Record<Team, number>;
  turn: Turn | null;
  next: Slot | null;
  preview?: Card[];
  summary?: Summary;
}
export interface Room {
  id: string;
  me: string;
  admin: string;
  players: Player[];
  scores: Record<Team, number>;
  games: Summary[];
  game: Game | null;
  serverTime: number;
}
export interface Session {
  roomId: string;
  token: string;
}
export type ServerMessage =
  { type: 'state'; room: Room } | { type: 'error' | 'closed'; message: string };
