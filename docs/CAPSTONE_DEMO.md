# Capstone demo — luxury candles

Everything here was run against the deployed app, not estimated. The figures are what the
screen will show.

---

## 1. The opening line

Type exactly this and nothing more:

> I want to open a luxury candle business, selling online on Instagram and also setting up
> offline stalls, and engaging with leads to take orders.

Keep the operational detail (wax, packaging, COD split, capacity) **out of the opening
line** and give it through the questions instead. Section 4 explains why, and what happens
if you paste it all in.

---

## 2. The answers to give

All 24 below. **The app will prompt you 19 times**, because the opening line
already tells it the stage, the category, the geography, the channel and the
business type — it does not ask what it has just read. Verified on production:
19 prompts, returns 4th, own pay 18th, bills last.

If it asks **21** times, the sentence-reading step did not fire and it is asking
the stage and the category as well. Harmless — answer them from the table — but
do not count the questions out loud on stage.

The numbers below are the catalog order, so use the table as a lookup rather
than a script.

| # | Question | Answer |
|---:|---|---|
| 1 | Where are you in your journey? | **Just an idea** |
| 2 | Which category? | **Home décor & furniture** |
| 3 | Primary geography? | **Pan-India** |
| 4 | Out of 100 orders, how many are COD? | **Hardly any** |
| 5 | What type of e-commerce business? | **Direct online selling of products** |
| 6 | How will you source your products? | **Own manufacturing / in-house** |
| 7 | How will you sell? | **Instagram / WhatsApp** |
| 8 | What evidence do you have? | **Pre-orders / waitlist** |
| 9 | Out of 100 orders, how many come back? | **Under 5** |
| 10 | How large is the market? | **Medium (1–10 Lakh)** |
| 11 | How closely validated with customers? | **Interviewed 6–20 people** |
| 12 | How often will a customer buy? | **Every 3–6 months** |
| 13 | What makes you stand out? | **Better personalization / experience** |
| 14 | How crowded is the market? | **Emerging, limited competition** |
| 15 | Expected AOV? | **₹1,000 – ₹2,500** |
| 16 | What does a customer pay for one order? | **1200** |
| 17 | Gross margin before ads & shipping? | **55% – 75%** |
| 18 | Regular discounts? | **No discounts (0%)** |
| 19 | Orders you can pack a day? | **25 to 50** |
| 20 | How do customers find you? | **A little paid** |
| 21 | One-off setup spend? | **80000** |
| 22 | What will you pay every month? | **30000** |
| 23 | What do you pay yourself each month? | **0** |
| 24 | Money available right now? | **300000** |

**Why these are defensible, if challenged**

- A candle sells at about **₹600** and a typical order is **two candles**, so ₹1,200 an
  order. Materials are ₹49 a candle — wax ₹4 (100 g at ₹400/10 kg), fragrance ₹18 (10 ml at
  ₹1,800/L), colour ₹2, decoration ₹25 — plus a ₹100 luxury box. **₹149 a candle, ₹298 an
  order.**
- That is 29.3% of the ex-GST price, so a **55–75% band** is the honest answer at question
  17. Not "above 75%" — the box is two thirds of your unit cost and it keeps you out of
  that band.
- *Emerging market* and *a little paid* hold acquisition cost at ₹488. Against a ₹1,200
  order that works; it would not against a ₹600 one.
- *Just an idea* with *pre-orders* is coherent. Do **not** pick "Actual sales" at question
  8 — it contradicts the stage and changes nothing in the numbers.

---

## 3. The two beats on the Understanding screen

The questionnaire now carries the wages and the return rate, so only one figure
is left to correct by hand.

| | Net / month | Margin | Per order | Breakeven | Month 1 | 12-month |
|---|---:|---:|---:|---:|---:|---:|
| **Beat 1** — straight from the questions | ₹95,358 | 24.5% | ₹294 | 78 of 324 | ₹8,395 | ₹1,209,543 |
| **Beat 2** — landed cost → **298** | **₹113,130** | **29.1%** | ₹349 | 68 | ₹14,616 | ₹1,437,505 |

**Beat 1.** Month 1 is already a profit, because the ₹30,000 of real bills went in
as an answer rather than being assumed at ₹48,000. The one figure still ours is
landed cost, which the app puts at ₹355.93 — a margin band is a band.

**Beat 2.** Edit *Landed Cost per Unit* to **298** — two candles at ₹149. The badge
on that row flips from `2024–25 INDUSTRY AVG` to `YOUR INPUT`.

**On the 29.1%.** Your own hand calculation came to 25%, and for a long time the
app agreed with it — because it was throwing your answer away. You had said
customers come back every three to six months; the settled month was being
costed as though none of them ever did. It now keeps that answer: 128 of the 324
orders in a settled month are repeat buyers, you pay nothing to win those, and
the ad bill falls from ₹39,528 to ₹23,871.

Say that gap out loud rather than smoothing it over. Your 25% assumed every
order had to be bought fresh. The 29.1% is the same business with your own
repeat rate applied. **If anyone asks why the app beats your figure, the answer
is that you under-counted your own customers** — a better moment than matching
the number would have been.

The 12-month totals are identical either way. The schedule always honoured the
repeat answer; it was only this one settled month that did not, which is exactly
why the two disagreed on screen.

Both beats raise an amber *"Return Rate May Be Optimistic"*. **Do not avoid it —
use it.** The app is comparing your 3% against a 14% category average and asking
you to justify the gap. Made-to-order candles, paid for in advance, with no size
to get wrong. Say that, and point out the app was right to ask.

Also worth pointing at:

- **GST slab 18%**, the only figure on the screen still marked *"We worked this
  out"*. Click **12%** and back to **18%** to show it is yours to correct.
- **The 12-month table.** Month 1 is deliberately below the run rate. Hover the
  **(i)** on *Orders Shipped*: 35%, 60%, 85%, full rate from month 4.
- **Capacity.** 324 orders is 648 candles a month against 1,500 you can make.
  Volume is not the constraint — finding customers is.

---

## 4. "Same result whether I type it or answer it"

**Now yes, for every field.** Re-tested against production on 18 December: all **24 answers come out identical** either way, and every figure on screen — the settled month, the 12-month total, the cash available — matches to the rupee.

One difference that does not reach the screen: reading the opening sentence also sets the supplier terms (21 days' lead time, 15 days' credit, 35 days of stock) where answering the questions alone leaves the defaults (14 / 0 / 30). Neither moves any figure the demo shows. Do not raise it; if someone finds it, that is the answer.

The two that used to diverge were return rate and monthly bills, and they diverged
for one reason — a launch plan was never asked either, so typing "returns are
minimal" in the opening line set 3% while answering the questions left the 14%
benchmark. Both are asked of everyone now, so both paths land in the same place.

**For the demo:** use the short opening line and the 24 answers. Repeatable, and
every figure on the screen is one you gave.

**If you paste the whole brief anyway:** the app extracts ten answers — category,
geography, business type, channel, sourcing, COD share, returns, differentiation,
AOV band, packing capacity — and asks the rest. Same end state.

---

## 5. Questions worth adding to the catalog

All generic — gaps for any business, not candle-specific.

### 5.1 A launch plan could not state its fixed costs or its returns — **fixed**

**Shipped.** This was the biggest gap and the demo walked straight into it. Four
questions were follow-ups of `already_selling` / `existing_expanding`:

| Question | What a launch plan used to get | Now |
|---|---|---|
| `s6_monthly_bills` — what you pay every month | ₹48,000 assumed | **asked of everyone** |
| `s2_actual_returns` — returns out of 100 orders | 14% benchmark | **asked of everyone** |
| `s2_actual_marketing` — monthly ad spend | derived from CAC | still gated, correctly |
| `s2_actual_orders` — orders a month | derived from traffic | still gated, correctly |

The distinction that decided it: orders shipped and ad spend are **measurements** a
month of trading produced, and a founder with no shop cannot count them. Rent and
wages are a **decision already made**, and whether a made-to-order product comes
back is a **property of the product**. Only measurements belong behind a trading
stage.

Both now say so when nobody answers: pick *"Not sure"* and the benchmark stays,
but the screen marks it ours rather than yours. That was broken for these two
fields regardless of stage — a pure benchmark wore `YOUR INPUT`.

Worth ~₹45,000 a month on this scenario, and it moves month 1 from a loss to a
profit before anyone edits anything.

### 5.2 What it costs to get one order to the customer

Nothing asks this. Delivery is benchmark-derived for everyone, yet it is one of the largest
per-order costs and founders know it exactly.

> **What do you pay to get one order to the customer?**
> Numeric, currency. "Not sure" keeps the benchmark.

### 5.3 How much is sold in person

Nothing asks this. Stalls, shops, markets, exhibitions — an in-person order carries **no
delivery cost and no COD return risk**, so treating every order as shipped overstates cost
for any business with an offline leg.

> **Out of every 100 orders, how many do you hand over in person?**
> None, all shipped · A few · About half · Most · All of them

### 5.4 Made after the order, or sold from stock

Nothing asks this. It sets inventory cover and therefore working capital: a made-to-order
business holds almost none, a reseller holds a month or more. The Understanding screen
shows *Inventory Cover* as a number but never asks the question behind it.

> **Do you make or buy each order after it comes in, or sell from stock you already hold?**
> Made or bought after the order · Some stock, topped up · Held in stock before selling

### 5.5 Whether the founder's own time is costed — **shipped**

Nothing asked this at any stage. 5.1 covers paying *other people*; this is the
founder themselves, and for a business run from home it is usually the largest
uncosted input. This scenario had two workers in the model and ~300 candles a
month of hand-pouring at zero.

> **How much do you pay yourself each month out of this business?**
> Numeric, currency, **0 allowed** — and 0 is the common answer.

It folds into monthly bills rather than becoming a cost of its own, so the engine
keeps one bills term and the screen keeps one number to edit. The bills question
is worded to exclude it (*"but not your own pay, which is the next question"*) so
the two cannot be counted twice.

The point is not the arithmetic, it is that the screen now **says which number it
is showing**, under Monthly Bills:

- *Includes ₹25,000 a month for you.*
- *Nothing in here for your own time, so the profit below is before paying
  yourself.*

**For the demo, answer 0.** The headline stays ₹113,130 and the app volunteers the
caveat for you — which is far better than being asked about it. Answering ₹25,000
instead gives ₹88,130 a month, still comfortably profitable, if you would rather
show a fully costed business.

### 5.6 Let a founder who knows their cost give it

`s5_margin_range` and `s5_landed_unit_cost` are mutually exclusive — whichever is asked
first skips the other, and the margin band always wins. A manufacturer who knows their cost
to the rupee is made to pick a band instead, which is exactly the inaccuracy Beat 2 fixes
by hand.

Add an option to the margin card — **"I know my exact cost per unit"** → ask
`s5_landed_unit_cost` — or ask landed cost first when sourcing is *own manufacturing*.

### 5.7 For a maker, what you can produce is not what you can pack

`s5_packing_capacity` asks how many **orders** you can pack. A business that makes its own
stock is limited by what it can **make**, in units, and the two are not the same number.

You make 50 candles a day and sell two a time: 750 orders a month. Answering "25 to 50
orders" tells the app 37 a day — **1,110 orders a month, about 1.5× your real ceiling**. It
does not bite in this demo because we only need 324, but it would the moment the business
grows, and a capacity ceiling that is 50% too generous is exactly the kind of error a
founder would not catch.

> *(when sourcing is own manufacturing)* **How many units can you make in a day?**
> …and how many units are in a typical order?

Generic: it applies to any maker, baker, printer or assembler.

---

## 6. Two-person demo transcript

**A** drives the laptop. **B** narrates and takes questions. Target 7-8 minutes.

---

**B:** Most people test a business idea in a spreadsheet, and the spreadsheet
agrees with whatever they already believed. We wanted to build the opposite:
a model that pushes back. Aditya will describe an idea in one sentence. We will
not open a spreadsheet at any point.

**A:** *(types)* "I want to open a luxury candle business, selling online on
Instagram and also setting up offline stalls, and engaging with leads to take
orders."

**B:** That is everything it gets. No numbers. Watch which questions it asks and
which it declines to ask, because that is where most of the work is.

**A:** *(answers the opening block)* Just an idea. Hardly any cash on delivery,
we take payment upfront. Pre-orders from a waitlist.

**B:** It has not asked for the category or the sales channel. It read "candles"
and "Instagram" out of that sentence and will not make us say it twice. It also
never asks which GST slab a candle falls under. It knows: eighteen percent. We
will come back to that one.

**A:** It is asking how many orders come back. *(selects "Under 5")*

**B:** This question is worth pausing on. In an earlier build it appeared only
for a business already trading, on the assumption that a plan has nothing to
report. A launch plan was therefore given the home-decor average of fourteen
percent and shown it as settled fact. For candles made to order and paid for in
advance, fourteen percent is not a cautious estimate, it is the wrong number.
The rule we arrived at is that a figure nobody stated must never be presented as
though the founder had given it.

**A:** *(answers the middle block)* Medium market. Interviewed about a dozen
people. Repeat every three to six months. Personalisation. Emerging market.

**B:** Now the economics.

**A:** Twelve hundred rupees an order. Margin between fifty-five and seventy-five
percent.

**B:** A candle sells at six hundred and customers buy two. Materials are
forty-nine rupees - wax, fragrance, colour, decoration - and the presentation box
is a hundred more. A hundred and forty-nine a candle, so two hundred and
ninety-eight an order. The box costs twice what goes inside it, which is why we
are not claiming the top of that band.

**A:** *(continues)* No discounts. Twenty-five to fifty orders a day. A little
paid promotion. Eighty thousand on setup. And the last one: what we pay every
month regardless of sales. *(enters 30000)*

**B:** Two staff at ten thousand each, plus roughly ten thousand of overheads.
This question was also reserved for trading businesses, so a founder who knew
they were hiring two people had nowhere to record it, and the model assumed
forty-eight thousand. That single difference decides whether month one reads as
a profit or a loss.

**A:** *(opens Our Understanding)* Ninety-five thousand a month, and month one is
already positive.

**B:** Before the number, look at what the screen admits to. One figure is marked
as the model's rather than ours: the GST slab. Everything else here, we supplied.
Change the slab.

**A:** *(selects 12%, then returns to 18%)*

**B:** The badge cleared the moment it was touched. It stopped being the model's
assumption and became a stated input. One figure remains estimated, and it is
product cost: two hundred and ninety-eight is what we know it to be, three
hundred and fifty-six is what a margin band gives you.

**A:** *(edits Landed Cost per Unit to 298)*

**B:** One lakh thirteen thousand. Twenty-nine point one percent net margin.

**A:** Which is not the figure I calculated. I worked out twenty-five percent by
hand.

**B:** You did, and the model agreed with you until recently, because it was
discarding something you had told it. You said customers return every three to
six months. Open Cash Leak Two.

**A:** *(scrolls)* A hundred and twenty-eight of the three hundred and twenty-four
orders are repeat buyers.

**B:** Which cost nothing to acquire. The advertising bill is twenty-four
thousand rather than thirty-nine. The hand calculation assumed every order had to
be bought fresh; the model is counting customers that calculation left out. Until
we corrected it, this card reported all three hundred and twenty-four as first
orders while the schedule beside it showed the repeats. A model that contradicts
itself across two screens is only found by reading both.

**A:** And it is still pushing back. *(indicates the amber alert)*

**B:** *"Return rate may be optimistic."* It is holding our three percent against
a fourteen percent category average and asking us to account for the gap. We
believe we can - made to order, paid in advance, nothing to size incorrectly -
but the model is right to ask. At the full fourteen percent benchmark this
business still clears eighty-five thousand a month, so none of the conclusion
rests on winning that argument.

**A:** *(opens Profit Forecast, scrolls to the twelve-month table)*

**B:** One more. Month one is fourteen thousand, not one thirteen. Hover the
Orders Shipped row.

**A:** *(hovers the information mark)*

**B:** A business that opens on the first of the month does not trade at full
rate on day one. Thirty-five percent, sixty, eighty-five, full from month four.
A model whose first month matched its twelfth would be telling you something
false.

**B:** One point four million across twelve months. Breakeven at sixty-eight
orders of three hundred and twenty-four. Six hundred and forty-eight candles a
month against fifteen hundred we can produce, which tells us the constraint on
this business is finding customers, not making candles.

**A:** One final point. *(indicates the caption under Monthly Bills)*

**B:** *"Nothing in here for your own time, so the profit below is before paying
yourself."* We costed the two staff. The founder's own hours are not in that
figure, and the screen says so without being asked. A profit figure that excludes
an owner's wage looks identical to one that includes it, and the difference
matters to anyone deciding whether to do this full time. That is the standard we
held the whole model to: every number states what it is, and what it is not.

---

### Likely questions, and what to say

| They ask | Say |
|---|---|
| "Why is a candle home décor?" | Nearest benchmark bucket. The heading says *home décor & furniture*, not "candles" — the app is explicit about which averages it borrowed, and the category is editable. |
| "Three percent returns is convenient." | The model flags it too, unprompted. Made to order, paid in advance, nothing to size incorrectly. At the full 14% benchmark it still clears ₹85,764 a month, so the conclusion does not rest on that figure. |
| "Where is your own salary?" | Zero in this run, and the screen says so under Monthly Bills. Put ₹25,000 in and it still clears ₹88,130 a month. |
| "What if the market is crowded?" | Switch question 14 to *Fragmented*: acquisition cost goes ₹488 → ₹610 and it stays profitable. |
| "What if you spend more on ads?" | It gets worse, not better: at half-paid traffic the margin falls from 29.1% to 23.0% and the month drops from ₹113,130 to ₹89,259. Growth here comes from word of mouth and in-person stalls, not from buying traffic. |
| "The app says 29%. You said 25%." | Both are right about different things. The hand calculation assumed every order is bought fresh. The model counts the repeat rate we gave it — 128 of 324 orders in a settled month — and those cost nothing to acquire. |
| "Did you change the product for this demo?" | Yes. Preparing this run surfaced three defects and we fixed all three: two questions asked only of businesses already trading, and a stated repeat rate the settled-month view was discarding. Each is a commit with tests. |
| "Can it be wrong?" | Yes, and it says where. Anything marked *we assumed this* or *our guess* is a benchmark, and hovering tells you which. |
