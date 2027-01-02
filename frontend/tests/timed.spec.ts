import { test, expect, room, openRoom } from './support/room-fixtures';

for (const gameType of ['taboo', 'letter'] as const) {
  test(`${gameType}: resolves one card once and unlocks after the next snapshot`, async ({
    page,
  }) => {
    const snapshot = room(gameType, 'TURN_ACTIVE');
    const connection = await openRoom(page, snapshot);
    await expect(page.getByRole('heading', { name: 'Pingwin', exact: true })).toBeVisible();
    await page.getByRole('button', { name: '✓ Zgadnięte +1', exact: true }).click();
    await expect(page.getByRole('button', { name: '✓ Zgadnięte +1', exact: true })).toBeDisabled();
    expect(connection.messages).toEqual([
      { action: 'resolve', turnId: 'turn-1', cardId: 'card-1', outcome: 'correct' },
    ]);
    snapshot.game!.turn!.cardId = 'card-2';
    snapshot.game!.turn!.card = {
      id: 'card-2',
      word: 'Panda',
      forbidden_words: ['Miś', 'Bambus', 'Chiny'],
    };
    connection.push(snapshot);
    await expect(page.getByRole('button', { name: '✓ Zgadnięte +1', exact: true })).toBeEnabled();
    await expect(page.getByRole('heading', { name: 'Panda', exact: true })).toBeVisible();
  });
}

test('swiping a card sends the captured card context', async ({ page }) => {
  const connection = await openRoom(page, room('taboo', 'TURN_ACTIVE'));
  const bounds = await page.locator('.swipe-card').boundingBox();
  const x = bounds!.x + bounds!.width / 2;
  const y = bounds!.y + bounds!.height / 2;
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + 150, y, { steps: 6 });
  await page.mouse.up();
  await expect.poll(() => connection.messages.length).toBe(1);
  expect(connection.messages[0]).toMatchObject({
    action: 'resolve',
    cardId: 'card-1',
    outcome: 'correct',
  });
});

test('short holds and a changed turn cannot start a stale turn', async ({ page }) => {
  await page.clock.install();
  const snapshot = room('taboo');
  const connection = await openRoom(page, snapshot);
  const button = page.getByRole('button', { name: /^Rozpocznij turę\. Przytrzymaj/ });
  await button.focus();
  await page.keyboard.down('Space');
  await page.clock.runFor(400);
  await page.keyboard.up('Space');
  expect(connection.messages).toEqual([]);
  await page.keyboard.down('Space');
  snapshot.game!.next!.id = 'turn-2';
  connection.push(snapshot);
  await expect(page.locator('.hold-button')).not.toHaveClass(/holding/);
  await page.clock.runFor(1100);
  await page.keyboard.up('Space');
  expect(connection.messages).toEqual([]);
  await page.keyboard.down('Space');
  await page.clock.runFor(1100);
  await page.keyboard.up('Space');
  await expect.poll(() => connection.messages.length).toBe(1);
  expect(connection.messages[0]).toEqual({ action: 'start', turnId: 'turn-2' });
});

test('10 seconds: rapid scoring stays optimistic until confirmed and review rejects stray taps', async ({
  page,
}) => {
  await page.clock.install();
  const snapshot = room('ten_seconds', 'TURN_ACTIVE');
  const connection = await openRoom(page, snapshot);
  for (let index = 0; index < 3; index++)
    await page.getByRole('button', { name: '+1 Zalicz odpowiedź' }).click();
  await expect(page.locator('.ten-count strong')).toHaveText('6');
  expect(connection.messages.map((message) => message.delta)).toEqual([1, 1, 1]);
  expect(new Set(connection.messages.map((message) => message.actionId)).size).toBe(3);
  connection.push(snapshot);
  await expect(page.locator('.ten-count strong')).toHaveText('6');
  snapshot.game!.turn!.scores!.yellow = 6;
  connection.push(snapshot);
  await expect(page.locator('.ten-count strong')).toHaveText('6');
  const review = room('ten_seconds', 'TURN_REVIEW');
  connection.push(review);
  await expect(page.getByRole('button', { name: 'Dodaj punkt', exact: true })).toBeDisabled();
  await expect(
    page.getByRole('button', { name: 'Zatwierdź i przejdź dalej', exact: true }),
  ).toBeDisabled();
  await page.clock.runFor(600);
  await page.getByRole('button', { name: 'Odejmij punkt', exact: true }).click();
  await expect(page.locator('.ten-result output')).toHaveText('2');
  await page.getByRole('button', { name: 'Zatwierdź i przejdź dalej', exact: true }).click();
  expect(connection.messages.at(-1)).toEqual({ action: 'confirm', turnId: 'turn-1' });
});

test('spectators cannot score and paused cards are covered', async ({ page }) => {
  const snapshot = room('ten_seconds', 'TURN_ACTIVE', 'r1');
  const connection = await openRoom(page, snapshot);
  await expect(page.getByRole('heading', { name: 'Pingwin', exact: true })).toBeVisible();
  await expect(page.locator('.ten-award')).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Pauza', exact: true })).toHaveCount(0);
  snapshot.game!.state = 'TURN_PAUSED';
  delete snapshot.game!.turn!.card;
  connection.push(snapshot);
  await expect(page.getByRole('heading', { name: 'Pauza', exact: true })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Pingwin', exact: true })).toHaveCount(0);
});

test('server errors unlock an unconfirmed card and show the stale action message', async ({
  page,
}) => {
  const connection = await openRoom(page, room('taboo', 'TURN_ACTIVE'));
  await page.getByRole('button', { name: '✓ Zgadnięte +1', exact: true }).click();
  connection.send({ type: 'error', message: 'Stale card' });
  await expect(page.getByRole('alert')).toContainText('Gra poszła już dalej.');
  await expect(page.getByRole('button', { name: '✓ Zgadnięte +1', exact: true })).toBeEnabled();
});

test('skipping asks for confirmation only when the player is online', async ({ page }) => {
  const snapshot = room('taboo', 'READY');
  const connection = await openRoom(page, snapshot);
  const skip = page.getByRole('button', { name: 'Pomiń gracza', exact: true });
  let question = '';
  page.once('dialog', (dialog) => {
    question = dialog.message();
    return dialog.dismiss();
  });
  await skip.click();
  expect(question).toContain('Pominąć gracza Ania?');
  expect(question).toContain('z tej samej drużyny');
  expect(connection.messages).toEqual([]);
  page.once('dialog', (dialog) => dialog.accept());
  await skip.click();
  expect(connection.messages).toEqual([{ action: 'skipPlayer', player: 'y1' }]);
  snapshot.players.find((p) => p.id === 'y1')!.connected = false;
  connection.push(snapshot);
  await expect(page.getByRole('status')).toContainText('rozłączony');
  page.once('dialog', () => {
    throw new Error('An offline player must be skipped without a question');
  });
  await skip.click();
  expect(connection.messages).toHaveLength(2);
});

test.describe('starting a turn by touch', () => {
  test.use({ hasTouch: true, isMobile: true });

  for (const [game, me] of [
    ['taboo', 'y1'],
    ['taboo', 'host'],
    ['letter', 'y1'],
    ['ten_seconds', 'host'],
  ] as const)
    for (const releaseAfter of [150, 1300])
      test(`${game} ${me}: finger released after ${releaseAfter} ms never scores the first card`, async ({
        page,
      }) => {
        const connection = await openRoom(page, room(game, 'READY', me));
        const cdp = await page.context().newCDPSession(page);
        const finger = (type: 'touchStart' | 'touchEnd', x = 0, y = 0) =>
          cdp.send('Input.dispatchTouchEvent', {
            type,
            touchPoints: type === 'touchStart' ? [{ x, y }] : [],
          });
        const start = (await page.locator('.turn-start .hold-button').boundingBox())!;
        // Press exactly where the scoring button is going to appear.
        const active = room(game, 'TURN_ACTIVE', me);
        active.game!.turn!.remaining = 60;
        active.game!.turn!.deadline = Date.now() / 1000 + 60;
        await finger('touchStart', start.x + start.width / 2, start.y + 8);
        await expect.poll(() => connection.messages.map((m) => m.action)).toEqual(['start']);
        connection.push(active);
        const score = page.locator('.turn-actions .correct');
        await expect(score).toBeDisabled();
        await page.waitForTimeout(releaseAfter);
        await finger('touchEnd');
        await page.waitForTimeout(100);
        expect(connection.messages).toHaveLength(1);
        await expect(score).toBeEnabled();
        await score.tap();
        expect(connection.messages).toHaveLength(2);
      });
});

for (const me of ['y1', 'host'])
  test(`a double tap by ${me} resolves only the card that was on screen`, async ({ page }) => {
    await page.clock.install();
    const snapshot = room('taboo', 'TURN_ACTIVE', me);
    const connection = await openRoom(page, snapshot);
    const score = page.getByRole('button', { name: '✓ Zgadnięte +1', exact: true });
    const box = (await score.boundingBox())!;
    const tap = () => page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
    await tap();
    snapshot.game!.turn!.cardId = 'card-2';
    snapshot.game!.turn!.card = { id: 'card-2', word: 'Rower', forbidden_words: ['Koło'] };
    connection.push(snapshot);
    await expect(page.getByRole('heading', { name: 'Rower', exact: true })).toBeVisible();
    await tap();
    expect(connection.messages.map((m) => m.cardId)).toEqual(['card-1']);
    await expect(score).toBeDisabled();
    await page.clock.runFor(400);
    await expect(score).toBeEnabled();
    await score.click();
    expect(connection.messages.map((m) => m.cardId)).toEqual(['card-1', 'card-2']);
  });

test('a press begun on the previous card does not resolve the next one', async ({ page }) => {
  await page.clock.install();
  const snapshot = room('taboo', 'TURN_ACTIVE');
  const connection = await openRoom(page, snapshot);
  const score = page.getByRole('button', { name: '✓ Zgadnięte +1', exact: true });
  await score.hover();
  await page.mouse.down();
  // The other person resolves the card while this finger is still down.
  snapshot.game!.turn!.cardId = 'card-2';
  connection.push(snapshot);
  await expect(score).toBeDisabled();
  await page.clock.runFor(400);
  await expect(score).toBeEnabled();
  await page.mouse.up();
  expect(connection.messages).toEqual([]);
});
