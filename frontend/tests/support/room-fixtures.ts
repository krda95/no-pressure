import { test as base, expect, type Page, type WebSocketRoute } from '@playwright/test';
import type { Config, Game, GameId, Room, ServerMessage } from '../../src/core/models';

export const test = base.extend({
  page: async ({ page }, use) => {
    const errors: string[] = [];
    page.on('pageerror', (error) => errors.push(error.message));
    await use(page);
    expect(errors, 'The browser must not raise unhandled JavaScript errors').toEqual([]);
  },
});
export { expect };

export function config(game_type: GameId = 'taboo'): Config {
  return {
    game_type,
    rounds: 3,
    duration: game_type === 'ten_seconds' ? 10 : 60,
    category: 'General',
    difficulty: 'Medium',
    language: 'pl',
    mode: 'team',
    allowed_letter: 'P',
    word_count: 20,
    max_attempts: 5,
    spy_count: 1,
    admin_playing: false,
  };
}

export function room(gameType: GameId | null = null, state = 'READY', me = 'host'): Room {
  const players: Room['players'] = [
    { id: 'host', nickname: 'Prowadzący', team: 'neutral', connected: true, waiting: false },
    { id: 'y1', nickname: 'Ania', team: 'yellow', connected: true, waiting: false },
    { id: 'y2', nickname: 'Bartek', team: 'yellow', connected: true, waiting: false },
    { id: 'r1', nickname: 'Ola', team: 'red', connected: true, waiting: false },
    { id: 'r2', nickname: 'Jan', team: 'red', connected: true, waiting: false },
  ];
  const slot = {
    id: 'turn-1',
    player: 'y1',
    playerName: 'Ania',
    team: 'yellow' as const,
    round: 1,
  };
  const card = { id: 'card-1', word: 'Pingwin', forbidden_words: ['Ptak', 'Lód', 'Antarktyda'] };
  const game: Game | null = gameType
    ? {
        id: 'game-1',
        config: config(gameType),
        state,
        plan: [slot],
        index: 0,
        error: null,
        refilling: false,
        cardsRemaining: 6,
        scores: { yellow: 3, red: 1 },
        next: slot,
        turn: state.startsWith('TURN_')
          ? {
              ...slot,
              remaining: 10,
              deadline: null,
              waiting: false,
              adminRevealed: false,
              scores: { yellow: 3, red: 0 },
              ...(state === 'TURN_REVIEW'
                ? {
                    attempts: [
                      { card, points: 3, team: 'yellow', outcome: 'counted', corrections: [] },
                    ],
                  }
                : { card, cardId: card.id }),
            }
          : null,
      }
    : null;
  if (game && gameType === 'spy')
    Object.assign(game, {
      roundNumber: 1,
      roundId: 'round-1',
      participation: 'active',
      privateCard: { role: 'regular', location: 'Biblioteka' },
      participants: players
        .filter((player) => player.team !== 'neutral')
        .map((player) => ({ ...player, eliminated: false })),
      questions: ['Czy bywasz tutaj często?'],
      questioner: 'y1',
      questionId: 'question-1',
    });
  if (game && gameType === 'revolver')
    Object.assign(game, {
      revision: 4,
      role: 'clue',
      word: {
        id: 'word-1',
        team: 'yellow',
        guessers: { yellow: 'y1', red: 'r1' },
        clueGiver: 'y2',
        remaining: { yellow: 5, red: 5 },
        card,
        speaker: 'y2',
        speechKind: 'clue',
        history: [],
      },
    });
  return {
    id: '123456',
    me,
    admin: 'host',
    players,
    scores: { yellow: 3, red: 1 },
    games: [],
    game,
    serverTime: 0,
  };
}

export async function connectRoom(page: Page, initial: Room, restore = true) {
  let socket: WebSocketRoute;
  let current = initial;
  const messages: Record<string, unknown>[] = [];
  await page.route('**/api/options', (route) =>
    route.fulfill({
      json: {
        categories: ['General', 'Animals'],
        difficulties: ['Easy', 'Medium'],
        defaults: config(),
        inviteOrigin: 'http://192.168.1.10:8080',
      },
    }),
  );
  await page.route('**/api/invite-qr?*', (route) =>
    route.fulfill({
      contentType: 'image/svg+xml',
      body: '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240"/>',
    }),
  );
  await page.routeWebSocket('**/ws/**', (route) => {
    socket = route;
    route.onMessage((raw) => {
      const message = JSON.parse(String(raw));
      if (message.token) push(current);
      else messages.push(message);
    });
  });
  if (restore)
    await page.addInitScript(() => {
      sessionStorage.setItem(
        'party-session',
        JSON.stringify({ roomId: '123456', token: 'test-token' }),
      );
    });
  function send(message: ServerMessage) {
    socket.send(JSON.stringify(message));
  }
  function push(next: Room) {
    current = structuredClone(next);
    send({ type: 'state', room: { ...current, serverTime: Date.now() / 1000 } });
  }
  return { messages, push, send, close: () => socket.close() };
}

export async function openRoom(page: Page, initial: Room) {
  const connection = await connectRoom(page, initial);
  await page.goto('/');
  await expect(page.getByRole('tab', { name: 'Gracze', exact: true })).toBeVisible();
  return connection;
}
