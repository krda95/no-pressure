import asyncio
import copy
import json

import pytest
from pydantic import ValidationError

from app import engine as e, main, revolver
from app.main import RevolverConfig, command
from app.revolver_ai import Speech, respond
from test_revolver import act, room


def ai_room(team="yellow"):
    r = room(playing=True, words=6)
    # Three humans, including the playing host. The bot fills the fourth seat.
    ids = ("host", "r1", "r2") if team == "yellow" else ("host", "y1", "r1")
    r["players"] = [p for p in r["players"] if p["id"] in ids]
    g = r["game"] = revolver.new_game(r, r["game"]["config"] | {"ai_team": team})
    main.add_cards(r, [dict(id=f"c{i}", word=f"sekret{i}") for i in range(6)])
    g["refilling"] = False
    act(r, "Start")
    return r


def speak(r, text, actor="host"):
    act(r, "Text", actor=actor, text=text, wordId=r["game"]["word"]["id"])


def complete_bot(r, text):
    g = r["game"]
    kind, actor = revolver.expected_speaker(g)
    assert actor == g["bot"]["id"]
    revolver.record_text(g, kind, actor, text)


def test_config_and_three_humans_plus_bot_in_roster_and_rotation():
    assert RevolverConfig(game_type="revolver", category="General").ai_team is None
    with pytest.raises(ValidationError):
        RevolverConfig(game_type="revolver", category="General", ai_team="neutral")
    r = ai_room()
    g = r["game"]
    bot = g["bot"]
    assert g["queues"] == dict(yellow=["host", bot["id"]], red=["r1", "r2"])
    assert len(e.snapshot(r, "host")["players"]) == 4
    assert len(r["players"]) == 3  # No bot credentials, session or lobby slot.
    assert revolver.expected_speaker(g) == ("clue", bot["id"])
    act(r, "Skip")
    assert g["word"]["guessers"]["yellow"] == bot["id"]
    act(r, "Finish")
    command(r, "host", dict(action="lobby"))
    assert len(e.snapshot(r, "host")["players"]) == 3


def test_missing_human_partner_and_total_limit():
    r = room()
    c = r["game"]["config"] | {"ai_team": "yellow"}
    r["players"] = [p for p in r["players"] if p["team"] != "yellow"]
    with pytest.raises(e.RuleError, match="partnera"):
        revolver.new_game(r, c)
    r = room(True)
    r["players"].extend(dict(id=str(i), team="red", waiting=False) for i in range(15))
    with pytest.raises(e.RuleError, match="20"):
        revolver.new_game(r, c | {"admin_playing": True})


def test_bot_on_red_team_and_human_leaving_before_start():
    r = ai_room("red")
    g = r["game"]
    assert len(g["queues"]["red"]) == len(g["queues"]["yellow"]) == 2
    assert g["bot"]["id"] in g["queues"]["red"]
    act(r, "Skip")
    assert g["word"]["guessers"]["red"] == g["bot"]["id"]
    # Revalidate a roster containing the synthetic player after a human leaves.
    g.update(state="READY", word=None)
    g["queue"] = [dict(id=str(i), word=f"inne{i}") for i in range(g["config"]["word_count"])]
    command(r, "r1", dict(action="leave"))
    with pytest.raises(e.RuleError, match="2 aktywnych"):
        act(r, "Start")


def test_guessing_context_excludes_secret_and_future_cards_and_keeps_both_teams_history():
    r = ai_room()
    act(r, "Skip")  # The AI now guesses. Red starts.
    g = r["game"]
    speak(r, "morze", "r1")
    speak(r, "statek", "r2")
    act(r, "Wrong")
    speak(r, "plaża")
    context = revolver.ai_context(g)
    assert context["role"] == "guess" and "target" not in context
    assert [item["text"] for item in context["history"]] == ["morze", "statek", "plaża"]
    assert {item["team"] for item in context["history"]} == {"red", "yellow"}
    assert "sekret" not in json.dumps(context)
    assert "sekret" not in json.dumps(e.snapshot(r, "r2"))
    # A new word has a fresh transcript and no model conversation memory.
    act(r, "Skip")
    assert not g["word"]["history"]


def test_text_permissions_sequence_and_judging():
    r = ai_room()
    g = r["game"]
    with pytest.raises(e.RuleError, match="kolej AI"):
        speak(r, "obejście")
    with pytest.raises(e.RuleError, match="Najpierw"):
        act(r, "Correct")
    complete_bot(r, "podpowiedź")
    with pytest.raises(e.RuleError, match="innego gracza"):
        speak(r, "odpowiedź", "r1")
    speak(r, "odpowiedź")
    with pytest.raises(e.RuleError, match="ocenić"):
        speak(r, "druga odpowiedź")
    act(r, "Wrong")
    # Red's clue giver can write, while the moderator can transcribe the guess.
    speak(r, "przeciwnik", "r2")
    speak(r, "odpowiedź przeciwnika")
    act(r, "Correct")
    assert g["scores"] == dict(yellow=0, red=1)


def test_request_authorization_duplicates_and_stale_text():
    r = ai_room()
    with pytest.raises(e.RuleError, match="Administrator"):
        act(r, "AI", actor="r1", wordId=r["game"]["word"]["id"])
    with pytest.raises(e.RuleError, match="Stale word"):
        act(r, "AI", wordId="old")
    w = r["game"]["word"]
    act(r, "AI", wordId=w["id"])
    with pytest.raises(e.RuleError, match="już odpowiada"):
        act(r, "AI", wordId=w["id"])
    assert w["ai_request"]
    before = copy.deepcopy(r)
    with pytest.raises(e.RuleError, match="Stale action"):
        command(r, "host", dict(action="revolverText", gameId=r["game"]["id"], revision=-1,
                                 wordId=w["id"], text="stare"))
    assert r == before


@pytest.mark.parametrize("text", ["", "dwa słowa", "!", "a" * 101, None])
def test_invalid_clues(text):
    with pytest.raises(e.RuleError):
        revolver.validate_text(text, "clue")


def test_provider_receives_only_allowlisted_context_and_checks_clue():
    async def run():
        r = ai_room()
        context = revolver.ai_context(r["game"])
        assert context["target"] == "sekret0"

        class Provider:
            async def structured(self, instructions, data, schema):
                assert json.loads(data) == context and schema is Speech
                return Speech(text="podpowiedź")

        assert await respond(Provider(), context) == "podpowiedź"
        context["history"] = [dict(kind="clue", text="podpowiedź")]
        with pytest.raises(e.RuleError, match="Repeated"):
            await respond(Provider(), context)
        context["history"] = []
        context["target"] = "podpowiedź"
        with pytest.raises(e.RuleError, match="Invalid AI"):
            await respond(Provider(), context)
    asyncio.run(run())


def test_launch_runs_only_one_requested_utterance_and_never_generates_cards(monkeypatch):
    async def run():
        from app import revolver_ai
        r = ai_room()
        g = r["game"]
        calls = []

        class Repo:
            async def get(self, rid):
                return r

        async def persist(room):
            return True

        async def respond(provider, context):
            calls.append(context)
            await asyncio.sleep(0)
            return "podpowiedź"

        monkeypatch.setattr(main, "repo", Repo())
        monkeypatch.setattr(main, "persist", persist)
        monkeypatch.setattr(revolver_ai, "respond", respond)
        monkeypatch.setattr(main, "ai_tasks", {})
        main.launch(r)
        assert not main.ai_tasks
        act(r, "AI", wordId=g["word"]["id"])
        main.launch(r)
        task = main.ai_tasks[r["id"]][1]
        main.launch(r)
        assert main.ai_tasks[r["id"]][1] is task
        await task
        assert len(calls) == 1 and len(g["word"]["history"]) == 1
        main.launch(r)
        assert not main.ai_tasks
    asyncio.run(run())


@pytest.mark.parametrize("mode", ["ok", "error", "skip", "replace", "new_request"])
def test_async_response_persistence_errors_and_stale_results(monkeypatch, mode):
    async def run():
        from app import revolver_ai
        r = ai_room()
        g = r["game"]
        act(r, "AI", wordId=g["word"]["id"])
        w = g["word"]
        args = r["id"], g["id"], w["id"], w["ai_request"], revolver.ai_context(g)
        saved = []

        class Repo:
            async def get(self, rid):
                return r

        async def persist(room):
            saved.append(copy.deepcopy(room))

        async def respond(provider, context):
            if mode == "error":
                raise RuntimeError("provider failure")
            if mode == "skip":
                act(r, "Skip")
            if mode == "replace":
                r["game"] = None
            if mode == "new_request":
                w["ai_request"] = "different"
            return "podpowiedź"

        monkeypatch.setattr(main, "repo", Repo())
        monkeypatch.setattr(main, "persist", persist)
        monkeypatch.setattr(revolver_ai, "respond", respond)
        await main.revolver_ai(*args)
        if mode == "ok":
            assert w["history"][0]["text"] == "podpowiedź" and not w["ai_request"]
            assert len(saved) == 1
        elif mode == "error":
            assert w["ai_error"] and not w["ai_request"] and not w["history"]
            act(r, "AI", wordId=w["id"])
            assert w["ai_request"] and not w["ai_error"]
        else:
            assert not saved and not w["history"]
    asyncio.run(run())


def test_letter_case_never_changes_what_the_ai_receives_or_accepts():
    contexts = []
    for clue in ("Żółty", "żółty", "ŻÓŁTY"):
        r = ai_room()
        act(r, "Skip")  # The AI now guesses. Red starts.
        speak(r, clue, "r1")
        speak(r, "Słońce" if clue == "Żółty" else "SŁOŃCE", "r2")
        act(r, "Wrong")
        speak(r, "Lato")
        # Players still see their own spelling.
        assert r["game"]["word"]["history"][0]["text"] == clue
        contexts.append([item["text"] for item in revolver.ai_context(r["game"])["history"]])
    assert contexts == [["żółty", "słońce", "lato"]] * 3

    async def reply(text, target, history=()):
        class Provider:
            async def structured(self, instructions, data, schema):
                return Speech(text=text)
        return await respond(Provider(), dict(role="clue", target=target, history=list(history)))

    with pytest.raises(e.RuleError, match="Repeated"):
        asyncio.run(reply("ŻÓŁTY", "słońce", [dict(kind="clue", text="żółty")]))
    with pytest.raises(e.RuleError, match="Invalid AI"):
        asyncio.run(reply("SŁOŃCE", "Słońce"))
