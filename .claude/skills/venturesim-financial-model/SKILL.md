---
name: venturesim-financial-model
description: Rules the VentureSim P&L engine must obey. Read before changing server/app/engine/calculator.py, server/app/questionnaire/mapper.py, the ScenarioMetrics/BusinessDigitalTwin schemas, or adding a questionnaire card. Covers unit cost vs price, which orders owe which fee, GST, double-counting, and the rule that a question must be wired to the engine before it is asked.
---

# VentureSim financial model

The engine is a **deterministic single-month P&L**. There is no time dimension and no
dated cash schedule: one month is computed and the rest of the app reasons about that
month repeating. Keep that in mind before adding anything that implies a timeline.

`docs/FINANCIAL_CALCULATIONS.md` is the long-form reference — every formula with a line
number, a re-runnable worked example, and the ranked gap list. This file is the short
list of rules that have already been broken once each and must not break again.

## The invariants

Each of these was a real bug with a measured cost. The test named beside it exists to
stop it coming back; if you change the behaviour, that test should fail.

### 1. Unit cost does not follow the price

`cogs_percentage` is a share of order value, which is only a way of writing down a
**rupee cost per unit**. A supplier does not charge more because a higher price went on
the shelf.

When a scenario raises the price on the *same goods*, pass `hold_unit_cost=True` to
`simulate_scenario`; it re-expresses the share against the new price so the rupee cost
stays put. The break-even solver and the price lever both do this.

Two callers deliberately do **not**:
- the basket lever (*Increase Order Size by 10%*) — more goods per order really does
  cost more to fill;
- the market-average column — a benchmark's cost share belongs to that benchmark's own
  order value.

> Held fixed, the solver had to outrun a cost rising beneath it: it reported a
> break-even price of **+121.8% and called it unviable** where the honest answer is
> **+25.8% and viable**. The overstatement was `1/(1−cogs)`, so thin margins were
> misled worst. Tests: `test_product_cost_per_order_does_not_follow_the_price`,
> `test_a_bigger_basket_still_costs_more_to_fill`.

### 2. Each cost is charged on the orders that actually incur it

Before adding a cost line, say out loud **which orders owe it**:

| Cost | Charged on |
|---|---|
| Forward shipping | every shipped order — **including** COD orders later refused |
| Reverse shipping (prepaid return) | returned prepaid orders |
| COD RTO | refused COD orders — **reverse leg only**, the forward leg is already billed above |
| COD handling fee | all COD orders |
| Payment gateway fee | **prepaid orders only** — cash never touches a gateway; retained on refund |
| Marketplace commission | **delivered and kept orders** — reversed when goods come back |
| CAC | new customers who arrived through a paid channel |

> The RTO line used to add the forward leg a second time, on exactly the orders that
> earned nothing. Fees were charged on gross, billing a 25% commission on parcels
> refused at the door and a gateway fee on cash — ₹36,324 a month on the worked
> example. Tests: `test_a_refused_cod_parcel_pays_its_outbound_leg_once`,
> `test_no_gateway_fee_on_cash_and_no_commission_on_a_refusal`.

### 3. Tax collected for the government is not revenue

Indian prices are quoted **inclusive**, so the order value a founder types contains
GST. `twin.gst_rate` is set by category and geography in the mapper; it is `0.0`
outside India, where sales tax sits on top of the price rather than inside it and
dividing it out would be wrong.

- Revenue and product cost are **ex-tax** (the seller claims input credit on purchases).
- Fees stay on the **inclusive** amount — a gateway and a marketplace both charge on
  the total the customer actually paid.
- `gst_collected` is reported so a founder can see why net revenue is below the money
  that arrived.

> Tests: `test_gst_is_not_revenue`, `test_input_credit_means_product_cost_is_also_ex_tax`,
> `test_gst_rate_follows_the_goods_and_stops_at_the_border`.

### 4. Nothing is counted twice

A returned unit that goes back on the shelf is **inventory, not an expense** — the
revenue is already gone via `money_lost_to_returns`, so writing off its product cost
as well charges the business twice for one failed sale. `restock_recovery_prepaid` and
`restock_recovery_rto` carry separate rates because a refused COD parcel comes back
sealed and a prepaid return does not.

When you add a line, grep for the quantity it is built from and check nothing else
already charges it.

## The questionnaire rule

**Only add a question if you also wire its answer into the twin.**

Asking a founder something and discarding the answer is friction spent for nothing, and
it is a bug this codebase has shipped five times. Before adding a card, name the field
in `BusinessDigitalTwin` it will set, or the reality check it will raise.

Mechanics worth knowing:

- `CORE_SEQUENCE` (`catalog.py`) does **not** gate what is asked — it only sets display
  order. A card missing from it gets `order=500` and is asked last within its stage.
  `_pick_next_question` walks every non-follow-up card, so **anything you add is asked.**
- A follow-up needs `is_follow_up=True`, `parent_question_id`, and a `trigger_option_id`
  in `DEFAULT_TRIGGER_MAP` (`store.py`). The trigger accepts **several values separated
  by commas** — "already selling" is two options on the stage card.
- Gate by what a founder can actually know. A running store knows its returns, rent and
  ad spend; an idea cannot, and a benchmark is the honest answer there.
- Don't ask for two figures that over-determine each other. Stated orders are
  back-solved into traffic through the benchmark conversion rate, so asking for
  conversion as well would leave the model with two sources for one number.

To check nothing has rotted, count consumers per question id across `mapper.py`,
`engine/` and `agents/` — a card with zero is asked and discarded.

## Before you claim a number is right

- Run the suite: `cd server && .venv/bin/python3 -m pytest -q`.
- Exercise the engine rather than reading it. Several of the bugs above are invisible
  in the source and obvious in a worked example.
- `run_full_simulation(twin)` is the entry point, not `run_simulation`.
- Build the payload for `POST /api/v1/simulate` from a real twin
  (`build_twin_from_state(...).model_dump_json()`); the endpoint takes the twin
  unwrapped, not under a `twin` key.
- A probe needs `PYTHONPATH=server` when run from outside that directory.
