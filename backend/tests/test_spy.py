import asyncio
import copy
import json

import pytest
from pydantic import ValidationError

from app import engine as e, spy
from app.main import SpyConfig, command, launch, tasks
from app.spy_content import Locations, Questions, generate_content


def room(playing=True, rounds=2):
    players = [{"id": pid, "nickname": pid, "team": team, "waiting": False, "connected": True}
               for pid, team in [("host", "yellow" if playing else "neutral"),
                                 ("y1", "yellow"), ("y2", "yellow"),
                                 ("r1", "red"), ("r2", "red")]]
    result = dict(id="spy-room", admin="host", players=players, game=None, games=[], generated=[])
    command(result, "host", {"action": "setup", "config": dict(game_type="spy", rounds=rounds,
                                                               admin_playing=playing)})
    result["game"].update(locations=[f"Lokalizacja {i}" for i in range(rounds)],
                          questions=[f"Pytanie {i}?" for i in range(10 * rounds)], refilling=False, state="READY")
    return result


def act(r, action, actor="host", **fields):
    g = r["game"]
    command(r, actor, dict(action=action, gameId=g["id"],
                           roundId=g["round"]["id"] if g["round"] else None, **fields))


@pytest.mark.parametrize("field,value", [("spy_count", -1), ("spy_count", 1.5),
                                          ("spy_count", True), ("spy_count", 0), ("spy_count", 21), ("rounds", 0), ("rounds", 21)])
def test_invalid_spy_config_schema(field, value):
    with pytest.raises(ValidationError):
        SpyConfig.model_validate(dict(game_type="spy", rounds=2) | {field: value})


def test_spy_counts_and_participant_limits():
    r = room()
    config = r["game"]["config"]
    for count in (0, 6):
        with pytest.raises(e.RuleError):
            spy.new_game(r, config | {"spy_count": count})
    assert spy.new_game(r, config | {"spy_count": 5})
    for p in r["players"][2:]:
        p["waiting"] = True
    with pytest.raises(e.RuleError, match="4"):
        spy.new_game(r, config)


def test_nonplaying_host_waiting_and_neutral_are_excluded():
    r = room(False)
    extras = [dict(id="waiting", nickname="w", team="yellow", connected=True, waiting=True)]
    r["players"].extend(extras)
    g = spy.new_game(r, r["game"]["config"])
    assert {p["id"] for p in g["participants"]} == {"y1", "y2", "r1", "r2"}
    with pytest.raises(e.RuleError, match="administrator"):
        spy.new_game(r, g["config"] | {"admin_playing": True})


def test_roles_are_drawn_globally_and_playing_host_can_be_spy(monkeypatch):
    monkeypatch.setattr(spy.random, "sample", lambda candidates, count: candidates[:count])
    r = room()
    act(r, "spyNext")
    g = r["game"]
    assert g["round"]["roles"]["host"] == "spy"
    assert list(g["round"]["roles"].values()).count("spy") == 1


def test_private_snapshots_and_no_admin_bypass(monkeypatch):
    monkeypatch.setattr(spy.random, "sample", lambda candidates, count: candidates[:count])
    r = room()
    act(r, "spyNext")
    for pid, role in r["game"]["round"]["roles"].items():
        data = e.snapshot(r, pid)["game"]
        card = data.pop("privateCard")
        assert card == ({"role": "spy"} if role == "spy" else {"role": "regular", "location": "Lokalizacja 0"})
        encoded = json.dumps(data)
        assert "Lokalizacja" not in encoded and '"role"' not in encoded and '"roles"' not in encoded
        assert ("questions" in data) == (pid == "host" or pid == r["game"]["questioner"])
    before = copy.deepcopy(e.snapshot(r, "host")["game"])
    for action in ("preview", "reveal", "start", "pause", "end", "reorder", "finishGame"):
        with pytest.raises(e.RuleError):
            command(r, "host", {"action": action})
    assert e.snapshot(r, "host")["game"] == before


def test_spectator_and_nonplaying_host_get_no_card():
    r = room(False)
    act(r, "spyNext")
    for pid in ("host", "late-joiner"):
        data = e.snapshot(r, pid)["game"]
        assert data["participation"] == "spectator"
        assert "privateCard" not in data
        assert "Lokalizacja" not in json.dumps(data)


@pytest.mark.parametrize("action,fields", [("spyNext", {}), ("spyScore", {"team": "red", "delta": 2}),
                                          ("spyPlayer", {"player": "r1", "eliminated": True}), ("spyEnd", {})])
def test_admin_only_mutations(action, fields):
    r = room()
    act(r, "spyNext")
    before = copy.deepcopy(r)
    with pytest.raises(e.RuleError, match="Administrator"):
        act(r, action, actor="y1", **fields)
    assert r == before


def test_scoring_elimination_restore_and_no_automatic_end():
    r = room()
    act(r, "spyNext")
    for delta in (2, -1, 3, -1, -3, 1):
        act(r, "spyScore", team="red", delta=delta)
    assert e.total_scores(r) == {"yellow": 0, "red": 1}
    for p in r["game"]["participants"]:
        act(r, "spyPlayer", player=p["id"], eliminated=True)
        assert e.snapshot(r, p["id"])["game"]["participation"] == "eliminated"
        assert "privateCard" not in e.snapshot(r, p["id"])["game"]
    assert r["game"]["state"] == "ROUND_ACTIVE"
    act(r, "spyPlayer", player="y1", eliminated=False)
    assert "privateCard" in e.snapshot(r, "y1")["game"]
    assert not e.tick(r["game"], 10**12)


@pytest.mark.parametrize("fields", [{"team": "neutral", "delta": 2}, {"team": "red", "delta": True},
                                   {"team": "red", "delta": 1.5}, {"team": "red", "delta": 101},
                                   {"team": "red", "delta": 0}])
def test_invalid_score_adjustments(fields):
    r = room()
    act(r, "spyNext")
    with pytest.raises(e.RuleError):
        act(r, "spyScore", **fields)
    assert e.total_scores(r) == {"yellow": 0, "red": 0}


def test_stale_round_game_and_invalid_elimination_are_rejected():
    r = room()
    act(r, "spyNext")
    old = dict(action="spyEnd", gameId=r["game"]["id"], roundId=r["game"]["round"]["id"])
    act(r, "spyEnd")
    with pytest.raises(e.RuleError):
        command(r, "host", old)
    act(r, "spyNext")
    with pytest.raises(e.RuleError, match="Stale round"):
        command(r, "host", old)
    with pytest.raises(e.RuleError, match="Stale game"):
        command(r, "host", old | {"gameId": "old"})
    for fields in ({"player": "outsider", "eliminated": True}, {"player": "r1", "eliminated": "yes"}):
        with pytest.raises(e.RuleError):
            act(r, "spyPlayer", **fields)


def test_round_summaries_next_round_resets_status_and_game_totals_persist(monkeypatch):
    draws = []

    def sample(candidates, count):
        draws.append(candidates)
        return candidates[-count:]

    monkeypatch.setattr(spy.random, "sample", sample)
    r = room(False)
    act(r, "spyNext")
    first_id = r["game"]["round"]["id"]
    act(r, "spyScore", team="yellow", delta=3)
    act(r, "spyPlayer", player="y1", eliminated=True)
    act(r, "spyEnd")
    g = r["game"]
    assert g["state"] == "ROUND_SUMMARY"
    data = e.snapshot(r, "r1")["game"]
    assert data["roundSummary"]["location"] == "Lokalizacja 0"
    assert all("role" in p for p in data["roundSummary"]["players"])
    assert data["scores"] == {"yellow": 3, "red": 0}
    act(r, "spyNext")
    assert len(draws) == 2  # A fresh global draw each round.
    assert g["round"]["id"] != first_id
    assert not g["round"]["eliminated"]
    assert g["round"]["location"] == "Lokalizacja 1"
    assert "Lokalizacja 0" not in json.dumps(e.snapshot(r, "r1")["game"])
    act(r, "spyScore", team="red", delta=-1)
    act(r, "spyEnd")
    assert g["state"] == "GAME_FINISHED"
    assert e.summary(g)["completedRounds"] == 2
    assert e.summary(g)["scores"] == {"yellow": 3, "red": -1}
    with pytest.raises(e.RuleError):
        act(r, "spyNext")
    command(r, "host", {"action": "lobby"})
    assert e.total_scores(r) == {"yellow": 3, "red": -1}
    assert e.snapshot(r, "host")["games"][0]["spyRounds"][0]["scores"]["yellow"] == 3
    command(r, "host", {"action": "setup", "config": dict(game_type="letter", rounds=1, duration=60,
                                                             mode="team", language="pl", category="General", difficulty="Easy")})
    assert e.total_scores(r) == {"yellow": 3, "red": -1}


def test_reconnect_snapshot_keeps_roles_scores_and_elimination():
    r = room()
    act(r, "spyNext")
    act(r, "spyScore", team="yellow", delta=2)
    act(r, "spyPlayer", player="y1", eliminated=True)
    before = copy.deepcopy(r["game"])
    r["players"][1]["connected"] = False
    command(r, "y1", {"action": "leave"})
    launch(r)
    r["players"][1]["connected"] = True
    launch(r)
    assert r["game"] == before
    assert r["id"] not in tasks
    assert e.snapshot(r, "y1")["game"]["participation"] == "eliminated"


def test_generation_unique_multiword_locations_and_ten_questions_per_round():
    class Provider:
        calls = []

        async def structured(self, instructions, data, schema):
            self.calls.append((schema, json.loads(data)))
            if schema is Locations:
                return Locations(locations=["Port lotniczy", " port lotniczy ", "Muzeum"])
            assert "Port lotniczy" not in data and "Muzeum" not in data
            return Questions(questions=[f"Uniwersalne pytanie {i}?" for i in range(20)])

    provider = Provider()
    config = dict(rounds=2, language="pl")
    locations, questions, error = asyncio.run(generate_content(provider, config, [], [], 2))
    assert not error and sorted(locations) == ["Muzeum", "Port lotniczy"] and len(questions) == 20
    assert len(provider.calls) == 2
    assert asyncio.run(generate_content(provider, config, locations, questions, 2)) == (locations, questions, None)
    assert len(provider.calls) == 2


def test_generation_failure_preserves_locations_and_questions_without_extra_generation():
    class Provider:
        failed = True
        location_calls = 0

        async def structured(self, instructions, data, schema):
            if schema is Locations:
                self.location_calls += 1
                return Locations(locations=["Szpital"])
            if self.failed:
                return Questions(questions=["Czy bywa tu tłoczno?"] * 20)
            return Questions(questions=[f"Pytanie {i}?" for i in range(json.loads(data)["count"])])

    provider = Provider()
    config = dict(rounds=1, language="pl")
    locations, questions, error = asyncio.run(generate_content(provider, config, [], [], 1))
    assert locations == ["Szpital"] and len(questions) == 1 and error
    provider.failed = False
    locations, questions, error = asyncio.run(generate_content(provider, config, locations, questions, 1))
    assert not error and len(questions) == 10 and provider.location_calls == 1


def test_locations_come_from_a_larger_pool_and_skip_those_used_in_the_room():
    requests = []

    class Provider:
        async def structured(self, instructions, data, schema):
            data = json.loads(data)
            if schema is Locations:
                requests.append(data)
                return Locations(locations=["lotnisko", "SZPITAL"] + [f"miejsce {chr(97 + i)}" for i in range(38)])
            assert "excluded" in data and "lotnisko" not in str(data).lower()
            return Questions(questions=[f"Pytanie {i}?" for i in range(data["count"])])

    config = dict(rounds=5, language="pl")
    draws = [asyncio.run(generate_content(Provider(), config, [], [], 1, ["Lotnisko", "Szpital"]))[0] for _ in range(5)]
    assert requests[0]["count"] == 40 and requests[0]["excluded"] == ["Lotnisko", "Szpital"]
    for locations in draws:
        assert len(set(locations)) == 5
        assert not {"Lotnisko", "Szpital"} & set(locations)
        assert all(x[0].isupper() for x in locations)
    assert len({tuple(d) for d in draws}) > 1


def test_used_locations_are_remembered_by_the_room_for_the_next_game(monkeypatch):
    from app import main

    r = room()
    seen = []

    async def content(provider, config, locations, questions, retries, used):
        seen.append(list(used))
        return [f"Miejsce {len(seen)}{x}" for x in "ab"], ["Pytanie?"] * 20, None

    async def get(rid):
        return r

    async def persist(room):
        return True

    monkeypatch.setattr(main, "generate_content", content)
    monkeypatch.setattr(main, "OpenAIProvider", lambda: None)
    monkeypatch.setattr(main.repo, "get", get)
    monkeypatch.setattr(main, "persist", persist)

    async def generate():
        r["game"].update(state="GENERATING", refilling=True, locations=[], questions=[])
        launch(r)
        await tasks.pop(r["id"])

    asyncio.run(generate())
    asyncio.run(generate())
    assert seen == [[], ["Miejsce 1a", "Miejsce 1b"]]
    assert "Miejsce" not in json.dumps(e.snapshot(r, "host"))


def test_admin_can_correct_and_undo_scores_after_the_round_and_game():
    r = room(rounds=1)
    act(r, "spyNext")
    act(r, "spyScore", team="red", delta=2)
    act(r, "spyScore", team="red", delta=2)
    act(r, "spyUndo")
    assert e.total_scores(r)["red"] == 2
    with pytest.raises(e.RuleError, match="cofnąć"):
        act(r, "spyUndo")
    act(r, "spyEnd")
    r = json.loads(json.dumps(r))  # Redis storage breaks references between round copies.
    act(r, "spyScore", team="yellow", delta=3)
    assert e.snapshot(r, "host")["game"]["lastScore"] == {"team": "yellow", "delta": 3}
    assert "lastScore" not in e.snapshot(r, "y1")["game"]
    data = e.snapshot(r, "y1")["game"]
    assert data["roundSummary"]["scores"] == data["scores"] == {"yellow": 3, "red": 2}
    before = copy.deepcopy(r)
    for action in ("spyUndo", "spyScore", "spyFinish"):
        with pytest.raises(e.RuleError, match="Administrator"):
            act(r, action, actor="y1", team="red", delta=1)
    with pytest.raises(e.RuleError):
        act(r, "spyPlayer", player="y1", eliminated=True)
    assert r == before
    act(r, "spyUndo")
    command(r, "host", {"action": "lobby"})
    assert e.total_scores(r) == {"yellow": 0, "red": 2}


@pytest.mark.parametrize("state,played", [("READY", 0), ("ROUND_ACTIVE", 1), ("ROUND_SUMMARY", 1)])
def test_admin_can_finish_early_and_keep_points(state, played):
    r = room(rounds=5)
    if played:
        act(r, "spyNext")
        act(r, "spyScore", team="red", delta=2)
    if state == "ROUND_SUMMARY":
        act(r, "spyEnd")
    assert r["game"]["state"] == state
    act(r, "spyFinish")
    data = e.snapshot(r, "y1")["game"]
    assert data["state"] == "GAME_FINISHED"
    assert data["summary"]["endedEarly"] and data["summary"]["completedRounds"] == played
    assert ("roundSummary" in data) == bool(played)
    assert "questions" not in e.snapshot(r, "host")["game"]
    with pytest.raises(e.RuleError):
        act(r, "spyFinish")
    command(r, "host", {"action": "lobby"})
    assert e.total_scores(r)["red"] == 2 * played


def test_all_six_players_can_be_spies_and_one_team_can_have_only_spies():
    r = room()
    r['players'].append(dict(id='r3', nickname='r3', team='red', waiting=False, connected=True))
    config = r['game']['config'] | {'spy_count': 6}
    r['game'] = spy.new_game(r, config)
    r['game'].update(state='READY', locations=['Las', 'Port'], questions=[f'Pytanie {i}' for i in range(20)])
    act(r, 'spyNext')
    assert set(r['game']['round']['roles'].values()) == {'spy'}
    for p in r['players']:
        data = e.snapshot(r, p['id'])['game']
        assert data['privateCard'] == {'role': 'spy'}
        assert 'Las' not in json.dumps(data)


def test_question_rotation_alternates_teams_exhausts_rosters_and_survives_rounds(monkeypatch):
    monkeypatch.setattr(spy.random, 'shuffle', lambda queue: None)
    r = room()  # Three yellow, two red.
    act(r, 'spyNext')
    seen = []
    for i in range(12):
        g = r['game']
        pid = g['questioner']
        seen.append(pid)
        if i == 2:
            act(r, 'spyEnd')
            act(r, 'spyNext')
            r = json.loads(json.dumps(r))
        else:
            act(r, 'spyQuestion', actor=pid if i % 2 else 'host', questionId=g['question_id'])
    assert seen == ['host', 'r1', 'y1', 'r2', 'y2', 'r1', 'host', 'r2', 'y1', 'r1', 'y2', 'r2']


def test_question_permissions_stale_clicks_and_nonplaying_host(monkeypatch):
    monkeypatch.setattr(spy.random, 'shuffle', lambda queue: None)
    r = room()
    act(r, 'spyNext')
    g = r['game']
    question_id = g['question_id']
    with pytest.raises(e.RuleError):
        act(r, 'spyQuestion', actor='y1', questionId=question_id)
    act(r, 'spyQuestion', questionId=question_id)
    with pytest.raises(e.RuleError, match='Stale question'):
        act(r, 'spyQuestion', actor='r1', questionId=question_id)
    assert g['questioner'] == 'r1'
    act(r, 'spyQuestion', actor='r1', questionId=g['question_id'])
    assert g['questioner'] == 'y1'
    r = room(False)
    act(r, 'spyNext')
    assert r['game']['questioner'] is None
    for pid in ('y1', 'r1'):
        assert 'questions' not in e.snapshot(r, pid)['game']
        with pytest.raises(e.RuleError):
            act(r, 'spyQuestion', actor=pid, questionId=r['game']['question_id'])
    act(r, 'spyQuestion', questionId=r['game']['question_id'])
    assert len(e.snapshot(r, 'host')['game']['questions']) == 10


def test_elimination_skips_questioners_and_empty_teams_and_restores_next_round(monkeypatch):
    monkeypatch.setattr(spy.random, 'shuffle', lambda queue: None)
    r = room()
    act(r, 'spyNext')
    act(r, 'spyPlayer', player='host', eliminated=True)
    assert r['game']['questioner'] == 'r1'
    act(r, 'spyPlayer', player='r1', eliminated=True)
    assert r['game']['questioner'] == 'y1'
    act(r, 'spyPlayer', player='r2', eliminated=True)
    act(r, 'spyQuestion', actor='y1', questionId=r['game']['question_id'])
    assert r['game']['questioner'] == 'y2'
    act(r, 'spyPlayer', player='y1', eliminated=True)
    act(r, 'spyPlayer', player='y2', eliminated=True)
    assert r['game']['questioner'] is None
    act(r, 'spyPlayer', player='y1', eliminated=False)
    assert r['game']['questioner'] == 'y1'
    act(r, 'spyEnd')
    act(r, 'spyNext')
    assert not r['game']['round']['eliminated']
    assert r['game']['questioner'] == 'r2'


def test_ten_questions_change_per_round_and_reconnect_keeps_the_set():
    r = room()
    act(r, 'spyNext')
    first = e.snapshot(r, 'host')['game']['questions']
    assert len(first) == 10
    r = json.loads(json.dumps(r))
    assert e.snapshot(r, 'host')['game']['questions'] == first
    act(r, 'spyEnd')
    act(r, 'spyNext')
    second = e.snapshot(r, 'host')['game']['questions']
    assert len(second) == 10 and not set(first) & set(second)


def test_admin_reveal_is_explicit_private_resettable_and_not_inherited():
    r = room()
    act(r, 'spyNext')
    assert 'revealedRound' not in e.snapshot(r, 'host')['game']
    with pytest.raises(e.RuleError, match='Administrator'):
        act(r, 'spyReveal', actor='y1', revealed=True)
    act(r, 'spyReveal', revealed=True)
    revealed = e.snapshot(r, 'host')['game']['revealedRound']
    assert revealed['location'] == 'Lokalizacja 0'
    assert all(p['role'] in ('spy', 'regular') for p in revealed['players'])
    assert 'revealedRound' not in e.snapshot(r, 'y1')['game']
    act(r, 'spyReveal', revealed=False)
    assert 'revealedRound' not in e.snapshot(r, 'host')['game']
    act(r, 'spyReveal', revealed=True)
    command(r, 'host', dict(action='transfer', player='y1'))
    assert 'revealedRound' not in e.snapshot(r, 'y1')['game']
    assert 'revealedRound' not in e.snapshot(r, 'host')['game']
    act(r, 'spyReveal', actor='y1', revealed=True)
    act(r, 'spyEnd', actor='y1')
    act(r, 'spyNext', actor='y1')
    assert 'revealedRound' not in e.snapshot(r, 'y1')['game']


@pytest.mark.parametrize('rounds', [1, 3, 20])
def test_generation_prepares_exactly_ten_unique_questions_per_round(rounds):
    class Provider:
        async def structured(self, instructions, data, schema):
            request = json.loads(data)
            if schema is Locations:
                return Locations(locations=[f'Miejsce {i}' for i in range(request['count'])])
            assert 'Miejsce' not in data
            assert 'trzy' in instructions and 'dźwięki' in instructions
            assert request['count'] <= 30
            start = len(request['excluded'])
            return Questions(questions=[f'Pytanie {start + i}?' for i in range(request['count'])])

    _, questions, error = asyncio.run(generate_content(Provider(), dict(rounds=rounds, language='pl'), [], [], 1))
    assert error is None
    assert len(questions) == 10 * rounds
    assert len(set(questions)) == len(questions)


def test_spies_can_all_be_in_one_team(monkeypatch):
    monkeypatch.setattr(spy.random, 'sample', lambda candidates, count: candidates[:count])
    r = room()
    r['game']['config']['spy_count'] = 3
    act(r, 'spyNext')
    roles = r['game']['round']['roles']
    assert all(roles[pid] == 'spy' for pid in ('host', 'y1', 'y2'))
    assert all(roles[pid] == 'regular' for pid in ('r1', 'r2'))


def test_failed_question_batch_keeps_finished_batches_and_retry_resumes():
    class Provider:
        broken = True
        counts = []

        async def structured(self, instructions, data, schema):
            request = json.loads(data)
            if schema is Locations:
                return Locations(locations=[f'Miejsce {i}' for i in range(request['count'])])
            start = len(request['excluded'])
            self.counts.append(request['count'])
            if self.broken and start == 60:
                raise TimeoutError
            return Questions(questions=[f'Pytanie {start + i}?' for i in range(request['count'])])

    provider, config = Provider(), dict(rounds=10, language='pl')
    locations, questions, error = asyncio.run(generate_content(provider, config, [], [], 2))
    assert error and len(questions) == 60 and provider.counts == [30, 30, 30, 30]
    provider.broken, provider.counts = False, []
    _, questions, error = asyncio.run(generate_content(provider, config, locations, questions, 2))
    assert not error and len(set(questions)) == 100 and provider.counts == [30, 10]


def test_players_who_left_lose_the_turn_and_are_skipped_in_later_rounds(monkeypatch):
    monkeypatch.setattr(spy.random, 'shuffle', lambda queue: None)
    r = room()
    act(r, 'spyNext')
    act(r, 'spyQuestion', questionId=r['game']['question_id'])
    assert r['game']['questioner'] == 'r1'
    command(r, 'r1', {'action': 'leave'})
    assert r['game']['questioner'] == 'y1'
    question_id = r['game']['question_id']
    command(r, 'y2', {'action': 'leave'})  # Somebody else leaving does not move the turn.
    assert r['game']['question_id'] == question_id
    act(r, 'spyEnd')
    act(r, 'spyNext')
    seen = set()
    for _ in range(8):
        seen.add(r['game']['questioner'])
        act(r, 'spyQuestion', questionId=r['game']['question_id'])
    assert seen == {'host', 'y1', 'r2'}


def test_undoing_an_elimination_returns_the_turn_until_the_next_question(monkeypatch):
    monkeypatch.setattr(spy.random, 'shuffle', lambda queue: None)
    r = room()
    act(r, 'spyNext')
    act(r, 'spyPlayer', player='host', eliminated=True)
    r = json.loads(json.dumps(r))
    act(r, 'spyPlayer', player='host', eliminated=False)
    order = []
    for _ in range(4):
        order.append(r['game']['questioner'])
        act(r, 'spyQuestion', questionId=r['game']['question_id'])
    assert order == ['host', 'r1', 'y1', 'r2']
    assert r['game']['questioner'] == 'y2'
    act(r, 'spyPlayer', player='y2', eliminated=True)
    act(r, 'spyQuestion', questionId=r['game']['question_id'])
    current = r['game']['questioner']
    act(r, 'spyPlayer', player='y2', eliminated=False)
    assert r['game']['questioner'] == current != 'y2'


def test_reveal_does_not_come_back_with_returned_administration():
    r = room()
    act(r, 'spyNext')
    act(r, 'spyReveal', revealed=True)
    command(r, 'host', dict(action='transfer', player='y1'))
    command(r, 'y1', dict(action='transfer', player='host'))
    assert 'revealedRound' not in e.snapshot(r, 'host')['game']


def test_only_players_still_in_the_room_get_roles_in_the_next_round():
    r = room(rounds=3)
    r['game']['config']['spy_count'] = 4
    act(r, 'spyNext')
    for pid in ('y1', 'r1'):
        command(r, pid, {'action': 'leave'})
    r['players'][2]['connected'] = False  # A locked phone is not the same as leaving.
    act(r, 'spyEnd')
    assert len(r['game']['rounds'][0]['roles']) == 5
    act(r, 'spyNext')
    assert r['game']['round']['roles'] == dict.fromkeys(('host', 'y2', 'r2'), 'spy')
    assert [p['id'] for p in e.snapshot(r, 'host')['game']['participants']] == ['host', 'y2', 'r2']
    r['game']['config']['spy_count'] = 1
    act(r, 'spyEnd')
    act(r, 'spyNext')
    assert list(r['game']['round']['roles'].values()).count('spy') == 1
    act(r, 'spyEnd')
    summary = e.snapshot(r, 'y2')['game']['summary']
    assert [len(x['players']) for x in summary['spyRounds']] == [5, 3, 3]


def test_round_cannot_start_when_every_participant_left():
    r = room(False)
    for pid in ('y1', 'y2', 'r1', 'r2'):
        command(r, pid, {'action': 'leave'})
    with pytest.raises(e.RuleError, match='opuścili'):
        act(r, 'spyNext')
    act(r, 'spyFinish')
    assert r['game']['state'] == 'GAME_FINISHED'
