# Google Stitch Wireframe Design Prompt: VentureSim MVP

> **Target Tool:** [Google Stitch](https://stitch.google) (or Stitch AI UI / Wireframe Generator)  
> **Source Architecture Reference:** [VentureSim MVP Architecture Report v3.1](file:///c:/Users/jangr/Documents/Idea%20Sim/docs/VentureSim_MVP_Architecture_Report.docx)  
> **Core Architectural Paradigm:** Neuro-Symbolic Digital Twin + DuckDB Tabular SQL + Systems Thinking  
> **Target Persona:** Solo Founders, D2C E-Commerce Operators, Early-Stage Investors  

---

## Executive Summary & Design Rationale

This document provides a production-grade, highly structured prompt engineered specifically for **stitch.google** (Google's generative UI / wireframe design environment). It translates the **VentureSim MVP Architectural Specification** into a cohesive set of wireframe screens, component hierarchies, and interactive states.

### Cognitive Load & UX Laws Defense Matrix

VentureSim deals with complex multi-variable business models (funnels, logistics limits, unit economics, probabilistic scenarios). Without disciplined UX constraints, financial dashboards instantly induce severe **cognitive paralysis**. The following UX laws form the foundational design system of this prompt:

| UX Law | Architectural Threat | Wireframe Mitigation Strategy |
|---|---|---|
| **Sweller’s Cognitive Load Theory** | Information overload from simultaneous P&L, CAC, ROAS, and fulfillment metrics. | **Eliminate Extraneous Load:** Strict 3-zone visual layout; tabular numerals (`tnum`); zero decorative chartjunk; clean card anatomy with standard 16px/24px grid. |
| **Miller’s Law ($7 \pm 2$ chunks)** | Founders overwhelmed by 25+ simultaneous input fields. | **Categorical Chunking:** Split the entire business model into exactly **3 Operational Flows** (Information Flow, Material Flow, Cash Flow) across all views. |
| **The Blank Page Effect (Cognitive Paralysis)** | Founders don't know where to start or how to structure raw ideas into financial variables. | **Conversational Intake & Smart Slot Extraction:** Large natural language input field where founders describe their idea freely, supported by 1-tap concept chips and real-time PydanticAI slot extraction. |
| **Hick’s Law** | Decision paralysis when adjusting multiple sliders and reading complex outputs. | **Progressive Disclosure & Presets:** Guided conversational flow with instant DuckDB benchmark pre-fills; default 3-scenario toggle (Baseline vs. Benchmark vs. Stress). |
| **Jakob’s Law** | Unfamiliarity with digital twin / causal DAG interfaces. | **Familiar E-Commerce Mental Models:** Standard funnel terminology (Impressions → CVR → AOV → Net Margin) coupled with familiar spreadsheet-like comparison tables. |
| **Von Restorff Effect (Isolation)** | Critical bottlenecks (e.g. warehouse capacity capping revenue) missed amidst financial tables. | **Visual Throttling & Bottleneck Highlighting:** Crimson badge and visual capacity ceiling line on charts when Demand exceeds Logistics Throughput. |
| **Gestalt Law of Common Region & Proximity** | Confusion regarding which inputs govern which financial outcomes. | **Spatially Coupled Controls & Provenance:** Each parameter card groups the input slider, the empirical benchmark range, and the provenance badge together. |

---

```
================================================================================
                    COPY-PASTE STITCH.GOOGLE PROMPT
================================================================================
```

```markdown
# Role & Context
You are a Principal UX/UI Architect and Systems Designer specializing in enterprise-grade FinTech, Decision Support Systems, and B2B SaaS dashboards. 

Design a comprehensive, high-fidelity wireframe prototype for **VentureSim**, an AI-native Business Digital Twin and Quantitative Feasibility Engine for Direct-to-Consumer (D2C) brands. The platform stress-tests early-stage business models before founders commit capital by uniting deterministic unit economics, 2024–2025 empirical benchmarks (via DuckDB), and causal AI explanations.

---

## 1. Design System Tokens & Style Guide

- **Visual Theme:** Modern Data-Dense Minimalist Dark/Light Mode (Default: Slate Dark `#0B0F17` background, Card Surface `#151B28`, Elevated Card `#1E2638`, Border `#28334E`).
- **Typography:** 
  - Primary Font: `Inter` or `Geist Sans` (Clean, neutral neo-grotesque).
  - Data / Metrics Font: `JetBrains Mono` or tabular numerals enabled (`font-feature-settings: "tnum" 1, "zero" 1`).
  - Hierarchy: H1 24px/32px Bold, H2 18px/24px SemiBold, Body 14px/20px Regular, Micro-copy / Provenance 11px/14px Medium.
- **Semantic Color Palette:**
  - **Founder Assumption:** `#8B5CF6` (Vibrant Purple badge: `[Founder]`)
  - **Empirical Ground Truth (DuckDB):** `#3B82F6` (Electric Blue badge: `[2024 Benchmark]`)
  - **Deterministic Output / Healthy:** `#10B981` (Emerald Green)
  - **Warning / Moderate Friction:** `#F59E0B` (Amber Orange)
  - **Critical Bottleneck / Deficit:** `#EF4444` (Crimson Red)
  - **Neutral Grid & Borders:** `#334155`
- **Layout Grid:** 12-column responsive layout, 24px gutters, 16px card internal padding, 8px subtle border radius.

---

## 2. Core Screen Architecture & Flows

Generate the following 5 interconnected wireframe screens/views:

---

### SCREEN 1: Conversational AI Intake & Dynamic Slot Extraction Canvas
*Objective: Eliminate blank-canvas paralysis and cognitive fatigue. The founder enters their raw business concept in plain language; the PydanticAI IntakeAgent understands the idea, detects the business archetype, extracts financial/operational slots, and auto-anchors missing metrics to 2024–2025 empirical benchmarks.*

1. **Header Bar:**
   - App Logo: **VentureSim** (with `[D2C Engine v3.1]` pill badge).
   - Mode Switcher Pill: `[✨ Conversational AI Intake]` (Active - Blue) | `[Manual Structured Form]` (Subtle).
   - Provenance Tracker Pill: `Extracted: 7/8 Core Slots` | `DuckDB Benchmarks: Connected (2024–2025 Kaggle Data)`.

2. **Hero Conversational Intake Area (The Idea Understanding Field):**
   - **Headline:** *"What business are you building? Describe your idea in your own words."*
   - **Sub-headline:** *"Our AI understands your target customers, acquisition channels, and pricing, mapping them into a deterministic digital twin with real-world 2024–2025 benchmarks."*
   - **Natural Language Conversational Box:**
     - Large, inviting, multi-line interactive prompt container (height: 120px, dark surface `#1A2234`, glowing focus ring `#3B82F6`).
     - Placeholder / Sample Input: *"e.g. We are launching an eco-friendly compression activewear brand for women aged 22–35. We plan to acquire customers via TikTok Shop and Meta Ads. Expected price point is $85 per set. We are fulfilling orders ourselves out of a small warehouse with 2 staff members, starting with $45,000 in personal savings."*
     - Input Actions:
       - Microphone Icon: Voice dictation input.
       - Attachment Icon: `[Upload Pitch Deck / Notes (PDF/TXT)]`.
       - Send CTA: `[Understand Idea & Extract Model ↵]` (Electric Blue button with sparkle icon).
   - **One-Tap Concept Starter Chips (Hick’s Law / Anti-Paralysis):**
     - Quick chips to populate the prompt with realistic archetypes:
       - `[✨ D2C Activewear via TikTok]`
       - `[✨ Organic Skincare Serum]`
       - `[✨ Artisan Coffee Subscription]`
       - `[✨ Ergonomic Home Office D2C]`

3. **Live Conversational Co-Pilot Response & Dynamic Slot Extraction Canvas (Split View):**
   - **Left Panel (40% width) — AI Understanding & Context Dialogue:**
     - AI Agent Avatar Card:
       - Agent Name: `VentureSim Intake Agent (PydanticAI)`
       - Conversational Mirroring: *"I've parsed your concept for **AuraWear Athletics**. I identified a **D2C Activewear** archetype with paid social acquisition and in-house packaging.*
       - *I extracted your AOV ($85.00) and warehouse staffing (2 packagers). For customer acquisition and return rates, I've safely anchored you to 2024 Kaggle Apparel medians ($34.00 CAC, 22.0% return rate) to avoid ungrounded assumptions.*
       - *Notice: Apparel sizing return rates are high (20%–25%). Would you like to keep this benchmark, or do you have a specific return rate?"*
       - Quick-Reply Chips: `[Keep Benchmark (22%)]` | `[Set Custom: 15%]` | `[Ask: Why are returns so high?]`
   - **Right Panel (60% width) — Extracted Digital Twin Blueprint (Grouped into the 3 Flows):**
     - Card Header: *"Dynamic Slot Extraction (Click any card to override)"*
     - **Flow 1: Information Flow (Marketing)**
       - Channel: `TikTok Shop + Meta Ads` `[From Prompt]`
       - Projected Visitors: `25,000 / mo` `[Benchmark P50]`
       - Blended CAC: `$38.00` `[Inferred from Ad Spend Parquet]`
       - Net CVR: `1.90%` `[Funnel Dataset Median]`
     - **Flow 2: Material Flow (Logistics & Throughput)**
       - Staff Count: `2 Team Members` `[From Prompt]`
       - Daily Packaging Limit: `20 orders / day` `[Calculated]`
       - Monthly Capacity Ceiling: `600 orders / mo` `[Operational Constraint Gate]`
     - **Flow 3: Cash Flow (Financial Mechanics)**
       - Average Order Value (AOV): `$85.00` `[From Prompt]`
       - Estimated Gross Margin: `62%` `[Apparel Parquet Median]`
       - Sizing Return Rate: `22.0%` `[High Risk Alert ⚠️ - Sizing Friction]`
       - Starting Runway Capital: `$45,000` `[From Prompt]`

4. **Confirmation & Launch Bar (Fitts's Law):**
   - Left: `[← Reset Prompt]` | `[Export Extracted Blueprint (JSON)]`
   - Right: **Primary Action Button:** `[Generate Business Digital Twin & Open Command Center →]` (Vibrant Emerald CTA, 48px height).

---

### SCREEN 2: The Command Center — Business Digital Twin Dashboard
*Objective: The core workspace. Displays the 3 Operational Flows, multi-scenario sandboxing, and real-time sensitivity controls.*

1. **Top Global Navigation & Twin Header:**
   - Left: Venture Title: **AuraWear Athletics (D2C Activewear)** | Status: `v1.0 (Draft Baseline)`.
   - Center: **Viability Verdict Pill**: `Conditionally Viable (Confidence: 68%)` in Amber badge.
   - Right: Actions: `[+ Add Observation Actuals]` (Secondary) | `[Run Stress Simulation]` (Primary Dark Button) | User Avatar.

2. **Row 1: The 3 Operational Flows (Miller’s Law 3-Chunk Architecture):**
   - **Card 1: Information Flow (The Marketing Funnel)**
     - Mini Funnel Visualization: `Impressions (1.2M) → Visitors (25,000) → Purchases (475 orders)`.
     - Key Metrics: `CAC: $38.00` | `CVR: 1.90%` | `ROAS: 2.06x`.
     - Status: `Healthy (Demand in line with market)`.
   - **Card 2: Material Flow (Warehouse Capacity & Logistics Gate)**
     - Capacity Gauge: `Warehouse Throughput: 475 / 600 orders packed (79% Utilization)`.
     - Staffing breakdown: `2 packagers × 10 units/hr = 600 units/mo max capacity`.
     - **Constraint Alert (Von Restorff Effect):** Crimson hairline indicator at 600 orders: *"Bottleneck threshold: If demand hits > 600, unfulfilled orders will lapse."*
   - **Card 3: Cash Flow (P&L & Financial Runway)**
     - Topline: `Gross Revenue: $37,287` | `Net Margin: -$4,210 (Negative)`.
     - Burn & Runway: `Starting Cash: $45,000` | `Runway: 10.7 Months`.
     - Breakeven Target: `Breakeven: 580 orders/month`.

3. **Row 2 (Split View): Multi-Scenario Comparison vs. Interactive Sensitivity Sliders:**
   - **Left Panel (7 Columns) — Scenario Matrix Table:**
     - Tabs: `Overview` | `P&L Breakdown` | `Logistics Constraints`.
     - Table columns:
       | Metric | Founder Baseline | 2024–2025 Benchmark (DuckDB) | 20% Stressed Run | Variance Delta |
       |---|---|---|---|---|
       | **Monthly Orders** | 475 | 420 | 380 | `-95 orders` |
       | **Net Revenue** | $29,084 | $30,114 | $22,192 | `-$6,892` |
       | **Blended CAC** | $38.00 [F] | $34.00 [B] | $45.60 [S] | `+$7.60 (+20%)` |
       | **Return Rate** | 22.0% [F] | 21.4% [B] | 26.4% [S] | `+4.4%` |
       | **Net Profit / Month** | -$4,210 | +$1,120 | -$8,940 | `-$4,730` |
       | **Cash Runway** | 10.7 mos | Profitable | 5.0 mos | `-5.7 mos` |
     - Note: Each table cell has a tiny Provenance Tag `[F]` (Founder), `[B]` (Benchmark), `[S]` (Stressed).

   - **Right Panel (5 Columns) — Real-Time Sensitivity Sandbox & Tornado Ranking:**
     - Header: *"Live Parameter Sensitivity (< 5ms DuckDB/Python Engine)"*
     - Slider 1: `Blended CAC: $38.00` (Range: $20 – $60)
     - Slider 2: `Return Rate: 22.0%` (Range: 5% – 35%)
     - Slider 3: `Average Order Value (AOV): $78.50` (Range: $40 – $150)
     - Slider 4: `Daily Packing Limit: 20 units/day` (Range: 10 – 100)
     - **Tornado Lever Ranking (Elasticity Analysis):**
       - Bar 1: `Sizing Return Rate` (Elasticity: 1.84 - Highest profit sensitivity)
       - Bar 2: `CAC Efficiency` (Elasticity: 1.42)
       - Bar 3: `Conversion Rate` (Elasticity: 0.95)
     - Bottom CTA: `[Reset to Baseline]` | `[Save as Scenario v1.1]`.

---

### SCREEN 3: The Executive Verdict & Iceberg Causal Diagnosis
*Objective: Give founders plain-language, unshakeable causal understanding (not just raw numbers) and tell them what to test first.*

1. **Executive Summary Header:**
   - Large Status Card with Amber Warning Accent:
     - Title: **Verdict: CONDITIONALLY VIABLE — HIGH RETURN-RATE VULNERABILITY**
     - Confidence Rating: `68% (Moderate)` | Guardrails AI Check: `Verified Zero Hallucination ✓`.
   
2. **The Iceberg Diagnostic Card (Visual Split):**
   - **The Surface Event (Top 30% of card, Light tint):**
     - Icon: Visible Tip of Iceberg 🏔️
     - Text: *"The business generates $37.2k in gross sales, but bleeds $4.2k net cash every month despite acceptable Meta ad ROAS."*
   - **The Structural Reality (Bottom 70% of card, Deep Navy tint):**
     - Icon: Submerged Structural Depth ⚓
     - Text: *"A 22.0% apparel sizing return rate combined with a $38 CAC wipes out the 60% gross margin. Concurrently, warehouse staffing caps capacity at 600 units, preventing scale from offsetting fixed overhead."*

3. **Prioritized Real-World Validation Experiments (Ranked 1 to 3):**
   - **Experiment 1 (Priority #1 — High Impact / Fast):**
     - Title: **Fit & Sizing Interactive Quiz Pilot**
     - Assumption Tested: *Can customer sizing return rate be reduced from 22% to 14%?*
     - Method: *Embed a 3-question sizing recommendation widget on Shopify product page for 200 orders.*
     - Pass/Fail Threshold: `Returns ≤ 14% across 200 units` → *Adds +$3,120/mo to Net Profit.*
     - Status: `[Ready to Deploy]` button.
   - **Experiment 2 (Priority #2 — Paid Acquisition):**
     - Title: **TikTok Ads Creative Refresh for Lower CAC**
     - Assumption Tested: *Can UGC video ads drop CAC from $38 to ≤ $30?*
     - Method: *Test 4 user-generated video variants with $500 total ad spend.*
     - Pass/Fail Threshold: `Blended CAC ≤ $30.00` → *Pushes Net Profit to Breakeven.*

---

### SCREEN 4: Contradiction & Bottleneck Resolution Modal (Human-in-the-Loop)
*Objective: LangGraph interrupt checkpoint when impossible unit economics or severe contradictions are detected.*

- **Overlay:** Frosted semi-transparent dark backdrop (`backdrop-filter: blur(8px)`).
- **Modal Container:** 580px width, Crimson/Amber warning border.
- **Header:**
  - Alert Icon: Warning Octagon ⚠️
  - Title: **Operational Contradiction Detected by Sanity Agent**
- **Body Content:**
  - **Identified Contradiction:**
    *"Founder assumption specifies 35,000 monthly visitors at 2.5% conversion = **875 orders/month** demand. However, warehouse staff is set to **1 person (300 units/mo capacity)**."*
  - **Impact Analysis:**
    *"575 orders (65% of customer demand) will remain unfulfilled, creating customer churn and wasted ad spend ($14,200 ad burn without fulfillment)."*
  - **Empirical Benchmark Reference:**
    - `DuckDB Reference: Peer D2C apparel brands at 800+ orders maintain 3 warehouse FTEs or use a 3PL.`
- **Interactive Resolution Options (Hick’s Law 3-Choice Resolution):**
  - Option A: `[Increase Warehouse Staff to 3 FTEs (+$4,000/mo cost)]` (Recommended)
  - Option B: `[Throttle Ad Spend to cap demand at 300 orders]`
  - Option C: `[Keep As-Is & Acknowledge Risk (Bypass Check)]`
- **Actions:** `[Apply Selected Resolution & Re-simulate]`.

---

### SCREEN 5: Closed-Loop Observation Recalibration & Delta Diff Drawer
*Objective: Ingest actual real-world pilot metrics (Shopify/Meta Ads CSV or manual inputs) and render an instant before-and-after audit diff.*

- **Layout:** Slide-over right-side drawer (480px width) over the main dashboard.
- **Drawer Header:**
  - Title: **Log Real-World Observations (Recalibrate Twin)**
  - Subtitle: *Update digital twin with live Shopify / Meta Ads metrics.*
- **Tab Selection:** `[Manual Quick-Entry]` (Active) | `[Upload Shopify / Ads CSV]`.
- **Input Fields (Actuals):**
  - Actual Monthly Orders Fulfilled: `410` (Projected was 475)
  - Realized Blended CAC: `$42.50` (Projected was $38.00)
  - Realized Return Rate: `18.5%` (Projected was 22.0% — Better!)
  - Actual Net Revenue: `$26,900`
- **Live Version Delta Diff Table (Instant Recalibration v1.0 → v1.1):**
  | Parameter | Baseline (v1.0) | Live Actual (v1.1) | Delta Diff | Impact on Feasibility |
  |---|---|---|---|---|
  | **Blended CAC** | $38.00 | $42.50 | `+$4.50 (▲ 11.8%)` | 🔴 Worse |
  | **Return Rate** | 22.0% | 18.5% | `-3.5% (▼ 15.9%)` | 🟢 Better |
  | **Monthly Net Profit** | -$4,210 | -$3,890 | `+$320/mo` | 🟢 Improved |
  | **Cash Runway** | 10.7 mos | 11.5 mos | `+0.8 mos` | 🟢 Extended |
- **Drawer Footer Actions:**
  - `[Cancel]` | `[Commit Recalibration as Twin v1.1 →]` (Primary Green Button).

---

## 3. Micro-Interactions, Feedback & Responsive States

1. **Slider Drag Latency:** Sliders must feel instantaneous (< 5ms response); show real-time numerical tooltip while dragging.
2. **Visual Capacity Gate Clamping:** When demand slider exceeds warehouse limit, the demand graph turns semi-transparent with a red dashed line at the capacity ceiling.
3. **Provenance Hover Tooltip:** Hovering over any `[Founder]` or `[2024 Benchmark]` badge displays a card showing the source Parquet file, query execution time (`3.2ms via DuckDB`), and sample size (`N=120,000 sessions`).
4. **Empty & Error States:** Graceful fallbacks when variables are missing, rendering distinct `[Unknown - High Uncertainty]` styling rather than false zeros.
```

---

## Technical & Architectural Mapping (For Development Handoff)

To ensure fidelity when moving from Google Stitch wireframes to React/Vite implementation, the UI components map directly to the backend architecture:

```
┌────────────────────────────────────────────────────────────────────────┐
│               VENTURESIM UI COMPONENT TO ENGINE MAPPING                │
├───────────────────────────────┬────────────────────────────────────────┤
│ Wireframe Screen / Component  │ Backend Engine / Data Source           │
├───────────────────────────────┼────────────────────────────────────────┤
│ Screen 1: Intake Wizard       │ PydanticAI (IntakeAgent) + DuckDB SQL  │
│ Screen 2: 3 Operational Flows │ Multiplicative Python Math Engine      │
│ Screen 2: Sensitivity Sliders │ Python Elasticity Engine (< 5ms)       │
│ Screen 2: Scenario Matrix     │ scenarios.py (Baseline, Bench, Stress) │
│ Screen 3: Iceberg Diagnosis   │ LLM Causal Agent + Guardrails AI Rail  │
│ Screen 3: Validation Cards    │ PM Knowledge Hub (OOS Framework)       │
│ Screen 4: Contradiction Modal │ LangGraph Human-in-the-Loop Interrupt  │
│ Screen 5: Recalibration Diff  │ delta.py + Bayesian Recalibration      │
└───────────────────────────────┴────────────────────────────────────────┘
```

---

## How to Use This in Google Stitch

1. Open **[stitch.google](https://stitch.google)** (or your internal Google generative UI workspace).
2. Copy the entire markdown block inside `=== COPY-PASTE STITCH.GOOGLE PROMPT ===`.
3. Paste it directly into the Stitch generation prompt input.
4. When Stitch produces the initial layout, use its refinement prompt to review the 5 screens:
   - *"Show Screen 2 with the Material Flow Capacity bottleneck highlighted in crimson."*
   - *"Inspect the Scenario Matrix table with hover states on the Provenance badges."*
