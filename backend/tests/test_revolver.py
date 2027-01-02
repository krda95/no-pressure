import asyncio
import copy
import json

import pytest
from pydantic import ValidationError

from app import engine as e, main, revolver
from app.cards import IncompleteBatch, LetterBatch, OpenAIProvider, validate_cards
from app.main import RevolverConfig, command


def room(playing=False, words=6, attempts=5):
    players = [dict(id=pid, nickname=pid, team=team, waiting=False, connected=True)
               for pid, team in [("host", "yellow" if playing else "neutral"),
                                 ("y1", "yellow"), ("y2", "yellow"),
                                 ("r1", "red"), ("r2", "red")]]
    r = dict(id="revolver-room", admin="host", players=players, game=None, games=[], generated=[])
    command(r, "host", dict(action="setup", config=dict(game_type="revolver", category="General",
                          admin_playing=playing, word_count=words, max_attempts=attempts)))
    main.add_cards(r, [dict(id=f"c{i}", word=f"sekret{i}") for i in range(words)])
    r["game"]["refilling"] = False
    return r


def act(r, action, actor=None, **fields):
    g = r["game"]
    command(r, actor or r["admin"], dict(action="revolver" + action, gameId=g["id"],
                                      revision=g["revision"], **fields))


@pytest.mark.parametrize("field,value", [("word_count", 0), ("word_count", 101), ("word_count", True),
                                          ("max_attempts", 0), ("max_attempts", 21), ("max_attempts", 1.5),
                                          ("category", "")])
def test_config_validation(field, value):
    with pytest.raises(ValidationError):
        RevolverConfig.model_validate(dict(game_type="revolver", category="General") | {field: value})
    assert RevolverConfig(game_type="revolver", category="General").max_attempts == 5


def test_minimum_players_each_team_and_maximum():
    r = room()
    config = r["game"]["config"]
    r["players"][1]["waiting"] = True
    with pytest.raises(e.RuleError):
        revolver.new_game(r, config)
    r["players"].append(dict(id="r3", nickname="r3", team="red", waiting=False))
    with pytest.raises(e.RuleError, match="2 aktywnych"):
        revolver.new_game(r, config)
    r["players"].extend(dict(id=str(i), nickname=str(i), team="yellow", waiting=False) for i in range(20))
    with pytest.raises(e.RuleError, match="20"):
        revolver.new_game(r, config)


def test_nonplaying_admin_waiting_and_left_excluded():
    r = room(True)
    r["players"].extend(dict(id=str(i), nickname=str(i), team="yellow", waiting=i == 0, left=i == 1)
                        for i in range(2))
    g = revolver.new_game(r, r["game"]["config"] | {"admin_playing": False})
    assert g["queues"] == dict(yellow=["y1", "y2"], red=["r1", "r2"])
    r["players"][0]["team"] = "neutral"
    with pytest.raises(e.RuleError, match="administrator"):
        revolver.new_game(r, g["config"] | {"admin_playing": True})


def test_roster_is_checked_again_before_start_but_disconnect_keeps_place():
    r = room()
    r["players"][1]["connected"] = False
    act(r, "Start")
    assert "y1" in r["game"]["queues"]["yellow"]
    r = room()
    command(r, "y1", dict(action="leave"))
    with pytest.raises(e.RuleError, match="2 aktywnych"):
        act(r, "Start")
    r = room(True)
    command(r, "y1", dict(action="leave"))
    act(r, "Start")
    assert r["game"]["queues"]["yellow"] == ["host", "y2"]


def test_normal_streaming_threshold_cannot_start_partial_revolver_deck():
    r = room(words=20)
    r["game"].update(queue=[], state="GENERATING")
    main.add_cards(r, [dict(id=str(i), word=f"nowe{i}") for i in range(main.START_CARDS)])
    assert r["game"]["state"] == "GENERATING"
    with pytest.raises(e.RuleError):
        act(r, "Start")


def test_unequal_teams_guessers_rotate_and_remain_fixed_during_word():
    r = room(True)  # 3 vs 2; every player must guess.
    g = r["game"]
    act(r, "Start")
    seen = {t: [] for t in e.TEAMS}
    for i in range(6):
        before = dict(g["word"]["guessers"])
        assert len(set(before.values())) == 2
        for t in e.TEAMS:
            seen[t].append(before[t])
        act(r, "Wrong")
        assert before == g["word"]["guessers"]
        act(r, "Skip")
    assert g["state"] == "GAME_FINISHED" and g["index"] == 6
    assert all(set(seen[t]) == set(g["queues"][t]) for t in e.TEAMS)


@pytest.mark.parametrize("size", range(2, 11))
@pytest.mark.parametrize("wrong", [0, 1, 2])
def test_everyone_answers_and_gives_clues_whatever_the_team_size(size, wrong):
    # Guesser rotation must not lock step with the alternating starting team.
    words = 6 * size  # large teams need a few cycles before everyone has given a clue
    r = room(words=words)
    r["players"] = [r["players"][0]] + [
        dict(id=f"{t}{i}", nickname=f"{t}{i}", team=t, waiting=False, connected=True)
        for t in e.TEAMS for i in range(size)]
    g = r["game"] = revolver.new_game(r, r["game"]["config"])
    main.add_cards(r, [dict(id=f"n{i}", word=f"inne{i}") for i in range(words)])
    act(r, "Start")
    everyone = {p for q in g["queues"].values() for p in q}
    guessing = dict.fromkeys(everyone, 0)
    answered, clued = set(), set()
    while g["state"] == "WORD_ACTIVE":
        for p in g["word"]["guessers"].values():
            guessing[p] += 1
        for turn in range(wrong + 1):
            w = g["word"]
            answered.add(w["guessers"][w["team"]])
            clued.add(w["clueGiver"])
            act(r, "Wrong" if turn < wrong else "Correct")
    assert set(guessing.values()) == {6}
    assert answered == everyone and clued == everyone


def test_next_turn_preview_matches_what_a_wrong_answer_does():
    r = room(True, attempts=2)
    g = r["game"]
    act(r, "Start")
    for expected in ["red", "yellow", "red", None]:
        upcoming = e.snapshot(r, "r1")["game"]["word"]["upcoming"]
        assert (upcoming and upcoming["team"]) == expected
        before = copy.deepcopy(g)
        act(r, "Wrong")
        if expected:
            assert upcoming == dict(team=g["word"]["team"], clueGiver=g["word"]["clueGiver"])
        else:
            assert g["index"] == before["index"] + 1
    # When the opponents are out of attempts, the same team continues.
    g["word"]["attempts"][e.TEAMS[1 - e.TEAMS.index(g["word"]["team"])]] = 2
    team = g["word"]["team"]
    upcoming = e.snapshot(r, "r1")["game"]["word"]["upcoming"]
    act(r, "Wrong")
    assert upcoming == dict(team=team, clueGiver=g["word"]["clueGiver"]) and g["word"]["team"] == team


def test_clue_rotation_skips_guesser_wraps_and_continues_across_words():
    r = room(True)
    g = r["game"]
    act(r, "Start")
    assert g["word"]["guessers"]["yellow"] == "host"
    assert g["word"]["clueGiver"] == "y1"
    for expected in ["r2", "y2", "r2", "y1"]:
        act(r, "Wrong")
        w = g["word"]
        assert w["clueGiver"] == expected
        assert w["clueGiver"] != w["guessers"][w["team"]]
    cursor = g["clue_cursors"]["yellow"]
    act(r, "Skip")  # Red starts word 2, without resetting yellow's cursor.
    assert g["clue_cursors"]["yellow"] == cursor
    act(r, "Wrong")
    assert g["word"]["clueGiver"] == "y2"


def test_alternating_teams_and_starters_independent_of_winner():
    r = room()
    g = r["game"]
    act(r, "Start")
    assert g["word"]["team"] == "yellow"
    act(r, "Wrong")
    assert g["word"]["team"] == "red"
    act(r, "Correct")
    assert g["word"]["team"] == "red"  # previous winner does not affect starter
    act(r, "Skip")
    assert g["word"]["team"] == "yellow"


def test_exhaustion_consumes_both_teams_attempts_and_awards_no_points():
    r = room(attempts=2)
    g = r["game"]
    act(r, "Start")
    for team in ["yellow", "red", "yellow", "red"]:
        assert g["word"]["team"] == team
        act(r, "Wrong")
    assert g["index"] == 1 and g["scores"] == dict(yellow=0, red=0)
    assert g["word"]["attempts"] == dict(yellow=0, red=0)


def test_correct_skip_last_word_and_cumulative_scores():
    r = room(words=2)
    g = r["game"]
    act(r, "Start")
    act(r, "Score", team="red", delta=-1)
    act(r, "Correct")
    assert e.total_scores(r) == dict(yellow=1, red=-1)
    act(r, "Skip")
    assert g["state"] == "GAME_FINISHED"
    s = e.snapshot(r, "host")["game"]["summary"]
    assert s["completedWords"] == 2 and not s["endedEarly"]
    command(r, "host", dict(action="lobby"))
    assert r["game"] is None and not r.get("spares")
    # Existing games still use the common room totals.
    command(r, "host", dict(action="setup", config=dict(game_type="letter", rounds=1, duration=60,
                          category="General", difficulty="Medium", language="pl", mode="team")))
    assert e.total_scores(r) == dict(yellow=1, red=-1)
    assert r["games"][0]["scores"] == dict(yellow=1, red=-1)


def test_only_clue_givers_receive_active_word_and_no_future_words():
    r = room(True)
    act(r, "Start")
    word = r["game"]["word"]
    for p in r["players"]:
        data = e.snapshot(r, p["id"])["game"]
        guessing = p["id"] in word["guessers"].values()
        assert ("card" in data["word"]) != guessing
        assert data["role"] == ("guesser" if guessing else "clue")
        assert "sekret1" not in json.dumps(data)
        if guessing:
            assert "sekret0" not in json.dumps(data)
    assert "host" in word["guessers"].values()
    with pytest.raises(e.RuleError, match="Zgadujący"):
        act(r, "Reveal")
    r["players"].append(dict(id="new", nickname="new", team="yellow", waiting=True, connected=True))
    assert e.snapshot(r, "new")["game"]["role"] == "spectator"
    assert "sekret0" not in json.dumps(e.snapshot(r, "new"))


def test_nonplaying_admin_reveal_resets_on_word_and_admin_transfer():
    r = room()
    act(r, "Start")
    assert "card" not in e.snapshot(r, "host")["game"]["word"]
    act(r, "Reveal")
    assert e.snapshot(r, "host")["game"]["word"]["card"]["word"] == "sekret0"
    act(r, "Skip")
    assert "card" not in e.snapshot(r, "host")["game"]["word"]
    act(r, "Reveal")
    command(r, "host", dict(action="transfer", player="y2"))
    assert "card" not in e.snapshot(r, "y2")["game"]["word"]  # new admin guesses this word
    assert "card" not in e.snapshot(r, "host")["game"]["word"]


def test_snapshot_and_roundtrip_reconnect_preserve_role_order_and_timer_absence():
    r = room(True)
    act(r, "Start")
    act(r, "Wrong")
    before = copy.deepcopy(r["game"])
    r = json.loads(json.dumps(r))  # Redis JSON serialization, without integration services
    for p in r["players"]:
        p["connected"] = False
        e.snapshot(r, p["id"])
    assert not e.tick(r["game"], 10**20)
    assert before == r["game"]


@pytest.mark.parametrize("action", ["Start", "Correct", "Wrong", "Skip", "Reveal", "Score", "Finish"])
def test_all_revolver_actions_admin_only(action):
    r = room()
    with pytest.raises(e.RuleError, match="Administrator"):
        act(r, action, actor="y1")


@pytest.mark.parametrize("action", ["resolve", "start", "reveal", "end", "confirm", "pause", "finishGame", "spyNext"])
def test_other_game_commands_cannot_bypass_revolver_permissions(action):
    r = room()
    act(r, "Start")
    with pytest.raises(e.RuleError):
        command(r, "host", dict(action=action))


def test_repeated_and_stale_commands_do_not_award_points_twice():
    r = room()
    act(r, "Start")
    g = r["game"]
    msg = dict(action="revolverCorrect", gameId=g["id"], revision=g["revision"])
    command(r, "host", msg)
    for stale in [msg, msg | {"gameId": "old"}, msg | {"revision": True}]:
        with pytest.raises(e.RuleError):
            command(r, "host", stale)
    assert g["scores"] == dict(yellow=1, red=0) and g["index"] == 1


@pytest.mark.parametrize("start", [False, True])
def test_early_finish_keeps_scores_and_does_not_count_unfinished_word(start):
    r = room()
    if start:
        act(r, "Start")
        act(r, "Correct")
    act(r, "Finish")
    g = e.snapshot(r, "host")["game"]
    assert g["state"] == "GAME_FINISHED" and g["summary"]["endedEarly"]
    assert g["summary"]["completedWords"] == int(start)
    assert "word" not in g
    command(r, "host", dict(action="lobby"))
    assert e.total_scores(r)["yellow"] == int(start)


def test_preview_is_optional_admin_only_and_removed_on_start():
    r = room()
    assert "preview" not in e.snapshot(r, "host")["game"]
    command(r, "host", dict(action="preview"))
    assert len(e.snapshot(r, "host")["game"]["preview"]) == 6
    assert "sekret0" not in json.dumps(e.snapshot(r, "y1"))
    act(r, "Start")
    assert "preview" not in e.snapshot(r, "host")["game"]
    with pytest.raises(e.RuleError):
        command(r, "host", dict(action="preview"))


def test_word_only_schema_shared_room_exclusions_and_single_words():
    assert OpenAIProvider("revolver").batch_schema is LetterBatch
    cards = validate_cards([{"word": "Wulkan"}, {"word": "wulkan"}, {"word": "dwa słowa"},
                            {"word": "Pies"}, {"word": "Księżyc"}], ["pies"], game_type="revolver")
    assert [c["word"] for c in cards] == ["Wulkan", "Księżyc"]
    assert all("forbidden_words" not in c for c in cards)


def test_generation_requires_whole_deck_and_never_refills_during_play(monkeypatch):
    async def run():
        r = room(words=3)
        g = r["game"]
        g.update(state="GENERATING", queue=[], refilling=True)
        main.add_cards(r, [dict(id="a", word="Lawa")])
        assert g["state"] == "GENERATING"
        with pytest.raises(e.RuleError):
            act(r, "Start")
        calls = []

        async def fake_generation(rid, gid, config, excluded, count):
            calls.append((count, excluded))

        monkeypatch.setattr(main, "generation", fake_generation)
        main.launch(r)
        await main.tasks[r["id"]]
        assert calls == [(2, list(r["generated"]))]
        main.add_cards(r, [dict(id="b", word="Góra"), dict(id="c", word="Szczyt"), dict(id="d", word="Erupcja")])
        assert g["state"] == "READY" and len(g["queue"]) == 3
        assert "erupcja" in r["generated"]  # even reviewed surplus is reserved
        main.launch(r)
        act(r, "Start")
        main.launch(r, force=True)
        assert len(calls) == 1
        main.tasks.pop(r["id"], None)

    asyncio.run(run())


def test_partial_generation_retry_keeps_progress(monkeypatch):
    async def run():
        r = room(words=3)
        g = r["game"]
        g.update(state="GENERATING", queue=[], refilling=True)

        class Repo:
            async def get(self, rid):
                return r

        async def persist(room):
            return True

        async def partial(provider, config, excluded, count, retries, publish):
            cards = [dict(id="a", word="Lawa")]
            await publish(cards)
            raise IncompleteBatch(cards)

        monkeypatch.setattr(main, "repo", Repo())
        monkeypatch.setattr(main, "persist", persist)
        monkeypatch.setattr(main, "generate_batch", partial)
        await main.generation(r["id"], g["id"], g["config"], [], 3)
        assert g["state"] == "GENERATING" and g["error"] and not g["refilling"]
        assert len(g["queue"]) == 1 and r["generated"].count("lawa") == 1
        command(r, "host", dict(action="retry"))
        assert g["refilling"] and not g["error"]

        async def rest(provider, config, excluded, count, retries, publish):
            assert count == 2 and "lawa" in excluded
            cards = [dict(id="b", word="Góra"), dict(id="c", word="Szczyt")]
            await publish(cards)
            return cards

        monkeypatch.setattr(main, "generate_batch", rest)
        await main.generation(r["id"], g["id"], g["config"], list(r["generated"]), 2)
        assert g["state"] == "READY" and len(g["queue"]) == 3 and not g["refilling"]

    asyncio.run(run())


@pytest.mark.parametrize('yellow_size,red_size', [(2, 2), (3, 3), (3, 2), (2, 5), (10, 10)])
def test_active_and_preview_pairs_always_have_distinct_people_through_full_game(yellow_size, red_size):
    r = room(words=40, attempts=4)
    r['players'] = [r['players'][0]] + [
        dict(id=f'{team}{i}', nickname=f'{team}{i}', team=team, waiting=False, connected=True)
        for team, size in [('yellow', yellow_size), ('red', red_size)] for i in range(size)
    ]
    r['game'] = revolver.new_game(r, r['game']['config'])
    main.add_cards(r, [dict(id=str(i), word=f'haslo{i}') for i in range(40)])
    act(r, 'Start')
    step = 0
    while r['game']['state'] == 'WORD_ACTIVE':
        r = json.loads(json.dumps(r))
        g = r['game']
        w = e.snapshot(r, 'host')['game']['word']
        assert w['clueGiver'] != w['guessers'][w['team']]
        if w['upcoming']:
            upcoming = w['upcoming']
            assert upcoming['clueGiver'] != w['guessers'][upcoming['team']]
        current_word = w['id']
        # Cover team switches, exhausted attempts, correct guesses and skipped words.
        action = 'Correct' if step % 17 == 0 else 'Skip' if step % 19 == 0 else 'Wrong'
        act(r, action)
        if action == 'Wrong' and g['state'] == 'WORD_ACTIVE' and g['word']['id'] == current_word:
            assert w['upcoming'] == dict(team=g['word']['team'], clueGiver=g['word']['clueGiver'])
        step += 1


def test_invalid_stored_self_pair_is_never_sent_to_players():
    r = room()
    act(r, 'Start')
    w = r['game']['word']
    w['clueGiver'] = w['guessers'][w['team']]
    with pytest.raises(e.RuleError, match='różnymi'):
        e.snapshot(r, 'host')
    r['game']['queues'][w['team']] = [w['clueGiver']]
    with pytest.raises(e.RuleError, match='Brak podpowiadającego'):
        revolver.next_clue(r['game'], w['team'])


def test_absent_clue_giver_is_replaced_by_a_teammate_without_losing_an_attempt():
    r = room(True)  # Three yellow, two red.
    act(r, 'Start')
    g = r['game']
    w = g['word']
    before = copy.deepcopy(w)
    team = w['team']
    assert team == 'yellow' and e.snapshot(r, 'host')['game']['word']['canSkipPlayer']
    with pytest.raises(e.RuleError, match='Administrator'):
        act(r, 'SkipPlayer', actor='y1')
    act(r, 'SkipPlayer')
    assert w['clueGiver'] not in (before['clueGiver'], w['guessers'][team])
    assert w['clueGiver'] in g['queues'][team]
    for key in ('id', 'team', 'card', 'guessers', 'attempts'):
        assert w[key] == before[key]
    act(r, 'Wrong')
    assert w['team'] == 'red' and not e.snapshot(r, 'host')['game']['word']['canSkipPlayer']
    with pytest.raises(e.RuleError, match='zastąpić'):
        act(r, 'SkipPlayer')
