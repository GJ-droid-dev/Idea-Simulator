"""Declarative catalog of Stages 1-5 and dynamic follow-up questions from Dynamic Questionnaire Design.docx."""

from __future__ import annotations

from typing import Dict, List
from app.models.schemas import InteractivePromptCard, OptionItem


QUESTION_CATALOG: Dict[str, InteractivePromptCard] = {
    # --- STAGE 1: Understanding the Idea ---
    "s1_business_type": InteractivePromptCard(
        question_id="s1_business_type",
        stage=1,
        stage_title="Understanding the Idea",
        prompt="What type of e-commerce business are you planning or running?",
        selection_type="single_choice",
        options=[
            OptionItem(id="direct_selling", label="Direct online selling of products"),
            OptionItem(id="marketplace", label="Marketplace connecting buyers and sellers"),
            OptionItem(id="subscription", label="Subscription-based e-commerce"),
            OptionItem(id="digital_products", label="Digital products / downloads"),
            OptionItem(id="online_services", label="Online services platform"),
            OptionItem(id="social_commerce", label="Social commerce / community-driven selling"),
            OptionItem(id="not_sure", label="Other / Not sure yet", is_not_sure=True),
        ],
    ),
    "s1_category": InteractivePromptCard(
        question_id="s1_category",
        stage=1,
        stage_title="Understanding the Idea",
        prompt="Which product or service category does it belong to?",
        selection_type="multi_choice",
        options=[
            OptionItem(id="Apparel", label="Fashion, apparel & accessories"),
            OptionItem(id="Beauty", label="Beauty & personal care"),
            OptionItem(id="Food", label="Food, grocery & beverages"),
            OptionItem(id="Electronics", label="Electronics & gadgets"),
            OptionItem(id="Home", label="Home décor & furniture"),
            OptionItem(id="Health", label="Health & wellness"),
            OptionItem(id="Pet", label="Pet products"),
            OptionItem(id="Handicrafts", label="Handicrafts & handmade"),
            OptionItem(id="Digital", label="Digital products"),
            OptionItem(id="Other", label="Other / Not sure yet", is_not_sure=True),
        ],
    ),
    "s1_stage": InteractivePromptCard(
        question_id="s1_stage",
        stage=1,
        stage_title="Understanding the Idea",
        prompt="First, where are you in your journey—exploring a new idea or running an existing business?",
        selection_type="single_choice",
        options=[
            OptionItem(id="just_idea", label="Just an idea"),
            OptionItem(id="researching", label="Researching the opportunity"),
            OptionItem(id="concept_defined", label="Concept defined"),
            OptionItem(id="prototype", label="Prototype / sample developed"),
            OptionItem(id="website_ready", label="Website / app developed"),
            OptionItem(id="already_selling", label="Already selling"),
            OptionItem(id="existing_expanding", label="Existing business expanding online"),
        ],
    ),
    "s1_geography": InteractivePromptCard(
        question_id="s1_geography",
        stage=1,
        stage_title="Understanding the Idea",
        prompt="What is the primary geography you want to serve?",
        selection_type="single_choice",
        options=[
            OptionItem(id="local_india", label="My city / local market"),
            OptionItem(id="multi_city_india", label="Multiple cities in India"),
            OptionItem(id="pan_india", label="Pan-India"),
            OptionItem(id="international", label="International markets"),
            OptionItem(id="global", label="Global market"),
        ],
    ),
    "s1_channel": InteractivePromptCard(
        question_id="s1_channel",
        stage=1,
        stage_title="Understanding the Idea",
        prompt="How do you intend to sell your products?",
        selection_type="single_choice",
        options=[
            OptionItem(id="own_website", label="Own website (D2C)"),
            OptionItem(id="existing_platforms", label="Existing platforms (Amazon, Flipkart, etc.)"),
            OptionItem(id="social_media", label="Instagram / WhatsApp"),
            OptionItem(id="omnichannel", label="Multiple channels / Omnichannel"),
            OptionItem(id="not_sure", label="Not decided yet", is_not_sure=True),
        ],
    ),
    # Stage 1 Dynamic Follow-ups
    "s1_fu_marketplace": InteractivePromptCard(
        question_id="s1_fu_marketplace",
        stage=1,
        stage_title="Marketplace Follow-Up",
        prompt="For your marketplace: who owns inventory and handles delivery?",
        selection_type="single_choice",
        is_follow_up=True,
        parent_question_id="s1_business_type",
        options=[
            OptionItem(id="seller_ships", label="Sellers hold inventory & ship directly"),
            OptionItem(id="platform_ships", label="Sellers hold inventory, we handle delivery"),
            OptionItem(id="hybrid_warehouse", label="We warehouse & fulfill for top sellers"),
            OptionItem(id="not_sure", label="Not sure yet", is_not_sure=True),
        ],
    ),
    "s1_fu_subscription": InteractivePromptCard(
        question_id="s1_fu_subscription",
        stage=1,
        stage_title="Subscription Follow-Up",
        prompt="How often will subscribers be billed?",
        selection_type="single_choice",
        is_follow_up=True,
        parent_question_id="s1_business_type",
        options=[
            OptionItem(id="monthly", label="Monthly replenishment"),
            OptionItem(id="quarterly", label="Quarterly box"),
            OptionItem(id="annual", label="Annual membership"),
            OptionItem(id="not_sure", label="Not sure yet", is_not_sure=True),
        ],
    ),
    "s1_fu_direct": InteractivePromptCard(
        question_id="s1_fu_direct",
        stage=1,
        stage_title="Direct Selling Follow-Up",
        prompt="How will you source your products?",
        selection_type="single_choice",
        is_follow_up=True,
        parent_question_id="s1_business_type",
        options=[
            OptionItem(id="own_mfg", label="Own manufacturing / in-house"),
            OptionItem(id="third_party", label="Third-party contract manufacturing"),
            OptionItem(id="reselling", label="Wholesale reselling / dropshipping"),
            OptionItem(id="not_sure", label="Not sure yet", is_not_sure=True),
        ],
    ),
    # --- STAGE 2: Market Opportunity ---
    "s2_evidence": InteractivePromptCard(
        question_id="s2_evidence",
        stage=2,
        stage_title="Market Opportunity",
        prompt="What evidence do you have so far that customers want this?",
        selection_type="single_choice",
        options=[
            OptionItem(id="actual_sales", label="Actual sales"),
            OptionItem(id="pre_orders", label="Pre-orders / purchase commitments"),
            OptionItem(id="customer_discussions", label="Discussions / surveys with potential customers"),
            OptionItem(id="competitor_proof", label="Competitor sales / market reports"),
            OptionItem(id="personal_exp", label="Personal experience only"),
            OptionItem(id="no_evidence", label="No evidence yet", is_not_sure=True),
        ],
    ),
    "s2_market_size": InteractivePromptCard(
        question_id="s2_market_size",
        stage=2,
        stage_title="Market Opportunity",
        prompt="How large do you think the potential customer market is?",
        selection_type="range_pills",
        options=[
            OptionItem(id="niche_10k", label="Very niche (< 10,000 customers)"),
            OptionItem(id="small_100k", label="Small (10K – 1 Lakh / 100K)"),
            OptionItem(id="medium_1m", label="Medium (1 – 10 Lakh / 1M)"),
            OptionItem(id="large_10m", label="Large (10 Lakh – 1 Crore / 10M)"),
            OptionItem(id="very_large", label="Very large (> 1 Crore / 10M+)"),
            OptionItem(id="not_sure", label="Not sure yet", is_not_sure=True),
        ],
    ),
    # --- STAGE 3: Customer Validation ---
    "s3_customer_understanding": InteractivePromptCard(
        question_id="s3_customer_understanding",
        stage=3,
        stage_title="Customer Validation",
        prompt="How closely have you validated this with target customers?",
        selection_type="single_choice",
        options=[
            OptionItem(id="actual_data", label="I have actual customer purchase data"),
            OptionItem(id="interviews_6_20", label="Spoken to 6–20+ potential customers"),
            OptionItem(id="spoken_1_5", label="Spoken to 1–5 potential customers"),
            OptionItem(id="target_myself", label="I am part of the target group myself"),
            OptionItem(id="no_interaction", label="Haven't interacted with customers yet", is_not_sure=True),
        ],
    ),
    "s3_frequency": InteractivePromptCard(
        question_id="s3_frequency",
        stage=3,
        stage_title="Customer Validation",
        prompt="How frequently do you expect a customer to buy?",
        selection_type="single_choice",
        options=[
            OptionItem(id="monthly", label="Monthly / Multiple times a month"),
            OptionItem(id="quarterly", label="Every 3–6 months"),
            OptionItem(id="yearly", label="Once a year"),
            OptionItem(id="one_time", label="One-time purchase"),
            OptionItem(id="not_sure", label="Not sure yet", is_not_sure=True),
        ],
    ),
    # --- STAGE 4: Value Proposition & Competition ---
    "s4_differentiation": InteractivePromptCard(
        question_id="s4_differentiation",
        stage=4,
        stage_title="Value Proposition & Competition",
        prompt="What makes your offering stand out from existing alternatives?",
        selection_type="single_choice",
        options=[
            OptionItem(id="better_quality", label="Better quality / formulation"),
            OptionItem(id="niche_segment", label="Niche / underserved customer segment"),
            OptionItem(id="lower_price", label="Lower price"),
            OptionItem(id="personalization", label="Better personalization / experience"),
            OptionItem(id="faster_delivery", label="Faster / more reliable delivery"),
            OptionItem(id="tech_innovation", label="Technology-led innovation"),
            OptionItem(id="no_diff", label="No clear differentiation yet", is_not_sure=True),
        ],
    ),
    "s4_market_crowding": InteractivePromptCard(
        question_id="s4_market_crowding",
        stage=4,
        stage_title="Value Proposition & Competition",
        prompt="How crowded is your target market right now?",
        selection_type="single_choice",
        options=[
            OptionItem(id="saturated", label="Highly saturated — many established players"),
            OptionItem(id="fragmented", label="Competitive but fragmented"),
            OptionItem(id="few_dominant", label="A few dominant players"),
            OptionItem(id="emerging", label="Emerging market with limited competition"),
            OptionItem(id="not_sure", label="Not sure yet", is_not_sure=True),
        ],
    ),
    # --- STAGE 5: Business & Revenue Model ---
    "s5_aov_range_inr": InteractivePromptCard(
        question_id="s5_aov_range_inr",
        stage=5,
        stage_title="Business & Revenue Model",
        prompt="What is your expected Average Order Value (AOV)?",
        selection_type="range_pills",
        options=[
            OptionItem(id="under_500", label="Below ₹500"),
            OptionItem(id="500_1000", label="₹500 – ₹1,000"),
            OptionItem(id="1000_2500", label="₹1,000 – ₹2,500"),
            OptionItem(id="2500_5000", label="₹2,500 – ₹5,000"),
            OptionItem(id="above_5000", label="Above ₹5,000"),
            OptionItem(id="not_sure", label="Not sure yet (use industry avg)", is_not_sure=True),
        ],
    ),
    "s5_aov_range_usd": InteractivePromptCard(
        question_id="s5_aov_range_usd",
        stage=5,
        stage_title="Business & Revenue Model",
        prompt="What is your expected Average Order Value (AOV)?",
        selection_type="range_pills",
        options=[
            OptionItem(id="under_30", label="Below $30"),
            OptionItem(id="30_60", label="$30 – $60"),
            OptionItem(id="60_100", label="$60 – $100"),
            OptionItem(id="100_200", label="$100 – $200"),
            OptionItem(id="above_200", label="Above $200"),
            OptionItem(id="not_sure", label="Not sure yet (use industry avg)", is_not_sure=True),
        ],
    ),
    "s5_margin_range": InteractivePromptCard(
        question_id="s5_margin_range",
        stage=5,
        stage_title="Business & Revenue Model",
        prompt="What gross profit margin do you expect (before ads & shipping)?",
        selection_type="range_pills",
        options=[
            OptionItem(id="under_20", label="Below 20%"),
            OptionItem(id="20_35", label="20% – 35%"),
            OptionItem(id="35_55", label="35% – 55%"),
            OptionItem(id="55_75", label="55% – 75%"),
            OptionItem(id="above_75", label="Above 75%"),
            OptionItem(id="not_sure", label="Not sure yet (use industry avg)", is_not_sure=True),
        ],
    ),
    # --- Figures the forecast used to invent ---
    # Each of these was a hardcoded default: the typical order value came from the
    # category benchmark, opening cash was assumed at ₹5,00,000, launch costs at
    # ₹1,20,000, and every order was charged for advertising. A founder was shown a
    # runway built on three numbers they had never been asked for.
    "s5_exact_aov": InteractivePromptCard(
        question_id="s5_exact_aov",
        stage=5,
        stage_title="Business & Revenue Model",
        prompt="What does a customer pay for one typical order? The price on the label - GST included, before any discount.",
        selection_type="numeric",
        numeric_unit="currency",
        numeric_min=1,
        numeric_placeholder="e.g. 600",
        options=[
            OptionItem(id="not_sure", label="Not sure yet (use industry avg)", is_not_sure=True),
        ],
        order=95,
    ),
    "s5_landed_unit_cost": InteractivePromptCard(
        question_id="s5_landed_unit_cost",
        stage=5,
        stage_title="Business & Revenue Model",
        prompt="What is your landed cost per unit (product + inbound freight + packaging), if you know it?",
        selection_type="numeric",
        numeric_unit="currency",
        numeric_min=0,
        numeric_placeholder="e.g. 240",
        options=[
            OptionItem(id="not_sure", label="Not sure yet (derive from margin)", is_not_sure=True),
        ],
        order=102,
    ),
    "s5_discount_rate": InteractivePromptCard(
        question_id="s5_discount_rate",
        stage=5,
        stage_title="Business & Revenue Model",
        prompt="Do you plan to offer regular discounts or promo codes off the shelf price?",
        selection_type="range_pills",
        options=[
            OptionItem(id="no_discount", label="No discounts (0%)"),
            OptionItem(id="disc_5", label="Small promo (~5%)"),
            OptionItem(id="disc_10", label="Moderate (~10%)"),
            OptionItem(id="disc_20", label="Heavy promos (~20%)"),
            OptionItem(id="not_sure", label="Not sure yet", is_not_sure=True),
        ],
        order=104,
    ),
    # Nothing asked this, anywhere, at any stage. A business run from home reports a
    # profit while the founder works unpaid, and the figure looks like earnings when
    # it is really earnings plus their uncosted labour. Asking makes the choice
    # explicit instead of silent: 0 is a perfectly good answer, and the confirm
    # screen says so rather than leaving the reader to assume a wage is in there.
    #
    # It folds into fixed_monthly_bills rather than becoming a cost of its own, so
    # the engine needs no new term and there is one number on screen to edit. The
    # bills question above is worded to exclude it so the two cannot be counted twice.
    "s6_founder_pay": InteractivePromptCard(
        question_id="s6_founder_pay",
        stage=6,
        stage_title="Your Real Numbers",
        prompt="How much do you pay yourself each month out of this business?",
        selection_type="numeric",
        numeric_unit="currency",
        numeric_min=0,
        numeric_placeholder="e.g. 25000, or 0 if you take nothing yet",
        options=[OptionItem(id="not_sure", label="Not sure", is_not_sure=True)],
    ),
    "s6_starting_capital": InteractivePromptCard(
        question_id="s6_starting_capital",
        stage=6,
        stage_title="Money You're Starting With",
        prompt="How much money do you have available for this business right now?",
        selection_type="numeric",
        numeric_unit="currency",
        numeric_min=0,
        numeric_placeholder="e.g. 200000",
        options=[
            OptionItem(id="not_sure", label="Not sure yet", is_not_sure=True),
        ],
        order=60,
    ),
    "s6_launch_spend": InteractivePromptCard(
        question_id="s6_launch_spend",
        stage=6,
        stage_title="Money You're Starting With",
        prompt="How much of that goes on one-off setup before you sell anything — stock, photos, packaging, listing fees?",
        selection_type="numeric",
        numeric_unit="currency",
        numeric_min=0,
        numeric_placeholder="e.g. 50000",
        options=[
            OptionItem(id="not_sure", label="Not sure yet (use a category estimate)", is_not_sure=True),
        ],
        order=140,
    ),
    "s6_paid_traffic_share": InteractivePromptCard(
        question_id="s6_paid_traffic_share",
        stage=6,
        stage_title="Money You're Starting With",
        prompt="How do customers find you? Paid ads cost money per customer; marketplace search and word of mouth don't.",
        selection_type="range_pills",
        options=[
            OptionItem(
                id="no_ads",
                label="No paid ads at all",
                description="Marketplace search, word of mouth, social posts",
            ),
            OptionItem(id="mostly_organic", label="A little paid", description="About a quarter"),
            OptionItem(id="half_half", label="Half and half"),
            OptionItem(id="mostly_paid", label="Mostly paid", description="About three quarters"),
            OptionItem(id="all_paid", label="Everything comes from ads"),
            OptionItem(id="not_sure", label="Not sure yet (use industry avg)", is_not_sure=True),
        ],
        order=62,
    ),
    # ---- Numbers a running store already has -------------------------------
    # The engine needs eighteen figures and asked for four, filling the rest from
    # category averages. For a founder with no shop yet that is right: an average
    # is the best anyone can do. For a founder already selling it is not - they
    # know their own returns, their own rent, their own ad spend - and the stage
    # question has already told us which of the two we are talking to. So these
    # fire only for someone already trading, and each one replaces a guess.
    "s2_actual_orders": InteractivePromptCard(
        question_id="s2_actual_orders",
        stage=2,
        stage_title="Your Real Numbers",
        prompt="Roughly how many orders do you get in a month right now?",
        selection_type="numeric",
        numeric_unit="orders",
        numeric_min=0,
        numeric_placeholder="e.g. 300",
        is_follow_up=True,
        parent_question_id="s1_stage",
        options=[OptionItem(id="not_sure", label="Not sure", is_not_sure=True)],
    ),
    "s2_actual_returns": InteractivePromptCard(
        question_id="s2_actual_returns",
        stage=2,
        stage_title="Your Real Numbers",
        # Asked of everyone. This used to be a follow-up of "already selling", so a
        # launch plan silently took the category benchmark - 14% for home decor,
        # ruinous for anything made to order. The wording has to carry both
        # readings now: the same card goes to a shop with a year of data and to
        # an idea with none.
        prompt="Out of every 100 orders, how many come back to you - refused at the door, or returned after delivery?",
        selection_type="single_choice",
        options=[
            OptionItem(id="under_5", label="Under 5", description="Almost nothing comes back"),
            OptionItem(id="5_10", label="About 5 to 10"),
            OptionItem(id="10_20", label="About 10 to 20"),
            OptionItem(id="20_35", label="About 20 to 35"),
            OptionItem(id="above_35", label="More than 35"),
            OptionItem(id="not_sure", label="Not sure", is_not_sure=True),
        ],
    ),
    "s2_actual_marketing": InteractivePromptCard(
        question_id="s2_actual_marketing",
        stage=2,
        stage_title="Your Real Numbers",
        prompt="How much do you spend on ads in a month?",
        selection_type="numeric",
        numeric_unit="currency",
        numeric_min=0,
        numeric_placeholder="e.g. 50000",
        is_follow_up=True,
        parent_question_id="s1_stage",
        options=[OptionItem(id="not_sure", label="Not sure", is_not_sure=True)],
    ),
    "s6_monthly_bills": InteractivePromptCard(
        question_id="s6_monthly_bills",
        stage=6,
        stage_title="Your Real Numbers",
        # Asked of everyone. A launch plan was handed an assumed 48,000 and never
        # asked, so a founder who knows they will pay two people 10,000 each had
        # nowhere to say so - and that figure decides whether month 1 is a profit
        # or a loss.
        prompt="What will you pay every month whether you sell anything or not? Rent, other people's salaries, electricity, software, accounting - but not your own pay, which is the next question.",
        selection_type="numeric",
        numeric_unit="currency",
        numeric_min=0,
        numeric_placeholder="e.g. 30000",
        options=[OptionItem(id="not_sure", label="Not sure", is_not_sure=True)],
    ),
    # Cash on delivery decides more of an Indian month than almost anything else -
    # at the hard-coded 40% it was destroying 36 of 324 orders in a worked example -
    # and it was never once put to the founder.
    "s1_cod_share": InteractivePromptCard(
        question_id="s1_cod_share",
        stage=1,
        stage_title="How People Pay You",
        prompt="Out of every 100 orders, how many are cash on delivery?",
        selection_type="single_choice",
        is_follow_up=True,
        parent_question_id="s1_geography",
        options=[
            OptionItem(id="mostly_prepaid", label="Hardly any", description="Almost everyone pays upfront"),
            OptionItem(id="half_half", label="About half"),
            OptionItem(id="mostly_cod", label="Most of them"),
            OptionItem(id="all_cod", label="Nearly all of them"),
            OptionItem(id="not_sure", label="Not sure", is_not_sure=True),
        ],
    ),
    "s5_packing_capacity": InteractivePromptCard(
        question_id="s5_packing_capacity",
        stage=5,
        stage_title="What You Can Pack",
        prompt="On a normal day, how many orders can you pack and send out?",
        selection_type="single_choice",
        options=[
            OptionItem(id="under_10", label="Under 10", description="It is just me"),
            OptionItem(id="10_25", label="10 to 25"),
            OptionItem(id="25_50", label="25 to 50"),
            OptionItem(id="50_100", label="50 to 100"),
            OptionItem(id="above_100", label="More than 100", description="We have a warehouse"),
            OptionItem(id="not_sure", label="Not sure", is_not_sure=True),
        ],
    ),
}

# Questions this app used to ask and no longer should.
#
# Dropping a card from QUESTION_CATALOG is not enough: the store only ever *adds*
# what the catalog has gained, so an environment that has booted once keeps asking
# a question forever after it is deleted here. These ids are removed from the store
# on load and remembered, so reconciling cannot bring them back.
#
# s5_gst_rate: the slab follows from what is being sold and what it costs, and
# default_gst_rate_india() has always known it. Asking a founder to classify their
# own product against a tax schedule is work we can do for them - and work most of
# them will get wrong.
RETIRED_QUESTION_IDS: set[str] = {"s5_gst_rate"}

# Questions that used to be follow-ups and are now asked of everyone.
#
# The same trap as RETIRED_QUESTION_IDS, from the other side: the store keeps
# every existing card exactly as written, so flipping is_follow_up here reaches a
# fresh environment and nothing else. Any environment that has booted once would
# go on gating these behind "already selling" forever.
PROMOTED_TO_ROOT: set[str] = {"s2_actual_returns", "s6_monthly_bills"}


# The category key is a benchmark lookup ("Home"), not a phrase anybody writes.
# Printed raw it reached founders as "real Home stores pay..." and "normal Home
# ranges". These are the names to use wherever a person reads one: shorter than
# the question's own option labels, because they have to sit inside a sentence.
#
# client/src/utils/categoryLabel.js holds the same names for the screens it
# draws. test_category_names_match_the_catalog.py keeps the two in step.
CATEGORY_DISPLAY_NAMES: Dict[str, str] = {
    "Apparel": "fashion & apparel",
    "Beauty": "beauty & personal care",
    "Food": "food & grocery",
    "Electronics": "electronics & gadgets",
    "Home": "home decor & furniture",
    "Health": "health & wellness",
    "Pet": "pet products",
    "Handicrafts": "handmade & handicrafts",
    "Digital": "digital products",
    "Other": "general retail",
    "General": "general retail",
}


def category_label(key: str) -> str:
    """The name of a category as a reader should see it, mid-sentence."""
    return CATEGORY_DISPLAY_NAMES.get(key) or str(key or "general retail").lower()



# Ordered core questions to surface selectively when not yet covered by user text
CORE_SEQUENCE: List[str] = [
    "s1_stage",
    "s1_category",
    "s1_geography",
    "s1_business_type",
    "s1_channel",
    "s2_evidence",
    "s3_customer_understanding",
    "s4_differentiation",
    "s5_aov_range",  # dynamically resolves to _inr or _usd
    "s5_margin_range",
    "s5_packing_capacity",
    "s2_actual_returns",
    # Asked, not assumed. Opening cash is the founder's own fact and nothing can derive
    # it. Setup cost used to be asked too, and is now worked out from what they sell, how
    # they sell it and what a customer costs - a better figure than the round number that
    # question invited, and one less thing to answer. It stays editable on Our
    # Understanding, where the four lines behind it are shown.
    "s6_paid_traffic_share",
    "s6_monthly_bills",
    "s6_founder_pay",
    "s6_starting_capital",
]
