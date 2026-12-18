"""Core Pydantic schemas for VentureSim Digital Twin, Questionnaire, and Simulations."""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class BusinessMode(str, Enum):
    NEW_IDEA = "new_idea"
    RUNNING_BUSINESS = "running_business"


class CurrencyCode(str, Enum):
    INR = "INR"
    USD = "USD"


class ProvenanceSource(str, Enum):
    FOUNDER_ESTIMATE = "FOUNDER_ESTIMATE"
    BENCHMARK_AVG = "BENCHMARK_AVG"
    ACTUAL_30D = "ACTUAL_30D"
    IMPORTED_CSV = "IMPORTED_CSV"
    UNKNOWN = "UNKNOWN"


class ParameterValue(BaseModel):
    nominal: float
    min_val: float
    max_val: float
    provenance: ProvenanceSource = ProvenanceSource.BENCHMARK_AVG
    source_note: str = "2024-2025 Industry Benchmark"
    is_unknown: bool = False


class StartupCosts(BaseModel):
    initial_inventory: float = Field(default=1500.0, ge=0)
    store_and_tech_setup: float = Field(default=350.0, ge=0)
    creative_and_samples: float = Field(default=400.0, ge=0)
    launch_marketing_test: float = Field(default=500.0, ge=0)

    @property
    def total(self) -> float:
        return (
            self.initial_inventory
            + self.store_and_tech_setup
            + self.creative_and_samples
            + self.launch_marketing_test
        )


class LandedUnitCostBreakdown(BaseModel):
    """Per-unit landed cost components in the store's currency (independent of selling price)."""

    base_product_cost: float = Field(default=0.0, ge=0)
    inbound_freight_per_unit: float = Field(default=0.0, ge=0)
    customs_duty_per_unit: float = Field(default=0.0, ge=0)
    packaging_kitting_per_unit: float = Field(default=0.0, ge=0)

    @property
    def total(self) -> float:
        return (
            self.base_product_cost
            + self.inbound_freight_per_unit
            + self.customs_duty_per_unit
            + self.packaging_kitting_per_unit
        )


class WorkingCapitalConfig(BaseModel):
    """Inventory cover, collection timing, supplier credit terms, and growth rate."""

    target_inventory_days: int = Field(default=30, ge=0, le=365)
    opening_inventory_units: Optional[int] = Field(default=None, ge=0)
    supplier_lead_time_days: int = Field(default=14, ge=0, le=180)
    prepaid_settlement_days: int = Field(default=2, ge=0, le=60)
    cod_remittance_days: int = Field(default=10, ge=0, le=90)
    marketplace_payout_days: int = Field(default=14, ge=0, le=90)
    supplier_credit_days: int = Field(default=0, ge=0, le=120)
    monthly_growth_rate_pct: float = Field(default=0.05, ge=-0.5, le=1.0)


class AssumptionEntry(BaseModel):
    """Single auditable assumption or benchmark entry behind a Digital Twin."""

    key: str
    label: str
    category: str
    value_display: str
    numeric_value: Optional[float] = None
    unit: str = ""
    provenance: str
    source_name: str
    data_vintage: str = "2024–2025"
    rationale: str = ""
    is_assumed: bool = True
    editable_field: Optional[str] = None


class BusinessDigitalTwin(BaseModel):
    """Unified Business Digital Twin state across New Idea and Running Business modes."""

    venture_name: str = "Untitled D2C Store"
    idea_summary: str = ""
    mode: BusinessMode = BusinessMode.NEW_IDEA
    currency: CurrencyCode = CurrencyCode.INR
    geography: str = "Global"
    category: str = "Apparel"
    business_type: str = "Direct online selling of products"
    primary_channel: str = "Own website"
    is_physical: bool = True
    fulfillment_model: str = "default"

    # Information Flow (Marketing & Funnel)
    monthly_visitors: ParameterValue
    site_conversion_rate: ParameterValue  # decimal e.g. 0.022 = 2.2%
    customer_acquisition_cost: ParameterValue  # per new customer

    # Material Flow (Logistics & Capacity)
    daily_packing_limit: ParameterValue  # orders/day
    staff_count: int = Field(default=2, ge=1)

    # Cash Flow (Pricing, Costs & Returns)
    average_order_value: ParameterValue
    cogs_percentage: ParameterValue  # decimal e.g. 0.35 = 35% (derived from landed cost when set)
    landed_unit_cost: Optional[ParameterValue] = None
    landed_cost_breakdown: Optional[LandedUnitCostBreakdown] = None

    # What the founder draws for themselves, already inside fixed_monthly_bills.
    #
    # It is folded in rather than charged separately so the engine has one bills
    # term and the confirm screen has one number to edit. This field is kept only
    # so the screen can say whether a wage is in that number at all - a business
    # run from home otherwise reports a profit that is really profit plus the
    # founder's uncosted labour, and nothing on screen would say which.
    founder_monthly_pay: float = Field(default=0.0, ge=0)
    discount_rate_pct: float = Field(default=0.0, ge=0.0, le=0.75)
    prepaid_discount_pct: float = Field(default=0.0, ge=0.0, le=0.50)
    gst_rate_pct: float = Field(default=0.0, ge=0.0, le=0.50)
    price_includes_gst: bool = True
    return_rate: ParameterValue  # decimal e.g. 0.22 = 22%
    forward_shipping_cost: float = Field(default=6.5, ge=0)
    reverse_shipping_cost: float = Field(default=6.5, ge=0)
    fixed_monthly_bills: ParameterValue
    payment_gateway_fee_pct: float = Field(default=0.029, ge=0, le=0.5)
    marketplace_take_rate_pct: float = Field(default=0.0, ge=0, le=0.6)

    # Share of customers who arrived through a paid ad. The rest - marketplace search,
    # word of mouth, repeat visits - cost nothing to acquire, so they carry no CAC.
    # Defaults to 1.0, which is the original "every order is a paid order" behaviour.
    paid_traffic_share: float = Field(default=1.0, ge=0, le=1.0)

    # Which figures the app supplied because nobody told it otherwise. The forecast is
    # only as good as these, so the UI is expected to say which ones are guesses.
    assumed_fields: List[str] = Field(default_factory=list)
    assumptions_ledger: List[AssumptionEntry] = Field(default_factory=list)

    # Share of a returned unit's product cost recovered by reselling it. Two rates, because
    # a parcel refused at the door comes back sealed while a customer return has been
    # opened. Both default to 0: returned stock is written off unless told otherwise.
    restock_recovery_prepaid: float = Field(default=0.0, ge=0, le=1.0)
    restock_recovery_rto: float = Field(default=0.0, ge=0, le=1.0)

    # Share of orders placed by a customer already acquired, so no CAC is paid again.
    # Defaults to 0: with nothing known about retention, every order pays full freight.
    repeat_order_share: float = Field(default=0.0, ge=0, le=0.95)

    # Payment & India RTO Mechanics
    cod_ratio: float = Field(default=0.0, ge=0, le=1.0)
    cod_rto_rate: float = Field(default=0.28, ge=0, le=1.0)
    cod_handling_fee: float = Field(default=0.0, ge=0)

    # Capital & Startup
    starting_cash: float = Field(default=30000.0, ge=0)
    startup_costs: StartupCosts = Field(default_factory=StartupCosts)
    working_capital: WorkingCapitalConfig = Field(default_factory=WorkingCapitalConfig)

    # Qualitative flags gathered from Dynamic Questionnaire
    # Roughly how many customers exist to be won, as the founder sees it. Nothing in a
    # single-month P&L constrains demand, so this does not change the forecast - it is
    # what lets the app notice that the month it just modelled would eat the entire
    # market inside a year.
    market_size_estimate: Optional[float] = None
    qualitative_risk_flags: List[str] = Field(default_factory=list)
    questionnaire_answers: Dict[str, Any] = Field(default_factory=dict)
    version: str = "v1.0"


class RealityCheckAlert(BaseModel):
    alert_id: str
    severity: Literal["CRITICAL_CONTRADICTION", "OPERATIONAL_FRICTION", "PLAUSIBILITY_WARNING", "INFO"]
    title: str
    message: str
    your_value: Optional[str] = None
    market_average: Optional[str] = None
    recommended_action_label: Optional[str] = None
    suggested_field: Optional[str] = None
    suggested_value: Optional[float] = None
    citation: Optional[str] = None


class ScenarioMetrics(BaseModel):
    scenario_name: str
    subtitle: str
    visitors: int
    orders_placed: int
    packing_cap_monthly: int
    orders_shipped: int
    unfulfilled_orders: int
    # Orders billed at full CAC, and the rest that came from customers already paid for.
    new_customer_orders: int = 0
    repeat_orders: int = 0
    wasted_ad_spend: float
    gross_sales: float
    discounts_total: float = 0.0
    gst_collected: float = 0.0
    net_revenue_ex_gst: float = 0.0
    money_lost_to_returns: float
    unit_landed_cost: float = 0.0
    # Product cost of returned stock that went back on the shelf instead of being
    # written off. Already netted out of product_costs below.
    returned_stock_recovered: float = 0.0
    card_and_platform_fees: float
    actual_sales_kept: float
    ad_spend: float
    product_costs: float
    forward_shipping_total: float
    return_handling_total: float
    cod_rto_loss_total: float
    monthly_bills: float
    total_monthly_expenses: float
    net_monthly_profit: float
    profit_per_order: float
    unit_contribution: float = 0.0
    breakeven_orders: int
    # The runway headline is cash minus launch costs, divided by the monthly burn. All
    # three were invisible, so a founder could not tell why 8.5 months was shown as 6.
    starting_cash: float = 0.0
    startup_costs_total: float = 0.0
    available_cash: float = 0.0
    startup_payback_months: Optional[float] = None
    cash_runway_months: float
    bottleneck_hit: bool
    is_profitable: bool


class SensitivityLever(BaseModel):
    id: str
    label: str
    description: str
    extra_monthly_cash: float
    profit_boost_pct: float
    current_value_display: str
    improved_value_display: str


class ValidationExperiment(BaseModel):
    priority: int
    title: str
    badge: str
    assumption_tested: str
    method: str
    test_cost: float
    expected_monthly_savings: float
    pass_fail_threshold: str
    time_to_payback: str


class ObservationDeltaRow(BaseModel):
    metric: str
    original_forecast: str
    actual_results: str
    difference: str
    monthly_savings: str
    status: Literal["better", "worse", "neutral"]
    why_it_happened: str


class SimpleFindingsSummary(BaseModel):
    business_state_label: str
    profit_forecast_summary: str
    cash_leaks_summary: str
    what_to_fix_summary: str
    improvement_suggestions: List[str]
    next_action_steps: List[str]


class BreakevenPath(BaseModel):
    """What it would actually take to stop losing money, solved by the engine."""

    is_profitable: bool
    monthly_gap: float = 0.0
    # Price on its own
    price_only_breakeven: Optional[float] = None
    price_only_pct: Optional[float] = None
    price_only_viable: bool = False
    # Growing the top line can make a loss-making store worse
    growth_delta: float = 0.0
    growth_is_harmful: bool = False
    # Best single thing, and whether it is enough on its own
    best_single_label: str = ""
    best_single_recovers: float = 0.0
    best_single_remaining_gap: float = 0.0
    # A combination that does reach break-even
    combo_steps: List[str] = Field(default_factory=list)
    combo_net: float = 0.0
    combo_recovers: float = 0.0
    combo_price_breakeven: Optional[float] = None
    combo_price_pct: Optional[float] = None


class MonthlyProjectionRow(BaseModel):
    """Single month in a 12-month accrual P&L and cash-flow schedule."""

    month: int
    label: str
    ramp_factor: float = 1.0
    visitors: int
    orders_placed: int
    orders_shipped: int
    unfulfilled_orders: int
    stockout_unfulfilled_orders: int = 0
    delivered_orders: int
    new_customer_orders: int
    repeat_orders: int
    repeat_order_share_effective: float = 0.0
    gross_mrp_sales: float
    discounts_total: float
    returns_and_rto_revenue_loss: float
    gst_output_collected: float
    net_revenue_ex_gst: float
    landed_cogs_sold: float
    returned_stock_recovered: float
    gross_profit: float
    ad_spend: float
    fulfillment_and_rto_logistics: float
    channel_and_gateway_fees: float
    fixed_bills: float
    total_operating_expenses: float
    ebitda_net_profit: float
    opening_inventory_units: int
    units_purchased: int
    ending_inventory_units: int
    ending_inventory_value: float
    accounts_receivable: float
    accounts_payable: float
    gst_payable: float
    working_capital_balance: float
    opening_cash: float
    cash_collections_inflow: float
    inventory_cash_outflow: float
    capex_setup_outflow: float
    operating_cash_outflow: float
    gst_cash_outflow: float
    net_cash_flow: float
    ending_cash: float


class ScenarioProjection12M(BaseModel):
    """12-month P&L, cash flow, peak funding, and runway summary for one scenario."""

    scenario_key: Literal["baseline", "market_average", "stressed"]
    scenario_name: str
    mode: BusinessMode
    months: List[MonthlyProjectionRow]
    total_12m_gross_sales: float
    total_12m_discounts: float
    total_12m_gst: float
    total_12m_net_revenue: float
    total_12m_cogs: float
    total_12m_net_profit: float
    total_12m_cash_flow: float
    ending_cash_month_12: float
    peak_funding_need: float
    lowest_cash_balance: float
    lowest_cash_month: int
    cash_runway_months: float
    breakeven_month: Optional[int] = None
    cash_positive_month: Optional[int] = None
    ending_working_capital: float


class SimulationResponse(BaseModel):
    twin: BusinessDigitalTwin
    baseline: ScenarioMetrics
    market_average: ScenarioMetrics
    stressed: ScenarioMetrics
    reality_checks: List[RealityCheckAlert]
    sensitivity_levers: List[SensitivityLever]
    recommended_experiment: ValidationExperiment
    secondary_experiments: List[ValidationExperiment] = Field(default_factory=list)
    headline_takeaway: str
    impact_multiplier: float
    plain_summary: Optional[SimpleFindingsSummary] = None
    # The category's own benchmark figures, so a founder's number can be shown beside
    # the average it was compared against. Already loaded to build market_average.
    category_benchmark: Dict[str, Any] = Field(default_factory=dict)
    breakeven_path: Optional[BreakevenPath] = None
    projections_12m: Dict[str, ScenarioProjection12M] = Field(default_factory=dict)


class ObservationInput(BaseModel):
    actual_orders_shipped: Optional[int] = None
    actual_visitors: Optional[int] = None
    actual_cac: Optional[float] = None
    actual_return_rate: Optional[float] = None
    actual_aov: Optional[float] = None
    actual_fixed_bills: Optional[float] = None
    note: str = "After Sizing Quiz / 14-day store sync"


class ObservationResponse(BaseModel):
    previous_version: str
    new_version: str
    updated_simulation: SimulationResponse
    delta_rows: List[ObservationDeltaRow]
    summary_cards: Dict[str, Any]


# --- Chat-First Dynamic Questionnaire Schemas ---

class OptionItem(BaseModel):
    id: str
    label: str
    description: Optional[str] = None
    is_not_sure: bool = False


class InteractivePromptCard(BaseModel):
    question_id: str
    stage: int
    stage_title: str
    prompt: str
    selection_type: Literal["single_choice", "multi_choice", "range_pills", "numeric"]
    options: List[OptionItem]
    # For selection_type "numeric": the founder types a figure instead of picking a band,
    # so a stated ₹600 stays ₹600 rather than becoming the midpoint of ₹500-₹1,000.
    # `options` may still carry a single is_not_sure entry as an explicit opt-out.
    numeric_unit: Optional[str] = None  # "currency", "percent" or "count"
    numeric_min: Optional[float] = None
    numeric_max: Optional[float] = None
    numeric_step: Optional[float] = None
    numeric_placeholder: Optional[str] = None
    is_follow_up: bool = False
    parent_question_id: Optional[str] = None
    trigger_option_id: Optional[str] = None
    order: int = 0


class InferredAnswer(BaseModel):
    """Something the app worked out for itself, shown back so it can be challenged."""

    question_id: str
    prompt: str
    label: str  # the chosen option's wording, or the figure, as a founder would read it
    # Worked out on this turn rather than an earlier one. The chat shows only these, so a
    # founder sees each guess once, as it is made, instead of the whole list repeated
    # above every question they are asked.
    new_this_turn: bool = False


class ChatMessageInput(BaseModel):
    message: str = ""
    selected_question_id: Optional[str] = None
    selected_option_ids: List[str] = Field(default_factory=list)
    answers: Dict[str, Any] = Field(default_factory=dict)
    # How each answer arrived: "selected" when the founder chose or typed it,
    # "inferred" when the app worked it out from their words. An answer missing from
    # this map is treated as selected, so saved conversations keep their answers.
    answer_sources: Dict[str, str] = Field(default_factory=dict)
    # Ask this question again, discarding whatever is currently recorded for it.
    revisit_question_id: Optional[str] = None
    current_twin: Optional[BusinessDigitalTwin] = None
    mode_override: Optional[BusinessMode] = None
    already_unlocked: bool = False


class ChatIntakeResponse(BaseModel):
    assistant_message: str
    route_taken: Literal["path_a_direct_metrics", "path_b_guided_chips", "ready_to_simulate"]
    recommended_mode: BusinessMode
    extracted_slots_summary: List[str]
    next_card: Optional[InteractivePromptCard] = None
    answers: Dict[str, Any]
    answer_sources: Dict[str, str] = Field(default_factory=dict)
    # Everything currently answered by inference rather than by the founder. The UI
    # shows these so a wrong guess can be seen and corrected instead of silently
    # shaping the whole forecast.
    inferred_answers: List[InferredAnswer] = Field(default_factory=list)
    twin: BusinessDigitalTwin
    progress_pct: int
    # A bare percentage tells a founder nothing about what is left. The counts
    # do, and the tracker already works them out to compute the percentage.
    answered_count: int = 0
    total_questions: int = 0
    total_stages: int = 0
    ready_for_forecast: bool
    has_enough_context: bool = False
    missing_context_hints: List[str] = Field(default_factory=list)
    is_post_unlock_qa: bool = False


class ChatSessionRecord(BaseModel):
    session_id: str
    title: str
    updated_at: str
    messages: List[Dict[str, Any]]
    answers: Dict[str, Any] = Field(default_factory=dict)
    # Kept alongside the answers so a reopened conversation still knows which of them
    # the founder chose and which the app guessed.
    answer_sources: Dict[str, str] = Field(default_factory=dict)
    twin: Optional[BusinessDigitalTwin] = None
    is_forecast_unlocked: bool = False
    has_enough_context: bool = False
    progress: int = 0
    # Owner of this saved conversation. None means "written before accounts
    # existed" -- those records are orphaned and are served to nobody. The API
    # always stamps this from the authenticated session, never from the payload.
    user_id: Optional[str] = None


class ChatSessionSummary(BaseModel):
    """History list entry: enough to show and reopen, without the full transcript."""

    session_id: str
    title: str
    updated_at: str
    is_forecast_unlocked: bool = False
    progress: int = 0
    message_count: int = 0


# --- Accounts ------------------------------------------------------------


class User(BaseModel):
    """A VentureSim account. ``password_hash`` never leaves the server."""

    id: str
    email: str
    password_hash: str
    email_verified: bool = False
    # Admin is a property of the account, checked against the session. It
    # defaults false, so a record written before this existed stays a founder.
    is_admin: bool = False
    created_at: str
    updated_at: str


class UserPublic(BaseModel):
    """The only shape of a user the API ever returns."""

    id: str
    email: str
    email_verified: bool
    is_admin: bool = False
    # Derived from configuration on every response, never stored: an owner may
    # grant admin, a granted admin may only edit the questionnaire.
    is_owner: bool = False
    created_at: str


class SignupRequest(BaseModel):
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class VerifyEmailRequest(BaseModel):
    token: str


class ResendVerificationRequest(BaseModel):
    email: str
