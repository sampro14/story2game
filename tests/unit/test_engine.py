from __future__ import annotations

from story2game.engine import apply_choice, evaluate, initial_state, pick_ending, resolve
from story2game.schemas import Beat, Choice, Condition, Game


def test_conditions(game: Game) -> None:
    st = initial_state(game)
    st.flags.add("a")
    assert evaluate(None, st)
    assert evaluate(Condition(f="a"), st)
    assert not evaluate(Condition(f="b"), st)
    assert evaluate(Condition(rel=("kavya", 60)), st)
    assert not evaluate(Condition(rel=("kavya", 61)), st)
    assert evaluate(Condition(any=[Condition(f="b"), Condition(f="a")]), st)
    assert not evaluate(Condition(all=[Condition(f="b"), Condition(f="a")]), st)


def test_resolve_prefers_first_matching_variant(game: Game) -> None:
    beat = Beat.model_validate(
        {
            "s": "kavya",
            "t": "default",
            "v": [{"if": {"f": "x"}, "t": "x-line", "r": "m_x"}, {"if": {"f": "y"}, "t": "y-line"}],
        }
    )
    st = initial_state(game)
    assert resolve(beat, st).text == "default"  # type: ignore[union-attr]
    st.flags |= {"x", "y"}
    resolved = resolve(beat, st)
    assert resolved is not None and resolved.text == "x-line" and resolved.recall == "m_x"


def test_variant_only_beat_is_skipped_when_nothing_matches(game: Game) -> None:
    beat = Beat.model_validate({"s": "kavya", "v": [{"if": {"f": "x"}, "t": "only"}]})
    assert resolve(beat, initial_state(game)) is None


def test_apply_choice_clamps_trust_and_is_pure(game: Game) -> None:
    st = initial_state(game)
    choice = Choice(t="go", fx={"kavya": 15, "vikram": -15}, set=["f1"])
    for _ in range(5):
        st = apply_choice(st, choice)
    assert st.rel["kavya"] == 100
    assert st.rel["vikram"] == 0
    assert initial_state(game).rel["kavya"] == 60


def test_ending_fallback(game: Game) -> None:
    st = initial_state(game)
    assert pick_ending(game, st).id == "broken"  # type: ignore[union-attr]
    st.flags |= {"told_kavya", "plan_expose"}
    st.rel["arjun"] = 55
    assert pick_ending(game, st).id == "truth"  # type: ignore[union-attr]
