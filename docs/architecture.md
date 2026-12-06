# System Architecture: VentureSim

**Document Version:** 1.0  
**Status:** Approved Architectural Blueprint  
**Target:** MVP & Extensible Foundation  
**Reference Document:** [problemStatement.md](file:///c:/Users/jangr/Documents/Idea%20Sim/docs/problemStatement.md)  
**Lean Implementation Guide:** For the fast 1-week walking skeleton, see [MVP Architecture: Thin Slice](file:///c:/Users/jangr/Documents/Idea%20Sim/docs/mvp_architecture.md).

---

## 1. Executive Summary & Architecture Objectives

**VentureSim** is a business feasibility and simulation platform designed to evaluate early-stage business models, uncover operational bottlenecks, flag hidden risks, and recommend prioritized validation experiments before capital is deployed.

Traditional modeling tools rely on brittle, static spreadsheets or ungrounded conversational AI. VentureSim bridges this gap with an active **Business Digital Twin (BDT)**: a directed causal graph coupling financial calculations, operational constraints, and empirical evidence benchmarks.

### Key Architectural Objectives

1. **Strict Provenance & Truth Boundary**: Every model parameter strictly records its origin (`FOUNDER`, `BENCHMARK`, `OBSERVED`, `SYSTEM_DERIVED`) along with confidence ratings and uncertainty ranges.
2. **Zero-Hallucination Computational Core**: Financial and operational computations (P&L, capacity limits, breakeven, cash burn, sensitivities) are calculated by a deterministic math engine in pure Python. LLMs are never permitted to guess arithmetic.
3. **Dual Knowledge Retrieval (Quantitative DuckDB + Qualitative RAG)**:
   - **Quantitative Data**: In-process DuckDB SQL engine queries 2024–2025 transaction Parquet files in `< 5ms` for exact medians and percentiles.
   - **Qualitative Domain Rules (RAG)**: Hybrid Vector (ChromaDB) + Keyword retrieval indexes authoritative industry reports (Bain 2025, IBEF, Q-Commerce) to inject executable business rules (COD-RTO penalties, delivery SLAs, statutory guardrails).
4. **Conversational Intake with Dynamic 3-Flow Extraction**: Natural-language input interface that automatically extracts and mirrors slots categorized into Information Flow, Material Flow, and Cash Flow.
5. **Interactive Simulation (< 500ms)**: The simulation engine evaluates multi-scenario projections and sensitivity matrices with sub-second latency to support real-time slider updates in the user interface.
6. **Closed-Loop Iterative Learning**: Real-world observations submitted via manual forms or CSV/Excel imports trigger automated model recalculation, delta diffing, and versioned audit history.

---

## 2. High-Level Architecture Overview

VentureSim employs a modular **Clean Architecture** with a decoupling between the client presentation layer, API orchestration layer, deterministic computational engines, dual knowledge retrieval subsystems, and AI-assisted explainability services.

### System Context Diagram

```mermaid
flowchart TD
    subgraph ClientLayer["Frontend Client (React + Vite SPA)"]
        UI_Intake["Conversational Intake Canvas\n(Voice/Text Input & 3-Flow Slots)"]
        UI_Twin["Digital Twin Explorer"]
        UI_Sim["Scenario Matrix & Sensitivity Dashboard"]
        UI_Verdict["Executive Verdict & Cited Experiments"]
        UI_Obs["Observation & Delta Portal"]
    end

    subgraph APILayer["API Gateway & Orchestration (FastAPI)"]
        AuthService["Auth & Session Manager"]
        IntakeOrch["Conversational Intake Orchestrator"]
        SimOrch["Simulation Controller"]
        ObsOrch["Observation Ingestor"]
        RAGOrch["Literature Ingestion Controller"]
    end

    subgraph DualKnowledge["Dual Knowledge Engines"]
        subgraph TabularCore["Quantitative Knowledge (DuckDB)"]
            DuckDB_Engine["DuckDB Analytical SQL Engine\n(< 5ms Vectorized Aggregations)"]
            Local_Parquet[("Local 2024–2025 Parquet Files\nSales, Ad Spend, Funnels")]
            DuckDB_Engine --- Local_Parquet
        end

        subgraph RuleRAGCore["Qualitative Domain Rule RAG"]
            RAG_Retriever["Hybrid Rule Retriever\n(Semantic Vector + Metadata Filter)"]
            RAG_Ingestor["Literature Ingestion Engine\n(Trafilatura + PyMuPDF)"]
            Vector_Store[("ChromaDB / DuckDB VSS\nLiterature Embeddings")]
            Rules_DB[("Structured Rule Registry\nBain 2025, IBEF, Q-Commerce")]
            
            RAG_Ingestor --> Vector_Store
            RAG_Ingestor --> Rules_DB
            RAG_Retriever --- Vector_Store
            RAG_Retriever --- Rules_DB
        end
    end

    subgraph CoreEngine["Core Computational Subsystems"]
        BDT["Business Digital Twin (BDT) Graph Engine"]
        SanityChecker["Contradiction & Sanity Checker\n(Audits against DuckDB & RAG Rules)"]
        SimEngine["Deterministic Simulation Engine\n(Multiplicative P&L, Capacity & COD-RTO)"]
        SensitivityAnalyzer["Sensitivity & Bottleneck Analyzer"]
        LearningLoop["Model Recalibration & Delta Engine"]
    end

    subgraph AIServices["Controlled AI Services (PydanticAI & Guardrails)"]
        LLM_Extractor["Conversational Slot Extractor"]
        LLM_Explainer["Causal Narrative Generator (Guardrails AI)"]
    end

    subgraph DataStorage["Data Persistence"]
        DB_Relational["PostgreSQL / SQLite (Metadata & Audit)"]
        DB_Graph["Graph / JSONB State Store (BDT Versions)"]
        Storage_Blob["File / S3 Store (CSV Imports & Reports)"]
    end

    UI_Intake --> IntakeOrch
    UI_Twin --> SimOrch
    UI_Sim --> SimOrch
    UI_Verdict --> SimOrch
    UI_Obs --> ObsOrch

    IntakeOrch --> LLM_Extractor
    IntakeOrch --> DuckDB_Engine
    IntakeOrch --> RAG_Retriever
    IntakeOrch --> BDT

    SimOrch --> SanityChecker
    SimOrch --> SimEngine
    SimOrch --> SensitivityAnalyzer
    SimOrch --> LLM_Explainer

    ObsOrch --> LearningLoop
    LearningLoop --> BDT

    RAGOrch --> RAG_Ingestor

    BDT --> DB_Graph
    SimOrch --> DB_Relational
    ObsOrch --> Storage_Blob
```

---

## 3. Subsystem Decomposition & Component Breakdown

### 3.1 Conversational Intake & Slot Extraction Pipeline

* **Responsibility**: Translates unstructured conversational founder input or structured step-by-step intake into normalized business variables.
* **Key Components**:
  * `ConversationalIntakeController`: Manages natural language input, voice dictation, and one-tap concept starters.
  * `PydanticAI_IntakeAgent`: Parses conversational input into strict Pydantic v2 schemas and mirrors back detected archetypes.
  * `FlowCategorizer`: Automatically maps extracted parameters into the **3 Operational Flows** (Information Flow, Material Flow, Cash Flow).
  * `UncertaintyAssigner`: Detects missing, vague, or unknown fields and explicitly tags them with `status: UNKNOWN`, assigning variance ranges and low confidence scores rather than silently assuming defaults.

### 3.2 Dual Knowledge Subsystem (DuckDB SQL + Domain Rule RAG)

* **Responsibility**: Supplies both exact quantitative benchmark aggregates and qualitative domain business rules.
* **Key Components**:
  * `DuckDBBenchmarkEngine`: Columnar analytical SQL querying local Parquet files in `< 5ms` for category medians (AOV, gross margin, return rate, CAC).
  * `DomainRuleRAGService`: Hybrid vector and keyword retrieval service querying curated industry reports (e.g., Bain 2025, IBEF, Q-Commerce) to match contextual business rules based on geography, business model, and category.
  * `ContinuousLiteratureIngestor`: Background pipeline utilizing `trafilatura` and `pypdf` to parse new web articles and PDF whitepapers, using LLM agents to extract and register verified `BusinessRule` schemas.
  * `ProvenanceTagger`: Attaches source attribution, release year, sample confidence, and applicability weights to all retrieved benchmarks and rules.

### 3.3 Business Digital Twin (BDT) Engine

* **Responsibility**: The central domain model. Represents the business as a versioned Directed Acyclic Graph (DAG) connecting inputs, derived variables, operational throughput gates, and financial line items.
* **Graph Node Categories**:
  * `PrimitiveNode`: Raw founder assumptions or evidence parameters (e.g., Base Price, Staff Count, Rent).
  * `CalculatedNode`: Deterministic formulas (e.g., Gross Revenue = Price × Realized Volume).
  * `ConstraintNode`: Physical and operational bottlenecks (e.g., Max Capacity = Staff × Hours/Month × Throughput/Hour).
  * `MetricNode`: Key performance indicators (e.g., Net Profit, CAC Payback Period, Runway in Months).
* **Graph Features**:
  * Topological sorting for deterministic dependency updates.
  * Immutable snapshotting and version tagging (`v1.0`, `v1.1-observation`).
  * Bidirectional dependency tracking (enables causal "what caused this change?" inspections).

```text
               ┌──────────────────────┐
               │    Base Price ($)    │ (Primitive)
               └──────────┬───────────┘
                          │
                          ▼
┌──────────────────┐    ┌──────────────────────┐    ┌──────────────────────┐
│  Demand (Leads)  ├───►│ Realized Volume (Mo) │◄───┤ Capacity Limit (Mo)  │ (Constraint)
└──────────────────┘    └──────────┬───────────┘    └──────────────────────┘
                                   │
                                   ▼
                        ┌──────────────────────┐
                        │  Gross Revenue ($)   │ (Calculated)
                        └──────────┬───────────┘
                                   │
                                   ▼
                        ┌──────────────────────┐
                        │    Net Profit ($)    │ (Metric)
                        └──────────────────────┘
```

### 3.4 Contradiction Detection & Sanity Checker

* **Responsibility**: Evaluates the business model against physical, mathematical, and market consistency rules before simulation.
* **Rule Sets**:
  * **Capacity vs. Demand**: Flags if projected monthly bookings exceed maximum operational capacity (`Projected > Staff × Hours × MaxThroughput`).
  * **Unit Economics & Margin Compression**: Flags if unit variable cost (COGS + direct labor) exceeds pricing (`VariableCostPerUnit >= Price`).
  * **Domain & Regional Rules (RAG Augmented)**:
    - *COD & RTO Logistics Penalty*: Flags if an Indian D2C brand assumes $<15\%$ returns while maintaining $\ge 30\%$ Cash-on-Delivery (Bain 2025 benchmark: 22%–38% RTO).
    - *Quick Commerce Delivery SLA*: Flags high CAC churn for impulse categories under ₹800 competing against 10-minute delivery.
    - *Tier 2/3 Price Elasticity*: Flags unrealistic AOV (>₹1,400) or unviable free shipping below ₹500 in Tier 2/3 markets.
    - *Statutory FDI Compliance*: Flags regulatory violations if foreign capital is modeled for multi-brand inventory retail.
  * **Unit Economics**: Flags if unit variable cost (COGS + direct labor) exceeds pricing (`VariableCostPerUnit >= Price`).
  * **CAC Payback**: Flags when customer acquisition cost exceeds lifetime customer contribution margin (`CAC > LTV`).
  * **Market Share Realism**: Flags if projected annual volume exceeds addressable population share without significant marketing budget.
* **Output**: Formatted alerts categorized as `CRITICAL_CONTRADICTION`, `OPERATIONAL_FRICTION`, or `PLAUSIBILITY_WARNING`.

### 3.5 Multi-Scenario Simulation & Sensitivity Engine

* **Responsibility**: Executes projections under multiple market environments and identifies the primary levers of success or failure.
* **Simulation Scenarios**:
  1. **Founder Baseline**: Uses founder-specified parameters as submitted.
  2. **Evidence-Adjusted Benchmark**: Replaces low-confidence founder assumptions with industry baseline ranges.
  3. **Stress Test**: Applies worst-case conditions to volatile parameters (-30% demand volume, +50% CAC, +20% operating overhead).
* **Sensitivity Analysis Algorithm**:
  * Evaluates partial derivatives / tornado analysis across all primitive parameters relative to Net Profit and Cash Runway.
  * Computes elasticity: $\% \Delta \text{ Profit} / \% \Delta \text{ Parameter}$.
  * Ranks top 3–5 variables with the highest leverage on business survival.

### 3.6 Executive Verdict & Causal Explainability Subsystem

* **Responsibility**: Synthesizes mathematical projections into an executive verdict and actionable validation roadmap.
* **Components**:
  * `VerdictRulesClassifier`: Categorizes model state into `VIABLE`, `CONDITIONALLY_VIABLE`, or `UNVIABLE` based on breakeven thresholds, margin safety buffers, and runway viability.
  * `CausalNarrativeGenerator`: Grounded LLM agent that receives deterministic simulation tables, bottlenecks, and sensitivity rankings to generate plain-English explanations of *why* the business succeeds or fails.
  * `ExperimentPrioritizer`: Maps the top 2-3 highest-risk, highest-uncertainty variables to standard validation playbooks (e.g., smoke tests, concierge pre-sales, ad-spend tests, price elasticity quotes).

### 3.7 Observation Feedback & Iterative Learning Engine

* **Responsibility**: Ingests real-world data and updates the Digital Twin.
* **Workflow**:
  1. User enters actuals (e.g., realized CAC of $165 vs. projected $120; 8 events booked vs. 16 projected).
  2. The engine calculates the **Observation Delta** (`Projected vs. Actual`).
  3. Updates node provenance from `FOUNDER`/`BENCHMARK` to `OBSERVED`, raising parameter confidence to 100%.
  4. Generates a new immutable BDT version (`v2.0`).
  5. Re-runs simulations, updates the verdict, and renders a side-by-side comparison showing how reality shifted the business horizon.

---

## 4. Data Architecture & Domain Model

### 4.1 Parameter Contract & Provenance Schema

All business variables inside the Business Digital Twin implement a uniform schema:

```json
{
  "id": "param_cac",
  "name": "Customer Acquisition Cost",
  "category": "demand",
  "unit": "USD",
  "data_type": "number",
  "value": {
    "nominal": 120.00,
    "min": 90.00,
    "max": 180.00,
    "distribution": "pert"
  },
  "provenance": {
    "source_type": "FOUNDER",
    "confidence": 0.60,
    "source_description": "Founder estimate from LinkedIn ads estimate",
    "last_updated": "2026-10-22T01:00:00Z"
  },
  "status": "ACTIVE"
}
```

### 4.2 Entity Relationship Model

```mermaid
erDiagram
    VENTURE ||--o{ BDT_VERSION : contains
    VENTURE ||--o{ OBSERVATION_LOG : records
    BDT_VERSION ||--o{ BDT_NODE : defines
    BDT_VERSION ||--o{ SIMULATION_RUN : executes
    BDT_VERSION ||--o{ CONTRADICTION_ALERT : detects
    SIMULATION_RUN ||--o{ SCENARIO_RESULT : produces
    SIMULATION_RUN ||--o{ SENSITIVITY_ITEM : ranks
    SIMULATION_RUN ||--|| EXECUTIVE_VERDICT : generates
    EXECUTIVE_VERDICT ||--o{ VALIDATION_EXPERIMENT : recommends

    VENTURE {
        uuid id PK
        string title
        string industry
        string status
        timestamp created_at
    }

    BDT_VERSION {
        uuid id PK
        uuid venture_id FK
        string version_tag
        jsonb graph_snapshot
        string parent_version_id
        timestamp created_at
    }

    OBSERVATION_LOG {
        uuid id PK
        uuid venture_id FK
        uuid applied_to_version_id FK
        string source_type
        jsonb raw_payload
        timestamp observed_at
    }
```

---

## 5. End-to-End Sequence Workflows

### 5.1 Intake to Simulation & Executive Verdict

```mermaid
sequenceDiagram
    autonumber
    actor Founder
    participant UI as Web Frontend
    participant API as FastAPI Gateway
    participant Ingest as Intake & Slot Extractor
    participant Evidence as Benchmark Service
    participant Twin as BDT Graph Engine
    participant Solver as Simulation & Sensitivity
    participant Explainer as Causal Narrative (LLM)

    Founder->>UI: Submits business concept & initial assumptions
    UI->>API: POST /api/v1/ventures/{id}/intake
    par Parallel Extraction & Evidence Fetching
        API->>Ingest: Extract structured parameters & flag unknowns
        Ingest-->>API: Extracted Parameter DTO
        API->>Evidence: Query industry benchmarks for cohort
        Evidence-->>API: Benchmark Values & Confidence Ranges
    end
    API->>Twin: Construct BDT Graph v1.0
    Twin->>Twin: Validate dependencies & topological sort
    API->>Solver: Run multi-scenario & sensitivity analysis
    Solver->>Solver: Sanity checks & bottleneck detection
    Solver->>Solver: Simulate Baseline, Benchmark, Stress Scenarios
    Solver->>Solver: Compute elasticity & tornado ranking
    Solver-->>API: Deterministic Simulation Tables
    API->>Explainer: Generate Causal Narrative & Prioritized Experiments
    Explainer-->>API: Verdict Narrative & Action Plan
    API-->>UI: Complete Feasibility Verdict & Dashboard Payload
    UI-->>Founder: Interactive Verdict, Scenario Sliders & Bottlenecks
```

### 5.2 Observation Ingestion & Recalibration Flow

```mermaid
sequenceDiagram
    autonumber
    actor Founder
    participant UI as Web Frontend
    participant API as FastAPI Gateway
    participant Learning as Learning & Recalibration Engine
    participant Twin as BDT Graph Engine
    participant Solver as Simulation Engine

    Founder->>UI: Uploads actual month-1 metrics (Manual/CSV)
    UI->>API: POST /api/v1/ventures/{id}/observations
    API->>Learning: Ingest actuals & compute parameter deltas
    Learning->>Twin: Clone BDT v1.0 -> Create BDT v2.0
    Learning->>Twin: Override nodes with OBSERVED provenance (100% confidence)
    API->>Solver: Re-run multi-scenario simulation on v2.0
    Solver-->>API: Updated Projections & Sensitivity Shifts
    API-->>UI: Delta Report (v1.0 vs v2.0 comparison, verdict change)
    UI-->>Founder: Displays updated viability verdict and trajectory
```

---

## 6. Recommended Technology Stack

| Layer | Technology | Rationale |
|---|---|---|
| **Frontend Application** | **React / Next.js + Vanilla CSS** | Component-driven architecture, ultra-fast initial loads, clean custom styling matching the design system, zero bloated CSS runtime. |
| **Data Visualization** | **Recharts / Chart.js + React Flow** | Lightweight rendering for scenario charts, tornado sensitivity bars, and interactive Digital Twin dependency graphs. |
| **Backend API** | **FastAPI (Python 3.11+)** | High performance async REST framework, native Pydantic validation for parameter contracts, seamless integration with scientific math libraries. |
| **Math & Simulation Engine** | **NumPy / Pandas / SciPy** | Vectorized simulation execution, sub-second Monte Carlo iterations, deterministic financial modeling, sensitivity derivatives. |
| **Relational & Graph Storage** | **PostgreSQL (with JSONB)** *(or SQLite for standalone MVP)* | Relational structure for venture versions and audit trails; JSONB for flexible, versioned DAG node states. |
| **LLM Orchestration** | **OpenAI / Anthropic API / LiteLLM** | JSON Schema mode for slot extraction; prompt templates restricted to summarizing deterministic calculation results into causal explanations. |
| **File Processing** | **Pandas / OpenPyXL** | Robust ingestion and validation of CSV/Excel founder observation files. |
| **Hosting & Deployment** | **Fly.io** (Backend) + **Vercel / Cloudflare Pages** (Frontend) | Native Firecracker microVMs with persistent volume support (`/app/data`) for local Parquet benchmarks; 100% free/low-cost tier; eliminates AWS EC2 overhead. *Alternative for rapid internal prototyping:* **Streamlit Community Cloud (Steamcloud)** directly from GitHub. |

---

## 7. Suggested Directory Structure

```text
venturesim/
├── docs/
│   ├── problemStatement.md
│   ├── problemStatement_Template.md
│   └── architecture.md
├── client/                              # Frontend Next.js / React Application
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   │   ├── intake/                  # Intake wizard & conversational input
│   │   │   ├── digital-twin/            # DAG graph visualizer & node inspectors
│   │   │   ├── simulation/              # Scenario comparison & slider controls
│   │   │   ├── sensitivity/             # Tornado charts & bottleneck cards
│   │   │   ├── verdict/                 # Executive summary & experiment cards
│   │   │   └── observations/            # Actuals entry form & CSV uploader
│   │   ├── styles/
│   │   │   └── index.css                # Core design system & theme tokens
│   │   ├── hooks/
│   │   └── pages/ or app/
│   ├── package.json
│   └── tsconfig.json
├── server/                              # Backend FastAPI Application
│   ├── app/
│   │   ├── api/
│   │   │   ├── v1/
│   │   │   │   ├── endpoints/
│   │   │   │   │   ├── intake.py
│   │   │   │   │   ├── digital_twin.py
│   │   │   │   │   ├── simulations.py
│   │   │   │   │   ├── observations.py
│   │   │   │   │   └── exports.py
│   │   │   │   └── router.py
│   │   ├── core/
│   │   │   ├── config.py                # App configuration & environment variables
│   │   │   └── security.py
│   │   ├── domain/                      # Pure Business Logic & Modeling
│   │   │   ├── digital_twin/
│   │   │   │   ├── graph.py             # DAG implementation & topological solver
│   │   │   │   ├── nodes.py             # Primitive, Calculated & Constraint nodes
│   │   │   │   └── schema.py            # Parameter contract & provenance schemas
│   │   │   ├── evidence/
│   │   │   │   ├── benchmarks.py        # Industry benchmark catalog
│   │   │   │   └── matcher.py           # Cohort lookup & applicability weighting
│   │   │   ├── sanity/
│   │   │   │   ├── rules.py             # Capacity, unit economic & margin rules
│   │   │   │   └── contradiction.py     # Contradiction detection engine
│   │   │   ├── simulation/
│   │   │   │   ├── engine.py            # Baseline, Benchmark, Stress scenario runner
│   │   │   │   ├── financial.py         # P&L, breakeven, cash burn models
│   │   │   │   ├── operational.py       # Capacity queues & throughput bottlenecks
│   │   │   │   └── sensitivity.py       # Tornado analysis & elasticity ranking
│   │   │   ├── verdict/
│   │   │   │   ├── classifier.py        # Viability categorization matrix
│   │   │   │   └── playbooks.py         # Prioritized validation experiment rules
│   │   │   └── observations/
│   │   │       ├── parser.py            # CSV / Excel / Manual payload normalizer
│   │   │       └── delta.py             # Model recalibration & diff engine
│   │   ├── services/
│   │   │   └── llm/
│   │   │       ├── client.py            # Controlled LLM API wrapper
│   │   │       ├── slot_extractor.py    # Strict JSON extraction prompts
│   │   │       └── explainer.py         # Causal narrative synthesis prompts
│   │   ├── storage/
│   │   │   ├── models.py                # SQL models (Ventures, BDT versions, logs)
│   │   │   └── repository.py
│   │   └── main.py
│   ├── requirements.txt
│   └── tests/
│       ├── test_graph.py
│       ├── test_simulation.py
│       ├── test_sanity_rules.py
│       └── test_delta.py
├── .env.example
└── README.md
```

---

## 8. Non-Functional Requirements & Architectural Constraints

### 8.1 Performance & Latency Budgets
* **Simulation Turnaround**: Re-computing multi-scenario calculations and sensitivity rankings must finish within **< 300ms** on the backend, allowing immediate visual feedback on UI sliders.
* **Intake Extraction**: Natural language slot extraction via LLM must respond within **< 3 seconds**.
* **Initial Page Load**: Client bundle load and render time must be under **1.5 seconds**.

### 8.2 Explainability & Auditability
* **Traceability Guarantee**: For any projected output (e.g., "$4,360 Net Profit"), the system must expose the exact DAG path of upstream variables and formulas that generated it.
* **No Uncontrolled Numbers**: The LLM is never permitted to calculate or guess dollar amounts, ratios, or probabilities. All figures displayed in narratives must be injected directly from the deterministic math engine.
* **Immutable Version History**: Every observation update creates a new immutable version entry with a record of what changed, who changed it, and why.

### 8.3 Security & Data Isolation
* **User Isolation**: All venture models, financial records, and uploaded files are isolated by workspace and tenant credentials.
* **Safe Ingestion**: All CSV/Excel uploads are strictly parsed with file-size limits (max 5MB for MVP) and checked against code injection / malformed schemas.

---

## 9. Implementation Roadmap & Milestones

### Phase 1: Core Computational Engine & Digital Twin (Weeks 1–2)
* Implement the BDT DAG graph representation and parameter provenance schema.
* Build the deterministic financial (P&L, breakeven, runway) and operational (capacity limits) simulation engine.
* Build the contradiction detection and sanity check rule engine.
* Write comprehensive unit tests for mathematical correctness and constraint enforcement.

### Phase 2: Evidence Service & Sensitivity Analysis (Weeks 3–4)
* Seed the industry benchmark database with key baseline cohorts.
* Implement the tornado sensitivity analyzer and elasticity ranking algorithms.
* Build the three standard scenario pipelines (Founder Baseline, Benchmark, Stress Test).

### Phase 3: Guided Intake, Controlled AI & Verdicts (Weeks 5–6)
* Develop the interactive web UI (Intake wizard, scenario comparison views, Digital Twin explorer).
* Integrate LLM structured extraction for intake and causal explanation generation for the executive verdict.
* Implement the validation experiment prioritization matrix.

### Phase 4: Observation Loop & Iterative Recalibration (Weeks 7–8)
* Implement manual and CSV/Excel observation ingestion.
* Build the model delta diff engine, version history timeline, and before-vs-after comparison dashboard.
* Perform end-to-end integration testing and user validation walkthroughs.
