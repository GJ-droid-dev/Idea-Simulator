# Local PM Knowledge Hub: VentureSim Modeling Foundation

**Source:** Localized from Notion PM Knowledge Hub (Fellowship Master Notes)  
**Status:** Local Embedded Knowledge Asset (Zero Network Fetch at Runtime)  
**References:** Systems Thinking, KPI Breakdown, Mapping Business Outcomes to Product Outcomes, Outcome-Opportunity Trees

---

## 1. Systems Thinking Applied to the Business Digital Twin

### 1.1 The Definition of the Venture System
A business venture is a **group of interacting parts forming a unified whole serving a specific goal**.
* **Interconnectedness:** A change in one variable (e.g., higher CAC or lower conversion) triggers non-linear, outsized second-order impacts across financial runway and fulfillment capacity.
* **Dual Role of VentureSim:** Enables the founder to **understand** the business system as currently modeled, and safely **change** it in simulation before committing capital.

### 1.2 The 3 Core Modeling Dimensions

Every e-commerce venture in VentureSim is dissected across three foundational dimensions:

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        THE 3 MODELING DIMENSIONS                       │
│                                                                        │
│   1. BUSINESS MODEL          2. ACTORS               3. FLOWS          │
│   (Revenue Equation)       (Customer Segments)     (Operational DAG)   │
│   • Direct Product Sales   • Early Adopters        • Information Flow  │
│   • Subscription Box       • Repeat Buyers           (Ad Funnel)       │
│   • Marketplace Dropship   • Suppliers / 3PL       • Material Flow     │
│   • Wholesale / B2B        • Warehouse Staff         (Packing/Logistics│
│                                                    • Cash Flow         │
│                                                      (P&L & Runway)    │
└────────────────────────────────────────────────────────────────────────┘
```

1. **Business Model Archetype (E-Commerce):**
   * **Direct D2C Product Sales:** $\text{Net Revenue} = \text{Orders} \times \text{AOV} \times (1 - \text{Return Rate})$
   * **Subscription / Auto-Replenishment:** $\text{Net Revenue} = \text{Subscribers} \times \text{Monthly Fee} \times (1 - \text{Monthly Churn})$
   * **Marketplace Dropshipping:** $\text{Net Margin} = \text{Orders} \times (\text{Retail Price} - \text{Wholesale Cost}) - \text{Ad Spend}$
2. **Actors:** First-time TikTok/Meta buyers, High-LTV repeat customers, Warehouse fulfillment staff, Third-party logistics (3PL) carriers.
3. **The 3 Operational Flows:**
   * **Information Flow:** Ad Impressions $\rightarrow$ Clicks (CPC) $\rightarrow$ Store Visitors $\rightarrow$ Add to Cart $\rightarrow$ Checkout $\rightarrow$ Purchase.
   * **Material Flow (Logistics Capacity):** Warehouse daily order packing limit ($\text{Staff Count} \times \text{Daily Unit Packaging Speed}$).
   * **Cash Flow:** $\text{Net Margin} = \text{Net Revenue} - \text{COGS} - \text{Ad Spend} - \text{Shipping} - \text{Return Restocking} - \text{Fixed Overhead}$.

### 1.3 The Iceberg Model for Causal Explanations
* **The Visible Event (Tip of Iceberg):** "The store generated $40,000 in sales but lost $4,200 this month."
* **The Structural Reality (Under the Surface):** "A 22% sizing return rate combined with a $38 CAC on Meta Ads completely consumed the 60% gross margin, while packaging capacity capped volume at 600 orders."

---

## 2. Multiplicative KPI Breakdown & Sensitivity Mechanics

### 2.1 The 6 Core Principles of KPI Breakdown

| # | Principle | VentureSim Implementation |
|---|---|---|
| **1** | **Start with the User Journey** | Decomposes business volume along user milestones: $\text{Ad Impression} \rightarrow \text{Click} \rightarrow \text{Product View} \rightarrow \text{Cart} \rightarrow \text{Checkout} \rightarrow \text{Purchase} \rightarrow \text{Repeat Purchase}$. |
| **2** | **Multiplicative > Additive** | Decomposes KPIs into causal multiplications: $\text{Orders} = \text{Visitors} \times \text{Conversion Rate}$. Avoids arbitrary descriptive category slices. |
| **3** | **Behavior-First Decomposition** | Models actions taken by users (e.g., adding to cart, completing checkout, initiating a return), not passive outputs. |
| **4** | **Product-Leverable Components** | Every variable in the Digital Twin must be directly movable by a founder action (e.g., ad targeting, landing page speed, pricing tier, sizing guide). |
| **5** | **Diagnostic Clarity** | Isolates ad spend efficiency (CAC) from logistics friction (Returns, Fulfillment). |
| **6** | **The Stop Rule** | **Stop breaking down metrics once atomic user behaviors are reached**; immediately switch from diagnosing to designing low-cost validation experiments! |

### 2.2 Mathematical Decomposition in the BDT Core

$$\text{Monthly Orders} = \min\left(\text{Monthly Visitors} \times \text{Conversion Rate},\; \text{Daily Packing Limit} \times 30\right)$$

$$\text{Net Profit} = \text{Monthly Orders} \times \left[\text{AOV} \times (1 - \text{Return Rate}) - \text{COGS} - \text{Shipping} - (\text{Return Rate} \times \text{Restock Cost})\right] - \text{Total Ad Spend} - \text{Fixed Overhead}$$

### 2.3 Brutal KPI Critique Framework (Integrated in Sanity Agent)

The `SanityAgent` runs this critique prompt to eliminate fake precision:
1. *Is the breakdown multiplicative and mathematically sound ($A \times B \times C = \text{Metric}$)?*
2. *Are components independently movable, or confounded/correlated?*
3. *Can each parameter be influenced through realistic founder levers?*
4. *Did the founder stop at the right level, or are they relying on unmeasurable vanity guesses?*

---

## 3. Outcome-Opportunity-Solution Framework for Validation Experiments

### 3.1 Lagging vs. Leading Indicators
* **Lagging Indicators (Business Outcomes):** Net Profit, Breakeven Month, Runway Duration.
* **Leading Indicators (Product Outcomes):** Customer Acquisition Cost (CAC), Funnel Conversion Rate (CVR), Sizing Return Rate %, Repeat Purchase Rate (90-day).

### 3.2 Impact Mapping for Founder Experiments

```text
1. Define Business Outcome (e.g. Ensure Net Margin >= 22% in Apparel DTC)
          │
          ▼
2. Identify Actor Segment (e.g. First-time buyers acquired via Meta/TikTok Ads)
          │
          ▼
3. Define Desired Behavioral Change (e.g. Reducing sizing return rate from 22% to 12%)
          │
          ▼
4. Formulate Testable Hypothesis (e.g. "Adding interactive 3D sizing guide reduces order returns")
          │
          ▼
5. Validation Experiment ($100 Typeform / sizing quiz test before manufacturing bulk sizes)
```
