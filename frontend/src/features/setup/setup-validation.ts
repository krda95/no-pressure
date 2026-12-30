import { display } from '../../core/display';
import { Config, Room, Team } from '../../core/models';

export function isIntegerInRange(value: number, min: number, max: number) {
  return Number.isInteger(value) && value >= min && value <= max;
}

export function countParticipants(config: Config, room: Room | null, team: Team) {
  return (
    room?.players.filter(
      (player) =>
        player.team === team &&
        !player.waiting &&
        (config.admin_playing || player.id !== room.admin),
    ).length ?? 0
  );
}

export function countRevolverPlayers(config: Config, room: Room | null, team: Team) {
  return countParticipants(config, room, team) + (config.ai_team === team ? 1 : 0);
}

function hostHasNoTeam(config: Config, room: Room | null) {
  const host = room?.players.find((player) => player.id === room.admin);
  return config.admin_playing && host?.team === 'neutral';
}

// Return the first actionable problem, preserving the order shown to the host.
export function spySetupProblem(config: Config, room: Room | null) {
  const counts = {
    yellow: countParticipants(config, room, 'yellow'),
    red: countParticipants(config, room, 'red'),
  };
  const total = counts.yellow + counts.red;
  if (!isIntegerInRange(config.rounds, 1, 20)) return 'Ustaw od 1 do 20 rund.';
  if (hostHasNoTeam(config, room)) {
    return 'Aby grać, przejdź do drużyny w zakładce Gracze albo wybierz „Tylko prowadzę”.';
  }
  if (total < 4) return `Potrzeba co najmniej 4 graczy. Teraz: ${total}.`;
  if (total > 20) return `Może grać najwyżej 20 osób. Teraz: ${total}.`;
  const spiesByTeam: [Team, number][] = [
    ['yellow', config.yellow_spies ?? 0],
    ['red', config.red_spies ?? 0],
  ];
  for (const [team, spies] of spiesByTeam) {
    if (!counts[team]) return `${display.label(team)} nie mają żadnego gracza.`;
    if (spies >= counts[team]) {
      return (
        `${display.label(team)}: szpiegów może być najwyżej ${counts[team] - 1}, ` +
        'bo potrzebny jest też zwykły gracz.'
      );
    }
  }
  if (!config.yellow_spies && !config.red_spies) return 'Wybierz co najmniej jednego szpiega.';
  return '';
}

export function revolverSetupProblem(config: Config, room: Room | null) {
  if (!isIntegerInRange(config.word_count ?? 0, 1, 100)) return 'Ustaw od 1 do 100 haseł.';
  if (!isIntegerInRange(config.max_attempts ?? 0, 1, 20))
    return 'Ustaw od 1 do 20 prób na drużynę.';
  if (hostHasNoTeam(config, room)) {
    return 'Wybierz drużynę w zakładce Gracze albo „Tylko prowadzę”.';
  }
  const teams: Team[] = ['yellow', 'red'];
  const total = teams.reduce((sum, team) => sum + countRevolverPlayers(config, room, team), 0);
  if (total > 20) return 'Może grać najwyżej 20 graczy, wliczając AI.';
  for (const team of teams) {
    const count = countRevolverPlayers(config, room, team);
    if (count < 2) {
      return `${display.label(team)} potrzebują co najmniej 2 aktywnych graczy. Teraz: ${count}.`;
    }
  }
  return '';
}
