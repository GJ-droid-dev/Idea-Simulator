# VentureSim — every financial calculation, and where its inputs come from

Written to be reviewed for gaps. Every formula is quoted from the code with a line
reference, and anchored to one worked example you can re-run. Section 9 is the gap
list; it merges my own reading with an independent audit run against a reference
specification of correct small-business finance, and marks which findings that audit
confirmed by executing the engine.

- Engine: `server/app/engine/calculator.py`
- Inputs assembled in: `server/app/questionnaire/mapper.py`
- Category constants: `server/app/engine/benchmark_sql.py`
- Shapes: `server/app/models/schemas.py`

---

## 1. What the model is, and what it is not

**It is a single month.** There is no time dimension anywhere. Every figure on every
page is one month of trading, computed in one pass by `simulate_scenario()`
(`calculator.py:53`). Nothing is dated, nothing accrues, nothing is scheduled.

That one decision explains most of what follows:

- There is **no cash schedule**. Runway is a division, not a projection (§5.2).
- There are **no receivables or payables**. A grep for `payout|receivab|payable|working capital`
  across `server/` returns nothing outside comments. Marketplace payout delay,
  supplier credit and COD remittance lag are invisible — moving a payout from 14 to
  28 days changes nothing in this model, because there is no construct that would move.
- There is **no stock position**. Inventory is expensed as cost-of-goods on the
  month's orders; never held, never counted, never runs out.
- There is **no balance sheet**, so working capital tied up is not computed.

These are defensible simplifications for "is this idea viable at all". They are the
model's boundary, and §9 separates them from things that are simply wrong.

---

## 2. The worked example used throughout

A running home-decor store in India selling on its own website:

```
s1_stage=already_selling   s1_category=["Home"]    s1_geography=pan_india
s1_channel=own_website     s2_evidence=actual_sales s5_aov_range_inr=1000_2500
s5_margin_range=20_35      s6_paid_traffic_share=mostly_paid
s6_starting_capital=500000
```

### 2.1 The inputs this produces — and where each came from

**Every input is tracked in `twin.assumptions_ledger`. Of the eighteen P&L numbers,
this worked run asks four explicitly and fills the rest from category/India benchmarks:**

| Input | Value | Where it comes from |
|---|---:|---|
| `average_order_value` | ₹1,650 | **Asked** (`s5_aov_range_inr="1000_2500"` midpoint in `mapper.py`), or parsed from free text |
| `cogs_percentage` | 0.72 | **Asked** (`s5_margin_range="20_35"` → `margin_to_cogs`) |
| `paid_traffic_share` | 0.75 | **Asked** (`s6_paid_traffic_share="mostly_paid"`) |
| `starting_cash` | ₹5,00,000 | **Asked** (`s6_starting_capital`) |
| `monthly_visitors` | 18,000 | Category benchmark |
| `site_conversion_rate` | 1.80% | Category benchmark |
| `customer_acquisition_cost` | ₹610 | Category benchmark |
| `return_rate` | 14.0% | Category benchmark |
| `daily_packing_limit` | 15/day | Category benchmark |
| `fixed_monthly_bills` | ₹48,000 | Category benchmark |
| `forward_shipping_cost` | ₹110 | Category benchmark (editable on *Our Understanding*) |
| `reverse_shipping_cost` | ₹100 | Category benchmark (editable on *Our Understanding*) |
| `repeat_order_share` | 0.3961 | UCI category floor (or `s3_frequency` if answered) |
| `restock_recovery_prepaid/rto` | 0.60 / 0.90 | Category rule (`RESTOCK_RECOVERY["Home"]`) |
| `cod_ratio` | 0.40 | India default (`s1_cod_share` if answered; editable on *Our Understanding*) |
| `cod_rto_rate` | 0.28 | Bain 2025 India default (editable on *Our Understanding*) |
| `cod_handling_fee` | ₹35 | India COD default |
| `marketplace_take_rate_pct` | 0.00 | From channel: 0.25 marketplace / 0.08 omnichannel / else 0 |
| `payment_gateway_fee_pct` | 0.029 | Default MDR on collected prepaid orders (editable on *Our Understanding*) |

Only `startup_costs` and `repeat_order_share` are flagged to the founder as assumed
(`twin.assumed_fields`). The other thirteen are presented without a provenance chip.

---

## 3. Demand, capacity and what ships

```python
orders_placed       = visitors * cvr                                    # :83
packing_cap_monthly = max(1, int(round(daily_pack * 30)))               # :86
orders_shipped      = min(orders_placed, packing_cap_monthly)           # :87
unfulfilled_orders  = max(0, orders_placed - packing_cap_monthly)       # :88
```

Worked: `18,000 × 0.018 = 324` placed; cap `15 × 30 = 450`; 324 ship, 0 unfulfilled.

Shipments are the lower of demand and capacity **only — there is no stock gate**.
`initial_inventory` appears solely as a cash line, never as units available. The
month is a flat 30 days, so a founder answering "20 a day" about a six-day week has
capacity overstated by about 15%.

---

## 4. The monthly P&L, line by line

### 4.1 Revenue

```python
gross_sales            = orders_shipped * aov
money_lost_to_returns  = total_lost_orders * aov
prepaid_collected      = successful_prepaid * aov
delivered_sales        = successful_orders * aov
card_and_platform_fees = prepaid_collected * gateway_pct + delivered_sales * marketplace_pct
actual_sales_kept      = gross_sales - money_lost_to_returns - card_and_platform_fees
```

Failures are split by payment method first: prepaid orders fail at
`return_rate`; COD orders fail at `max(return_rate, cod_rto_rate)`.

Worked (`AOV = ₹1,650`): 194.4 prepaid × 14% = 27.216, plus 129.6 COD × 28% = 36.288 → **63.5 of 324
orders fail (19.6%)**. Gross ₹5,34,600 − returns ₹1,04,781.60 − gateway fees on collected prepaid ₹7,999.75 =
**₹4,21,818.65 kept**.

*(Fixed in Phase 1: fees no longer charge gateway MDR on COD/uncollected orders or marketplace commission on returned/RTO orders.)*

Two structural gaps remain for Phase 3:

- **Discounts do not exist** — no field, no question, no term. Gross sales is always
  orders × full price.
- **GST is neither modelled nor excluded.** Shelf prices are treated as net revenue.

### 4.2 Cost of goods, and the returns question

```python
unit_product_cost        = aov * cogs_pct
returned_stock_recovered = unit_product_cost * (
      returned_prepaid * restock_prepaid + rto_cod_orders * restock_rto)
product_costs            = max(0, orders_shipped * unit_product_cost
                                  - returned_stock_recovered)
```

Worked: `324 × ₹1,188 = ₹3,84,912` gross COGS − `₹58,198.69` recovered (`60%` of prepaid returns + `90%` of sealed COD RTO) = **₹3,26,713.31**.
`Screen3CashLeaks.jsx` and `SimpleFindingsSummary` now both quote the same net returns & RTO leak (**₹57,469.31/mo** = `₹1,04,781.60 + ₹2,721.60 + ₹8,164.80 − ₹58,198.69`).

**Product cost is a percentage of selling price, not a landed unit cost** (`:134`).
This is the divergence with the biggest consequence, because `_solve_breakeven_price`
re-runs the engine as price rises. **Fixed.** Product cost is stored as a share of
order value, which is only a way of writing down a rupee cost per unit; the two came
apart the moment the price moved, because the share was held fixed and so cost chased
price upward. On the worked example the engine reported a break-even price of ₹4,104
(**+121.8%**) and called it unviable; holding unit cost fixed gives **₹2,327 (+25.8%),
viable** — and the recommended lever changes from cutting marketing to raising the
price. The overstatement was `1/(1 − cogs_pct)`, so thin-margin stores were misled
worst. `simulate_scenario` now takes `hold_unit_cost`, set by the break-even solver
and the price lever. The basket lever (*Increase Order Size by 10%*) and the market-
average column deliberately do **not** set it: a bigger basket really does buy more
goods, and a benchmark's cost share belongs to that benchmark's own order value.

### 4.3 Marketing

```python
new_customer_orders      = orders_placed * (1 - clamp(repeat_share, 0, 0.95))  # :116
paid_new_customer_orders = new_customer_orders * paid_share                    # :124
ad_spend                 = paid_new_customer_orders * cac                      # :126
```

Marketing buys a **customer**, not an order, and only through **paid** traffic.
Worked: 324 × (1 − 0.3961) = 196 new customers × 0.75 = 147 × ₹610 = **₹89,516**.
This satisfies the spec's "spend ÷ new paying customers" in substance.

Two issues. `paid_traffic_share` is applied consistently inside the engine but **not
in the mapper**: `launch_marketing_test = cac × 30` (`mapper.py:491`) ignores it, so a
marketplace seller who spends ₹0/mo on ads still carries 30 × CAC of launch
advertising in startup costs, shortening their runway. And halving paid share halves
ad spend while leaving `monthly_visitors` untouched — traffic has no cost driver, so
the marketing lever is pure margin with no volume consequence.

### 4.4 Fulfilment and COD

```python
forward_shipping_total = orders_shipped * forward_shipping_cost
return_handling_total  = returned_prepaid * reverse_shipping_cost
cod_rto_loss_total     = rto_cod_orders * reverse_shipping_cost
                       + cod_orders * cod_handling_fee
```

*(Fixed in Phase 1: `cod_rto_loss_total` charges only the reverse leg on refused COD parcels, because `forward_shipping_total` already covers outbound postage for all shipped orders.)*
Worked: `324 × ₹110 = ₹35,640` forward + `27.216 × ₹100 = ₹2,721.60` prepaid return + `36.288 × ₹100 + 129.6 × ₹35 = ₹8,164.80` COD RTO.

### 4.5 Operating profit

```python
total_monthly_expenses = ad_spend + product_costs + forward_shipping_total
                       + return_handling_total + cod_rto_loss_total + bills
net_monthly_profit     = actual_sales_kept - total_monthly_expenses
profit_per_order       = net_monthly_profit / orders_shipped
```

Worked: `₹4,21,818.65 − ₹5,10,755.80 =` **−₹88,937.16/mo**, or **−₹274.50/order** (`unit_contribution = -₹126.35/order`).

### 4.6 Contribution and break-even

```python
unit_contribution = unit_rev_kept - variable_cost_per_order
breakeven_orders  = int(math.ceil(bills / unit_contribution))
                    if unit_contribution > 0 else -1
```

*(Fixed in Phase 1: `breakeven_orders` rounds up via `math.ceil` and `unit_contribution` is exposed on `ScenarioMetrics` and shown on `Screen2ProfitForecast.jsx`.)*

---

## 5. Cash

### 5.1 Startup costs and payback

`StartupCosts` is derived, not asked (`mapper.py:477`): initial inventory = one month
of orders at unit cost; store/tech setup = a fraction of bills by channel; creative
and samples; launch marketing = 30 × CAC.

`startup_payback_months` is correctly gated — new idea, profitable, non-zero startup,
else `None` → "Not profitable yet". No division by zero. It does treat recoverable
inventory as sunk, so payback is overstated by roughly `initial_inventory / profit`.

**The stock is paid for twice in the cash view.** `initial_inventory` is one month of
product cost; it is deducted from cash as part of `startup_costs.total`, and then the
same month of stock is charged again inside `product_costs` in the monthly burn.
Audit measured ~0.9 months of runway lost on a ₹5,00,000 / ₹2,45,000 twin.

### 5.2 Runway

```python
cash_runway_months = round(available_cash / abs(net_monthly_profit), 1)
                     if net_monthly_profit < 0 else 999.0                # :195
```

Worked: `₹5,00,000 ÷ ₹88,937.16 =` **5.6 months**.

**This is the model's largest divergence from the spec**, which asks for a dated cash
schedule, a peak funding need, and runway as the first date cash goes negative. Here
it is a stock divided by a flow. No peak funding figure exists at all.

Defects sitting on top of it:

- The runway is **presented with date precision the model does not have** —
  `ResultsOverview.jsx` converts it to a calendar date and prints "around 14 Mar".
- **The headline claims a runway even when opening cash was assumed.** `starting_cash`
  defaults to ₹5,00,000 for INR and is flagged in `assumed_fields`;
  `Screen2ProfitForecast` caveats it, but the full-width "Your money runs out in N
  weeks" headline does not check the flag. The spec says: if opening cash is unknown,
  do not claim a runway.
- `available_cash` clamps at zero, so a founder who cannot afford to open gets
  `cash_runway_months = 0.0`, which `runwayWords()` floors to **"1 week"**.
- A store at *exactly* zero profit takes the `else` branch and is rendered
  "Infinite" / "Self-Funded" while `is_profitable` is `False`.
- **(Fixed in this branch.)** The chart divided `twin.starting_cash` while the
  headline divided `available_cash`, so a new idea saw a nineteen-month first bar
  under a ten-month headline. Both now use `available_cash`, and the "cash today"
  tile says what was taken out.

---

## 6. The three scenarios

| Scenario | What changes | Worked net |
|---|---|---:|
| **Your Current Store** | worked example inputs (`AOV ₹1,650`, `COGS 0.72`) | −₹88,937 |
| **Real Market Average** | category benchmarks (`AOV ₹1,850`, `COGS 0.48`, repeat `0.3961`) | +₹44,696 |
| **If Costs Rise 20%** | `cost_stress_mult=1.20`, return rate ×1.20 capped 0.65 | −₹1,36,874 |

`cost_stress_mult` hits CAC, shipping and RTO at full strength but COGS at **quarter
strength** (`:76`) — +5%, not +20%. Deliberate, but undocumented in the UI.

The market-average column substitutes the founder's price and margin too, so it is
not "your business at market rates" — it is "the market's business".

---

## 7. Derived analysis

### 7.1 Sensitivity levers (`:237`)

Four full re-simulations, each with one input changed, ranked by cash gained:

| Lever | Change | Worth (worked) |
|---|---|---:|
| Increase Order Size | AOV × 1.10 | +₹9,511 |
| Lower Marketing Costs | CAC × 0.90 | +₹8,952 |
| Cut Returns | return rate × 0.80 | +₹5,385 |
| Get More Visitors to Buy | CVR × 1.10 | **+₹0** |

The conversion lever is zero because at negative unit margin selling more loses more.
*(Fixed in Phase 1: return lever never clamps upward below 2.5%, and `impact_multiplier` is no longer fabricated as `1.5` when the second lever is zero.)*

### 7.2 Break-even path

Only when the baseline loses money; each line is a re-simulation.

- **price-only break-even** — bisection holding unit cost fixed: **₹1,997.89 (+21.1%, viable)**.
- **growth test** — CVR × 1.30: **−₹12,281**: growing makes it worse.
- **best single lever**: Raise the price 20% recovers **₹84,364**, leaving **₹4,573** short.
- **all three together**: recovers **₹68,746** to **−₹20,192**, then needs **+4.6%** on price (`₹1,725.10`).

### 7.3 The "real results" path

`ObservationInput.actual_orders_shipped` is accepted from the founder and **never
read**. `compute_observation_delta` re-derives shipped orders from `visitors × cvr`.
A founder who reports 40 real shipped orders sees an "actual results" column computed
from an assumption. The same function computes returned orders ignoring COD RTO
entirely, and can only report "better" or "neutral" — never "worse".

---

## 8. Which numbers the founder is actually asked for

The questionnaire asks **eighteen** questions. `CORE_SEQUENCE` (`catalog.py:343`) does
**not** decide which are asked — it only sets display order, and any card missing from
it falls to `order=500` and is asked last within its stage (`store.py:26-42`).
`_pick_next_question` (`tracker.py:21`) walks every non-follow-up card until none are
left. `_evaluate_minimum_context` is a separate thing: it unlocks the result pages
early after stage + category + geography, but does not end the flow.

Verified by walking the real tracker to exhaustion, for both stages:

```
s1_stage -> s1_category -> s1_geography -> s1_business_type -> s1_fu_direct
-> s1_channel -> s2_evidence -> s2_market_size -> s3_customer_understanding
-> s3_frequency -> s4_differentiation -> s4_market_crowding -> s5_aov_range_inr
-> s5_margin_range -> s5_exact_aov -> s6_paid_traffic_share -> s6_starting_capital
-> s6_launch_spend
```

### 8.1 Three questions are asked and the answers thrown away

Counting references to each question id across the mapper, engine and agents:

| Question | Consumers | Verdict |
|---|---:|---|
| `s1_fu_direct` | 0 | **Asked, discarded** |
| `s1_fu_marketplace` | 0 | **Asked, discarded** (on its trigger) |
| `s1_fu_subscription` | 0 | **Asked, discarded** (on its trigger) |
| `s2_market_size` | 1 | Now used — bounds how many times the month can repeat (§8.3) |
| `s4_market_crowding` | 1 | Now used — lifts a benchmark cost per customer (§8.3) |
| `s3_frequency` | 1 | Used — sets `repeat_order_share` |
| `s5_margin_range` | 7 | Used — sets `cogs_percentage` |
| `s2_evidence` | 5 | Used — risk flags |
| everything else | 1–4 | Used |

The three sourcing and billing follow-ups remain pure friction: the founder answers
them and nothing downstream looks.

### 8.2 Which P&L inputs are asked, and of whom

| Input | Source | Asked of |
|---|---|---|
| `cod_ratio` | **asked** (was hard-coded 0.40 for India) | India |
| `return_rate` | **asked**, else category benchmark | Already selling |
| `fixed_monthly_bills` | **asked**, else category benchmark | Already selling |
| `monthly_visitors` | **back-solved from stated orders**, else benchmark | Already selling |
| `customer_acquisition_cost` | **derived from stated ad spend**, else benchmark adjusted for crowding | Already selling |
| `daily_packing_limit` | **asked** | Everyone |
| `site_conversion_rate` | category benchmark | nobody |
| `payment_gateway_fee_pct` | schema default 0.029, never set | nobody |

A new idea genuinely cannot know most of these, so a benchmark remains the right
answer there — which is why the first five fire only for a founder already trading.
Two gaps remain: conversion rate (which a running store does know, but which is
currently the hinge the stated orders are back-solved through, so asking for both
would over-determine the model) and the gateway fee.

### 8.3 What the two repurposed questions now drive

**`s4_market_crowding` → cost per customer.** Competitors bid in the same ad auction
the founder buys from. The category benchmark is an average across all crowding
levels, so "competitive but fragmented" is the baseline and the rest step off it:
emerging ×0.80, fragmented ×1.00, a few dominant players ×1.15, saturated ×1.35. On
the worked example that is a spread of ₹488 to ₹824 a customer, about ₹9,900 a month.
It only ever moves a *benchmark* — a founder who stated their real ad spend has a
real cost per customer, and that overwrites this. Saturated also raises
`Q_SATURATED_MARKET`, which says the number out loud rather than leaving it buried.

**`s2_market_size` → how many times the month can repeat.** The forecast models one
month and repeats it, which quietly assumes there is always another customer to win.
A stated market size makes that assumption checkable: new customers a month divided
into the market gives the months before it is exhausted. Under 12 raises
`Q_MARKET_EXHAUSTED`, under 30 an informational note. This deliberately **changes no
number in the forecast** — a vague answer to a vague question should not move a P&L —
it only says how long the P&L can be believed.

## 9. Gaps, ranked

**Fixed in Phase 1 & 2**

1. ~~**COD forward shipping charged twice**~~ — **Fixed** (outbound charged once in `forward_shipping_total`).
2. ~~**Platform and gateway fees charged on gross**~~ — **Fixed** (gateway fee on collected prepaid; marketplace commission on delivered orders).
3. ~~**`actual_orders_shipped` discarded**~~ — **Fixed** (`compute_observation_delta` reads `actual_orders_shipped`).
4. ~~**Return lever can propose a worse return rate**~~ — **Fixed** (`ret * 0.80` without `0.02` upward clamp).
5. ~~**`breakeven_orders` rounds to nearest**~~ — **Fixed** (`math.ceil`).
6. ~~**CAC benchmark comparison denominator mismatch**~~ — **Fixed** (compares against `bench["customer_acquisition_cost"]`).
7. ~~**`impact_multiplier` fabricated as 1.5**~~ — **Fixed** (`0.0` when second lever is zero; headline updated).
8. ~~**Returns leak mismatch across screens**~~ — **Fixed** (`Screen3CashLeaks.jsx` and `SimpleFindingsSummary` both net `returned_stock_recovered`).
9. ~~Chart and headline divided different cash.~~ **Fixed.**
10. ~~COGS is a share of price, not a landed unit cost (for break-even price)~~ — **Fixed** (`hold_unit_cost` in break-even solver; full landed-cost model scheduled for Phase 3).
11. ~~`unit_contribution` hidden, zero-cash `"1 week"`, zero-profit `"Infinite"`, hidden assumptions & Stage 1 follow-ups~~ — **Fixed** (`unit_contribution` on `ScenarioMetrics`, runway zero/break-even labels, `assumptions_ledger`, editable shipping/COD/MDR controls, Stage 1 follow-ups wired).

**Remaining for Phases 3–6**

12. **GST absent** — not modelled, not excluded (Phase 3).
13. **Discounts absent** (Phase 3).
14. **Landed unit cost breakdown** (Phase 3).
15. **Separate pre-revenue vs. existing business simulation pipelines & inventory not double-counted in cash** (Phase 4 & 5).
16. **Working capital, dated 12-month cash flow schedule, stock gate, payment terms, peak funding need** (Phase 5 & 6).
