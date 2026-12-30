import { GUESSING_RULES, RULES } from '../shared/rules/game-rules';
import { Config, GameId, Team } from './models';

const CATEGORY_LABELS: Record<string, string> = {
  General: 'Ogólne',
  Animals: 'Zwierzęta',
  Food: 'Jedzenie',
  Travel: 'Podróże',
  Movies: 'Filmy',
  Sports: 'Sport',
  Science: 'Nauka',
  Music: 'Muzyka',
  'Everyday life': 'Życie codzienne',
};
const DIFFICULTY_LABELS: Record<string, string> = {
  Easy: 'Łatwy',
  Medium: 'Średni',
  Hard: 'Trudny',
  Mixed: 'Mieszany',
};
const OUTCOME_LABELS: Record<string, string> = {
  correct: 'Zgadnięte',
  skip: 'Pominięte',
  violation: 'Naruszenie',
  unresolved: 'Nierozstrzygnięte',
  corrected: 'Skorygowane',
  counted: 'Zaliczone odpowiedzi',
};
const GAME_NAMES: Record<GameId, string> = {
  taboo: 'Taboo',
  letter: 'Gra na P',
  spy: 'Szpieg',
  revolver: 'Rewolwer',
  ten_seconds: '10 sekund',
};

function categoryLabel(value: string) {
  return CATEGORY_LABELS[value] ?? value;
}
function difficultyLabel(value: string) {
  return DIFFICULTY_LABELS[value] ?? value;
}
function outcomeLabel(value: string) {
  return OUTCOME_LABELS[value] ?? 'Nieznany wynik';
}
function gameName(config: Config) {
  return GAME_NAMES[config.game_type ?? 'taboo'] ?? 'Taboo';
}

function ruleFor(id: string, mode?: string) {
  const rule = RULES[id as GameId] ?? RULES.taboo;
  if (id !== 'taboo' && id !== 'letter') return rule;
  const guessingMode = mode === 'all' || mode === 'team' ? mode : 'choice';
  return { ...rule, points: [...rule.points, ...GUESSING_RULES[guessingMode]] };
}

function label(team: string) {
  if (team === 'yellow') return 'Żółci';
  if (team === 'red') return 'Czerwoni';
  return 'Prowadzący';
}
function num(value: number) {
  return String(value).replace('-', '−');
}
function signed(value: number) {
  return (value > 0 ? '+' : '') + num(value);
}
function winner(scores: Record<Team, number>) {
  if (scores.yellow === scores.red) return 'Remis';
  return label(scores.yellow > scores.red ? 'yellow' : 'red') + ' wygrywają';
}

export const display = {
  categoryLabel,
  difficultyLabel,
  outcomeLabel,
  gameName,
  ruleFor,
  label,
  num,
  signed,
  winner,
};
