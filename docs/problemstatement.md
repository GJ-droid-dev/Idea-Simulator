# Problem Statement: VentureSim

---

## 1. Project Summary

**VentureSim** is an intelligent business simulation and feasibility validation platform that helps founders, aspiring entrepreneurs, and business owners evaluate whether a business can work, under what conditions it succeeds, what could go wrong, and what must be tested before investing significant time or money. A user describes a new concept or existing business through guided intake, and VentureSim constructs a versioned "Business Digital Twin" modeling financial and operational dynamics. In parallel, it incorporates relevant market evidence, runs multi-scenario simulations, sanity-checks assumptions, flags contradictions, and produces an executive verdict with prioritized validation experiments. As the user gathers real-world feedback, VentureSim ingests observations via manual entry or CSV/Excel imports to iteratively update projections, preserve audit history, and reveal critical second-order effects.

---

## 2. Problem Statement

Founders and small business owners face severe uncertainty when launching a new venture or making major operational changes. Every year, significant capital and countless hours are lost pursuing unviable business models or flawed assumptions that could have been identified and tested earlier.

Existing approaches fall short in several critical ways:

- **Static Spreadsheets and Templates**: Traditional financial models in Excel are brittle, manual, and disconnected from operational realities (e.g., staffing bottlenecks, throughput limits, marketing conversion shifts). They lack automated sanity checks and require deep modeling expertise.
- **Generic AI Chatbots**: Standard conversational AI tools produce surface-level optimism, hallucinated market figures, and generic advice without structured causal modeling, mathematical consistency, or verifiable provenance.
- **High-Cost Enterprise Consulting & Complex Tools**: Management consulting and specialized enterprise simulation software are prohibitively expensive, slow, and overly complex for early-stage founders.
- **Lack of Ongoing Learning & Provenance**: Existing tools do not maintain a living relationship between assumptions, evidence, and outcomes. When founders gather real market data, there is no easy mechanism to update the model, measure the delta, and recalibrate confidence.

**VentureSim solves this by building a living Business Digital Twin that couples financial and operational modeling with parallel evidence checks, causal explainability, and prioritized validation experiments—giving founders actionable clarity on what to test before spending money.**

---

## 3. Project Goal

Build a **dynamic business feasibility and scenario simulation platform (MVP)** that guides a founder from an unstructured business idea to a structured digital model, runs financial and operational simulations across varying conditions, identifies critical sensitivities and bottlenecks, and recommends prioritized real-world validation experiments.

### High-Level Workflow

```text
[Founder Idea / Guided Intake]
             │
             ▼
[Business Digital Twin Assembly & Parallel Evidence Ingestion]
             │
             ▼
[Contradiction Detection & Benchmark Sanity Checks]
             │
             ▼
[Multi-Scenario Simulation & Sensitivity Driver Analysis]
             │
             ▼
[Executive Verdict, Causal Explanations & Prioritized Experiment List]
             │
             ▼
[Founder Observation Ingestion (Manual / CSV) ──► Model Update & Delta]
```

---

## 4. Target Users

### Primary Users

1. **Aspiring Entrepreneurs**: Individuals evaluating a new venture concept before quitting a job or committing savings.
2. **Early-Stage Startup Founders**: Founders testing unit economics, funding runways, customer acquisition assumptions, and competing go-to-market strategies.
3. **Existing Business Owners**: Small-to-medium business operators evaluating pricing changes, hiring, capacity expansion, or new service lines.

### Example User Story

> As an early-stage startup founder, I want to simulate my business model under optimistic, realistic, and stressed market conditions, so that I can identify operational bottlenecks and know exactly which high-risk assumptions to test in the real world before committing capital.

---

## 5. Inputs

The system accepts initial inputs through a guided intake workflow, as well as subsequent observation updates:

| Field | Type | Required | Description |
|---|---|---|---|
| `business_concept` | String | ✅ | High-level description of the business, value proposition, and industry. |
| `target_customer_segments` | Array / Text | ✅ | Target customer profile, estimated addressable population, and sales channels. |
| `pricing_model` | Object / Text | ✅ | Pricing structure (e.g., subscription, one-off, hourly), price point, and margins. |
| `demand_assumptions` | Object / Text | ✅ | Expected volume, sales conversion rate, customer acquisition cost (CAC), sales cycle. |
| `cost_structure` | Object / Text | ✅ | Fixed monthly costs (rent, software, overhead) and unit variable costs (COGS, fulfillment). |
| `operational_capacity` | Object / Text | ✅ | Headcount, working hours, maximum capacity/throughput constraints, delivery limits. |
| `capital_and_runway` | Object / Text | ❌ | Initial investment capital, target funding, or available cash reserve. |
| `actual_observations` | CSV / JSON / Form | ❌ | Post-simulation actuals (e.g., actual CAC, realized sales, actual monthly costs) for model updating. |

### Example Input

```json
{
  "business_concept": "B2B mobile espresso bar catering for tech offices and corporate events",
  "target_customer_segments": [
    "Mid-size corporate offices (50-200 employees) within metro area"
  ],
  "pricing_model": {
    "model_type": "per_event",
    "base_rate": 650,
    "included_drinks": 75,
    "overage_per_drink": 4.50
  },
  "demand_assumptions": {
    "projected_monthly_events": 16,
    "lead_to_booking_rate": 0.20,
    "estimated_cac": 120
  },
  "cost_structure": {
    "fixed_monthly_costs": 1800,
    "variable_cost_per_event": 140
  },
  "operational_capacity": {
    "staff_count": 2,
    "max_events_per_day": 2,
    "monthly_max_capacity": 30
  },
  "capital_and_runway": {
    "starting_cash": 15000
  }
}
```

---

## 6. Outputs

For each simulation run and subsequent update, the system produces:

1. **Executive Feasibility Verdict**: A high-level assessment (e.g., *Viable with High Sensitivity to CAC*, *Unviable under Current Capacity*, *Viable with Clear Pricing Adjustment*) with overall confidence score and expected outcome ranges (financial & operational).
2. **Business Digital Twin & Driver Breakdown**: Structured breakdown of the business model connecting revenue, fixed/variable costs, unit margins, and capacity utilization.
3. **Multi-Scenario Comparison**: Side-by-side performance comparison between Founder Baseline, Evidence-Adjusted Benchmark, and Stressed Downturn scenarios.
4. **Causal Sensitivity & Bottleneck Analysis**: Identification of the top 3-5 variables that materially determine success/failure, highlighting operational friction (e.g., staffing bottlenecks limiting revenue potential).
5. **Prioritized Validation Experiments**: Ranked action list of high-impact, high-uncertainty assumptions that must be validated first in the real world before committing capital.
6. **Observation Update Delta** (Post-Update): Comparative view showing how real-world observations adjusted model confidence, viability verdict, and financial projections.

### Example Output

```text
================================================================================
VENTURESIM EXECUTIVE SUMMARY & VERDICT
================================================================================
Verdict: CONDITIONALLY VIABLE (Moderate Confidence: 68%)
Key Takeaway: The concept achieves operational profitability at 12 events/mo,
but revenue is strictly capped at $19,500/mo by 2-person van capacity.
Customer Acquisition Cost (CAC) is the most critical vulnerability.

--------------------------------------------------------------------------------
1. SCENARIO PROJECTIONS (Monthly)
--------------------------------------------------------------------------------
Scenario              Events   Revenue    Net Profit   Breakeven   Status
• Founder Baseline    16       $10,400    $4,360       7 events    Profitable
• Market Benchmark    11       $7,150     $1,810       8 events    Profitable
• Stressed (CAC x2)   9        $5,850     -$110        9 events    Vulnerable

--------------------------------------------------------------------------------
2. CRITICAL SENSITIVITY DRIVERS & BOTTLENECKS
--------------------------------------------------------------------------------
[Bottleneck] Staff Capacity: 2 staff members cap throughput at 30 events/month.
[Sensitivity #1] CAC > $185 drops net margin below 10%.
[Sensitivity #2] Corporate re-booking rate under 25% requires unsustainable outbound effort.

--------------------------------------------------------------------------------
3. RECOMMENDED EXPERIMENTS TO VALIDATE FIRST
--------------------------------------------------------------------------------
Priority 1: Test Corporate CAC
  • Action: Run $250 targeted LinkedIn/email outreach to 50 local office managers.
  • Metric to validate: Lead-to-meeting rate ≥ 15%; estimated CAC ≤ $130.
Priority 2: Price Elasticity Test
  • Action: Quote $750/event to next 5 qualified prospects with enhanced package.
  • Metric to validate: ≥ 40% close rate at higher price tier.
================================================================================
```

---

## 7. Functional Requirements (MVP)

### FR1: Conversational & Guided Business Model Intake
- The system must provide an inviting natural-language conversational input interface with one-tap concept starter chips and optional voice input, powered by an AI slot-extraction agent (`IntakeAgent`).
- The system must dynamically understand the founder's business idea, detect the business archetype, and mirror back extracted variables categorized into the **3 Operational Flows** (Information Flow, Material Flow, and Cash Flow).
- The system must preserve unknown or unstated variables as explicitly "Unknown" with assigned uncertainty ranges rather than silently assuming default numbers.

### FR2: Business Digital Twin Construction & Dual Knowledge Retrieval
- The system must generate a unified, versioned digital model of the business connecting inputs, assumptions, calculations, and downstream financial and operational outputs.
- All variables must track provenance: clearly distinguishing `FOUNDER` assumptions, `BENCHMARK` (DuckDB analytical SQL on local 2024–2025 Parquet transaction logs), `DOMAIN_RULE` (RAG-retrieved industry knowledge from Bain, IBEF, whitepapers), and `OBSERVED` actuals.
- The dual knowledge engine must supply sub-5ms exact statistical benchmarks alongside contextual business rules with full citations.

### FR3: Contradiction Detection & Benchmark/Domain Sanity Checks
- The system must perform automated sanity checks across both physical/mathematical equations and regional/domain market rules:
  - Market size vs. projected revenue share.
  - Operational fulfillment capacity (staff, packaging throughput) vs. projected marketing demand.
  - Pricing vs. unit variable costs, payment gateway fees, and realistic CAC payback.
  - **Regional & Domain Business Rules (RAG Augmented)**:
    - *COD & RTO Logistics Penalties*: Flags unrealistic return assumptions ($<15\%$) for markets with high Cash-on-Delivery ($\ge 30\%$).
    - *Quick Commerce SLAs*: Flags margin erosion for low-AOV impulse categories competing with 10-minute delivery.
    - *Tier 2/3 Price Elasticity & Courier Shipping Floors*.
    - *Statutory FDI & Consumer Protection Boundaries*.
- When contradictions or mathematical impossibilities occur, the system must actively flag them with a human-in-the-loop interruption gate prompting the user for clarification.

### FR4: Multi-Scenario Simulation & Sensitivity Analysis
- The system must simulate business performance across at least three standard scenarios:
  1. *Founder Baseline*: Inputs as specified by the user.
  2. *Evidence-Adjusted Benchmark*: Inputs adjusted against realistic industry/market baseline ranges.
  3. *Stress Test*: Worst-case conditions applied to high-sensitivity variables (e.g., -30% demand, +50% CAC).
- The system must conduct sensitivity analysis to rank variables by their material impact on net outcome and survival.

### FR5: Causal Explanations & Executive Reporting
- The system must provide a plain-language executive view containing:
  - Overall viability verdict with confidence rating and expected ranges.
  - Causal "why" explanations connecting root drivers to outcomes (e.g., explaining how a bottleneck causes margin collapse).
  - Clear breakdown of drivers, risks, and hidden opportunities.

### FR6: Prioritized Real-World Experiment Recommendations
- The system must generate a prioritized checklist of the top assumptions that the founder must validate before investing further resources.
- Each recommended validation experiment must define the assumption tested, suggested low-cost test method, and pass/fail success threshold.

### FR7: Observation Logging & Iterative Model Learning
- The system must allow users to submit actual real-world observations via manual form entry or CSV/Excel upload.
- Upon receiving observations, the system must update the relevant model parameters, recalculate the simulation, display a clear delta comparison (before vs. after), and record the change in version history.

---

## 8. Non-Functional Requirements & Product Principles

- **Provenance & Distinction**: Founder assumptions, external evidence benchmarks, and system estimates must remain visually and structurally distinct at all times.
- **Explainability & Traceability**: No "black-box" outputs. Every key recommendation, risk alert, and projection must trace directly to underlying causal factors and mathematical models.
- **Honest Uncertainty & No False Precision**: Predictions must be communicated with confidence scores and outcome ranges rather than misleadingly exact figures. Missing information must remain highlighted.
- **Decision Support, Not Replacement**: The system provides advisory simulation and clarity, explicitly keeping the founder in control of business decisions without offering legal or investment guarantees.
- **Rapid Time-to-Insight**: A user should be able to complete the full intake-to-verdict journey within 15–20 minutes in a single sitting.

---

## 9. MVP Scope & Boundaries

### What the MVP Must Include

1. Guided conversational or step-by-step intake covering core business variables (concept, pricing, demand, cost, operations).
2. Automated creation of a versioned Business Digital Twin linking assumptions to financial/operational calculations.
3. Automated sanity checks for capacity, pricing margins, CAC viability, and contradiction detection.
4. Three-scenario simulation engine (Founder Baseline, Market Benchmark, Stress Test) with sensitivity driver ranking.
5. Executive verdict view displaying outcome ranges, confidence levels, causal risk explanations, and 2-4 prioritized validation experiments.
6. Observation capture via manual form and CSV/Excel import to trigger model recalculation and delta comparison.

### Explicitly Excluded from MVP (Boundaries)

- **Automated Experiment Execution**: The MVP recommends experiments, but does not manage tasks, ad campaign creation, budget deployment, or CRM workflows.
- **Live Third-Party SaaS Integrations**: Direct automated sync with live accounting (QuickBooks, Xero), payment processors (Stripe), or CRMs is out of scope for MVP (handled via manual/CSV import).
- **Automated Autonomous Decision Making**: The system never executes business decisions on behalf of the user.
- **Complex Multi-Tier Corporate Enterprise Workflows**: Tailored workflows for enterprise M&A teams and complex supply-chain logistics are deferred to post-MVP versions.

---

## 10. Acceptance Criteria

The MVP is complete and successful when:

- [ ] A founder can complete the guided intake flow from an unstructured business idea in under 20 minutes.
- [ ] The system accurately builds a structured Business Digital Twin showing financial (P&L, breakeven, cash burn) and operational (capacity, labor) dynamics.
- [ ] Provenance is maintained across all model parameters with clear visual indicators (Founder vs. System vs. Evidence).
- [ ] The system automatically identifies at least one contradiction or operational/financial bottleneck when present in test business profiles.
- [ ] The simulation engine executes Founder, Benchmark, and Stressed scenarios, correctly ranking the top 3-5 sensitivity variables.
- [ ] The executive report delivers an understandable verdict with outcome ranges and at least two specific, actionable validation experiments.
- [ ] A user can upload an actual observation (manual or CSV), causing the model to re-run, display what changed, and adjust the verdict and confidence rating accordingly.

---

## 11. One-Line Product Description

> **VentureSim** is an intelligent business simulation and validation platform that models financial and operational digital twins to uncover hidden risks, test scenarios, and prioritize critical assumptions for founders before they commit capital.
