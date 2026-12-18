---
name: venturesim-financial-model
description: Rules the VentureSim P&L engine must obey. Read before changing server/app/engine/unit_economics.py, calculator.py, working_capital.py, projections.py, server/app/questionnaire/mapper.py, the BusinessDigitalTwin or ScenarioMetrics schemas, or adding a questionnaire card. Covers landed cost vs price, which orders owe which fee, GST, double-counting, and the rule that a question must be wired to the engine before it is asked.
---

# VentureSim financial model

`docs/FINANCIAL_CALCULATIONS.md` is the long-form reference. This file is the short list
of rules that have each already been broken once, with the test that stops it recurring.

## Where things live

| Concern | File |
|---|---|
| One month's unit economics and P&L | `server/app/engine/unit_economics.py` |
| Scenarios, levers, break-even path, observations | `server/app/engine/calculator.py` |
| Cash tied up in stock and receivables | `server/app/engine/working_capital.py` |
| Multi-month projection | `server/app/engine/projections.py` |
| Benchmark vs stated inputs, provenance | `server/app/engine/assumptions.py` |
| Answers to `BusinessDigitalTwin` | `server/app/questionnaire/mapper.py` |

`run_full_simulation(twin)` is the entry point, not `run_simulation`.

## The invariants

### 1. Landed cost does not follow the price

A supplier does not charge more because a higher price went on the shelf.
`twin.landed_unit_cost` holds the rupee cost per unit; `cogs_percentage` is only a
fallback way of expressing it.

When a scenario raises the price on the *same goods*, pass `hold_unit_cost=True`
(`resolve_unit_landed_cost`, `unit_economics.py:49`). The break-even solver and the price
lever both do. Two callers deliberately do **not**: the basket lever (*Increase Order Size
by 10%*), because more goods per order really does cost more to fill, and the
market-average column, where a benchmark's cost share belongs to that benchmark's own
order value.

> Held as a share of price, the solver had to outrun a cost rising beneath it: it reported
> a break-even price of **+121.8% and called it unviable** where the honest answer is
> **+25.8% and viable**. The overstatement was `1/(1-cogs)`, so thin margins were misled
> worst. Tests: `test_product_cost_per_order_does_not_follow_the_price`,
> `test_a_bigger_basket_still_costs_more_to_fill`.

### 2. Each cost is charged to the orders that actually incur it

Before adding a cost line, say out loud **which orders owe it**:

| Cost | Charged on |
|---|---|
| Forward shipping | every shipped order, **including** COD orders later refused |
| Reverse shipping | returned prepaid orders |
| COD RTO | refused COD orders, **reverse leg only** - the forward leg is already billed above |
| COD handling fee | all COD orders |
| Payment gateway (MDR) | **collected prepaid value only** - cash never touches a gateway |
| Marketplace take | **ex-GST delivered revenue** - reversed when goods come back |
| CAC | new customers who arrived through a paid channel |

> The RTO line used to add the forward leg a second time, on exactly the orders that
> earned nothing. Fees were charged on gross, billing a 25% commission on parcels refused
> at the door and a gateway fee on cash - about 36,000 a month on the worked example.
> See `unit_economics.py:192` and `:229`.

### 3. Tax collected for the government is not revenue

`twin.gst_rate_pct` with `twin.price_includes_gst`. Indian prices are usually quoted
inclusive, so the order value contains the tax and `resolve_ex_gst_unit_price`
(`unit_economics.py:36`) divides it back out. Outside India the rate is zero: a US sales
tax sits *on top of* the price, so dividing it out would be wrong.

- Revenue and product cost are **ex-tax** - a registered seller claims input credit.
- The **gateway fee stays on collected cash**, tax included, because that is what the
  customer actually paid.
- `gst_collected` is reported so a founder can see why net revenue is below the money that
  arrived.

**`gross_sales` is not revenue.** It is the top of the funnel - every shipped order at
full price, before discounts, before returns, and tax-inclusive where prices include GST.
Reach for `net_revenue_ex_gst` when you mean revenue. The exposed chain, which reconciles
exactly, on a worked Home/India example:

```
gross_sales            599,400   orders_shipped x aov
- discounts_total            0
- money_lost_to_returns 117,482   returned and refused orders never invoice
= delivered             481,918
/ (1 + gst)                       18%
= net_revenue_ex_gst    408,405   <- revenue
- card_and_platform_fees  8,969
= actual_sales_kept     399,435
```

Note `gst_collected` (73,513) is charged on *delivered* sales, not on everything shipped -
a parcel refused at the door raises no invoice and owes no tax.

### 4. Nothing is counted twice

A returned unit that goes back on the shelf is **inventory, not an expense**. The revenue
is already gone via the returns line, so writing off its product cost as well charges the
business twice for one failed sale. `restock_recovery_prepaid` and `restock_recovery_rto`
carry separate rates because a refused COD parcel comes back sealed and a prepaid return
does not.

Working capital has the same trap: stock counted in `working_capital.py` must not also be
deducted from the cash schedule.

When you add a line, grep for the quantity it is built from and check nothing already
charges it.

### 5. Say what the model does not do

It is a deterministic month, projected forward, not a dated cash schedule. Do not add
anything implying a day-level timeline without reading `projections.py` first. If opening
cash is unknown, make no runway claim.

## The questionnaire rule

**Only add a question if you also wire its answer into the twin.**

Asking a founder something and discarding the answer is friction spent for nothing, and
this codebase shipped exactly that five times. Before adding a card, name the field in
`BusinessDigitalTwin` it will set, or the reality check it will raise.

Mechanics:

- `CORE_SEQUENCE` (`catalog.py`) does **not** gate what is asked - it only sets display
  order. A card missing from it gets `order=500` and is asked last within its stage.
  `_pick_next_question` walks every non-follow-up card, so **anything you add is asked.**
- A follow-up needs `is_follow_up=True`, `parent_question_id`, and a `trigger_option_id`
  in `DEFAULT_TRIGGER_MAP` (`store.py`). The trigger accepts **several values separated by
  commas** - "already selling" is two options on the stage card, and India is three on the
  geography card.
- Gate by what a founder can actually know. A running store knows its returns, rent and ad
  spend; an idea cannot, and a benchmark is the honest answer there.
- Do not ask for two figures that over-determine each other. Stated orders are back-solved
  into traffic through the conversion rate, so asking for conversion as well leaves the
  model with two sources for one number.

To check nothing has rotted, count consumers per question id across `mapper.py`, `engine/`
and `agents/`. A card with zero is asked and discarded.

### Removing a question needs more than deleting it

Deleting a card from `QUESTION_CATALOG` does **not** stop it being asked. The store
reconciles by *adding* what the catalog has gained and never removing what it has lost,
so every environment that has booted once goes on asking a deleted question forever,
including production. Put the id in `RETIRED_QUESTION_IDS` (`catalog.py`) as well; the
store drops it on load.

Before retiring one, check what the mapper does when the answer is absent. `s5_gst_rate`
could go because `default_gst_rate_india(category, aov)` already derived the slab and the
question only overrode it - a founder classifying their own product against a tax
schedule is work the app can do, and most will get it wrong.

### A figure the app derives has two obligations

Anything the app works out in a founder's place must go in `assumed_fields`, or the
confirm screen shows a number with nothing to say whose it is - and for GST that number
sets the revenue every other line is taken from.

It must also be **re-derived whenever its inputs change**, and only stop being re-derived
once the founder has set it themselves. The mapper's carry-forward branch is keyed on
`"gst_rate_pct" not in base_twin.assumed_fields` for exactly this: a category guessed as
Apparel at a 1,750 order gives 12%, and correcting it to home decor has to give 18%.
Carrying the old figure left the screen saying "we worked this out" beside a rate that
followed from nothing on it. Editing it on the confirm screen drops the field from
`assumed_fields` (`handleParamChange` in `App.jsx`), which is what makes it stick.

### Do not make a founder type the option back

Typing an answer rather than tapping one has to count. `_bind_free_text` (`tracker.py`)
binds a typed reply to the card on screen: a number for a numeric card, an id or label
match, or a number that lands inside a banded option id like `10_20` or `under_5`.

Two traps, both of which this code fell into:

- **Match numbers before words.** `"3"` is a substring of the label `"About 20 to 35"`, so
  a founder's real 3% return rate was recorded as 20-35%. A wrong answer is worse than no
  answer, because nothing downstream admits it was invented.
- **Do not treat every message as a new description.** `twin.idea_summary` is set from the
  message that gave it and not overwritten, or typing `"20%"` at a question replaces the
  founder's own account of their business - and that line is what the summary page reads
  back to them.

## Before claiming a number is right

- Run the suite: `cd server && .venv/bin/python3 -m pytest -q`.
- **Exercise the engine rather than reading it.** Several of the bugs above are invisible
  in the source and obvious in a worked example.
- `POST /api/v1/simulate` takes the twin **unwrapped**, not under a `twin` key. Build the
  payload from a real twin: `build_twin_from_state(...)` then `.model_dump_json()`.
- A probe run from outside `server/` needs `PYTHONPATH=server`.
- `server/app/data/questions.json` is local runtime data rewritten on reload. Keep it
  unstaged; never `git add server/app` wholesale.

## A question gated behind a stage is a question nobody audits

`s2_actual_returns` and `s6_monthly_bills` were follow-ups of "already selling".
Every launch plan was therefore handed the category's return rate and an assumed
48,000 of bills, and the confirm screen showed both as the founder's own. A
founder paying two people 10,000 each had nowhere in the questionnaire to say so
- and that figure decides whether month 1 reads as a profit or a loss.

The reasoning that put them there was sound and is still in the tests: a founder
with no shop cannot count last month's orders, and a guess wearing a founder's
provenance is worse than an honest benchmark. The flaw is in the word *actual*.
Orders shipped and ad spend are **measurements** - a month of trading produced
them. Rent and wages are a **decision the founder has already made**, and whether
a made-to-order product comes back is a **property of the product**. Only
measurements belong behind a trading stage.

Before gating a card on `s1_stage`, ask which of the three it is. If it is not a
measurement, ask it of everyone and word it for both readings ("What *will* you
pay every month" covers the plan and the shop).

The guess objection is answered by provenance, not by silence: "not sure" keeps
the benchmark and lands in `assumed_fields`, so the screen still says the figure
is ours. A question that cannot be answered "not sure" should not be promoted.

Promoting one needs the same migration as retiring one. `_reconcile_with_catalog`
only ever adds, so flipping `is_follow_up` in the catalog reaches a fresh
environment and nothing else - every environment that had booted once would go on
gating it forever. Add the id to `PROMOTED_TO_ROOT`, which rewrites the gating on
load and leaves wording, options and order alone. Three things now need that
treatment - `RETIRED_QUESTION_IDS`, `_CORRECTED_PROMPTS`, `PROMOTED_TO_ROOT` - so
assume any catalog change that is not a brand-new card needs one.

## "Did we learn anything" is not "did the extractor return anything"

`parse_free_text_metrics` reads a category and a stage out of almost any
sentence, whether or not they are already answered. So a guard written as
`not extracted` means "the message contained words" and never "the message told
us something". Typing "Home decor" at a question about ad spend returned both
slots, already known, and that was enough to suppress the explanation the
founder needed - the question came back in silence with nothing recorded.

Compare the answers a turn produced against the ones it was given. `answers`
starts as `dict(payload.answers)`, so anything added or changed came from this
message, and that is the only honest test of whether a reply moved the model on.

## Read the units this market actually writes in

`25k`, `25 thousand`, `2 lakh`, `1.5 crore`. A bare number regex reads those as
25, 25, 2 and 1.5, and the binding path then records the figure *with the
founder's own provenance on it* - three to five orders of magnitude out, on a
number nothing downstream will question. That is strictly worse than recording
nothing, because an unanswered question still shows as ours.

Take the scale word that follows a number, with a word boundary: `25 kg` is 25
and `25 crates` is not thirty million. Leave bare `m` alone - metres, or an
initial. Percentage bands must stay unscaled.

Both routes in now share one table: `SCALE_WORDS` and `_amount` live in
`mapper.py` and `tracker.py` imports them. Two copies is how the two paths came
to disagree in the first place, so there is a test asserting they are the same
object. A new number regex uses `_amount(t, match)` rather than converting its
own capture, and `_SCALE_OPT` where the scale word can sit between the number
and the word identifying it ("25k visitors").

Percentages must stay unscaled. The return-rate and margin patterns are safe
because they require `%` immediately after the number - keep it that way.
