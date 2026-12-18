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
| **Beat 1** — straight from the questions | ₹95,336 | 24.5% | ₹294 | 78 of 324 | ₹8,395 | ₹1,209,543 |
| **Beat 2** — landed cost → **298** | **₹113,130** | **29.1%** | ₹349 | 68 | ₹14,616 | ₹1,437,505 |

**Beat 1.** Month 1 is already a profit, because the ₹30,000 of real bills went in
as an answer rather than being assumed at ₹48,000. The one figure still ours is
landed cost at ₹356 — a margin band is a band.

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

**Now yes, for every field.** Tested both ways against production: **19 of 19 match**, the two new questions included.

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

**A** drives the laptop. **B** narrates and takes questions. Target 7–8 minutes.

---

**B:** Most people validate a business idea with a spreadsheet, and the spreadsheet
agrees with whatever they already believed. We wanted to see what happens when the
model argues back. Aditya will type in an idea. We will not touch a spreadsheet at
all.

**A:** *(types)* "I want to open a luxury candle business, selling online on Instagram and also setting up offline stalls, and engaging with leads to take orders."**
B:** That is all it gets — no numbers. Watch what it does and does not ask,because that turns out to be the whole story.

**A:** *(answers the first few)* Just an idea. Hardly any COD, we take payment upfront. Pre-orders from a waitlist.

**B:** Notice it has not asked the category or the channel. It read "candles" and "Instagram" out of that sentence and did not ask us to say it twice. It also never asks which GST slab a candle falls under — it knows, eighteen percent, and we will
come back to that.

**A:** Now it is asking how many orders come back. *(picks "Under 5")*

**B:** Hold on that one, because a week ago it would not have asked us at all. That
question used to appear only for a business already trading, so a plan like ours was
handed the home-décor average — fourteen percent returns — and shown it as though we
had said it. For candles made to order and paid for in advance, fourteen percent is
not conservative, it is wrong.

**A:** *(answers the middle block)* Medium market. Interviewed about a dozen people.
Repeat every three to six months. Personalisation. Emerging market.

**B:** Now the money.

**A:** Twelve hundred rupees an order. Margin between fifty-five and seventy-five
percent.

**B:** A candle sells at six hundred and people buy two. Materials are forty-nine
rupees — wax, fragrance, colour, decoration — and the luxury box is a hundred on
top. A hundred and forty-nine a candle, so two hundred and ninety-eight an order.
The box costs twice everything inside it, which is why we are not claiming
seventy-five percent.

**A:** *(continues)* No discounts. Twenty-five to fifty orders a day. A little
paid. Eighty thousand on setup. And the last one — what will we pay every month,
whatever we sell. *(types 30000)*

**B:** Two workers at ten thousand each, plus about ten thousand of overheads. That
question was the other one gated behind "already selling", so until last week a
founder who knew they were hiring two people had nowhere to put it and the app
assumed forty-eight thousand. The difference between those two numbers is whether
month one reads as a profit or a loss.

**A:** *(opens Our Understanding)* Ninety-five thousand a month, and month one is
already positive.

**B:** And look at what is marked as ours rather than theirs. One thing: the GST
slab. Everything else on this screen, we said. Aditya, change the slab.

**A:** *(clicks 12%, then back to 18%)*

**B:** The badge vanished the moment he touched it. It stopped being ours and became
his. There is one figure left that the app guessed, and it is product cost — two
hundred and ninety-eight is what we know, three hundred and fifty-six is what a
margin band gives you.

**A:** *(edits Landed Cost per Unit to 298)*

**B:** One lakh thirteen thousand. Twenty-nine point one percent net margin.

**A:** Which is not what I got. I worked out twenty-five percent by hand.

**B:** You did, and the app agreed with you until last week - because it was
throwing away something you had told it. You said customers come back every
three to six months. Scroll to Cash Leak Two.

**A:** *(scrolls)* A hundred and twenty-eight of the three hundred and
twenty-four orders are repeat buyers.

**B:** Which cost nothing to win. The ad bill is twenty-four thousand, not
thirty-nine. Your twenty-five percent assumed every order had to be bought
fresh - the app is counting customers you did not count yourself. Until we
fixed it, this card said all three hundred and twenty-four were first orders
while the table beside it showed the repeats. That contradiction is the kind of
thing you only find by reading your own screens.

**A:** And it is pushing back. *(points at the amber alert)*

**B:** *"Return rate may be optimistic."* It is comparing our three percent with a
fourteen percent category average and asking us to justify it. We think we can —
made to order, paid in advance, no size to get wrong — but the app is right to ask,
and that is the point of it. At the fourteen percent benchmark this business still
clears eighty-five thousand a month, so nothing here depends on winning that
argument.

**A:** *(opens Profit Forecast, scrolls to the 12-month table)*

**B:** Last thing. Month one is fourteen thousand, not one thirteen. Hover the
Orders Shipped row.

**A:** *(hovers the (i))*

**B:** A shop that opens on the first of the month does not sell at full rate on the
first day. Thirty-five percent, sixty, eighty-five, full from month four. The model
would be lying if month one matched month twelve.

**B:** One point four million over twelve months, breakeven at sixty-eight orders
out of three hundred and twenty-four, and six hundred and forty-eight candles a
month against fifteen hundred we can make — so what limits this business is finding
customers, not making candles.

**A:** One last thing, and it is my favourite. *(points under Monthly Bills)*

**B:** *"Nothing in here for your own time, so the profit below is before paying
yourself."* We put the two workers in. Aditya's own hours are not costed, and the
app says so without being asked. A week ago it did not ask that question at all,
and a profit figure with no owner's wage in it looked exactly like one with it.
If you take one thing from this, take that — the number is only worth what it
tells you about its own gaps.

---

### Likely questions, and what to say

| They ask | Say |
|---|---|
| "Why is a candle home décor?" | Nearest benchmark bucket. The heading says *home décor & furniture*, not "candles" — the app is explicit about which averages it borrowed, and the category is editable. |
| "Three percent returns is convenient." | The app flags it too. Made to order, paid in advance, no size to get wrong. At the 14% benchmark it still clears ₹70,107 a month — the business does not depend on that number. |
| "Where is your own salary?" | Zero in this run, and the screen says so under Monthly Bills. Put ₹25,000 in and it still clears ₹88,130 a month. |
| "What if the market is crowded?" | Switch question 14 to *Fragmented*: acquisition cost goes ₹488 → ₹610 and it stays profitable. |
| "What if you spend more on ads?" | It gets worse, not better — at half-paid traffic the margin falls to about 15%. This business grows on word of mouth and stalls. |
| "Did you change the product for this demo?" | Yes, and that is the interesting part — we found two questions the app only asked businesses already trading, and shipped the fix. Both paths now give identical numbers. |
| "Can it be wrong?" | Yes, and it says where. Anything marked *we assumed this* or *our guess* is a benchmark, and hovering tells you which. |
