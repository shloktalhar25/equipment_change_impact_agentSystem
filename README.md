
# TransformTechX — Engineering Change Impact Analysis (ECIA)

> A strong engineering system isn't one that scores 85%. It's one whose failures you can identify, explain and fix.

## The Problem

A company makes scientific instruments. Inside each instrument are circuit boards, and each board carries hundreds of small electronic parts (chips, resistors, capacitors).

Engineers often need to change a part: it is being discontinued, a cheaper one exists, or it has a flaw. Before they can make the change, someone has to work out what else it touches:

- Which boards use the part, and which bigger assemblies and products contain those boards?
- Which tests must be run again?
- Which documents (drawings, test procedures, manuals) must be updated?

Today, people do this by hand with spreadsheets, and it takes weeks. The goal is to help engineers perform this analysis in minutes.

Because this is a regulated engineering environment, every identified impact must have an explanation and traceable source-record evidence. A missing item can cause a failed audit, and so can an item nobody can explain.

## The Solution

This POC combines:

- **Deterministic impact engine:** Traces component usage through BOMs, parent assemblies and products, then identifies affected tests and documents.
- **Evidence-backed AI:** Generates summaries, item-level explanations and advisory engineering suggestions.
- **Engineer approval workflow:** Supports per-item approval and rejection with an application-level audit history.
- **Design 2 — Free-acting agent:** An LLM dynamically selects tools to investigate engineering dependencies.
- **MCP integration:** Exposes impact-analysis functionality to an MCP-compatible external AI application.

The deterministic engine remains responsible for the core impact calculation. AI output is advisory and does not approve engineering changes.

## Technology Stack

- **Backend:** Python, FastAPI
- **Frontend:** HTML, CSS, JavaScript
- **AI:** Groq API — `openai/gpt-oss-120b`
- **Agent tools:** LLM tool calling
- **Integration:** Model Context Protocol (MCP)
- **Testing:** Pytest
- **Data:** Synthetic engineering datasets in CSV format

## Run Locally

### 1. Clone the repository

```bash
git clone shloktalhar25/equipment_change_impact_agentSystem
cd TransformTechX-ECIA
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file using `.env.example` and add your Groq API key where required.

Do not commit your `.env` file or API credentials.

### 5. Start the backend

```bash
uvicorn src.api.main:app --host 127.0.0.1 --port 8001 --reload
```

### 6. Start the frontend

Open another terminal from the project root:

```bash
python -m http.server 5500 --directory frontend
```

Open the application:

**http://127.0.0.1:5500**

Backend API documentation:

**http://127.0.0.1:8001/docs**

## Project Evaluation

The POC includes two synthetic benchmark evaluations:

- **Benchmark v1:** 15 change requests.
- **Benchmark v2:** 18 adversarial and edge-case requests.

Both evaluate deterministic impact results against generated expected-result datasets. These results demonstrate consistency against the current synthetic answer keys, not verified accuracy on real engineering data.

The free-acting Design 2 agent was separately evaluated on the same 15 requests to compare its flexibility and reliability with the deterministic workflow.

## Documentation

- **[Project Submission](SUBMISSION.md)** — Main evaluation summary, key results and submission details.
- **[AI Usage Log](AI_LOG.md)** — AI tools used, observed failures and how they were caught.
- **[Mid-Project Change Note](MID_PROJECT_CHANGE.md)** — Changes introduced during development.
- **[Final Evaluation Memo](data/generated/reports/final_evaluation_memo.pdf)** — Detailed benchmark results, architecture comparison and limitations.

---

**Note:** This is a proof of concept using synthetic engineering data. It is not a certified engineering validation or safety approval system.
