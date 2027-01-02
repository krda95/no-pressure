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

for (const me of ['host', 'y1', 'r1']) {
  test(`spy question controls follow the current questioner for ${me}`, async ({ page }) => {
    const snapshot = room('spy', 'ROUND_ACTIVE', me);
    snapshot.game!.config.admin_playing = true;
    if (me === 'r1') delete snapshot.game!.questions;
    const connection = await openRoom(page, snapshot);
    const next = page.getByRole('button', { name: 'Następny pytający', exact: true });
    await expect(page.getByRole('status')).toContainText('Pyta: Ania');
    if (me === 'r1') {
      await expect(next).toHaveCount(0);
      await expect(page.getByText('Proponowane pytania', { exact: false })).toHaveCount(0);
    } else {
      await next.click();
      expect(connection.messages.at(-1)).toEqual({
        action: 'spyQuestion',
        gameId: 'game-1',
        roundId: 'round-1',
        questionId: 'question-1',
      });
    }
    snapshot.game!.questioner = 'r1';
    snapshot.game!.questionId = 'question-2';
    snapshot.game!.questions = me === 'y1' ? undefined : ['Wymień trzy cechy tego miejsca.'];
    connection.push(snapshot);
    if (me === 'y1') await expect(next).toHaveCount(0);
    else {
      await next.click();
      expect(connection.messages.at(-1)).toMatchObject({
        action: 'spyQuestion',
        questionId: 'question-2',
      });
    }
  });
}

test('spy only the organiser asks and admin reveal is explicit and can be hidden', async ({
  page,
}) => {
  const snapshot = room('spy', 'ROUND_ACTIVE');
  snapshot.game!.questioner = null;
  snapshot.game!.participation = 'spectator';
  delete snapshot.game!.privateCard;
  const connection = await openRoom(page, snapshot);
  await expect(page.getByRole('status')).toContainText('Pytania zadaje prowadzący: Prowadzący');
  await expect(page.getByRole('button', { name: 'Następny pytający', exact: true })).toHaveCount(0);
  await expect(
    page.getByRole('heading', { name: 'Runda 1 · Biblioteka', exact: true }),
  ).toHaveCount(0);
  await page.getByRole('button', { name: 'Podejrzyj role i miejsce', exact: true }).click();
  expect(connection.messages.at(-1)).toMatchObject({ action: 'spyReveal', revealed: true });
  snapshot.game!.revealedRound = {
    id: 'round-1',
    round: 1,
    location: 'Biblioteka',
    scores: { yellow: 0, red: 0 },
    players: snapshot.game!.participants!.map((p) => ({
      ...p,
      role: p.id === 'r1' ? 'spy' : 'regular',
    })),
  };
  connection.push(snapshot);
  await expect(
    page.getByRole('heading', { name: 'Runda 1 · Biblioteka', exact: true }),
  ).toBeVisible();
  await page.getByRole('button', { name: 'Ukryj role i miejsce', exact: true }).click();
  expect(connection.messages.at(-1)).toMatchObject({ action: 'spyReveal', revealed: false });
  delete snapshot.game!.revealedRound;
  connection.push(snapshot);
  await expect(
    page.getByRole('heading', { name: 'Runda 1 · Biblioteka', exact: true }),
  ).toHaveCount(0);
});

test('revolver shows distinct partners in the active and upcoming pair', async ({ page }) => {
  const snapshot = room('revolver', 'WORD_ACTIVE');
  snapshot.game!.word!.upcoming = { team: 'red', clueGiver: 'r2' };
  await openRoom(page, snapshot);
  await expect(page.locator('.revolver-turn .turn-in > p').first().locator('b')).toHaveText([
    'Bartek',
    'Ania',
  ]);
  await expect(page.locator('.revolver-next')).toContainText(/Jan.*Ola/);
});

test('spy next questioner ignores a double tap even after the new state arrives', async ({
  page,
}) => {
  await page.clock.install();
  const snapshot = room('spy', 'ROUND_ACTIVE');
  snapshot.game!.config.admin_playing = true;
  const connection = await openRoom(page, snapshot);
  const next = page.getByRole('button', { name: 'Następny pytający', exact: true });
  await next.click();
  snapshot.game!.questioner = 'r1';
  snapshot.game!.questionId = 'question-2';
  connection.push(snapshot);
  await expect(page.getByRole('status')).toContainText('Pyta: Ola');
  await expect(next).toBeDisabled();
  expect(connection.messages).toHaveLength(1);
  await page.clock.runFor(600);
  await expect(next).toBeEnabled();
});

test('spy playing administrator must confirm before peeking at the secrets', async ({ page }) => {
  const snapshot = room('spy', 'ROUND_ACTIVE');
  snapshot.game!.config.admin_playing = true;
  const connection = await openRoom(page, snapshot);
  const reveal = page.getByRole('button', { name: 'Podejrzyj role i miejsce', exact: true });
  page.once('dialog', (dialog) => dialog.dismiss());
  await reveal.click();
  expect(connection.messages).toEqual([]);
  page.once('dialog', (dialog) => dialog.accept());
  await reveal.click();
  expect(connection.messages.at(-1)).toMatchObject({ action: 'spyReveal', revealed: true });
});

test('revolver skips an online clue giver after confirmation when a substitute exists', async ({
  page,
}) => {
  const snapshot = room('revolver', 'WORD_ACTIVE');
  const connection = await openRoom(page, snapshot);
  const skip = page.getByRole('button', { name: 'Pomiń gracza: Bartek', exact: true });
  await expect(skip).toHaveCount(0);
  snapshot.game!.word!.canSkipPlayer = true;
  connection.push(snapshot);
  page.once('dialog', (dialog) => dialog.accept());
  await skip.click();
  expect(connection.messages).toEqual([
    { action: 'revolverSkipPlayer', gameId: 'game-1', revision: 4 },
  ]);
});
