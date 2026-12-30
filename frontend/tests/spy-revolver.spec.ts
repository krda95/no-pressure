import { test, expect, room, openRoom } from './support/room-fixtures';

test('spy keeps the location outside the DOM until the private card is held', async ({ page }) => {
  const snapshot = room('spy', 'ROUND_ACTIVE', 'y1');
  const connection = await openRoom(page, snapshot);
  const card = page.locator('app-secret-card button');
  await expect(page.getByText('Biblioteka', { exact: true })).toHaveCount(0);
  await card.focus();
  await page.keyboard.down('Space');
  await expect(page.getByText('Biblioteka', { exact: true })).toBeVisible();
  await page.keyboard.up('Space');
  await expect(page.getByText('Biblioteka', { exact: true })).toHaveCount(0);
  await page.keyboard.down('Space');
  snapshot.game!.roundId = 'round-2';
  snapshot.game!.privateCard!.location = 'Lotnisko';
  connection.push(snapshot);
  await expect(page.getByText('Lotnisko', { exact: true })).toHaveCount(0);
  await page.keyboard.up('Space');
});

test('spy scores once per tap, sends round context and supports undo', async ({ page }) => {
  await page.clock.install();
  const snapshot = room('spy', 'ROUND_ACTIVE');
  const connection = await openRoom(page, snapshot);
  await page.getByRole('button', { name: 'Żółci +2', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Czerwoni +3', exact: true })).toBeDisabled();
  expect(connection.messages).toEqual([
    { action: 'spyScore', team: 'yellow', delta: 2, gameId: 'game-1', roundId: 'round-1' },
  ]);
  snapshot.game!.lastScore = { team: 'yellow', delta: 2 };
  connection.push(snapshot);
  await page.getByRole('button', { name: 'Cofnij: Żółci +2', exact: true }).click();
  expect(connection.messages.at(-1)).toMatchObject({ action: 'spyUndo', roundId: 'round-1' });
});

test('revolver preserves private cards, validates text and attaches the current revision', async ({
  page,
}) => {
  const snapshot = room('revolver', 'WORD_ACTIVE', 'y2');
  snapshot.game!.bot = {
    id: 'ai',
    nickname: 'AI',
    team: 'red',
    bot: true,
    connected: true,
    waiting: false,
  };
  const connection = await openRoom(page, snapshot);
  await expect(page.getByText('Pingwin', { exact: true })).toHaveCount(0);
  const input = page.locator('#revolver-text');
  await input.fill('dwa slowa');
  await expect(page.getByRole('button', { name: 'Zapisz', exact: true })).toBeDisabled();
  await expect(page.locator('#revolver-text-help')).toHaveText('Wpisz tylko jedno słowo.');
  await input.fill('Antarktyda');
  await page.getByRole('button', { name: 'Zapisz', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Zapisuję…', exact: true })).toBeDisabled();
  expect(connection.messages).toEqual([
    { action: 'revolverText', gameId: 'game-1', revision: 4, wordId: 'word-1', text: 'Antarktyda' },
  ]);
  connection.send({ type: 'error', message: 'Powtórzona podpowiedź.' });
  await expect(page.locator('#revolver-text-help')).toHaveText('Powtórzona podpowiedź.');
  await expect(page.getByRole('button', { name: 'Zapisz', exact: true })).toBeEnabled();
  snapshot.game!.revision = 5;
  snapshot.game!.word!.history = [
    { kind: 'clue', player: 'y2', team: 'yellow', text: 'Antarktyda' },
  ];
  connection.push(snapshot);
  await expect(input).toHaveValue('');
  await expect(page.locator('.revolver-history')).toContainText('Antarktyda');
});

test('revolver actions block double scoring and unlock on the next word', async ({ page }) => {
  const snapshot = room('revolver', 'WORD_ACTIVE');
  snapshot.game!.word!.speaker = null;
  const connection = await openRoom(page, snapshot);
  await page.getByRole('button', { name: '✓ Odgadnięto · Żółci +1', exact: true }).click();
  await expect(
    page.getByRole('button', { name: '✓ Odgadnięto · Żółci +1', exact: true }),
  ).toBeDisabled();
  expect(connection.messages).toEqual([
    { action: 'revolverCorrect', gameId: 'game-1', revision: 4 },
  ]);
  snapshot.game!.word!.id = 'word-2';
  snapshot.game!.revision = 5;
  connection.push(snapshot);
  await expect(page.locator('.revolver-card')).not.toHaveClass(/leave-correct/);
});
