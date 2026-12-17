"""Nine things a founder hit in a live demo, each one a test.

Every case here was reported from an actual run-through, not imagined. The
comments say what the founder saw, because that is the part worth not breaking
again.
"""

from app.models.schemas import ChatMessageInput, CurrencyCode
from app.questionnaire.catalog import QUESTION_CATALOG, RETIRED_QUESTION_IDS
from app.questionnaire.store import QuestionStore
from app.questionnaire.tracker import process_chat_turn

IDEA = (
    "I want to open a luxury candle business, want to sell online on Instagram "
    "and also setting up offline stalls"
)


def _open():
    return process_chat_turn(ChatMessageInput(message=IDEA, answers={}))


def _say(prev, text):
    return process_chat_turn(
        ChatMessageInput(
            message=text,
            answers=prev.answers,
            answer_sources=prev.answer_sources,
            current_twin=prev.twin,
        )
    )


# --- 1. typing an answer instead of tapping one ---------------------------

def test_a_typed_answer_is_an_answer():
    """Typing the option rather than tapping it used to bind to nothing, so the
    same question came straight back with no word about why."""
    r = _open()
    asked = r.next_card.question_id
    label = next(o.label for o in r.next_card.options if not o.is_not_sure)

    out = _say(r, label)
    assert asked in out.answers, f"typing {label!r} left {asked} unanswered"
    assert out.next_card is None or out.next_card.question_id != asked


def test_a_number_lands_in_the_band_that_contains_it():
    """"20%" at a margin question is an answer, not noise."""
    from app.questionnaire.tracker import _bind_free_text

    card = QUESTION_CATALOG["s5_margin_range"]
    bound = _bind_free_text(card, "about 20%")
    assert bound is not None, "20% matched no margin band"
    assert bound in {o.id for o in card.options}


def test_a_bare_number_is_not_matched_by_a_digit_in_some_label():
    """"3" is a substring of the label "About 20 to 35". Matching on that
    recorded a founder's 3% return rate as 20-35%, and nothing downstream ever
    admitted the figure was invented - a wrong answer is worse than none."""
    from app.questionnaire.tracker import _bind_free_text

    card = QUESTION_CATALOG["s2_actual_returns"]
    assert _bind_free_text(card, "3") == "under_5"
    assert _bind_free_text(card, "40") == "above_35"
    assert _bind_free_text(card, "about 12") == "10_20"


def test_both_edges_of_a_band_pick_that_band():
    from app.questionnaire.tracker import _bind_free_text

    assert _bind_free_text(QUESTION_CATALOG["s2_actual_returns"], "20 to 35") == "20_35"


def test_a_single_stray_character_matches_nothing():
    from app.questionnaire.tracker import _bind_free_text

    assert _bind_free_text(QUESTION_CATALOG["s2_actual_returns"], "u") is None


def test_something_unmatchable_says_so_rather_than_repeating():
    """Re-asking in silence reads as though the app ignored them."""
    r = _say(_open(), "banana republic zzz")
    assert r.next_card is not None
    assert "could not match" in r.assistant_message.lower()


def test_the_opening_message_is_never_called_unmatchable():
    """The first sentence describes the business; it answers nothing, and
    saying so is a poor hello."""
    r = process_chat_turn(ChatMessageInput(message="Hello, I need help with my venture"))
    assert r.assistant_message == ""


# --- 2. the GST slab is ours to work out ----------------------------------

def test_nobody_is_asked_to_classify_their_own_product_for_tax():
    assert "s5_gst_rate" not in QUESTION_CATALOG
    assert "s5_gst_rate" in RETIRED_QUESTION_IDS


def test_a_store_that_already_holds_a_retired_question_drops_it(tmp_path):
    """Reconciling only ever *adds*, so without this a deployed environment
    would go on asking a deleted question forever."""
    import json

    path = tmp_path / "questions.json"
    seed = QuestionStore(path=path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = raw["questions"] if isinstance(raw, dict) else raw
    items.append(
        {
            "question_id": "s5_gst_rate",
            "stage": 5,
            "stage_title": "Tax",
            "prompt": "Which GST slab applies?",
            "selection_type": "single_choice",
            "options": [{"id": "gst_18", "label": "18%"}],
        }
    )
    path.write_text(json.dumps({"questions": items, "removed": []}), encoding="utf-8")

    assert "s5_gst_rate" not in QuestionStore(path=path).as_dict()


def test_retiring_a_question_twice_writes_nothing_the_second_time(tmp_path):
    path = tmp_path / "questions.json"
    QuestionStore(path=path)
    first = path.read_text(encoding="utf-8")
    QuestionStore(path=path)
    assert path.read_text(encoding="utf-8") == first


def test_the_slab_is_inferred_from_what_is_being_sold():
    from app.questionnaire.mapper import build_twin_from_state

    food, _ = build_twin_from_state(
        {"s1_category": ["Food"], "s1_geography": "pan_india", "s5_exact_aov": 600}, {}
    )
    home, _ = build_twin_from_state(
        {"s1_category": ["Home"], "s1_geography": "pan_india", "s5_exact_aov": 600}, {}
    )
    assert food.gst_rate_pct > 0 and home.gst_rate_pct > 0
    assert food.gst_rate_pct != home.gst_rate_pct, "every product cannot be one slab"


# --- 3. the order-value question read like a cost question ----------------

def test_the_order_question_asks_what_a_customer_pays():
    """It feeds average_order_value - a selling price - but was worded in a way
    that invited a founder to type their cost."""
    prompt = QUESTION_CATALOG["s5_exact_aov"].prompt.lower()
    assert "customer pay" in prompt
    assert "cost" not in prompt


def test_a_reworded_prompt_reaches_a_store_that_already_had_the_question(tmp_path):
    """Existing cards are left exactly as they are so an admin's wording is never
    trampled - which also meant a question that asked for the wrong figure went on
    asking for it in every environment that had booted once, production included."""
    import json

    path = tmp_path / "questions.json"
    QuestionStore(path=path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    old = "What does a typical order come to? Enter your actual price if you know it."
    for q in raw["questions"]:
        if q["question_id"] == "s5_exact_aov":
            q["prompt"] = old
    path.write_text(json.dumps(raw), encoding="utf-8")

    assert "customer pay" in QuestionStore(path=path).as_dict()["s5_exact_aov"].prompt


def test_a_prompt_someone_rewrote_on_purpose_is_left_alone(tmp_path):
    """The correction is keyed on the old text, so it only replaces that."""
    import json

    path = tmp_path / "questions.json"
    QuestionStore(path=path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    mine = "Apna average order value batao"
    for q in raw["questions"]:
        if q["question_id"] == "s5_exact_aov":
            q["prompt"] = mine
    path.write_text(json.dumps(raw), encoding="utf-8")

    assert QuestionStore(path=path).as_dict()["s5_exact_aov"].prompt == mine


def test_the_cost_question_still_asks_for_cost():
    assert "cost" in QUESTION_CATALOG["s5_landed_unit_cost"].prompt.lower()


# --- 4. the business description was being overwritten --------------------

def test_a_reply_to_a_question_is_not_a_new_description_of_the_business():
    """Typing "20%" replaced "a luxury candle business..." with "20%", and that
    line is what the summary page reads back under "Here is what we understood"."""
    r = _say(_open(), "20%")
    assert "candle" in r.twin.idea_summary.lower()
    assert r.twin.idea_summary.strip() != "20%"


def test_the_opening_description_is_still_captured():
    assert "candle" in _open().twin.idea_summary.lower()


# --- the slab is ours to work out, and theirs to correct -------------------

def test_an_inferred_slab_is_marked_as_ours():
    """It drives the revenue every other line is taken from, so a founder has to
    be able to see we chose it rather than them."""
    from app.questionnaire.mapper import build_twin_from_state

    twin, _ = build_twin_from_state(
        {"s1_category": ["Home"], "s1_geography": "pan_india", "s5_exact_aov": 1200}, {}
    )
    assert twin.gst_rate_pct > 0
    assert "gst_rate_pct" in twin.assumed_fields


def test_no_gst_abroad_is_a_fact_and_not_a_guess():
    from app.questionnaire.mapper import build_twin_from_state

    twin, _ = build_twin_from_state(
        {"s1_category": ["Home"], "s1_geography": "international", "s5_exact_aov": 1200}, {}
    )
    assert twin.gst_rate_pct == 0.0
    assert "gst_rate_pct" not in twin.assumed_fields


def test_a_slab_the_founder_set_stops_being_marked_as_ours():
    """Editing it on the confirm screen drops it from assumed_fields, and that
    has to survive the next trip through the mapper."""
    from app.questionnaire.mapper import build_twin_from_state

    answers = {"s1_category": ["Home"], "s1_geography": "pan_india", "s5_exact_aov": 1200}
    twin, _ = build_twin_from_state(answers, {})
    twin.gst_rate_pct = 0.12
    twin.assumed_fields = [f for f in twin.assumed_fields if f != "gst_rate_pct"]

    again, _ = build_twin_from_state(answers, {}, base_twin=twin)
    assert again.gst_rate_pct == 0.12
    assert "gst_rate_pct" not in again.assumed_fields


def test_changing_the_slab_moves_revenue_and_tax_the_right_way():
    """A shelf price that includes GST holds more tax at a higher slab, so the
    revenue underneath it is smaller - the price does not rise to cover it."""
    from app.engine.calculator import run_full_simulation
    from app.questionnaire.mapper import build_twin_from_state

    base, _ = build_twin_from_state(
        {
            "s1_category": ["Home"],
            "s1_geography": "pan_india",
            "s5_exact_aov": 1200,
            "s1_stage": "already_selling",
            "s2_actual_orders": 300,
        },
        {},
    )
    assert base.price_includes_gst is True

    out = {}
    for pct in (0.05, 0.18):
        twin = base.model_copy(deep=True)
        twin.gst_rate_pct = pct
        out[pct] = run_full_simulation(twin).baseline

    assert out[0.18].net_revenue_ex_gst < out[0.05].net_revenue_ex_gst
    assert out[0.18].gst_collected > out[0.05].gst_collected
    assert out[0.18].net_monthly_profit < out[0.05].net_monthly_profit

    # The two halves still add back up to the one price.
    gross = out[0.05].net_revenue_ex_gst + out[0.05].gst_collected
    assert abs(gross - (out[0.18].net_revenue_ex_gst + out[0.18].gst_collected)) < 1.0


def test_a_price_that_excludes_gst_leaves_revenue_alone():
    """Tax goes on top instead of coming out, so the slab must not touch what
    the business actually earns."""
    from app.engine.calculator import run_full_simulation
    from app.questionnaire.mapper import build_twin_from_state

    base, _ = build_twin_from_state(
        {
            "s1_category": ["Home"],
            "s1_geography": "pan_india",
            "s5_exact_aov": 1200,
            "s1_stage": "already_selling",
            "s2_actual_orders": 300,
        },
        {},
    )
    rows = {}
    for pct in (0.0, 0.18):
        twin = base.model_copy(deep=True)
        twin.gst_rate_pct = pct
        twin.price_includes_gst = False
        rows[pct] = run_full_simulation(twin).baseline

    assert abs(rows[0.0].net_revenue_ex_gst - rows[0.18].net_revenue_ex_gst) < 1.0
    assert rows[0.18].gst_collected > 0


def test_a_slab_we_worked_out_is_worked_out_again_when_the_category_changes():
    """What it was derived *from* can change underneath it. A category guessed as
    Apparel at a 1,750 order gives 12%; correcting it to home decor has to give
    18%, or the screen says "we worked this out" beside a rate that no longer
    follows from anything on it."""
    from app.questionnaire.mapper import build_twin_from_state

    answers = {"s1_geography": "pan_india", "s5_exact_aov": 1750, "s1_category": ["Apparel"]}
    guessed, _ = build_twin_from_state(answers, {})
    assert guessed.gst_rate_pct == 0.12

    corrected, _ = build_twin_from_state(
        dict(answers, s1_category=["Home"]), {}, base_twin=guessed
    )
    assert corrected.gst_rate_pct == 0.18


def test_a_slab_the_founder_picked_survives_a_category_change():
    """Theirs is theirs. Re-deriving over the top would quietly undo the edit."""
    from app.questionnaire.mapper import build_twin_from_state

    answers = {"s1_geography": "pan_india", "s5_exact_aov": 1750, "s1_category": ["Apparel"]}
    twin, _ = build_twin_from_state(answers, {})
    twin.gst_rate_pct = 0.05
    twin.assumed_fields = [f for f in twin.assumed_fields if f != "gst_rate_pct"]

    after, _ = build_twin_from_state(dict(answers, s1_category=["Home"]), {}, base_twin=twin)
    assert after.gst_rate_pct == 0.05
    assert "gst_rate_pct" not in after.assumed_fields


def test_the_price_re_derives_the_slab_too():
    """Apparel crosses from 5% to 12% at 1,000, so the order value moves it."""
    from app.questionnaire.mapper import build_twin_from_state

    cheap, _ = build_twin_from_state(
        {"s1_geography": "pan_india", "s5_exact_aov": 800, "s1_category": ["Apparel"]}, {}
    )
    assert cheap.gst_rate_pct == 0.05

    dearer, _ = build_twin_from_state(
        {"s1_geography": "pan_india", "s5_exact_aov": 1750, "s1_category": ["Apparel"]},
        {},
        base_twin=cheap,
    )
    assert dearer.gst_rate_pct == 0.12
