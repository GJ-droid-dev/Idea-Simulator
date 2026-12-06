# VentureSim RAG Architecture: Domain Business Rules & Continuous Literature Ingestion

> **Document Version:** 1.0  
> **Status:** Approved Engineering & Knowledge Architecture Specification  
> **Target Subsystem:** Hybrid Neuro-Symbolic Layer (Qualitative Rule RAG + Quantitative Analytical SQL)  
> **Primary Focus:** India E-Commerce & D2C Market Nuances (Bain, IBEF, Q-Commerce, RTO, UPI/COD Dynamics)  
> **Related Architecture References:**  
> - [VentureSim MVP Architecture Report v3.1](file:///c:/Users/jangr/Documents/Idea%20Sim/docs/VentureSim_MVP_Architecture_Report.docx)  
> - [System Architecture Blueprint](file:///c:/Users/jangr/Documents/Idea%20Sim/docs/architecture.md)  
> - [Local PM Knowledge Hub](file:///c:/Users/jangr/Documents/Idea%20Sim/docs/pm_knowledge_hub.md)  

---

## 1. Executive Summary & Architectural Rationale

In the VentureSim architectural paradigm, we explicitly rejected Vector RAG for **quantitative tabular benchmarks** (such as calculating `median(unit_price)` or interquartile CAC ranges), deploying **DuckDB Analytical SQL on Parquet** instead because vector embeddings cannot perform exact arithmetic.

However, for **unstructured domain intelligence, qualitative market heuristics, localized business friction rules, and statutory compliance guardrails**, a **Hybrid Domain Rule RAG (Retrieval-Augmented Generation) System** is the exact correct architecture.

```text
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                     VENTURESIM HYBRID NEURO-SYMBOLIC CORE ARCHITECTURE                 │
├───────────────────────────────────────────┬────────────────────────────────────────────┤
│ QUANTITATIVE DATA (Exact Arithmetic)      │ QUALITATIVE & DOMAIN RULES (Semantic RAG)  │
├───────────────────────────────────────────┼────────────────────────────────────────────┤
│ • DuckDB In-Process Analytical SQL        │ • Hybrid Vector (Embeddings) + BM25 Search │
│ • 2024–2025 Parquet Transaction Tables    │ • Curated Industry Intelligence (Bain,     │
│ • Deterministic Python P&L & Runway       │   IBEF, Whitepapers, Academic Journals)    │
│ • Exact Statistical Medians, P25, P75     │ • Executable Business Rules & Guardrails   │
│ • Output: 1KB Exact Benchmark JSON Card   │ • Output: Contextual Sanity Rules & Why    │
└───────────────────────────────────────────┴────────────────────────────────────────────┘
                                     │
                                     ▼
                    ┌─────────────────────────────────┐
                    │      LANGGRAPH STATE MACHINE    │
                    │  • Sanity & Contradiction Agent │
                    │  • Math & Capacity Gate Engine  │
                    │  • Causal Verdict & Experiments │
                    └─────────────────────────────────┘
```

By ingesting seminal industry reports—including **Bain & Company 2025**, **IBEF**, **MerchantSpring**, **Talon.one**, **PaymentsCMI**, and regulatory databases—this RAG subsystem continuously extracts, indexes, and evaluates **executable business rules** tailored to regional market realities (specifically the high-growth, high-friction **India D2C and E-Commerce ecosystem**).

---

## 2. Ingested Literature Analysis & Extracted Business Rules

The following 8 benchmark sources have been analyzed to derive domain-specific business rules for early-stage e-commerce feasibility modeling in India:

| # | Source Reference | Core Domain Focus | Key Market Nuance Extracted |
|---|---|---|---|
| **1** | **[IBEF E-Commerce](https://www.ibef.org/industry/ecommerce)** | Macro Market & Public Infrastructure | India reaching $350B by 2030; ONDC disrupting 25–30% marketplace take-rates down to 5–10%; Tier 2/3 city penetration driven by UPI. |
| **2** | **[Bain & Co. How India Shops Online 2025](https://www.bain.com/insights/how-india-shops-online-2025/)** | Consumer Behavior & Channel Shifts | Quick Commerce surging ~100–150% YoY, capturing 20–30% of impulse categories in Metros; Tier 2+ driving 60%+ of new shoppers; Gen Z video discovery. |
| **3** | **[MerchantSpring 2025 Marketplaces & Q-Commerce](https://merchantspring.io/resources/india-ecommerce-marketplaces-social-quick-commerce-2025)** | Marketplace & Channel Economics | Commission take-rates on Amazon/Flipkart/Blinkit (18%–35%); rapid consumer shift toward 10–15 minute delivery expectations. |
| **4** | **[IJSERM Academic Journal (Logistics & Trends)](https://ijsrem.com/download/e-commerce-in-india-emerging-trends-opportunities-and-challenges/fulltext.pdf)** | Reverse Logistics & Supply Chain | RTO (Return to Origin) logistics penalties; reverse shipping + restocking eroding up to 30% of gross margin in apparel. |
| **5** | **[US PrivacyShield (India E-Commerce Regulation)](https://www.privacyshield.gov/ps/article?id=India-e-Commerce)** | Regulatory & Foreign Investment (FDI) | 100% FDI permitted in B2B/Marketplace models; 0% FDI in inventory-based B2C multi-brand retail; Consumer Protection 2020 compliance. |
| **6** | **[Talon.one E-Commerce India Analysis](https://www.talon.one/blog/a-look-at-the-current-state-of-ecommerce-in-india)** | Discounting, Loyalty & Festive Waves | 30%–40% annual revenue surge during festive Q3/Q4; coupon dependency; high churn (>70%) if discounts are withdrawn without loyalty hooks. |
| **7** | **[PaymentsCMI Market Trends](https://paymentscmi.com/insights/india-ecommerce-market-growth-trends/)** | Payment Economics (UPI vs. COD) | UPI dominating digital transactions (75%+), but COD remaining at 35%–50% for D2C brands, driving 25%–40% RTO cancellations. |
| **8** | **[Shopaccino D2C Infrastructure](https://www.shopaccino.com/blog/why-indian-brands-are-switching-to-allinone-ecommerce-platforms)** | Integrated D2C Tech & Operations | Multi-courier APIs (Shiprocket/Delhivery) across 29,000 pin codes; automated WhatsApp NDR (Non-Delivery Report) verification to curb RTO. |

---

## 3. Extracted Executable Business Rules (Pydantic Specifications)

These qualitative insights are compiled into **formal, testable business rules** executed by VentureSim's `SanityAgent` and `MathEngine`.

### Rule 1: The Cash-on-Delivery (COD) & RTO (Return-to-Origin) Double-Penalty Rule
* **Rule ID:** `IND_LOG_001`
* **Category:** Logistics & Cash Flow
* **Sources:** *Bain & Co. (2025)*, *PaymentsCMI*, *IJSERM*
* **The Domain Reality:** In India, first-time D2C buyers heavily distrust unfamiliar websites and choose COD for 35%–50% of orders. Unlike standard returns where an item is accepted and later mailed back, **RTO occurs when the buyer rejects the package at the doorstep**. The brand receives ₹0 revenue, forfeits forward courier charges (~₹60–₹90), pays reverse shipping charges (~₹50–₹75), and absorbs packaging damage.
* **Deterministic Mathematical Formula:**
  $$\text{Orders}_{\text{COD}} = \text{Monthly Orders} \times \text{COD Ratio}$$
  $$\text{Loss}_{\text{RTO}} = \text{Orders}_{\text{COD}} \times \text{RTO Rate}_{\text{COD}} \times (\text{Forward Shipping} + \text{Reverse Shipping} + \text{Damaged Packaging Fee})$$
* **Sanity Check Trigger:**
  - If `market == "India"` and `category in ["Apparel", "Footwear", "Lifestyle"]`:
    - If `cod_ratio > 0.30` and `assumed_return_rate < 0.15`: Flag **CRITICAL_CONTRADICTION** (*"Unrealistic RTO assumption: Empirical Indian D2C benchmark demonstrates 22%–38% RTO on COD orders"*).
* **Recommended Low-Cost Experiment:**
  - *"Implement automated WhatsApp OTP confirmation or offer an instant 5% UPI discount at checkout to migrate COD customers to prepaid, targeting an RTO drop from 30% to 12%."*

---

### Rule 2: Quick Commerce (Q-Commerce) Delivery SLA & Category Cannibalization
* **Rule ID:** `IND_MKT_002`
* **Category:** Channel Strategy & Demand Plausibility
* **Sources:** *Bain & Co. (2025)*, *MerchantSpring 2025*
* **The Domain Reality:** Blinkit, Zepto, and Instamart have conditioned urban consumers in Tier 1 Indian metros to expect 10-minute delivery. For low-ticket, high-urgency impulse categories (beauty, personal care, packaged snacks, essentials) under ₹800 ($10), a standalone D2C brand promising 3–5 day shipping suffers severe funnel abandonment.
* **Sanity Check Trigger:**
  - If `category in ["Snacks", "Impulse Beauty", "Basic Hygiene"]` and `aov < 600` and `delivery_time_days > 2`:
    - Flag **OPERATIONAL_FRICTION** (*"Q-Commerce Disadvantage: In Tier 1 metros, 25%–35% of this category's volume has shifted to 10-minute delivery apps. Standalone D2C acquisition CAC will be 40% higher unless differentiated by exclusive bundles, subscriptions, or high personalization."*)
* **Deterministic Adjustment:**
  - Increase baseline CAC by $+35\%$ if competing directly against Q-Commerce inventory without high-AOV bundling.

---

### Rule 3: Tier 2/3 City Price Elasticity & Unit Margin Compression
* **Rule ID:** `IND_GEO_003`
* **Category:** Pricing & Target Demographics
* **Sources:** *Bain & Co. (2025)*, *IBEF*
* **The Domain Reality:** Over 60% of new Indian e-commerce shoppers are in Tier 2+ cities (e.g., Jaipur, Lucknow, Coimbatore). While customer acquisition on Meta may show lower CPMs, these shoppers have lower disposable income, lower average basket sizes (AOV ₹400–₹700), and a higher COD preference (>60%).
* **Sanity Check Trigger:**
  - If `target_demographic == "Tier 2/3 India"` and `aov > 1500`:
    - Flag **PLAUSIBILITY_WARNING** (*"Price Elasticity Warning: Median Tier 2/3 online apparel/lifestyle order value is ₹550–₹850. An AOV of ₹1,500+ requires strong brand trust or localized vernacular marketing."*)
  - If `target_demographic == "Tier 2/3 India"` and `free_shipping_threshold < 500`:
    - Flag **MARGIN_RISK** (*"Shipping cost (₹70–₹90) will represent over 15% of gross basket value, making unit contribution negative."*)

---

### Rule 4: Marketplace Commission vs. ONDC Network Take-Rate Parity
* **Rule ID:** `IND_CHL_004`
* **Category:** Channel Economics & Contribution Margin
* **Sources:** *MerchantSpring 2025*, *IBEF*
* **The Domain Reality:** Selling through Amazon India, Flipkart, or Myntra incurs total channel take-rates of 22%–35% (listing commission + fixed closing fees + shipping + marketplace ads). Selling on ONDC (Open Network for Digital Commerce) limits buyer/seller application commissions to 5%–10%.
* **Mathematical Channel Margin Comparison:**
  $$\text{Margin}_{\text{Marketplace}} = \text{AOV} - \text{COGS} - (\text{AOV} \times 0.28) - \text{Return Allowance}$$
  $$\text{Margin}_{\text{ONDC}} = \text{AOV} - \text{COGS} - (\text{AOV} \times 0.08) - \text{Logistics} - \text{Return Allowance}$$
  $$\text{Margin}_{\text{D2C Website}} = \text{AOV} - \text{COGS} - \text{Blended CAC} - \text{Payment Gateway (2%)} - \text{Logistics}$$

---

### Rule 5: Festive Quarter Seasonality & Discount Churn Rule
* **Rule ID:** `IND_FIN_005`
* **Category:** Financial Runway & Retention
* **Sources:** *Talon.one*, *PaymentsCMI*
* **The Domain Reality:** Indian consumer retail is heavily cyclical. 30%–45% of annual sales occur during the 45-day festive window between Raksha Bandhan, Dussehra, and Diwali. Outside this window, discounting-led acquisition causes steep churn (>75% single-purchase rate).
* **Sanity Check Trigger:**
  - If the founder projects flat, linear month-over-month growth throughout Month 1 to Month 12 without accounting for Q3/Q4 festive surge and post-festive January–March slump:
    - Issue **SEASONALITY_ALERT** (*"Indian e-commerce exhibits extreme festive seasonality. Build cash reserves for inventory stocking in August–September to prevent cash-flow stockouts."*)

---

### Rule 6: Statutory Compliance & FDI Operational Boundaries
* **Rule ID:** `IND_REG_006`
* **Category:** Legal & Regulatory Sanity
* **Sources:** *US PrivacyShield / DPIIT*, *Consumer Protection (E-Commerce) Rules 2020*
* **The Domain Reality:**
  1. **FDI Restriction:** Foreign Direct Investment is permitted up to 100% in the *marketplace model*, but is strictly **prohibited (0% FDI)** in multi-brand *inventory-based retail*. If the venture plans to raise foreign venture capital while owning physical retail inventory, corporate restructuring (such as a marketplace facilitator entity or contract manufacturing arm) is legally required.
  2. **Consumer Protection 2020:** E-commerce entities must display Country of Origin, explicit MRP breakdown, and maintain an appointed Indian resident Nodal Grievance Officer.

---

## 4. End-to-End RAG Subsystem Architecture

The following diagram illustrates the complete RAG pipeline for domain rules and continuous literature ingestion:

```mermaid
flowchart TD
    subgraph IngestionPipeline["1. Continuous Ingestion Pipeline (Articles, PDFs, URLs)"]
        Raw_URL["Web Article URLs\n(Bain, IBEF, Blogs)"] --> Scraper[Crawler & Text Normalizer\nTrafilatura / PyMuPDF]
        Raw_PDF["Industry Reports\n(PDF Whitepapers)"] --> Scraper
        
        Scraper --> Cleaner[Metadata Extractor & Chunker\nGeography, Sector, Archetype, Year]
        Cleaner --> LLM_Extractor[PydanticAI Rule Extraction Agent\nIdentifies Bounds, Formulas, Citations]
    end

    subgraph StorageLayer["2. Hybrid Rule & Vector Store"]
        LLM_Extractor --> DB_Rules[(Structured Rule Registry\nSQLite / DuckDB)]
        Cleaner --> DB_Vector[(Dense & Sparse Vector Store\nChromaDB / DuckDB VSS)]
        
        DB_Rules -.-> ReviewGate{Human Approval\nGate}
        ReviewGate -- Approved --> DB_Rules_Active[(Active Business Rules)]
    end

    subgraph RetrievalEngine["3. Context-Aware Hybrid Retrieval"]
        FounderInput["Founder Business Concept\n(e.g., D2C Activewear in India)"] --> QueryAnalyzer[Query Intent & Concept Analyzer]
        
        QueryAnalyzer --> VectorSearch[Dense Semantic Search\ntext-embedding-3-small]
        QueryAnalyzer --> ParametricFilter[Metadata Filter\nmarket=India, model=D2C]
        
        VectorSearch --> HybridReranker[Cross-Encoder Reranker\nRelevance + Confidence Scoring]
        ParametricFilter --> HybridReranker
        DB_Vector --> VectorSearch
        DB_Rules_Active --> ParametricFilter
    end

    subgraph VentureSimRuntime["4. VentureSim Execution Pipeline"]
        HybridReranker --> Node_Sanity[Sanity & Contradiction Agent\nEvaluates Contradictions against Rules]
        HybridReranker --> Node_Math[Deterministic Math Engine\nApplies RTO & Logistics Formulas]
        HybridReranker --> Node_Verdict[Causal Verdict Agent\nCites Sources in Iceberg & Experiments]
    end
```

---

## 5. Software Component Specifications

### 5.1 The Pydantic Business Rule Schema

```python
# server/app/rag/schema.py
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from enum import Enum

class RuleCategory(str, Enum):
    LOGISTICS_AND_RTO = "LOGISTICS_AND_RTO"
    CHANNEL_AND_QCOMMERCE = "CHANNEL_AND_QCOMMERCE"
    PRICING_AND_ELASTICITY = "PRICING_AND_ELASTICITY"
    PAYMENT_DYNAMICS = "PAYMENT_DYNAMICS"
    SEASONALITY_AND_CHURN = "SEASONALITY_AND_CHURN"
    REGULATORY_COMPLIANCE = "REGULATORY_COMPLIANCE"

class SeverityLevel(str, Enum):
    CRITICAL_CONTRADICTION = "CRITICAL_CONTRADICTION"
    OPERATIONAL_FRICTION = "OPERATIONAL_FRICTION"
    PLAUSIBILITY_WARNING = "PLAUSIBILITY_WARNING"
    INFORMATIONAL_BENCHMARK = "INFORMATIONAL_BENCHMARK"

class CitationSource(BaseModel):
    title: str
    url: str
    organization: str # e.g. "Bain & Company", "IBEF", "DPIIT"
    publication_year: int
    excerpt: str

class BusinessRule(BaseModel):
    rule_id: str = Field(..., description="Unique alphanumeric identifier (e.g. IND_LOG_001)")
    name: str = Field(..., description="Human-readable rule name")
    category: RuleCategory
    target_geography: str = Field(default="India")
    target_archetypes: List[str] = Field(default_factory=lambda: ["D2C", "E-Commerce"])
    target_categories: List[str] = Field(default_factory=list, description="e.g. ['Apparel', 'Beauty']")
    
    # Executable Logic & Boundaries
    trigger_expression: str = Field(..., description="Python/DuckDB boolean expression to evaluate")
    quantitative_bounds: Dict[str, Any] = Field(default_factory=dict, description="e.g. {'cod_rto_min': 0.22, 'cod_rto_max': 0.38}")
    mathematical_formula_adjustment: Optional[str] = Field(None, description="Formula adjustment string")
    
    # Qualitative & Causal Output
    severity: SeverityLevel
    contradiction_message: str
    iceberg_root_cause: str
    recommended_experiment: str
    citation: CitationSource
    is_active: bool = True
```

---

### 5.2 Article Ingestion & Rule Extraction Pipeline

```python
# server/app/rag/ingest.py
import trafilatura
from pydantic_ai import Agent
from typing import List
from .schema import BusinessRule

rule_extractor_agent = Agent(
    "openai:gpt-4o-mini",
    result_type=List[BusinessRule],
    system_prompt=(
        "You are an expert E-Commerce Research Analyst and Systems Modeler. "
        "Analyze the provided industry publication, research whitepaper, or market report. "
        "Extract actionable, testable business rules and quantitative thresholds applicable to early-stage "
        "e-commerce ventures in India and emerging markets. Formulate clear trigger conditions, "
        "operational friction flags, and low-cost validation experiments with exact source citations."
    )
)

async def ingest_article_from_url(url: str, org_name: str, year: int) -> List[BusinessRule]:
    """Downloads an article, normalizes content, and extracts structured business rules."""
    downloaded = trafilatura.fetch_url(url)
    cleaned_text = trafilatura.extract(downloaded, include_comments=False, include_tables=True)
    
    if not cleaned_text:
        raise ValueError(f"Could not extract readable content from {url}")
        
    prompt = f"Source Organization: {org_name}\nYear: {year}\nURL: {url}\n\nDocument Text:\n{cleaned_text[:12000]}"
    result = await rule_extractor_agent.run(prompt)
    return result.data
```

---

### 5.3 Hybrid RAG Rule Retriever & LangGraph Integration

```python
# server/app/rag/retriever.py
from typing import List, Dict, Any
from .schema import BusinessRule, SeverityLevel

class DomainRuleRAG:
    """Retrieves relevant market rules and injects them into the Sanity and Verdict agents."""
    
    def __init__(self, rule_registry: List[BusinessRule]):
        self.rules = rule_registry

    def evaluate_founder_assumptions(self, model_inputs: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Evaluates model inputs against applicable regional business rules."""
        triggered_alerts = []
        is_india = model_inputs.get("geography", "India").lower() == "india"
        
        for rule in self.rules:
            if not rule.is_active:
                continue
            if rule.target_geography.lower() == "india" and not is_india:
                continue
                
            # Category match
            cat = model_inputs.get("category", "")
            if rule.target_categories and cat not in rule.target_categories:
                continue
                
            # Rule IND_LOG_001: COD RTO Check
            if rule.rule_id == "IND_LOG_001":
                cod_ratio = model_inputs.get("cod_order_percentage", 0.40)
                assumed_returns = model_inputs.get("return_rate_percentage", 0.05)
                if cod_ratio >= 0.30 and assumed_returns < 0.15:
                    triggered_alerts.append({
                        "rule_id": rule.rule_id,
                        "severity": rule.severity,
                        "title": rule.name,
                        "message": rule.contradiction_message,
                        "root_cause": rule.iceberg_root_cause,
                        "experiment": rule.recommended_experiment,
                        "citation": rule.citation.model_dump()
                    })
                    
        return triggered_alerts
```

---

## 6. Mathematical Core Adjustment for India E-Commerce (RTO Integration)

To accurately simulate Indian D2C economics, `calculator.py` is augmented with the **COD-RTO Formula**:

```python
# server/app/engine/calculator.py (Augmented for Indian Market Nuances)

def simulate_india_ecommerce_scenario(inputs: dict) -> dict:
    """Augmented deterministic simulation accounting for UPI vs COD and RTO losses."""
    visitors = inputs["monthly_visitors"]
    cvr = inputs["site_conversion_rate"]
    aov = inputs["average_order_value"]
    cac = inputs["customer_acquisition_cost"]
    cogs_pct = inputs["cogs_percentage"]
    forward_ship_fee = inputs.get("forward_shipping_cost", 70.0) # Standard ₹70
    reverse_ship_fee = inputs.get("reverse_shipping_cost", 60.0) # Standard ₹60
    fixed_overhead = inputs["fixed_monthly_overhead"]
    
    # Operational Capacity Gate
    demand_orders = visitors * cvr
    max_monthly_capacity = inputs["max_orders_packable_per_day"] * 30
    fulfilled_orders = min(demand_orders, max_monthly_capacity)
    
    # Payment Method Breakdown
    cod_pct = inputs.get("cod_ratio", 0.40) # 40% default for Indian D2C
    prepaid_pct = 1.0 - cod_pct
    
    prepaid_orders = fulfilled_orders * prepaid_pct
    cod_orders = fulfilled_orders * cod_pct
    
    # Distinct Return vs. RTO Dynamics
    prepaid_return_rate = inputs.get("prepaid_return_rate", 0.06) # ~6%
    cod_rto_rate = inputs.get("cod_rto_rate", 0.28) # ~28% (Bain 2025 benchmark)
    
    # Realized Completed Deliveries (Revenue Generating)
    net_prepaid_delivered = prepaid_orders * (1.0 - prepaid_return_rate)
    net_cod_delivered = cod_orders * (1.0 - cod_rto_rate)
    total_successful_orders = net_prepaid_delivered + net_cod_delivered
    
    # Financial Line Items
    net_revenue = total_successful_orders * aov
    cogs_total = (fulfilled_orders) * (aov * cogs_pct) # COGS committed
    ad_spend = demand_orders * cac
    
    # Logistics Costs:
    # 1. Forward shipping paid on all dispatched orders
    # 2. Reverse shipping paid on prepaid returns + rejected COD RTOs
    total_forward_shipping = fulfilled_orders * forward_ship_fee
    prepaid_returns_count = prepaid_orders * prepaid_return_rate
    cod_rto_count = cod_orders * cod_rto_rate
    total_reverse_shipping = (prepaid_returns_count + cod_rto_count) * reverse_ship_fee
    
    # Courier COD Collection Fee (typically ₹35 or 1.5% of AOV)
    cod_handling_fees = cod_orders * 35.0
    
    total_costs = (
        cogs_total 
        + ad_spend 
        + total_forward_shipping 
        + total_reverse_shipping 
        + cod_handling_fees 
        + fixed_overhead
    )
    
    net_profit = net_revenue - total_costs
    
    return {
        "fulfilled_orders": round(fulfilled_orders, 0),
        "successful_delivered_orders": round(total_successful_orders, 0),
        "cod_rto_cancelled_orders": round(cod_rto_count, 0),
        "net_revenue": round(net_revenue, 2),
        "logistics_burn_from_rto": round(cod_rto_count * (forward_ship_fee + reverse_ship_fee), 2),
        "net_profit": round(net_profit, 2),
        "is_profitable": net_profit > 0
    }
```

---

## 7. Roadmap & Step-by-Step Implementation Plan

```mermaid
gantt
    title VentureSim Business Rule RAG Implementation Sprint
    dateFormat  YYYY-MM-DD
    section Rule Schema & Ingestion
    Pydantic Schema & Ingestion Pipeline :done, r1, 2026-11-26, 1d
    Scrape & Index the 8 India Articles  :active, r2, 2026-11-27, 1d
    section RAG Retrieval & Store
    ChromaDB / DuckDB Rule Knowledge Base :r3, 2026-11-28, 1d
    Hybrid Reranker & Metadata Filters    :r4, 2026-11-29, 1d
    section Pipeline Integration
    SanityAgent Contradiction Injection   :r5, 2026-11-30, 1d
    Calculator RTO Math & UI Delta Diff   :r6, 2026-12-01, 1d
```

### Milestone 1: Automated Rule Ingestion CLI (`ingest.py`)
- Build the CLI command `python -m app.rag.ingest --url <url>` to download any future article or PDF whitepaper, parse via `trafilatura` and `pypdf`, and execute the `rule_extractor_agent`.
- Seed the database with the initial 8 core benchmark rules documented in Section 3.

### Milestone 2: Hybrid Rule Store (`DuckDB` + `ChromaDB`)
- Store parsed text chunks and vectors in a local vector collection (`rag_literature_index`).
- Store the verified `BusinessRule` records in a structured table (`business_rules.json` / SQLite table) with status flags (`APPROVED`, `PENDING_REVIEW`).

### Milestone 3: SanityAgent & LangGraph Integration
- In the LangGraph workflow, insert the `RuleRAGNode` immediately before the `SanityAgent`.
- The `SanityAgent` cross-references extracted founder slots with retrieved domain rules, generating high-authority, cited contradiction warnings.

### Milestone 4: Verdict Narrative & Experiment Citation
- The `VerdictAgent` uses the rule citation metadata to produce evidence-backed recommendations:
  > *"According to Bain & Company's 2025 E-Commerce Report, D2C brands in your category experience up to 28% RTO on COD orders. We recommend deploying an automated WhatsApp order verification pilot to recover ₹24,000/month in reverse logistics waste."*
