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

## 2. The answers, in the order the app asks

21 questions.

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
| 9 | How large is the market? | **Medium (1–10 Lakh)** |
| 10 | How closely validated with customers? | **Interviewed 6–20 people** |
| 11 | How often will a customer buy? | **Every 3–6 months** |
| 12 | What makes you stand out? | **Better personalization / experience** |
| 13 | How crowded is the market? | **Emerging, limited competition** |
| 14 | Expected AOV? | **₹1,000 – ₹2,500** |
| 15 | What does a customer pay for one order? | **1200** |
| 16 | Gross margin before ads & shipping? | **55% – 75%** |
| 17 | Regular discounts? | **No discounts (0%)** |
| 18 | Orders you can pack a day? | **25 to 50** |
| 19 | How do customers find you? | **A little paid** |
| 20 | Money available right now? | **300000** |
| 21 | One-off setup spend? | **80000** |

**Why these are defensible, if challenged**

- A candle sells at about **₹600** and a typical order is **two candles**, so ₹1,200 an
  order. Materials are ₹49 a candle — wax ₹4 (100 g at ₹400/10 kg), fragrance ₹18 (10 ml at
  ₹1,800/L), colour ₹2, decoration ₹25 — plus a ₹100 luxury box. **₹149 a candle, ₹298 an
  order.**
- That is 29.3% of the ex-GST price, so a **55–75% band** is the honest answer at question
  16. Not "above 75%" — the box is two thirds of your unit cost and it keeps you out of
  that band.
- *Emerging market* and *a little paid* hold acquisition cost at ₹488. Against a ₹1,200
  order that works; it would not against a ₹600 one.
- *Just an idea* with *pre-orders* is coherent. Do **not** pick "Actual sales" at question
  8 — it contradicts the stage and changes nothing in the numbers.

---

## 3. The four beats on the Understanding screen

This is the demo. Each is one edit and the numbers move live.

| | Net / month | Margin | Per order | Breakeven | Month 1 | 12-month |
|---|---:|---:|---:|---:|---:|---:|
| **Beat 1** — straight after the questions | ₹35,388 | 9.1% | ₹109 | 187 of 324 | −₹18,814 | ₹656,036 |
| **Beat 2** — landed cost → **298** | ₹52,107 | 13.4% | ₹161 | 156 | −₹12,962 | ₹870,492 |
| **Beat 3** — monthly bills → **30000** | ₹70,107 | 18.0% | ₹216 | 98 | **+₹5,038** | ₹1,086,492 |
| **Beat 4** — returns → **3** | **₹97,473** | **25.1%** | ₹301 | 77 | ₹14,616 | ₹1,437,505 |

**Beat 1.** A margin band is a band, so the app puts landed cost at ₹356. Say it is a
benchmark, not yours. Month 1 is a loss here — do not hide it, you are about to fix it.

**Beat 2.** Edit *Landed Cost per Unit* to **298** — two candles at ₹149. The badge on that
row flips from `2024–25 INDUSTRY AVG` to `YOUR INPUT`.

**Beat 3.** Edit *Monthly Bills* to **30000** — two workers at ₹10,000 plus about ₹10,000 of
overheads. The app had assumed ₹48,000. **Month 1 turns positive here.** Note out loud that
nobody was asked this: see 5.1.

**Beat 4.** Edit *Realized Returns* to **3**. Lands on **25.1%** — your own hand
calculation, reached independently by the model. Strongest moment in the demo.

Beat 4 raises an amber *"Return Rate May Be Optimistic"*. **Do not avoid it — use it.** The
app is comparing you with a 14% category average and asking you to justify 3%. The answer
is that made-to-order candles are not returned the way fashion is.

Also worth pointing at:

- **GST slab 18%**, marked *"We worked this out"*. Click **12%** and back to **18%** to show
  it is yours to correct.
- **The 12-month table.** Month 1 is deliberately below the run rate. Hover the **(i)** on
  *Orders Shipped*: 35%, 60%, 85%, full rate from month 4.
- **Capacity.** 324 orders is 648 candles a month against 1,500 you can make. Volume is not
  the constraint — acquisition is.

---

## 4. "Same result whether I type it or answer it"

Tested both ways against production. **17 of 18 fields come out identical** — category,
geography, price, COGS, GST, COD share, packing limit, CAC, visitors, capital, discount,
repeat share, channel, business type, sourcing, mode.

The fields that **do not** converge are exactly the ones a launch plan is never asked:
**return rate** and **monthly bills**. Typing "returns are minimal" in the opening line
sets returns to 3%; answering through the questions leaves them at the 14% benchmark,
because the question is a follow-up that only appears for a business already selling.

**For the demo:** use the short opening line and the 21 answers, then make returns and
bills Beats 3 and 4. Repeatable, and both numbers are visibly yours.

**If you paste the whole brief anyway:** the app correctly extracts ten answers —
category, geography, business type, channel, sourcing, COD share, returns,
differentiation, AOV band, packing capacity — and asks the remaining eleven. The end state
matches, except returns will already read 3%, so skip Beat 4.

---

## 5. Questions worth adding to the catalog

All generic — gaps for any business, not candle-specific.

### 5.1 A launch plan cannot state its fixed costs or its returns

**The biggest gap, and this scenario walks straight into it.** Four questions are
follow-ups of `already_selling` / `existing_expanding`:

| Question | What a launch plan gets instead |
|---|---|
| `s6_monthly_bills` — what you pay every month | **₹48,000 assumed** |
| `s2_actual_returns` — returns out of 100 orders | **14% category benchmark** |
| `s2_actual_marketing` — monthly ad spend | derived from CAC |
| `s2_actual_orders` — orders a month | derived from traffic |

So a founder who knows they will pay **two workers ₹10,000 each** has nowhere to say it.
The ₹20,000 goes in only by editing the Understanding screen afterwards — which is Beat 3,
and it moves month 1 from a loss to a profit. A number that decides whether month 1 is
positive should not be reachable only by someone who thinks to go and edit it.

Ask the first two of these of **everyone**, worded for both stages:

> **What will you pay every month whether you sell anything or not?**
> Rent, salaries, software, utilities. Numeric, currency, 0 allowed.

> **Out of every 100 orders, how many do you expect to come back?**
> Under 5 · About 5 to 10 · About 10 to 20 · About 20 to 35 · More than 35 · Not sure

Both are already wired to the engine. This is a trigger change, not engine work.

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

### 5.5 Whether the founder's own time is costed

5.1 covers paying *other people*. Nothing asks whether the founder pays **themselves**, and
for a business run from home that is usually the largest uncosted input. Here two workers
are in the model and the founder's own hours are not.

> **Do you take a salary from this business yourself?**
> Numeric, currency, 0 allowed — and if 0, say so on screen rather than silently.

The honest version is that a profit figure with no owner's wage in it is a different number
from one with it, and the screen should say which it is showing.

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

**B:** Most people validate a business idea with a spreadsheet, and the spreadsheet agrees
with whatever they already believed. We wanted to see what happens when the model argues
back. Aditya will type in an idea. We will not touch a spreadsheet at all.

**A:** *(types)* "I want to open a luxury candle business, selling online on Instagram and
also setting up offline stalls, and engaging with leads to take orders."

**B:** That is all it gets — no numbers. From here it asks about twenty questions, and
watch that it never asks anything it can work out for itself.

**A:** *(answers 1–7)* Just an idea. Home décor. Pan-India. Hardly any COD, we take payment
up front. Direct selling, own manufacturing, Instagram and WhatsApp.

**B:** Those seven have already set the delivery cost, the payment-gateway fee and the
return risk. Notice it never asked which GST slab a candle falls under. It knows —
eighteen percent — and we will come back to that.

**A:** *(answers 8–13)* Pre-orders. Medium market. Interviewed about a dozen people. Repeat
every three to six months. Personalisation. Emerging market.

**B:** Now the money.

**A:** Twelve hundred rupees an order. Margin between fifty-five and seventy-five percent.

**B:** A candle sells at six hundred and people buy two. Materials are forty-nine rupees —
wax, fragrance, colour, decoration — and the luxury box is a hundred on top. A hundred and
forty-nine a candle, so two hundred and ninety-eight an order. The box costs twice
everything inside it, which is why we are not claiming a seventy-five percent margin.

**A:** *(answers 17–21)* No discounts. Twenty-five to fifty orders a day. A little paid.
Three lakh available, eighty thousand on setup.

**B:** That is the whole interview. Open what it understood.

**A:** *(opens Our Understanding)*

**B:** Thirty-five thousand a month, and month one is a loss. That is the honest starting
point, and there are three things wrong with it that only we can fix. First, the GST slab —
it says *"we worked this out."* The app read the category and the price and chose eighteen
percent, and it tells you it did. Aditya, change it.

**A:** *(clicks 12%, then back to 18%)*

**B:** The badge vanished the moment he touched it. It stopped being ours and became his.
Now, the app has guessed our product cost at three hundred and fifty-six rupees, because a
band is a band. We know it exactly.

**A:** *(edits Landed Cost per Unit to 298)*

**B:** Thirty-five thousand to fifty-two. Second — and this one matters more — the app has
assumed our monthly bills at forty-eight thousand. We employ two people at ten thousand
each, plus about ten thousand of overheads.

**A:** *(edits Monthly Bills to 30000)*

**B:** Seventy thousand a month, and look at month one: it has just gone from a loss to a
profit. Here is the thing — **the app never asked us that question.** It only asks a
business that is already trading what its bills are. A founder who did not think to come
and edit this would be shown a loss that is not real. That is the first change we would
make to the product.

**A:** One more. *(edits Realized Returns to 3)*

**B:** Candles made to order are not returned the way fashion is. Three percent instead of
fourteen.

**A:** Ninety-seven thousand a month.

**B:** Twenty-five point one percent net margin. Aditya calculated twenty-five percent by
hand before we built any of this, and the model got there on its own from the questions. I
would rather show you that than a number we tuned.

**A:** And it is pushing back. *(points at the amber alert)*

**B:** *"Return rate may be optimistic."* It is comparing us with a fourteen percent
category average and asking us to justify three. We think we can — made to order, paid in
advance, no size to get wrong — but the app is right to ask, and that is the point of it.

**A:** *(opens Profit Forecast, scrolls to the 12-month table)*

**B:** Last thing. Month one is fourteen thousand, not ninety-seven. Hover the Orders
Shipped row.

**A:** *(hovers the (i))*

**B:** A shop that opens on the first of the month does not sell at full rate on the first
day. Thirty-five percent, sixty, eighty-five, full from month four. The model would be
lying if month one matched month twelve.

**B:** One point four million over twelve months, breakeven at seventy-seven orders out of
three hundred and twenty-four, and six hundred and forty-eight candles a month against
fifteen hundred we can make — so what limits this business is finding customers, not making
candles. The honest gap: the two workers are in the model and Aditya's own time is not.
That is the second change we would make.

---

### Likely questions, and what to say

| They ask | Say |
|---|---|
| "Why is a candle home décor?" | Nearest benchmark bucket. The heading says *home décor & furniture*, not "candles" — the app is explicit about which averages it borrowed, and the category is editable. |
| "Three percent returns is convenient." | The app flags it too. Made to order, paid in advance, no size to get wrong. At the 14% benchmark it still clears ₹70,107 a month — the business does not depend on that number. |
| "Where is your own salary?" | Not in the model, and we know it. The two employees are. It is the second change we would make. |
| "What if the market is crowded?" | Switch question 13 to *Fragmented*: acquisition cost goes ₹488 → ₹610 and it stays profitable. |
| "What if you spend more on ads?" | Then it gets worse, not better — at half-paid traffic the margin drops to about 15%. This business grows on word of mouth and stalls. |
| "Can it be wrong?" | Yes, and it says where. Everything marked *we assumed this* or *our guess* is a benchmark, and hovering tells you which. |
