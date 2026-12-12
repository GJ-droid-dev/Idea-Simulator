# VentureSim — UX & UI review

Reviewed 2026-12-11 against commit `191480e`, running locally and compared with
`https://venturesim-api.fly.dev`. Findings come from driving the real app at
1440×900 and 375×812, not from reading the code alone; each one below names the
evidence that produced it.

Tested path: landing → starter prompt → chat intake → *Finish Chat & Build
Forecast* → Profit Forecast → Cash Leaks → What to Fix, in both USD and INR.

---

## Summary

The product has a clear spine — one question-led conversation that unlocks three
result pages — and the Cash Leaks page in particular tells a genuinely good
story. The problems are concentrated in two places: **the result pages show the
wrong number as the headline**, and **the accessibility layer is largely
missing**. Both are fixable without redesigning anything.

Ranked by what a founder loses if it isn't fixed:

| # | Finding | Severity |
|---|---|---|
| 1 | Headline stat shows the market scenario, not the user's plan | Critical |
| 2 | Currency switch relabels without converting | Critical |
| 3 | Currency switch rewrites the business title | Critical |
| 4 | Two of the three scenario columns are identical by default | High |
| 5 | Nothing tells the founder the plan doesn't work | High |
| 6 | A lever worth `+$0.00/mo` is listed as a profit booster | High |
| 7 | Chat has no live region — messages never announced | High |
| 8 | Hero occupies 78% of the first screen | Medium |
| 9 | Export buried, and missing from the result pages | Medium |
| 10 | Scenario table unusable at 375px | Medium |

---

## 1. The headline stat shows the wrong scenario

**Critical.** On Profit Forecast the hero tile reads:

```
MONTHLY PROFIT / LOSS
-₹179,275 / mo
Your Plan: -₹61,224/mo
```

The large number is the **market-average** scenario. The founder's own plan —
the thing they just spent ten questions describing — is the small grey line
underneath, and it is three times better. The runway tile has the same
inversion: `0.2 Months` captioned *"At current market average burn rate"*.

A founder reads the big number as their result. Here that number is roughly 3×
worse than what their inputs actually produce.

**Fix.** Make the user's own baseline the hero figure in all three tiles. Show
the market comparison as a secondary delta (`vs. market avg −₹179,275`), which
is the comparison the page is already built to make.

---

## 2. Currency switch relabels without converting

**Critical.** Picking "Multiple cities in India" in the chat silently flips the
currency to INR. The benchmark column rescales to Indian presets; the user's own
figures do not. They keep their USD magnitudes and just gain a `₹`.

Same twin, both currencies, from the 3-Scenario Comparison:

| Row | USD | INR |
|---|---|---|
| Total Sales — your plan | $35,640 | ₹35,640 |
| Total Sales — market avg | $35,640 | ₹599,400 |
| Net monthly profit — your plan | −$10,829 | −₹61,224 |
| Net monthly profit — market avg | −$10,829 | −₹179,275 |

The user's AOV stays at 110 and becomes "₹110" — about $1.30 — while the
benchmark moves to ₹1,850. The side-by-side comparison, which is the product's
headline feature, ends up ~17× distorted.

**Fix.** Convert the twin's monetary parameters on currency change, or make the
switch re-derive the twin server-side. Either way the toggle should never leave
two columns on different scales. Until then it should at least announce itself —
right now a global change to every number on screen happens with no feedback.

---

## 3. The currency switch also rewrites the business title

**Critical and surprising.** The same toggle changes the `<h1>`:

- USD: **"Home Store"**
- INR: **"Apparel Launch Plan"**

I described a home decor store. The table header stays correct throughout
(*"26,258 real Olist Home orders"*), so only the title is wrong — which makes it
worse, because nothing else on the page contradicts it.

**Fix.** Derive the title from the twin's category once, and don't recompute it
on currency change.

---

## 4. Two of the three scenario columns are identical

**High.** On the default path in USD, "Your Current Store" and "Real Market
Average" are the same in every row:

```
Total Sales          $35,640   $35,640   $35,640
Money Lost to Returns -$4,990  -$4,990   -$5,988
NET MONTHLY PROFIT  -$10,829  -$10,829  -$16,245
```

The page is titled *3-Scenario Comparison* and sells itself as *"side-by-side
look at your plan, real market averages…"*. Until the founder overrides a
parameter, two of those three are one scenario shown twice.

**Fix.** When baseline and market average are equal, collapse to two columns and
say why — *"your plan currently uses market-average assumptions; change a number
below to see them diverge."* That turns a confusing repetition into a prompt to
engage.

---

## 5. Nothing tells the founder the plan doesn't work

**High.** For the default home decor store the app reports −$10,829/mo. The
four levers it offers add up to:

| Lever | Gain |
|---|---|
| Lower Ad Costs by 10% | +$1,426 |
| Cut Returns by 20% | +$1,089 |
| Increase Order Size by 10% | +$895 |
| Get More Visitors to Buy | +$0 |
| **Total** | **+$3,410** |

Applying every recommendation still leaves the business losing about $7,400 a
month. The page's "TOP TAKEAWAY" presents the best lever as the answer, with no
indication that the whole set falls 68% short.

For a feasibility tool this is the most consequential gap: the honest finding —
*this plan does not reach breakeven on these assumptions; here is the gap* — is
the one thing it never says.

**Fix.** Add a verdict line above the levers that compares the achievable total
against the gap, and states what would have to change (price, COGS, or channel)
for the business to clear zero.

---

## 6. A lever worth nothing is listed as a profit booster

**High.** Under "BIGGEST PROFIT BOOSTERS":

```
4. Get More Visitors to Buy (+10%)   +$0.00/mo
   Clearer product pages & faster checkout (1.80% → 1.98%)
```

It's correct — more orders at a negative contribution margin add nothing — but
presented as a booster worth zero, it reads as a bug and costs trust.

**Fix.** Either drop levers below a threshold, or keep it and explain:
*"More conversions don't help while each order loses money — fix margin first."*
Stated that way it becomes the most instructive row on the page.

---

## 7. The chat is invisible to screen readers

**High.** `document.querySelectorAll('[aria-live],[role=status],[role=log]')`
returns **0**. In a chat-first product, no assistant message is ever announced.
A screen-reader user sends a message and hears nothing.

Related, from the same audit pass:

| Problem | Detail |
|---|---|
| Locked tabs indistinguishable | All three share the accessible name *"Complete the AI chat or click Add Numbers to unlock"* |
| Starter chips unnamed | Rendered as `button` with no accessible name |
| Tabs aren't tabs | No `role="tab"`, no `aria-selected`; locked ones are not `disabled` either |
| Inputs announce values | `textbox "18000"`, `textbox "44"` — the value is the name; no label |
| Table semantics | 4 `<th>`, none with `scope`, no `<caption>` |
| Headings | One `<h1>` per page, no `<h2>`/`<h3>` — no structure to navigate by |
| Focus | 2 focus rules in the whole stylesheet, against 2 `outline: none` rules |
| Motion | No `prefers-reduced-motion` block, despite the animated hero aura and typing dots |
| Touch targets | Currency and Admin buttons are 24px tall on mobile (44px is the guideline) |

**Fix, in order of value:** `aria-live="polite"` on the message list; unique
labels on the three locked tabs; `aria-label` on the starter chips; visible
`:focus-visible` rings. Those four are small and cover most of the exposure.

---

## 8. The hero occupies 78% of the first screen

**Medium.** Measured at 1440×900: hero `702px` of a `900px` viewport. The chat
input — the only thing on the page a user can act on — is **below the fold** on
load.

The "Start ↓" button is a scroll affordance invented to solve this. It's a
well-made button for a problem the layout created.

**Fix.** Cap the hero at ~45vh so the first chat exchange is visible on load,
and let the content itself invite the scroll. The hero's craft survives the
reduction; its height is what's costing the interaction.

---

## 9. Export is buried, and missing where it's needed

**Medium.** The three export buttons (`Export Report (PDF)`, `Export CSV`,
`JSON`) sit **1,433px down** a 2,452px page — 58% of the way, about 1.6 screens
of scrolling — and only on the **Business Idea** tab. The three result pages
have no export control at all.

The in-app guidance compounds it. `plain_summary.next_action_steps` tells the
user: *"Click 'Export Results' below to save your launch feasibility report."*
There is no button called "Export Results", and on the page where a user would
look for one there is no export button at all.

**Fix.** Put export in the top bar, available from every unlocked page, and
align the copy with the button's real label.

---

## 10. The scenario table collapses at 375px

**Medium.** Four columns compress into 364px — roughly 86px each. The header row
alone wraps to about 200px tall before a single figure appears, because the
provenance string (*"26,258 real Olist Home orders · 541,909 UCI transactions ·
NYU Stern Damodaran"*) is in the header cell. The fourth column clips at the
viewport edge.

The provenance is one of the app's best features on desktop — it's what makes
the benchmarks credible. It just can't live in a table header on a phone.

**Fix.** Below ~640px, switch to stacked cards (one per line item, three labelled
figures inside) and move the provenance to a footnote under the table.

---

## 11. Smaller things worth a pass

- **Competing calls to action.** Once enough context is gathered, *"Finish Chat
  & Build Forecast →"* and *"Add Numbers"* sit side by side with similar weight
  and no explanation of the difference.
- **"Cash Leak 03" isn't a leak.** The capacity card fires at 324 of 450 boxes —
  72% utilisation, captioned *"Within warehouse capacity"* — while numbered as
  one of three leaks. It should appear only when the cap actually binds.
- **Same concept, two numbers.** Returns show as `-$4,990` on Profit Forecast
  ("Money Lost to Returns & RTO") and `-$5,443` on Cash Leaks ("Returns,
  Restocking & COD RTO"). Both are defensible aggregates; the near-identical
  labels make them look like an error.
- **Casing drift in generated copy.** *"Lower Ad Costs by 10% saves +$1,426/mo —
  1.31x more effective than cut returns by 20%."* — title case against lower
  case in one sentence. Worth normalising at the template.
- **15 contrast failures**, all marginal: `#6B7280` on white at 10–12px measures
  **4.35:1** against the 4.5:1 requirement, and the red `#DC2626` measures
  **4.41:1**. Moving the grey to `#4B5563` (7.0:1) clears all of them in one
  change.
- **No charts anywhere.** A simulation product renders entirely as numeric
  tables. A single waterfall on Cash Leaks — sales down to net — would carry
  more than the whole "Monthly Money Breakdown" table.

---

## Suggested order of work

1. Fix the headline scenario (#1) and the currency bugs (#2, #3). These make the
   primary output wrong, and all three are small changes.
2. Add the four accessibility basics from #7 — live region, unique tab labels,
   chip labels, focus rings.
3. Add the viability verdict (#5) and handle the zero-value lever (#6).
4. Shrink the hero (#8) and lift export into the top bar (#9).
5. Rework the table for mobile (#10), then the items in #11.

Items 1 and 2 are each under a day and remove every finding rated Critical or
High except #5.
