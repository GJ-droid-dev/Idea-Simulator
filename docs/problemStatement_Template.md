# Problem Statement: {Project Name}

<!--
╔══════════════════════════════════════════════════════════════════════════╗
║  PROBLEM STATEMENT TEMPLATE                                            ║
║                                                                        ║
║  How to use:                                                           ║
║  1. Replace all {PLACEHOLDER} tokens with your project-specific text.  ║
║  2. Delete any sections that don't apply (mark them N/A or remove).    ║
║  3. Keep the ✏️ guidance comments while drafting; delete them before    ║
║     handing the file to an LLM or publishing.                          ║
║  4. Sections marked [OPTIONAL] can be removed for simpler projects.    ║
╚══════════════════════════════════════════════════════════════════════════╝
-->

---

## 1. Project Summary

<!-- ✏️ One paragraph (3-5 sentences) explaining WHAT the project is, WHO it
     serves, and the KEY OUTCOME it produces. Think of this as the elevator
     pitch an LLM reads first to orient itself. -->

**{Project Name}** is a {type of system, e.g., "AI-powered web application", "CLI tool", "MCP server"} that {core action, e.g., "helps job seekers tailor resumes to specific job listings"}. A user provides {primary inputs}, and the system produces {primary outputs}. The goal is to {high-level purpose statement}.

---

## 2. Problem Statement

<!-- ✏️ Describe the PAIN POINT this project addresses. Explain why existing
     approaches are insufficient and what gap this project fills.
     2-4 short paragraphs or a paragraph + bullet list. -->

{Target users} currently face {describe the problem}. Existing solutions fall short because:

- {Shortcoming 1}
- {Shortcoming 2}
- {Shortcoming 3}

**{Project Name} solves this by {concise description of the approach and key differentiator}.**

---

## 3. Project Goal

<!-- ✏️ State the concrete end-to-end goal. Optionally include an ASCII or
     Mermaid workflow diagram showing the pipeline from input → output. -->

Build a **{concise product descriptor}** that {what it does end-to-end}.

### High-Level Workflow

```text
{Input Source}
      ↓
{Processing Step 1}
      ↓
{Processing Step 2}
      ↓
{Human Review / Decision Point (if applicable)}
      ↓
{Output / Delivery}
```

---

## 4. Target Users

<!-- ✏️ Identify primary and (optionally) secondary user personas. Include a
     user story in the standard "As a … I want … so that …" format. -->

### Primary Users

- {Persona 1, e.g., "Job seekers applying to multiple roles"}
- {Persona 2}

### Secondary Users [OPTIONAL]

- {Persona 3, e.g., "Career coaches reviewing client resumes"}

### Example User Story

> As a {persona}, I want to {action} so that {benefit}.

---

## 5. Inputs

<!-- ✏️ Define every piece of data the system accepts. Show the data shape
     (JSON, CSV schema, etc.) and distinguish required vs optional fields. -->

The system accepts the following input(s):

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `{field_name}` | `{type}` | ✅ | {Description} |
| `{field_name}` | `{type}` | ✅ | {Description} |
| `{field_name}` | `{type}` | ❌ | {Description} |

### Example Input

```json
{
  "field_1": "value",
  "field_2": "value"
}
```

---

## 6. Outputs

<!-- ✏️ Define what the system produces for each run / request. Include an
     example of the output format (terminal log, JSON response, PDF, etc.). -->

For each input, the system should produce:

1. {Output 1, e.g., "A tailored resume document"}
2. {Output 2, e.g., "A match score with explanation"}
3. {Output 3, e.g., "A log entry for auditing"}

### Example Output

```text
{Paste a realistic example of what the user would see}
```

---

## 7. Data Source [OPTIONAL]

<!-- ✏️ If the project relies on an external dataset or API, describe it here.
     Remove this section if the project is purely user-input driven. -->

| Item | Detail |
|------|--------|
| **Dataset / API** | {Name and provider} |
| **URL** | {Link} |
| **Relevant fields** | {Comma-separated list of key fields} |

### Data Ingestion Responsibilities

- {How the data should be loaded}
- {Any preprocessing steps}

---

## 8. Functional Requirements

<!-- ✏️ List each discrete feature the system must support. Use sub-headings
     (FR1, FR2, …) so an LLM can reference them individually. Include code
     snippets, schemas, or example UIs where helpful. -->

### FR1: {Feature Name}

{Description of what this feature does, its expected behavior, and any
 constraints. Include code examples or data schemas if they clarify intent.}

### FR2: {Feature Name}

{Description}

### FR3: {Feature Name}

{Description}

<!-- Add as many FRs as needed. -->

---

## 9. Non-Functional Requirements

<!-- ✏️ Cover qualities like simplicity, safety, performance, modularity,
     configurability, and error clarity. -->

The application should be:

- **{Quality 1}**: {Explanation, e.g., "Simple enough to demo live in 30 minutes"}
- **{Quality 2}**: {Explanation, e.g., "Modular — separate functions for generation, preview, and sending"}
- **{Quality 3}**: {Explanation, e.g., "Configurable via environment variables; no hardcoded secrets"}
- **{Quality 4}**: {Explanation, e.g., "Clear, structured error messages returned on failure"}

---

## 10. Safety, Ethics & Guardrails [OPTIONAL]

<!-- ✏️ If the project involves user data, external communication, LLM outputs,
     or automation, list the guardrails that prevent misuse. Remove this
     section for purely internal/analytical tools. -->

The system must enforce:

1. **{Guardrail 1}**: {e.g., "Human review required before any email is sent"}
2. **{Guardrail 2}**: {e.g., "The LLM must never fabricate experience or credentials"}
3. **{Guardrail 3}**: {e.g., "Low-volume sending — demo should send ≤ 5 emails"}

---

## 11. System Architecture [OPTIONAL]

<!-- ✏️ Describe the architecture for more complex projects. Include an ASCII
     or Mermaid diagram, plus descriptions of each layer. For simple scripts
     this section can be omitted. -->

```text
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  {Layer 1}   │ ──► │  {Layer 2}   │ ──► │  {Layer 3}   │
│  {detail}    │     │  {detail}    │     │  {detail}    │
└──────────────┘     └──────────────┘     └──────────────┘
```

### {Layer 1 Name}

- {Responsibility}

### {Layer 2 Name}

- {Responsibility}

### {Layer 3 Name}

- {Responsibility}

---

## 12. Suggested Tech Stack

<!-- ✏️ Recommend a concrete stack. Separate "Recommended MVP" from "Optional
     / Stretch" tools so the LLM knows what to start with. -->

### Recommended MVP Stack

| Category | Technology |
|----------|------------|
| Language | {e.g., Python 3, TypeScript} |
| Framework | {e.g., Next.js, FastAPI, Flask} |
| LLM | {e.g., OpenAI API, Claude API} |
| Database | {e.g., SQLite, Supabase, local JSON} |
| Styling | {e.g., Tailwind CSS, Vanilla CSS} |

### Optional / Stretch Tools

- {Tool 1 and what it adds}
- {Tool 2 and what it adds}

---

## 13. Suggested Folder Structure

<!-- ✏️ Give the LLM an explicit directory tree so it creates files in the
     right places from the start. -->

```text
{project-slug}/
│
├── {file or dir 1}
├── {file or dir 2}
├── {file or dir 3}
├── .env.example
├── requirements.txt / package.json
└── README.md
```

---

## 14. Environment Variables

<!-- ✏️ List every env var the project needs. Show an example .env.example
     file. Emphasize safety defaults. -->

Example `.env.example`:

```env
{VAR_1}={description or placeholder}
{VAR_2}={description or placeholder}
DRY_RUN=true
```

> **Important:** Never commit real secrets. Use `DRY_RUN=true` as the default where applicable.

---

## 15. LLM Prompting Requirements [OPTIONAL]

<!-- ✏️ If the project uses an LLM, describe how prompts should be structured,
     what rules the LLM must follow, and whether outputs should be strict JSON.
     Remove for non-LLM projects. -->

The system should use separate prompts for:

1. {Task 1, e.g., "JD extraction"}
2. {Task 2, e.g., "Bullet rewriting"}
3. {Task 3, e.g., "Gap analysis"}

### Prompt Rules

- {Rule 1, e.g., "Never invent experience"}
- {Rule 2, e.g., "Return strict JSON"}
- {Rule 3, e.g., "Explain every meaningful change"}

---

## 16. MVP Scope

<!-- ✏️ Define the minimum set of features that constitute a working first
     version. Number them so you can check them off. -->

The minimum viable version must:

1. {MVP requirement 1}
2. {MVP requirement 2}
3. {MVP requirement 3}
4. {MVP requirement 4}
5. {MVP requirement 5}

A successful MVP **does not** need:

- {Explicitly excluded feature 1}
- {Explicitly excluded feature 2}

---

## 17. Stretch Goals [OPTIONAL]

<!-- ✏️ List enhancements to pursue after the MVP is working. -->

After the MVP works, consider adding:

- {Stretch goal 1}
- {Stretch goal 2}
- {Stretch goal 3}

---

## 18. Suggested Implementation Plan [OPTIONAL]

<!-- ✏️ Break the build into sequential phases so the LLM (or developer) has a
     clear order of operations. Useful for complex, multi-day projects. -->

### Phase 1: {Phase Name}

- {Step}
- {Step}

### Phase 2: {Phase Name}

- {Step}
- {Step}

### Phase 3: {Phase Name}

- {Step}
- {Step}

---

## 19. Error Handling [OPTIONAL]

<!-- ✏️ Define expected error codes and response shapes, especially for API
     or tool-based projects. -->

Use consistent error codes:

| Error Code | Meaning |
|------------|---------|
| `{CODE_1}` | {When this occurs} |
| `{CODE_2}` | {When this occurs} |

All failures should return:

```json
{
  "success": false,
  "action": "{tool_or_endpoint_name}",
  "error_code": "{ERROR_CODE}",
  "message": "Human-readable safe message."
}
```

---

## 20. Testing & Verification

<!-- ✏️ Describe how correctness will be verified. Include unit tests,
     integration tests, and manual QA steps. -->

### Unit Tests

- {What to test, e.g., "Input validation", "Email formatting"}

### Integration Tests [OPTIONAL]

- {What to test, e.g., "End-to-end pipeline with mocked API"}

### Manual QA

1. {Manual verification step 1}
2. {Manual verification step 2}

---

## 21. Acceptance Criteria

<!-- ✏️ Define the exact checklist that determines "done". The LLM should be
     able to verify each item programmatically or via demo. -->

The project is complete when:

- [ ] {Criterion 1}
- [ ] {Criterion 2}
- [ ] {Criterion 3}
- [ ] {Criterion 4}
- [ ] {Criterion 5}

---

## 22. Demo / Submission Requirements [OPTIONAL]

<!-- ✏️ If this is a teaching or portfolio project, list what must be
     submitted or demonstrated. -->

### Demo Requirements

The final demo should show:

- {Demo item 1}
- {Demo item 2}

### Submission Checklist

1. {Deliverable 1, e.g., "GitHub repo or zipped code"}
2. {Deliverable 2, e.g., "Screenshots of working output"}
3. {Deliverable 3, e.g., "Log file showing successful runs"}

---

## 23. Risks & Edge Cases [OPTIONAL]

<!-- ✏️ Call out known risks so the LLM can build defensively. -->

| Risk Category | Risk | Mitigation |
|---------------|------|------------|
| {Category} | {What could go wrong} | {How to handle it} |
| {Category} | {What could go wrong} | {How to handle it} |

---

## 24. References [OPTIONAL]

<!-- ✏️ Link to official docs, APIs, datasets, or related resources. -->

- {Reference 1}: {URL}
- {Reference 2}: {URL}

---

## 25. One-Line Product Description

<!-- ✏️ A single sentence that captures the essence of the product. Useful as
     a README tagline or quick context primer. -->

> {Project Name} {does what} {for whom} {with what key differentiator}.
