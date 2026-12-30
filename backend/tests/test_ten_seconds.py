import asyncio
import copy
import json
import time

import pytest
from pydantic import ValidationError

from app import engine as e, main
from app.cards import IncompleteBatch, LetterBatch, OpenAIProvider, generate_batch, validate_cards
from app.main import TenSecondsConfig, command


def room(rounds=2, playing=False):
    players = [dict(id=pid, nickname=pid, team=team, waiting=False, connected=True)
               for pid, team in [('host', 'yellow' if playing else 'neutral'),
                                 ('y1', 'yellow'), ('y2', 'yellow'), ('r1', 'red')]]
    r = dict(id='ten-room', admin='host', players=players, game=None, games=[], generated=[])
    command(r, 'host', dict(action='setup', config=dict(game_type='ten_seconds', rounds=rounds,
                          category='General', difficulty='Medium', language='pl')))
    return r


def ready(r):
    main.add_cards(r, [dict(id=str(i), word=f'Wymień rzeczy z kategorii {i}')
                       for i in range(r['game']['config']['rounds']*2)])
    r['game']['refilling'] = False


def start(r):
    command(r, 'host', dict(action='start', turnId=r['game']['plan'][r['game']['index']]['id']))


def score(r, delta=1, actor='host', **overrides):
    g = r['game']
    msg = dict(action='tenScore', gameId=g['id'], turnId=g['turn']['id'], state=g['state'],
               actionId=e.uid(), delta=delta) | overrides
    command(r, actor, msg)
    return msg


def test_configuration_default_and_bounds():
    config = dict(game_type='ten_seconds', rounds=2, category='General', difficulty='Medium', language='pl')
    assert TenSecondsConfig(**config).duration == 10
    for field, value in [('duration', 4), ('duration', 301), ('duration', True), ('duration', 10.5),
                         ('rounds', 0), ('rounds', 21), ('rounds', True), ('mode', 'all')]:
        with pytest.raises(ValidationError):
            TenSecondsConfig(**(config | {field: value}))
    assert TenSecondsConfig(**(config | dict(duration=30))).duration == 30


def test_full_pool_required_and_future_questions_hidden():
    r = room(rounds=10)
    g = r['game']
    main.add_cards(r, [dict(id=str(i), word=f'Pytanie {i}') for i in range(19)])
    assert g['state'] == 'GENERATING'
    with pytest.raises(e.RuleError):
        start(r)
    main.add_cards(r, [dict(id='last', word='Ostatnie pytanie')])
    assert g['state'] == 'READY' and len(g['queue']) == 20
    for pid in ['host', 'y1', 'r1']:
        view = json.dumps(e.snapshot(r, pid))
        assert 'Ostatnie pytanie' not in view
        assert 'Pytanie 0' not in view
    with pytest.raises(e.RuleError):
        command(r, 'host', dict(action='preview'))
    start(r)
    for pid in ['host', 'y1', 'r1']:
        view = e.snapshot(r, pid)['game']
        assert view['turn']['card'] == g['turn']['card']
        assert 'queue' not in view and 'preview' not in view


def test_repeated_answers_increment_same_question_and_duplicate_delivery_is_rejected():
    r = room()
    ready(r)
    start(r)
    g = r['game']
    card = copy.deepcopy(g['turn']['card'])
    message = score(r)
    with pytest.raises(e.RuleError, match='already applied'):
        command(r, 'host', message)
    for _ in range(6):
        score(r)
    assert e.game_scores(g)[g['turn']['team']] == 7
    assert g['turn']['card'] == card and len(g['queue']) == 3
    assert e.snapshot(r, 'r1')['game']['turn']['scores'][g['turn']['team']] == 7
    assert len(g['turn']['attempts']) == 1


@pytest.mark.parametrize('bad', ['actor', 'game', 'turn', 'phase', 'delta', 'bool', 'action'])
def test_score_authorization_and_stale_controls(bad):
    r = room()
    ready(r)
    start(r)
    fields = {'game': dict(gameId='old'), 'turn': dict(turnId='old'), 'phase': dict(state='TURN_REVIEW'),
              'delta': dict(delta=2), 'bool': dict(delta=True), 'action': dict(actionId=None)}
    with pytest.raises(e.RuleError):
        score(r, actor='y1' if bad == 'actor' else 'host', **fields.get(bad, {}))
    assert sum(e.game_scores(r['game']).values()) == 0


def test_timeout_correction_confirm_and_room_totals(monkeypatch):
    r = room(rounds=1)
    ready(r)
    start(r)
    g, t = r['game'], r['game']['turn']
    score(r)
    score(r)
    late = dict(action='tenScore', gameId=g['id'], turnId=t['id'], state='TURN_ACTIVE', actionId=e.uid(), delta=1)
    deadline = t['deadline']
    monkeypatch.setattr(main.time, 'time', lambda: deadline)
    with pytest.raises(e.RuleError):
        command(r, 'host', late)
    assert e.tick(g, t['deadline']) and g['state'] == 'TURN_REVIEW'
    with pytest.raises(e.RuleError, match='phase'):
        command(r, 'host', late)
    score(r, -1)
    assert t['attempts'][0]['points'] == 1 and len(t['attempts'][0]['corrections']) == 1
    assert e.snapshot(r, 'r1')['game']['turn']['attempts'][0]['card']['word']
    before = e.total_scores(r)
    command(r, 'host', dict(action='confirm', turnId=t['id']))
    assert e.total_scores(r) == before
    with pytest.raises(e.RuleError):
        command(r, 'host', late)
    start(r)
    with pytest.raises(e.RuleError, match='Stale turn'):
        command(r, 'host', late)
    e.end_turn(g)
    command(r, 'host', dict(action='confirm', turnId=g['turn']['id']))
    assert g['state'] == 'GAME_FINISHED'
    command(r, 'host', dict(action='lobby'))
    assert e.total_scores(r) == before
    assert len(e.snapshot(r, 'host')['games'][0]['turns']) == 2


def test_score_floor_pause_resume_and_serialization():
    r = room()
    ready(r)
    start(r)
    g = r['game']
    with pytest.raises(e.RuleError):
        score(r, -1)
    score(r)
    card = copy.deepcopy(g['turn']['card'])
    e.pause(g, g['turn']['deadline'] - 4)
    with pytest.raises(e.RuleError):
        score(r)
    for pid in ['host', 'y1', 'r1']:
        assert 'card' not in e.snapshot(r, pid)['game']['turn']
    r = json.loads(json.dumps(r))
    g = r['game']
    e.resume(g, time.time())
    assert g['turn']['card'] == card and g['turn']['remaining'] == 4
    e.end_turn(g)
    score(r, -1)
    with pytest.raises(e.RuleError, match='negative'):
        score(r, -1)
    assert sum(e.game_scores(g).values()) == 0


def test_rotation_unequal_teams_and_playing_admin():
    r = room(rounds=6, playing=True)
    plan = r['game']['plan']
    yellow = [t['player'] for t in plan if t['team'] == 'yellow']
    assert set(yellow[:3]) == {'host', 'y1', 'y2'} and yellow[:3] == yellow[3:]
    assert all(plan[i]['team'] != plan[i+1]['team'] for i in range(len(plan)-1))
    assert all(t['player'] == 'r1' for t in plan if t['team'] == 'red')
    neutral = room()['game']['plan']
    assert all(t['player'] != 'host' for t in neutral)


@pytest.mark.parametrize('action', ['resolve', 'correct', 'preview'])
def test_legacy_actions_cannot_change_naming_score(action):
    r = room()
    ready(r)
    start(r)
    g, t = r['game'], r['game']['turn']
    if action == 'correct':
        e.end_turn(g)
    with pytest.raises(e.RuleError):
        command(r, 'host', dict(action=action, turnId=t['id'], cardId=t['attempts'][0]['card']['id'],
                                outcome='correct', points=-1, team='red'))
    assert sum(e.game_scores(g).values()) == 0


def test_generation_retry_keeps_partial_pool_and_never_refills_after_ready(monkeypatch):
    async def run():
        r = room()
        g = r['game']

        class Repo:
            async def get(self, rid):
                return r

        async def persist(room):
            return True

        async def partial(provider, config, excluded, count, retries, publish):
            cards = [dict(id='a', word='Wymień łaciate rzeczy')]
            await publish(cards)
            raise IncompleteBatch(cards)

        monkeypatch.setattr(main, 'repo', Repo())
        monkeypatch.setattr(main, 'persist', persist)
        monkeypatch.setattr(main, 'generate_batch', partial)
        await main.generation(r['id'], g['id'], g['config'], [], 4)
        assert len(g['queue']) == 1 and g['state'] == 'GENERATING' and g['error']
        command(r, 'host', dict(action='retry'))
        calls = []

        async def rest(provider, config, excluded, count, retries, publish):
            assert count == 3 and 'wymień łaciate rzeczy' in excluded
            calls.append(count)
            cards = [dict(id=str(i), word=f'Nowe pytanie {i}') for i in range(3)]
            await publish(cards)
            return cards

        monkeypatch.setattr(main, 'generate_batch', rest)
        main.launch(r)
        await main.tasks[r['id']]
        assert g['state'] == 'READY' and len(g['queue']) == 4
        main.launch(r)
        start(r)
        main.launch(r, force=True)
        assert calls == [3]
        main.tasks.pop(r['id'], None)
    asyncio.run(run())


def test_question_schema_generation_and_review():
    assert OpenAIProvider('ten_seconds').batch_schema is LetterBatch
    raw = [{'word': 'Wymień łaciate rzeczy'}, {'word': '  WYMIEŃ ŁACIATE RZECZY  '}, {'word': '123'},
           {'word': 'x' * 241}, {'word': 'Wymień rzeczy z kołami'}]
    assert len(validate_cards(raw, [], game_type='ten_seconds')) == 2
    assert not validate_cards(raw[:1], ['wymień łaciate rzeczy'], game_type='ten_seconds')
    assert not validate_cards(raw[:1], [], game_type='letter')

    class Provider:
        async def generate(self, prompt):
            assert 'party game "10 seconds"' in prompt and 'Medium' in prompt
            return [{'word': 'Wymień łaciate rzeczy'}, {'word': 'Name spotted things'}]

        async def review(self, cards, config):
            return [dict(index=i, accepted=i == 0, reason='language') for i in range(len(cards))]

    cards = asyncio.run(generate_batch(Provider(), room()['game']['config'], [], 1, 1))
    assert [c['word'] for c in cards] == ['Wymień łaciate rzeczy']
