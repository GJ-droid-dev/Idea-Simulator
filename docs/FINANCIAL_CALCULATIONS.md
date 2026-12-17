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
s1_stage=already_selling   s1_category=home        s1_geography=india
s1_channel=own_website     s2_evidence=some_sales  s5_aov_range=1000_2500
s5_margin_range=20_35      s6_paid_traffic_share=mostly_paid
s6_starting_capital=500000
```

### 2.1 The inputs this produces — and where each came from

**This is the table to review hardest. Of the eighteen numbers that drive the P&L,
the founder is asked for four.**

| Input | Value | Where it comes from |
|---|---:|---|
| `average_order_value` | ₹1,850 | **Asked** (`s5_aov_range`), or parsed from their text |
| `cogs_percentage` | 0.72 | **Asked** (`s5_margin_range` → `margin_to_cogs`, `mapper.py:416`) |
| `paid_traffic_share` | 0.75 | **Asked** (`s6_paid_traffic_share`) |
| `starting_cash` | ₹5,00,000 | **Asked** (`s6_starting_capital`); defaults to ₹5,00,000 if not |
| `monthly_visitors` | 18,000 | Category benchmark |
| `site_conversion_rate` | 1.80% | Category benchmark |
| `customer_acquisition_cost` | ₹610 | Category benchmark |
| `return_rate` | 14.0% | Category benchmark |
| `daily_packing_limit` | 15/day | Category benchmark |
| `fixed_monthly_bills` | ₹48,000 | Category benchmark |
| `forward_shipping_cost` | ₹110 | Category benchmark |
| `reverse_shipping_cost` | ₹100 | Category benchmark |
| `repeat_order_share` | 0.3961 | Benchmark — **the question that sets this is never asked** (§8) |
| `restock_recovery_prepaid/rto` | 0.0 | Benchmark; 0.0 means a returned unit is a total write-off |
| `cod_ratio` | 0.40 | **Hard-coded** `0.40 if geography == "India" else 0.0` (`mapper.py:433`) |
| `cod_rto_rate` | 0.28 | **Hard-coded** `0.28 if India else 0.15` (`mapper.py:607`) |
| `cod_handling_fee` | ₹35 | **Hard-coded** `35.0 if India else 0.0` (`mapper.py:434`) |
| `marketplace_take_rate_pct` | 0.00 | From channel: 0.25 marketplace / 0.08 omnichannel / else 0 |
| `payment_gateway_fee_pct` | 0.029 | **Schema default that nothing ever sets** |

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
gross_sales            = orders_shipped * aov                           # :104
money_lost_to_returns  = total_lost_orders * aov                        # :105
card_and_platform_fees = gross_sales * (gateway_pct + marketplace_pct)  # :106
actual_sales_kept      = gross_sales - money_lost_to_returns - card_fees # :107
```

Failures are split by payment method first (`:91–101`): prepaid orders fail at
`return_rate`; COD orders fail at `max(return_rate, cod_rto_rate)`.

Worked: 194.4 prepaid × 14% = 27.2, plus 129.6 COD × 28% = 36.3 → **63.5 of 324
orders fail (19.6%)**. Gross ₹5,99,400 − returns ₹1,17,482 − fees ₹17,383 =
**₹4,64,535 kept**.

Three gaps here, all confirmed by execution:

- **Discounts do not exist** — no field, no question, no term. Gross sales is always
  orders × full price. This bites: the engine's own recommendation tells the founder
  to "give 5% off for paying by UPI", and then cannot charge for it.
- **GST is neither modelled nor excluded.** The founder's stated price is treated as
  net revenue. An Indian seller typing ₹600 usually means the shelf price; at 5% net
  revenue is really ₹571, at 18% it is ₹508. **Net revenue and margin are overstated
  by the GST fraction, with no caveat anywhere.** This is the largest unstated
  assumption in the model.
- **Fees are charged on gross, including refunded and refused orders.** A 25%
  marketplace take on an RTO parcel that never delivered is unambiguously wrong.
  Audit measured ₹3,348/mo overstated on a 20%-return probe — 5.6% of gross sales.

### 4.2 Cost of goods, and the returns question

```python
unit_product_cost        = aov * cogs_pct                               # :134
returned_stock_recovered = unit_product_cost * (
      returned_prepaid * restock_prepaid + rto_cod_orders * restock_rto) # :143
product_costs            = max(0, orders_shipped * unit_product_cost
                                  - returned_stock_recovered)            # :147
```

**Returns are not double-counted.** Audit traced it: the failed order's revenue is
removed once at `:107`, its product cost is written off once at `:147`, and the
`max(0.0, ...)` cannot go negative. That is a correct full-write-off.

But the recovery rates sit at **0.0**, so every returned unit is a total loss of both
revenue and cost — pessimistic for home decor, close to wrong for an unopened COD
parcel. And `returned_stock_recovered` is **never displayed**, so the assumption is
invisible. Worse, the server nets it out of the "Returns & RTO" figure
(`calculator.py:586`) while `Screen3CashLeaks.jsx` does not, so **the same month's
returns leak is quoted at two different values on two pages.**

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
forward_shipping_total = orders_shipped * forward_shipping_cost          # :148
return_handling_total  = returned_prepaid * reverse_shipping_cost        # :149
cod_rto_loss_total     = rto_cod_orders * (forward + reverse)
                       + cod_orders * cod_handling_fee                   # :150
```

**The COD forward leg is charged twice.** `:148` charges every shipped order, then
`:150` charges RTO parcels the forward leg again. Audit verified at 100% COD / 30%
RTO / ₹50 forward: `forward_shipping_total = 5000` on 100 orders, and
`cod_rto_loss_total` includes 30 × ₹50 of the same outbound legs — **₹1,500/mo
phantom cost**. The prepaid path at `:149` charges the reverse leg only, which is
correct, and is what proves the COD path is the error rather than a convention. On
Apparel defaults it is about ₹8.40 per order.

### 4.5 Operating profit

```python
total_monthly_expenses = ad_spend + product_costs + forward_shipping_total
                       + return_handling_total + cod_rto_loss_total + bills  # :155
net_monthly_profit     = actual_sales_kept - total_monthly_expenses          # :164
profit_per_order       = net_monthly_profit / orders_shipped                 # :165
```

Worked: ₹4,64,535 − ₹5,54,349 = **−₹89,814/mo**, or **−₹277/order**.

Gross profit, contribution and operating profit are never named as separate outputs.
`wasted_ad_spend` is a reporting subset of `ad_spend`, not an extra charge — audit
confirmed the total adds up.

### 4.6 Contribution and break-even

```python
unit_contribution = unit_rev_kept - variable_cost_per_order              # :184
breakeven_orders  = int(round(bills / unit_contribution))
                    if unit_contribution > 0 else -1                     # :185
```

On the spec's own reference case the engine returns contribution of exactly **₹220**
(₹600 − ₹380) and a monthly loss of **−₹26,000** at 100 orders — both matching the
spec's worked expectations exactly.

Three problems:

- **It rounds instead of rounding up.** 48,000 ÷ 220 = 218.18 → engine says **218**,
  spec says **219**. At 218 orders the month still loses ₹40, so the number displayed
  as break-even is reliably a loss-making volume.
- **`unit_contribution` is a local variable never put on `ScenarioMetrics`**, so no
  page shows contribution per order. `Screen2ProfitForecast.jsx` shows
  `profit_per_order` instead, labelled "After ads, COGS, shipping & returns" — which
  omits that fixed bills are in there too. On the reference case that reads −₹260 an
  order where contribution is +₹220.
- **Acquisition is charged on two different bases**: `ad_spend` on `orders_placed`,
  the unit figure on `orders_shipped`. When the packing cap binds these disagree, and
  break-even can come back as a volume the business physically cannot reach.

No capacity bands: fixed costs never step with volume.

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

Worked: ₹5,00,000 ÷ ₹89,814 = **5.6 months**.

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
| **Your Current Store** / Your Launch Plan | nothing | −₹89,814 |
| **Real Market Average** | all eight benchmarks substituted, incl. repeat share | +₹32,291 |
| **If Costs Rise 20%** | `cost_stress_mult=1.20`, return rate ×1.20 capped 0.65 | −₹1,41,385 |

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
| Lower Marketing Costs | CAC × 0.90 | +₹14,823 |
| Increase Order Size | AOV × 1.10 | +₹9,822 |
| Cut Returns | return rate × 0.80 | +₹6,264 |
| Get More Visitors to Buy | CVR × 1.10 | **+₹0** |

The conversion lever is zero because at −₹277 an order selling more loses more;
`max(0.0, ...)` at `:252` floors it. **That clamp hides every harmful lever** — the
signal survives only via `growth_is_harmful` in the break-even path.

Two bugs here. **The returns lever can propose making returns worse**: `ret_new =
max(0.02, return_rate × 0.80)`, so any founder below 2.5% returns is shown
"0.0% → 2.0%" as an improvement. And **`impact_multiplier` is fabricated** when the
second lever is zero — `mult = ... if second.extra_monthly_cash > 0 else 1.5` — after
which the headline states "1.5x more effective" as fact.

### 7.2 Break-even path (`:678`)

Only when the baseline loses money; each line is a re-simulation.

- **price-only break-even** — bisection. Worked: ₹4,647.56, **+151.2%**, not viable.
  (Was inflated by the COGS-as-percentage issue; fixed — see §4.2.)
- **growth test** — CVR × 1.30. Worked: **−₹30,158**: growing makes it worse.
- **best single lever**: cut product cost 8 points, recovers ₹40,702, still ₹1,07,826 short.
- **all three together**: recovers ₹87,216 to −₹61,312, then needs +39.7% on price.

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

## 8.4 Findings resolved since the audit

| Finding | Status |
|---|---|
| COGS as a share of price inflated every price rise | **Fixed** — unit cost held fixed; +121.8% unviable → +25.8% viable |
| COD forward leg charged twice | **Fixed** — RTO line adds the reverse leg only (~₹4,000/mo) |
| Fees charged on gross, refunds and refusals included | **Fixed** — gateway on prepaid, commission on delivered-and-kept (₹167,233 → ₹130,909) |
| GST neither modelled nor excluded | **Fixed** — `twin.gst_rate` by category/geography; revenue and cost ex-tax, fees inclusive, `gst_collected` reported |
| `actual_orders_shipped` accepted and never read | **Fixed** — pins conversion and lifts the packing gate |
| Five questions asked and discarded | **Fixed** — two wired to the engine, three wired to stock cash, shipping ownership and repeat share |

Net effect on the worked example (Amazon India, AOV ₹1,850): the month moves from
**−₹269,503 to −₹246,822**. Revenue falls by the GST that was never the seller's, and
costs fall further because the fees and the doubled shipping leg were overstated.

The invariants behind these are written down as a skill at
`.claude/skills/venturesim-financial-model/SKILL.md`, so the next change to the engine
has them to hand.

## 9. Gaps, ranked

**Actually wrong — worth fixing**

1. **COD forward shipping charged twice** (`:148` vs `:150`). ~₹8.40/order on Apparel defaults.
2. **Platform and gateway fees charged on gross**, including refunded and refused orders. 5.6% of gross in the audit probe.
3. **`actual_orders_shipped` is accepted and discarded**; "actual results" are modelled, not measured.
4. **The returns lever can propose a worse return rate** for any store under 2.5%.
5. **`breakeven_orders` rounds to nearest** where it must round up, so the figure shown is a loss-making volume.
6. **The CAC benchmark comparison uses the wrong denominator** — `market_average.ad_spend / orders_placed` is `(1−repeat)×paid×bench_cac`, not `bench_cac`. Audit measured the threshold at ₹277.79 against a ₹460 benchmark, so a founder paying exactly market rate is told their marketing does not pay.
7. **`impact_multiplier` is fabricated as 1.5** when the second lever is zero, then stated as fact.
8. **The returns leak is quoted at two different values** on two pages — the server nets out restock recovery, the client does not.
9. ~~Chart and headline divided different cash.~~ **Fixed in this branch.**

**Material modelling divergence — changes the advice**

10. ~~**COGS is a share of price, not a landed unit cost**~~ — **fixed** (§4.2). Unit cost is now held fixed across a price rise; the worked example went from +121.8% unviable to +25.8% viable.
11. **GST absent** — not modelled, not excluded. Net revenue overstated 5–18% for Indian sellers.
12. **Discounts absent**, while the app's own advice recommends them.
13. **Inventory is paid for twice against cash** — once in startup costs, again in the monthly burn.
14. **Launch marketing ignores `paid_traffic_share`**, charging an organic seller 30 × CAC they will never spend.

**Defensible simplifications for a single-month model**

15. No dated cash schedule, no peak funding need, no receivables or payables.
16. No stock gate on shipments; no inventory position.
17. Fixed costs cannot step up with capacity bands.
18. 30 calendar days as the capacity base rather than working days.

**Misleading as displayed**

19. **Contribution per order is computed and never shown**; `profit_per_order` is labelled as though bills were excluded from it.
20. **A runway headline is printed from an assumed opening balance** without the caveat the other screens carry.
21. **`cash_runway_months = 0.0` renders as "1 week"** for a founder who cannot afford to start.
22. **Zero profit renders as "Infinite" / "Self-Funded"** while `is_profitable` is false.
23. **`returned_stock_recovered` is computed and never displayed**, hiding a full-write-off assumption.

**Input coverage**

24. **Four of eighteen P&L inputs are asked** (§8.2). Traffic, conversion, CAC, returns, packing capacity and bills are category averages — *including for a running store that knows its own numbers and has already said so*.
25. **COD share, RTO rate and COD fee are hard-coded by country**, though COD alone destroys 36 of 324 orders in the worked example.
26. **`payment_gateway_fee_pct` is a schema default nothing sets.**
27. **Three questions are asked and discarded** (§8.1) — the sourcing and billing follow-ups. Friction spent for nothing.
28. **`CORE_SEQUENCE` does not gate the flow**, so a card added to the catalog is asked whether or not anything consumes it.
