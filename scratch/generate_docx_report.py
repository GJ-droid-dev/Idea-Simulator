import docx
import os
import sys
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=120, bottom=120, left=180, right=180):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)

def add_callout(doc, text, title="KEY TAKEAWAY", border_color="1B365D", fill_color="F0F4F8"):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_background(cell, fill_color)
    set_cell_margins(cell, top=140, bottom=140, left=220, right=200)
    
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_color}"/>'
        f'<w:top w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:bottom w:val="none"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(tcBorders)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    run_title = p.add_run(f"[{title}]\n")
    run_title.bold = True
    run_title.font.name = "Calibri"
    run_title.font.size = Pt(10.5)
    run_title.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
    
    run_text = p.add_run(text)
    run_text.font.name = "Calibri"
    run_text.font.size = Pt(10)
    run_text.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)

def format_table_header(row, col_widths, headers, bg_hex="1B365D"):
    for cell, width, text in zip(row.cells, col_widths, headers):
        cell.width = width
        set_cell_background(cell, bg_hex)
        set_cell_margins(cell, top=140, bottom=140, left=160, right=160)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(text)
        run.bold = True
        run.font.name = "Calibri"
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

def format_table_row(row, col_widths, values, bg_hex="FFFFFF", is_bold_first=False):
    for idx, (cell, width, text) in enumerate(zip(row.cells, col_widths, values)):
        cell.width = width
        if bg_hex != "FFFFFF":
            set_cell_background(cell, bg_hex)
        set_cell_margins(cell, top=100, bottom=100, left=160, right=160)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        if idx == 0 and is_bold_first:
            run.bold = True
            run.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

def create_simplified_report():
    doc = docx.Document()
    
    # Page setup
    for section in doc.sections:
        section.top_margin = Inches(0.9)
        section.bottom_margin = Inches(0.9)
        section.left_margin = Inches(0.9)
        section.right_margin = Inches(0.9)
        
        # Header & Footer
        header = section.header
        hp = header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hrun = hp.add_run("VentureSim Architecture Report | Plain-Language Guide")
        hrun.font.name = "Calibri"
        hrun.font.size = Pt(8.5)
        hrun.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
        
        footer = section.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        frun = fp.add_run("VentureSim Architecture Overview — Version 3.1 — Simplified for Clarity")
        frun.font.name = "Calibri"
        frun.font.size = Pt(8.5)
        frun.font.color.rgb = RGBColor(0x88, 0x88, 0x88)

    # Document Title
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(2)
    run_title = p_title.add_run("VENTURESIM ARCHITECTURE REPORT")
    run_title.bold = True
    run_title.font.name = "Calibri"
    run_title.font.size = Pt(22)
    run_title.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    # Subtitle
    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(0)
    p_sub.paragraph_format.space_after = Pt(14)
    run_sub = p_sub.add_run("How VentureSim Tests E-Commerce Business Ideas with Real Data & Exact Math\n(Plain-Language Architectural Guide: Sections 1 through 5)")
    run_sub.font.name = "Calibri"
    run_sub.font.size = Pt(12)
    run_sub.font.italic = True
    run_sub.font.color.rgb = RGBColor(0x4A, 0x60, 0x7A)

    # Metadata Card
    meta_table = doc.add_table(rows=4, cols=2)
    meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    widths = [Inches(2.2), Inches(4.5)]
    meta_data = [
        ("Document Version", "Version 3.1 (Plain-Language Edition)"),
        ("Focus Area", "Direct-to-Consumer (D2C) & Online Retail Stores"),
        ("Core Engineering Design", "Python Math + Instant Local SQL (DuckDB) + AI Explanations"),
        ("How It Runs", "100% In-Browser Web App (No external internet calls needed during simulation)")
    ]
    for row_idx, (k, v) in enumerate(meta_data):
        row = meta_table.rows[row_idx]
        bg = "F4F6F9" if row_idx % 2 == 0 else "FFFFFF"
        format_table_row(row, widths, [k, v], bg_hex=bg, is_bold_first=True)
    doc.add_paragraph().paragraph_format.space_after = Pt(10)

    # Executive Overview
    p_exec = doc.add_paragraph()
    p_exec.paragraph_format.space_before = Pt(6)
    p_exec.paragraph_format.space_after = Pt(6)
    p_exec.paragraph_format.line_spacing = 1.15
    run_eh = p_exec.add_run("What Is VentureSim and Why Was It Built?\n")
    run_eh.bold = True
    run_eh.font.name = "Calibri"
    run_eh.font.size = Pt(13)
    run_eh.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
    
    run_ebody = p_exec.add_run(
        "When founders start an online store, they usually test their ideas in one of two ways:\n"
        "1. They build complex Excel spreadsheets that break easily and rely on overly optimistic guesses.\n"
        "2. They ask AI chatbots (like ChatGPT), which sound convincing but frequently invent realistic-sounding numbers out of thin air.\n\n"
        "VentureSim solves this by acting like a flight simulator for new online businesses. Before a founder spends real money on inventory or ads, "
        "VentureSim builds a live 'digital twin' of their business model. It checks their assumptions against real 2024–2025 e-commerce data, "
        "calculates exact profits and cash runway with code (not AI guesses), and uses AI to explain where the hidden risks are and what to test first.\n\n"
        "This report explains how the core system works (Sections 1 through 5 of the architecture) in simple, straightforward terms."
    )
    run_ebody.font.name = "Calibri"
    run_ebody.font.size = Pt(10)

    add_callout(
        doc,
        "1. The AI Never Does the Math: Pure code (Python) and local database queries (DuckDB) calculate all profits, shipping bills, and bank balances. The AI's only job is to understand founder ideas and explain the results.\n"
        "2. Real Numbers, Not Guesses: We check plans against actual 2024–2025 store sales, ad costs, and return rates.\n"
        "3. Zero Lag, Zero Extra Servers: Everything runs on the computer in under 5 milliseconds without needing external databases or complex cloud setups.",
        title="THE 3 GOLDEN RULES OF VENTURESIM"
    )

    # -------------------------------------------------------------
    # SECTION 1
    # -------------------------------------------------------------
    h1 = doc.add_heading("Section 1: The Design — Why We Chose Fast SQL Over 'Vector RAG'", level=1)
    h1.paragraph_format.space_before = Pt(14)
    h1.paragraph_format.space_after = Pt(6)
    h1.runs[0].font.name = "Calibri"
    h1.runs[0].font.size = Pt(14)
    h1.runs[0].font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    p1 = doc.add_paragraph()
    p1.paragraph_format.line_spacing = 1.15
    p1.paragraph_format.space_after = Pt(6)
    r1 = p1.add_run(
        "1.1 Why 'Vector RAG' Is the Wrong Tool for Spreadsheets and Data Tables\n"
        "Many modern AI apps use a technique called 'Vector RAG' (storing text as numbers in databases like ChromaDB). "
        "Vector RAG is fantastic for reading PDFs, books, or customer support manuals because it finds sentences that have similar meanings. "
        "However, using Vector RAG on tables of numbers (like sales spreadsheets or ad cost logs) is a mistake:\n\n"
        "• Vectors Cannot Do Math: Vector databases match words, not quantities. They cannot calculate the median order size, add up total revenue, or find what the top 25% of stores make.\n"
        "• Vectors Cannot Filter Numbers: A vector search cannot handle basic requests like: 'Show me orders over $50' or 'Only look at stores where returns were above 15%'.\n"
        "• Vectors Grab Random Rows: When you ask a vector database about activewear, it picks 5 random rows that mention leggings. Checking a business idea against 5 random purchases instead of the whole market produces completely misleading benchmarks.\n"
        "• Extra Delay and Complexity: Setting up vector databases adds extra software to manage and slows each response by 1 to 2 seconds."
    )
    r1.font.name = "Calibri"
    r1.font.size = Pt(10)

    p2 = doc.add_paragraph()
    p2.paragraph_format.line_spacing = 1.15
    p2.paragraph_format.space_after = Pt(6)
    r2 = p2.add_run(
        "1.2 The Simple, Faster Solution: DuckDB (Instant Local SQL) + Smart AI Context\n"
        "Instead of vector search, VentureSim uses DuckDB. Think of DuckDB as a supercharged, invisible spreadsheet engine built right into the app. "
        "Here is how it works:\n"
        "1. Real 2024–2025 store sales and ad logs are saved as compact files on the computer.\n"
        "2. When a founder describes their business (e.g., 'Selling organic activewear on TikTok'), DuckDB runs a lightning-fast SQL calculation in under 5 milliseconds.\n"
        "3. It finds the exact market median order value, typical ad costs, real conversion rates, and sizing return rates across thousands of real transactions.\n"
        "4. It turns this into a tiny 1-page summary card and feeds it directly into Python (to calculate the financials) and the AI (to write clear feedback)."
    )
    r2.font.name = "Calibri"
    r2.font.size = Pt(10)

    # Comparison Table
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    tbl_comp = doc.add_table(rows=5, cols=4)
    tbl_comp.alignment = WD_TABLE_ALIGNMENT.CENTER
    cwidths = [Inches(1.5), Inches(1.8), Inches(1.8), Inches(1.8)]
    headers = ["Feature", "Vector RAG (ChromaDB)", "Pasting Raw CSVs to AI", "DuckDB SQL (VentureSim)"]
    format_table_header(tbl_comp.rows[0], cwidths, headers)
    
    comp_rows = [
        ("Math Accuracy", "Fails; cannot do arithmetic", "Unreliable; AI guesses averages", "100% exact; verified code calculations"),
        ("Speed", "Slow (0.5 to 1.5 seconds)", "Very slow (15 to 40 seconds)", "Instant (Under 0.005 seconds)"),
        ("Cost per Run", "Small API fees for vectors", "High ($0.50 to $3.00 per question)", "Free ($0.00; runs locally on computer)"),
        ("Number Filtering", "Cannot filter ranges (e.g. > $50)", "Often ignores filters or gets confused", "Handles any standard database filter easily")
    ]
    for r_idx, (col1, col2, col3, col4) in enumerate(comp_rows):
        row = tbl_comp.rows[r_idx + 1]
        bg = "F9FAFC" if r_idx % 2 == 1 else "FFFFFF"
        format_table_row(row, cwidths, [col1, col2, col3, col4], bg_hex=bg, is_bold_first=True)
    doc.add_paragraph().paragraph_format.space_after = Pt(10)

    # -------------------------------------------------------------
    # SECTION 2
    # -------------------------------------------------------------
    h2 = doc.add_heading("Section 2: The Tech Stack — Built Lean with Zero Waste", level=1)
    h2.paragraph_format.space_before = Pt(14)
    h2.paragraph_format.space_after = Pt(6)
    h2.runs[0].font.name = "Calibri"
    h2.runs[0].font.size = Pt(14)
    h2.runs[0].font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    p_tech = doc.add_paragraph()
    p_tech.paragraph_format.line_spacing = 1.15
    p_tech.paragraph_format.space_after = Pt(6)
    r_tech = p_tech.add_run(
        "Every tool in VentureSim was chosen to keep the app fast, simple, and self-contained. "
        "There are no external database servers to pay for or maintain. The system does not need to connect to external tools like Notion at runtime; "
        "all product management frameworks and business formulas live directly inside the project code."
    )
    r_tech.font.name = "Calibri"
    r_tech.font.size = Pt(10)

    tbl_stack = doc.add_table(rows=8, cols=4)
    tbl_stack.alignment = WD_TABLE_ALIGNMENT.CENTER
    swidths = [Inches(1.4), Inches(1.5), Inches(1.6), Inches(2.4)]
    sheaders = ["Component", "Tool Used", "What It Does", "Why It Was Chosen"]
    format_table_header(tbl_stack.rows[0], swidths, sheaders)

    stack_rows = [
        ("Database Engine", "DuckDB", "Calculates real market averages from local files", "Runs inside the app in less than 5 milliseconds without needing any database servers."),
        ("Workflow Coordinator", "LangGraph", "Manages the multi-step simulation process", "Makes sure the AI asks clarifying questions if a founder enters unrealistic numbers."),
        ("AI Agent Framework", "PydanticAI", "Reads founder input and organizes parameters", "Forces the AI to output clean, structured information without missing required fields."),
        ("Knowledge Base", "Local Markdown (pm_knowledge_hub.md)", "Stores business models and product frameworks", "Keeps all business rules offline so the app works instantly without calling external APIs."),
        ("Web Interface", "React + Vite (Clean CSS)", "The interactive user dashboard", "Gives founders live sliders, clear charts, and instant before-and-after comparison views."),
        ("Safety Firewall", "Guardrails AI", "Checks the AI's writing against the real math", "Ensures every dollar amount or percentage mentioned in the AI's written report matches the real calculation tables."),
        ("System Monitoring", "Langfuse", "Tracks AI performance and token costs", "Monitors speed, cost, and reliability of every AI response behind the scenes.")
    ]
    for r_idx, (c1, c2, c3, c4) in enumerate(stack_rows):
        row = tbl_stack.rows[r_idx + 1]
        bg = "F9FAFC" if r_idx % 2 == 1 else "FFFFFF"
        format_table_row(row, swidths, [c1, c2, c3, c4], bg_hex=bg, is_bold_first=True)
    doc.add_paragraph().paragraph_format.space_after = Pt(10)

    # -------------------------------------------------------------
    # SECTION 3
    # -------------------------------------------------------------
    h3 = doc.add_heading("Section 3: Real Market Data — Verified 2024–2025 Benchmarks", level=1)
    h3.paragraph_format.space_before = Pt(14)
    h3.paragraph_format.space_after = Pt(6)
    h3.runs[0].font.name = "Calibri"
    h3.runs[0].font.size = Pt(14)
    h3.runs[0].font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    p_data = doc.add_paragraph()
    p_data.paragraph_format.line_spacing = 1.15
    p_data.paragraph_format.space_after = Pt(6)
    r_data = p_data.add_run(
        "A business simulator is useless if it relies on made-up industry rules of thumb from five years ago. "
        "VentureSim uses recent, downloadable public datasets from 2024 and 2025. These are saved locally as compressed data files (Parquet) "
        "and give the system empirical ground truth across every major part of an online store."
    )
    r_data.font.name = "Calibri"
    r_data.font.size = Pt(10)

    tbl_data = doc.add_table(rows=6, cols=4)
    tbl_data.alignment = WD_TABLE_ALIGNMENT.CENTER
    dwidths = [Inches(1.8), Inches(1.5), Inches(1.8), Inches(1.8)]
    dheaders = ["Dataset & Source", "What It Covers", "Size & Scope", "Real Metrics Extracted"]
    format_table_header(tbl_data.rows[0], dwidths, dheaders)

    data_rows = [
        ("E-Commerce Sales (2024–2025)\n[Kaggle: bwandowando]", "Orders, Pricing & Margins", "Real store sales across multiple categories", "Typical order size (AOV), real profit margins (60%), and average shipping costs per box."),
        ("Traffic & Ad Spend (2024)\n[Kaggle: 4506105]", "Paid Social & Search Ads", "Daily Meta and Google ad spend records", "Cost per ad click ($0.80 to $2.20), cost to acquire a customer ($22 to $55), and ad return rates (ROAS)."),
        ("Store Funnel Events (2024–2025)\n[Kaggle: 9441103]", "Shopper Website Journeys", "~120,000 real shopping visits", "What percentage of visitors buy (1.8% to 2.8%), and how many abandon their shopping carts."),
        ("Customer Churn (2025)\n[Kaggle: ziya07]", "Repeat Purchases & Retention", "Customer lifecycle and repurchase data", "How many customers buy a second time within 90 days (20% to 35%), and total customer lifetime value."),
        ("Marketplace Returns (2024)\n[Kaggle: shreyanshverma27]", "Product Return Rates", "Return logs across apparel, beauty, and tech", "Real return rates by category (e.g., 20% to 25% sizing returns in clothing vs. 4% to 8% in cosmetics).")
    ]
    for r_idx, (c1, c2, c3, c4) in enumerate(data_rows):
        row = tbl_data.rows[r_idx + 1]
        bg = "F9FAFC" if r_idx % 2 == 1 else "FFFFFF"
        format_table_row(row, dwidths, [c1, c2, c3, c4], bg_hex=bg, is_bold_first=True)
    doc.add_paragraph().paragraph_format.space_after = Pt(10)

    # -------------------------------------------------------------
    # SECTION 4
    # -------------------------------------------------------------
    h4 = doc.add_heading("Section 4: The Business Logic — How the Model Really Works", level=1)
    h4.paragraph_format.space_before = Pt(14)
    h4.paragraph_format.space_after = Pt(6)
    h4.runs[0].font.name = "Calibri"
    h4.runs[0].font.size = Pt(14)
    h4.runs[0].font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    p_sys = doc.add_paragraph()
    p_sys.paragraph_format.line_spacing = 1.15
    p_sys.paragraph_format.space_after = Pt(6)
    r_sys = p_sys.add_run(
        "4.1 The 3 Connected Flows of an Online Store\n"
        "Most founders look at revenue and ignore the operational gears behind it. VentureSim models a business across three connected streams:\n"
        "• Attention Flow (Ads to Clicks): Ad views turn into clicks, which turn into website visits, which turn into cart checkouts.\n"
        "• Physical Flow (Warehouse Reality): How many packages your team can physically tape and pack each day. If demand exceeds packing speed, orders pile up and customers cancel.\n"
        "• Money Flow (Bank Balance): Real money in minus inventory bills, ad spend, shipping labels, return restocking fees, and monthly overhead.\n\n"
        "4.2 The Exact Math Formulas\n"
        "Instead of guessing, the simulator uses straightforward, chained multiplication that respects real physical limits:"
    )
    r_sys.font.name = "Calibri"
    r_sys.font.size = Pt(10)

    # Formula Box
    add_callout(
        doc,
        "1. Real Orders Shipped (With Warehouse Capacity Cap):\n"
        "   Monthly Orders = Smaller of (Website Visitors × Conversion Rate) OR (Daily Box Packing Limit × 30 days)\n\n"
        "2. Real Revenue (After Returns):\n"
        "   Net Revenue = Monthly Orders × Average Order Value × (1 - Return Rate)\n\n"
        "3. True Net Profit (After All Real Costs):\n"
        "   Net Profit = Net Revenue - Product Costs - Ad Spend - Shipping Bills - Return Restocking Fees - Monthly Fixed Overhead\n\n"
        "4. Profit Made per Customer (Unit Contribution):\n"
        "   Cash from 1 Order = [Order Value × (1 - Return Rate)] - Product Cost - Shipping - Return Processing - Cost to Acquire Customer",
        title="THE SIMULATION MATH IN PLAIN ENGLISH",
        border_color="008080",
        fill_color="F2F9F9"
    )

    p_ice = doc.add_paragraph()
    p_ice.paragraph_format.line_spacing = 1.15
    p_ice.paragraph_format.space_after = Pt(6)
    r_ice = p_ice.add_run(
        "4.3 The Iceberg Principle: Diagnosing the Hidden Problem\n"
        "When an online business struggles, founders usually only see the surface symptom:\n"
        "• What the Founder Sees (Top of the Iceberg): 'We made $50,000 in sales this month, but we lost $4,200 in cash. We need to spend more on ads!'\n"
        "• What Is Actually Happening (Beneath the Waterline): 'Because clothing has a 22% return rate for wrong sizes, and Meta Ads cost $38 per customer, "
        "your profit margin was wiped out. Meanwhile, your warehouse can only ship 600 orders a month, so running more ads only burns cash faster.'\n"
        "• What the System Recommends: 'Do not spend more on ads. Run a quick $100 test with a digital sizing quiz on your store. "
        "If you lower returns from 22% to 12%, your business becomes profitable immediately.'"
    )
    r_ice.font.name = "Calibri"
    r_ice.font.size = Pt(10)

    # -------------------------------------------------------------
    # SECTION 5
    # -------------------------------------------------------------
    h5 = doc.add_heading("Section 5: The 7-Step Simulation Pipeline — Step-by-Step", level=1)
    h5.paragraph_format.space_before = Pt(14)
    h5.paragraph_format.space_after = Pt(6)
    h5.runs[0].font.name = "Calibri"
    h5.runs[0].font.size = Pt(14)
    h5.runs[0].font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    p_pipe = doc.add_paragraph()
    p_pipe.paragraph_format.line_spacing = 1.15
    p_pipe.paragraph_format.space_after = Pt(6)
    r_pipe = p_pipe.add_run(
        "When a founder types in their business idea or fills out the form, VentureSim processes it through a 7-step assembly line. "
        "Each step has a specific job, and the AI is never allowed to skip the math."
    )
    r_pipe.font.name = "Calibri"
    r_pipe.font.size = Pt(10)

    tbl_nodes = doc.add_table(rows=8, cols=3)
    tbl_nodes.alignment = WD_TABLE_ALIGNMENT.CENTER
    nwidths = [Inches(1.8), Inches(1.8), Inches(3.3)]
    nheaders = ["Step", "What Handles It", "What Happens"]
    format_table_header(tbl_nodes.rows[0], nwidths, nheaders)

    node_rows = [
        ("Step 1: Intake & Setup", "PydanticAI (Intake Agent)", "Reads the founder's plan and extracts standard numbers: expected visitors, prices, ad budget, returns, and daily packing capacity."),
        ("Step 2: Real Market Lookup", "DuckDB (Instant SQL)", "Queries local 2024–2025 data in under 5 milliseconds to find real industry medians for that product category."),
        ("Step 3: Reality & Sanity Check", "PydanticAI (Sanity Agent)", "Compares the founder's guesses against real numbers. Flags red alerts if the founder assumes $5 ad costs when the market median is $34."),
        ("Step 4: Founder Clarification Gate", "LangGraph Interrupt", "If the numbers make no sense (e.g. impossible margins), the app pauses and asks the founder to confirm or adjust before running."),
        ("Step 5: Code Financial Simulation", "Pure Python Calculator", "Runs the exact math across 3 scenarios: (1) Founder's plan, (2) Real market average, and (3) A 20% stress test (e.g., ad costs rise 20%)."),
        ("Step 6: Ranking the Levers", "Sensitivity Engine", "Tests which lever moves profit the most: Is it better to lower ad costs by 10%, increase conversion by 10%, or reduce returns by 10%?"),
        ("Step 7: Plain-English Verdict", "Guardrails AI + LLM", "Writes the summary report. Explains the root bottleneck (the Iceberg) and suggests cheap experiments to test before investing.")
    ]
    for r_idx, (c1, c2, c3) in enumerate(node_rows):
        row = tbl_nodes.rows[r_idx + 1]
        bg = "F9FAFC" if r_idx % 2 == 1 else "FFFFFF"
        format_table_row(row, nwidths, [c1, c2, c3], bg_hex=bg, is_bold_first=True)
    doc.add_paragraph().paragraph_format.space_after = Pt(10)

    p_flow = doc.add_paragraph()
    p_flow.paragraph_format.line_spacing = 1.15
    p_flow.paragraph_format.space_after = Pt(6)
    r_flow = p_flow.add_run(
        "5.1 The Real-World Learning Loop (In the Web Dashboard)\n"
        "Everything shows up on an interactive Web Dashboard with live sliders. Founders can play with prices, ad budgets, and return rates in real time. "
        "Later, when the store actually launches, the founder can type in their real Shopify sales and Meta ad receipts. "
        "The system updates the simulation model (v1.0 → v1.1) and shows a clear before-and-after difference, making the digital twin smarter over time."
    )
    r_flow.font.name = "Calibri"
    r_flow.font.size = Pt(10)

    # Summary Conclusion Callout
    add_callout(
        doc,
        "By letting code do the exact math, using real 2024–2025 market records, and letting AI do the reasoning and explanations, "
        "VentureSim gives founders a truthful, unhyped flight simulator for their business idea.",
        title="IN SUMMARY",
        border_color="1B365D",
        fill_color="F4F6F9"
    )

    primary_path = r"c:\Users\jangr\Documents\Idea Sim\docs\VentureSim_MVP_Architecture_Report.docx"
    alt_path = r"c:\Users\jangr\Documents\Idea Sim\docs\VentureSim_MVP_Architecture_Report_Simplified.docx"
    
    saved_path = None
    try:
        doc.save(primary_path)
        saved_path = primary_path
    except PermissionError:
        doc.save(alt_path)
        saved_path = alt_path
        
    print(f"Report successfully saved at: {saved_path}")

if __name__ == "__main__":
    create_simplified_report()
