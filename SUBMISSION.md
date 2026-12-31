# SUBMISSION.md

**Name:** Shlok Talhar  
**Track:** B  
**Why this track:** Engineering change impact analysis requires traceable, evidence-backed impact identification, deterministic calculations and accountable human approval.

**Hours spent (honest):** around 15 hours (spread around 4 days) ,
**Money spent:** ₹0 out-of-pocket (Groq free tier).

## My answer in 3 lines

I built an Engineering Change Impact Analysis (ECIA) system combining a deterministic rules engine (Design 1), an evidence-grounded AI explanation layer and mandatory human engineer approval.

Across 15 Benchmark v1 requests and 18 Benchmark v2 edge-case requests, Design 1 achieved 100% precision and recall against synthetic expected results, with approximately 0.000022 seconds per request in the latest reported deterministic run.

I also implemented a free-acting tool-calling agent (Design 2) and an MCP server integration, allowing an external AI client to access the engineering impact-analysis tools.

## Key numbers

### Design 1 — Deterministic workflow

- **Benchmark v1:** 15 requests; 100% precision, recall and F1 across assemblies, products, tests and documents.
- **Exact matches:** 60/60 category-request comparisons.
- **Execution time:** Approximately 0.000022 seconds/request in the latest reported run.
- **Benchmark v2:** 18/18 request-status matches, including 2 expected validation errors and 3 broken-reference cases.
- **V2 impact accuracy:** 100% precision and recall, with 16/16 exact matches per category.

### AI explanation optimization

- CR-001: 52 item explanations.
- Optimized item-explanation usage: 22,329 tokens.
- Average: 429.4 tokens/item across 7 batches.
- Baseline: 41,331 tokens across 18 batches.
- **Token reduction: 45.98%.**

### Design 2 — Free-acting agent

- 9/15 requests completed.
- 6 requests errored.
- 5/15 exact matches.
- Approximately 34.01 seconds/request.
- Approximately 3,395 tokens/request.
- Used the Groq free tier.

### MCP integration

- Implemented an MCP server exposing the engineering impact-analysis functionality as tools.
- Connected the server to an external AI client.
- Enables an AI client to interact with the impact-analysis functionality through the Model Context Protocol.

*Design 2 measurements should be supported by the corresponding evaluation logs. Benchmark accuracy figures are based on synthetic datasets and do not establish real-world engineering accuracy. Cost per request was not independently measured.*

## Links
- **Loom(Quick Explanation):** https://www.loom.com/share/6e6252444f90473cb31d22afb186ac41
- **Loom(implementation):** https://www.loom.com/share/83cf11ad3148446db8c53f80cb80ae33
- **Memo PDF:** `docs/TransformTechX_ECIA_Final_Evaluation_Memo.pdf`
- **Live demo:** `uvicorn src.api.main:app --host 127.0.0.1 --port 8001`
- **Frontend:** `python -m http.server 5500 --directory frontend`
- **MCP server:** [Add MCP server run command and client configuration location]

## How to run (max 5 steps)

1. Install dependencies: `pip install -r requirements.txt`.
2. Configure `GROQ_API_KEY` in `.env` for live AI calls.
3. Run automated tests: `python -m pytest tests -q`.
4. Start the FastAPI backend and frontend in separate terminals.
5. Open the frontend, load a change request, and inspect impact analysis, AI explanations, lineage and approvals. Run the free-acting agent and MCP integration using their documented commands.

## The one assumption that would change my answer most if it were wrong

That engineering change impacts can be identified from available BOM, parent-assembly, product, test and document relationships without additional revision-effectivity, approved manufacturer list (AML), or electrical/mechanical compatibility rules.

## What I cut, and what I would do next with 2 more weeks

- **Cut for the POC:** Production database persistence, authenticated identity/RBAC and real PLM/ERP integrations.
- **Next two weeks:** Add SSO/JWT authentication, PostgreSQL-backed audit records, dataset versioning per change request and validation against expert-reviewed real PLM data.

## Mid-project change: what I changed and why

We expanded the initial evaluation with an adversarial 18-request Benchmark v2, fixed three missing-reference crashes and strengthened AI record/evidence validation.

We also implemented Design 2, a free-acting tool-calling agent, and an MCP server integration to expose engineering impact tools to external AI clients.

Finally, we added explicit existing-versus-proposed change workflows and per-item engineer approval with application-level append-only audit history, improving reliability, interoperability and accountability.
