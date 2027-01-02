import { test, expect, openRoom, room } from './support/room-fixtures';
import type { GameId } from '../src/core/models';

for (const [id, name] of [
  ['taboo', 'Taboo'],
  ['letter', 'Grę na P'],
  ['spy', 'Szpiega'],
  ['revolver', 'Rewolwer'],
  ['ten_seconds', '10 sekund'],
] as [GameId, string][]) {
  test(`configures ${id} with the same server payload`, async ({ page }) => {
    const connection = await openRoom(page, room());
    await page.getByLabel('Wybierz grę').selectOption(id);
    await page.getByRole('button', { name: `Zagraj w ${name}`, exact: true }).click();
    if (id !== 'spy') {
      await page.getByRole('button', { name: 'Dalej', exact: true }).click();
      await page.getByRole('button', { name: 'Własna…', exact: true }).click();
      await page.getByLabel('Własna kategoria').fill('Seriale');
      await page.getByRole('button', { name: 'Dalej', exact: true }).click();
    }
    await page
      .getByRole('button', {
        name: id === 'revolver' ? 'Przygotuj hasła' : 'Rozpocznij grę',
        exact: true,
      })
      .click();
    expect(connection.messages).toHaveLength(1);
    expect(connection.messages[0]).toMatchObject({
      action: 'setup',
      config: {
        game_type: id,
        duration: id === 'ten_seconds' ? 10 : 60,
        category: id === 'spy' ? 'General' : 'Seriale',
        admin_playing: false,
      },
    });
    await expect(page.getByLabel('Wybierz grę')).toBeVisible();
  });
}

test('validates a letter and custom category before moving to the next wizard step', async ({
  page,
}) => {
  await openRoom(page, room());
  await page.getByLabel('Wybierz grę').selectOption('letter');
  await page.getByRole('button', { name: 'Zagraj w Grę na P', exact: true }).click();
  await page.getByLabel('Litera opisu').fill('AB');
  await expect(page.getByRole('button', { name: 'Dalej', exact: true })).toBeDisabled();
  await page.getByLabel('Litera opisu').fill(' ł ');
  await page.getByRole('button', { name: 'Dalej', exact: true }).click();
  await page.getByRole('button', { name: 'Własna…', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Dalej', exact: true })).toBeDisabled();
});

test('draws an available game and opens its configuration', async ({ page }) => {
  await openRoom(page, room());
  await page.getByLabel('Wybierz grę').selectOption('random');
  await page.getByRole('button', { name: 'Zakręć kołem', exact: true }).click();
  await expect(page.locator('.draw-result')).toContainText('Wylosowano:');
  await page.getByRole('button', { name: /^Zagraj w / }).click();
  await expect(page.getByRole('heading', { name: /Rozgrywka|Szpieg/ })).toBeVisible();
});

test('spy accepts six spies for six players and sends only the total count', async ({ page }) => {
  const snapshot = room();
  snapshot.players.push(
    { id: 'y3', nickname: 'Ewa', team: 'yellow', waiting: false, connected: true },
    { id: 'r3', nickname: 'Adam', team: 'red', waiting: false, connected: true },
  );
  const connection = await openRoom(page, snapshot);
  await page.getByLabel('Wybierz grę').selectOption('spy');
  await page.getByRole('button', { name: 'Zagraj w Szpiega', exact: true }).click();
  const more = page.getByRole('button', { name: 'Więcej: Liczba szpiegów', exact: true });
  for (let i = 1; i < 6; i++) await more.click();
  await expect(more).toBeDisabled();
  await expect(page.getByText('Wszyscy uczestnicy będą szpiegami.', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Rozpocznij grę', exact: true }).click();
  expect(connection.messages[0]).toMatchObject({ action: 'setup', config: { spy_count: 6 } });
  expect(connection.messages[0].config).not.toHaveProperty('yellow_spies');
  expect(connection.messages[0].config).not.toHaveProperty('red_spies');
});
