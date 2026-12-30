import { test, expect, room, connectRoom, openRoom } from './support/room-fixtures';

test('creates a room, preserves the session and authenticates the socket', async ({ page }) => {
  const connection = await connectRoom(page, room(), false);
  let submitted: unknown;
  await page.route('**/api/rooms', async (route) => {
    submitted = route.request().postDataJSON();
    await route.fulfill({ status: 201, json: { roomId: '123456', token: 'test-token' } });
  });
  await page.goto('/');
  await page.getByRole('button', { name: 'Utwórz pokój', exact: true }).click();
  await page.getByLabel('Twój pseudonim').fill('Krystian');
  await page.getByLabel('Hasło pokoju').fill('haslo-testowe');
  await page.getByRole('button', { name: 'Tylko prowadzę, bez drużyny' }).click();
  await page.getByRole('button', { name: 'Utwórz', exact: true }).click();
  await expect(page.getByRole('tab', { name: 'Lobby', exact: true })).toBeVisible();
  expect(submitted).toEqual({ nickname: 'Krystian', password: 'haslo-testowe', team: 'neutral' });
  expect(await page.evaluate(() => JSON.parse(sessionStorage.getItem('party-session')!))).toEqual({
    roomId: '123456',
    token: 'test-token',
  });
  expect(connection.messages).toEqual([]);
});

test('deep link opens join form and displays server validation errors', async ({ page }) => {
  await connectRoom(page, room(), false);
  await page.route('**/api/rooms/123456/join', (route) =>
    route.fulfill({ status: 403, json: { detail: 'Nieprawidłowe hasło.' } }),
  );
  await page.goto('/?room=123456');
  await expect(page.getByLabel('Numer pokoju')).toHaveValue('123456');
  await page.getByLabel('Twój pseudonim').fill('Krystian');
  await page.getByLabel('Hasło pokoju').fill('bledne');
  await page.getByRole('button', { name: 'Dołącz', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('Nieprawidłowe hasło.');
});

test('sharing, settings and keyboard navigation stay in sync across components', async ({
  page,
}) => {
  await openRoom(page, room());
  await page.getByRole('button', { name: 'Zaproś graczy', exact: true }).click();
  await expect(page.getByLabel('Link zaproszenia')).toHaveValue(
    'http://192.168.1.10:8080/?room=123456',
  );
  await expect(page.getByRole('button', { name: 'Kopiuj', exact: true })).toBeFocused();
  await page.getByRole('tab', { name: 'Gracze', exact: true }).focus();
  await page.keyboard.press('Enter');
  await expect(page.getByLabel('Link zaproszenia')).toBeHidden();
  await expect(page.locator('#room-players-panel')).toBeVisible();
  await page.keyboard.press('ArrowRight');
  await expect(page.getByRole('tab', { name: 'Wyniki', exact: true })).toBeFocused();
  await expect(page.locator('#room-results-panel')).toBeVisible();
  await page.keyboard.press('Home');
  await expect(page.getByRole('tab', { name: 'Lobby', exact: true })).toBeFocused();
  await page.getByRole('button', { name: 'Ustawienia pokoju', exact: true }).click();
  await page.getByLabel('Nowe hasło pokoju').fill('nowe-haslo');
  await page.keyboard.press('Escape');
  await expect(page.getByLabel('Nowe hasło pokoju')).toBeHidden();
  await expect(page.getByRole('button', { name: 'Ustawienia pokoju', exact: true })).toBeFocused();
});

test('only one player menu opens and moving a player sends the original command', async ({
  page,
}) => {
  const connection = await openRoom(page, room());
  await page.getByRole('tab', { name: 'Gracze', exact: true }).click();
  await page.getByRole('button', { name: /Ania/ }).click();
  await page.getByRole('button', { name: /Bartek/ }).click();
  await expect(page.locator('.member-actions:visible')).toHaveCount(1);
  await page.getByRole('button', { name: '→ Czerwoni', exact: true }).click();
  expect(connection.messages).toEqual([{ action: 'team', player: 'y2', team: 'red' }]);
});

test('a new stage returns everyone to the game while a score update keeps the selected tab', async ({
  page,
}) => {
  const snapshot = room('taboo');
  const connection = await openRoom(page, snapshot);
  await page.getByRole('tab', { name: 'Wyniki', exact: true }).click();
  snapshot.scores.yellow += 1;
  connection.push(snapshot);
  await expect(page.locator('#room-results-panel')).toBeVisible();
  snapshot.game!.state = 'GENERATING';
  connection.push(snapshot);
  await expect(page.locator('#room-main-panel')).toBeVisible();
});

test('a closed room clears the stored session', async ({ page }) => {
  const connection = await openRoom(page, room());
  connection.send({ type: 'closed', message: 'Pokój zakończony.' });
  await expect(page.getByRole('button', { name: 'Utwórz pokój', exact: true })).toBeVisible();
  expect(await page.evaluate(() => sessionStorage.getItem('party-session'))).toBeNull();
});
