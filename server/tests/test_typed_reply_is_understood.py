"""A typed reply to the question on screen.

Two faults, both of which ended with the founder worse off than if the app had
said nothing:

1. The same question came back with no word about why. The nudge was suppressed
   whenever slot extraction returned anything, and extraction returns the
   category and the stage from almost any sentence - including ones already
   answered. So "Home decor" typed at a question about ad spend taught the model
   nothing, recorded nothing, and got the question back in silence.

2. "25k", "25 thousand" and "2 lakh" were read as 25, 25 and 2. Recording a
   figure five orders of magnitude out, with the founder's own provenance on it,
   is worse than recording nothing at all. Lakh and crore are the ordinary units
   in this market.
"""

import pytest

from app.models.schemas import ChatMessageInput
from app.questionnaire.store import question_store
from app.questionnaire.tracker import _bind_free_text, _numbers_in, process_chat_turn

TRADING = {
    "s1_stage": "already_selling",
    "s1_category": ["Home"],
    "s1_geography": "pan_india",
    "s1_cod_share": "half_half",
    "s2_actual_orders": 300,
}


def _turn(message: str, answers=None):
    return process_chat_turn(
        ChatMessageInput(
            message=message,
            answers=dict(answers if answers is not None else TRADING),
            selected_question_id=None,
        )
    )


def _numeric_card():
    return question_store.as_dict()["s2_actual_marketing"]


def _band_card():
    return question_store.as_dict()["s2_actual_returns"]


# --------------------------------------------------------------------------
# 1. the silent re-ask
# --------------------------------------------------------------------------


@pytest.mark.parametrize("typed", ["Home decor", "I already sell", "xyzzy", "no idea mate"])
def test_an_unmatchable_reply_is_told_so_rather_than_re_asked(typed):
    result = _turn(typed)
    assert result.assistant_message.strip(), f"{typed!r} got the question back in silence"
    assert "could not match" in result.assistant_message.lower()


def test_the_question_that_could_not_be_matched_stays_on_screen():
    before = _turn("").next_card.question_id
    after = _turn("Home decor")
    assert after.next_card.question_id == before
    assert before not in after.answers


def test_a_reply_the_app_understood_draws_no_complaint():
    result = _turn("40000")
    assert not result.assistant_message.strip()
    assert result.answers["s2_actual_marketing"] == pytest.approx(40000)


def test_a_message_that_teaches_something_new_draws_no_complaint():
    """The guard is "nothing new", not "nothing at all" - but something genuinely
    new still has to pass quietly."""
    answers = {k: v for k, v in TRADING.items() if k != "s1_category"}
    result = _turn("I sell home decor", answers)
    assert not result.assistant_message.strip()


def test_the_opening_message_is_never_told_it_could_not_be_matched():
    """A founder's first sentence describes the business and answers nothing.
    Telling them it did not match is a poor hello."""
    result = process_chat_turn(
        ChatMessageInput(message="Hello, I need help evaluating my venture", answers={}, selected_question_id=None)
    )
    assert "could not match" not in (result.assistant_message or "").lower()


def test_a_long_description_is_not_treated_as_a_failed_answer():
    result = _turn("I sell luxury candles online across India and also at weekend stalls")
    assert "could not match" not in (result.assistant_message or "").lower()


def test_tapping_an_option_is_never_complained_about():
    result = process_chat_turn(
        ChatMessageInput(message="", answers=dict(TRADING), selected_question_id="s2_actual_marketing")
    )
    assert "could not match" not in (result.assistant_message or "").lower()


# --------------------------------------------------------------------------
# 2. the scale words
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "typed,expected",
    [
        ("40000", 40000),
        ("40,000", 40000),
        ("25k", 25000),
        ("25K", 25000),
        ("about 25 thousand", 25000),
        ("2 lakh", 200000),
        ("2.5 lakh", 250000),
        ("1 lac", 100000),
        ("3 lakhs", 300000),
        ("1.5 crore", 15000000),
        ("3 cr", 30000000),
        ("2 million", 2000000),
        ("₹40000", 40000),
        ("0", 0),
    ],
)
def test_a_written_amount_is_read_at_its_real_size(typed, expected):
    assert _bind_free_text(_numeric_card(), typed) == pytest.approx(expected)


@pytest.mark.parametrize("typed", ["25 kg of wax", "25 km away", "25 crates"])
def test_a_unit_that_merely_starts_like_a_scale_word_is_not_one(typed):
    """"k" must not swallow "kg", and "cr" must not swallow "crates"."""
    assert _numbers_in(typed) == [25.0]


@pytest.mark.parametrize(
    "typed,expected",
    [("3", "under_5"), ("about 12", "10_20"), ("40", "above_35"), ("20 to 35", "20_35")],
)
def test_percentage_bands_are_unaffected(typed, expected):
    assert _bind_free_text(_band_card(), typed) == expected


def test_a_lakh_answer_survives_the_whole_turn():
    """End to end, not just the helper - this is the figure that gets recorded."""
    result = _turn("2 lakh")
    assert result.answers["s2_actual_marketing"] == pytest.approx(200000)
    assert not result.assistant_message.strip()


# --------------------------------------------------------------------------
# 3. the same units, through the free-text extractor
# --------------------------------------------------------------------------
#
# Same blind spot, different route in. The binding path above reads a reply to
# the question on screen; this one reads a sentence and pulls slots out of it.
# "my price is 2 lakh" set an average order value of 2.


from app.questionnaire.mapper import parse_free_text_metrics  # noqa: E402


@pytest.mark.parametrize(
    "sentence,slot,expected",
    [
        ("my price is 2 lakh", "average_order_value", 200000),
        ("my price is 1200", "average_order_value", 1200),
        ("aov of 25k", "average_order_value", 25000),
        ("₹1.5 lakh product", "average_order_value", 150000),
        ("i get 25k visitors a month", "monthly_visitors", 25000),
        ("i get 18000 visitors a month", "monthly_visitors", 18000),
        ("50 orders a day", "daily_packing_limit", 50),
        ("2 lakh orders a day", "daily_packing_limit", 200000),
        ("starting with 3 lakh capital", "starting_cash", 300000),
        ("starting with 300000 capital", "starting_cash", 300000),
        ("budget of 80k", "starting_cash", 80000),
    ],
)
def test_the_extractor_reads_an_amount_at_its_real_size(sentence, slot, expected):
    assert parse_free_text_metrics(sentence).get(slot) == pytest.approx(expected)


def test_a_percentage_is_never_scaled_by_a_neighbouring_word():
    assert parse_free_text_metrics("14% returns")["return_rate"] == pytest.approx(0.14)


def test_a_weight_is_not_an_amount_of_money():
    """The word boundary that keeps "kg" from reading as "k"."""
    extracted = parse_free_text_metrics("i use 25 kg of wax a month")
    assert "average_order_value" not in extracted
    assert "starting_cash" not in extracted


def test_both_paths_share_one_table():
    """Two copies of this table is how they drift apart again."""
    from app.questionnaire import mapper, tracker

    assert tracker.SCALE_WORDS is mapper.SCALE_WORDS


def test_the_capstone_brief_still_reads_correctly():
    """The demo types plain numbers - this must not have moved them."""
    extracted = parse_free_text_metrics(
        "A typical order is about 1200 rupees and i get 18000 visitors a month"
    )
    assert extracted["monthly_visitors"] == pytest.approx(18000)
