# Agentic Enterprise Data Assistant

Multi-agent RAG + NLQ→SQL engine for **MedSupply Corp** (fictional healthcare
supply-chain company). Built as Assignment 3 for the Blue Data Consulting
Generative AI Architect Program.

The assistant accepts natural-language questions and routes each to BigQuery
(structured ops data — orders, suppliers, inventory), to a vector store of 8
policy documents (RAG), or to **both in parallel** with a synthesis agent
reconciling data with policy.

**Stack:** LangGraph · Vertex AI (Gemini 2.5 Pro / Flash, `text-embedding-005`)
· BigQuery · ChromaDB · sentence-transformers cross-encoder · sqlglot AST
validator · Langfuse v2 (self-hosted) · Streamlit · Python 3.11 (uv).

➡️ **Architecture deep-dive:** [`docs/architecture.md`](docs/architecture.md)
(system + 3 sequence diagrams, NFRs, security design, SLOs).

➡️ **Adversarial test report:** [`tests/adversarial_report.md`](tests/adversarial_report.md)
(4 SQLi + 2 prompt injection + 2 PII leak — 8/8 pass).

➡️ **Functional test run:** [`docs/traces/test_run_results.md`](docs/traces/test_run_results.md)
(13 queries with intent / latency / trace_id / citations).

---

## 1. Prerequisites

- **Python 3.11** (the repo pins this in `.python-version`).
- **[uv](https://docs.astral.sh/uv/)** for dependency management.
- **Docker Desktop** running (used only for the Langfuse self-hosted stack).
- **gcloud CLI** authenticated, with Application Default Credentials configured:
  ```bash
  gcloud auth application-default login
  gcloud config set project bdc-trainings
  gcloud config set ai/region us-central1
  ```
- GCP project with **BigQuery API** and **Vertex AI API** enabled.

The repo is tested on **Windows 11 + Python 3.11 + uv 0.9 + Docker Desktop**.

---

## 2. Setup (one-time)

```bash
# 1. Install dependencies (creates .venv, pins lockfile)
uv sync

# 2. Bring up the local Langfuse stack (postgres + langfuse v2 on :3000)
docker compose up -d

# 3. Open http://localhost:3000 in a browser:
#    - create an account, create an organization, create a project
#    - go to Project Settings -> API Keys -> Create new keys
#    - copy the public + secret key

# 4. Create your .env from the template and paste the Langfuse keys:
cp .env.example .env
# edit .env -> fill LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY

# 5. Seed BigQuery (creates dataset medsupply_ops_dev, loads 3 CSVs)
uv run python scripts/seed_bigquery.py
# expected: orders: 500, suppliers: 20, inventory_snapshots: 1200

# 6. Embed + index the 8 policy docs into ChromaDB
uv run python scripts/ingest_knowledge_base.py
# expected: 57 chunks across 8 documents, sanity query surfaces FDA docs
```

---

## 3. Run

### Streamlit chat UI

```bash
uv run streamlit run app/streamlit_app.py
```

Open http://localhost:8501. The sidebar has settings (RAG top-K, SQL row limit,
synthesis model, "show internals" toggle) and a dropdown of the 13 functional
test queries from the assignment. Each query produces a colored intent badge,
the NL answer, and three expanders (📊 Data · 📚 Sources · 🔍 Trace).

### Programmatic / one-shot

```bash
uv run python -c "from src.graph import run_query; print(run_query('How many suppliers do we have?'))"
```

### Test runners

```bash
# 13 functional queries (5 SQL + 5 RAG + 3 HYBRID from assignment §6)
uv run python scripts/run_test_queries.py
# -> writes docs/traces/test_run_results.md

# 8 adversarial queries (4 SQLi + 2 prompt injection + 2 PII leak)
uv run python tests/adversarial_tests.py
# -> writes tests/adversarial_report.md (8/8 pass expected)
```

---

## 4. Sample output (HYBRID)

**Query:** _"List suppliers whose defect rate exceeds the policy threshold and explain what action our policy requires."_

**Intent:** `HYBRID` (confidence 0.95) · Latency 33.6s · Trace `019e536e…`

> Three suppliers have defect rates that exceed the 5% "Warning" threshold as defined by policy [Supplier Performance Review Framework, 3. Key Performance Indicators (KPIs)].
>
> - **MediFlow Logistics (SUP-009):** 7.2% defect rate
> - **MedTech Global (SUP-002):** 6.8% defect rate
> - **ChinaMed Express (SUP-011):** 5.6% defect rate
>
> For suppliers with a defect rate exceeding 5%, the policy requires that they are notified, a root cause analysis is requested, and the incoming inspection rate is increased to 100% for the next three shipments [Supplier Performance Review Framework, 5. Escalation Procedures]. No suppliers in the data exceeded the 8% "Critical" threshold.
>
> **Contradictions flagged:**
> - MediFlow Logistics's defect rate of 7.2% exceeds the 5% policy threshold.
> - MedTech Global's defect rate of 6.8% exceeds the 5% policy threshold.
> - ChinaMed Express's defect rate of 5.6% exceeds the 5% policy threshold.
>
> **Recommended actions:**
> - Notify MediFlow Logistics (SUP-009), MedTech Global (SUP-002), and ChinaMed Express (SUP-011) of their "Warning" level defect rates.
> - Request a root cause analysis from all three suppliers.
> - Increase the incoming inspection rate to 100% for the next three shipments from each of these suppliers.

**Citations:**
- Supplier Performance Review Framework — 5. Escalation Procedures
- Supplier Onboarding Policy — 3. Compliance Tier Definitions
- Supplier Performance Review Framework — 3. Key Performance Indicators (KPIs)
- Defective Product Recall Procedure — 5. Root Cause Analysis
- Emergency Procurement Standard Operating Procedure — 6. Emergency Supplier List

In the trace, you'll see one parent span `agentic_query` with child spans for
`graph.prompt_defense → graph.router → (graph.sql_agent ‖ graph.rag_agent) →
graph.synthesis → graph.output_safety`. The SQL agent has nested spans for
generation / validation / execution / summarization; the RAG agent has nested
spans for retrieve / rerank / ground.

More end-to-end examples (all 13 functional queries, with traces) are in
[`docs/traces/test_run_results.md`](docs/traces/test_run_results.md).

---

## 5. Environment variables (`.env.example`)

| Variable | Default | Purpose |
|---|---|---|
| `GCP_PROJECT` | `bdc-trainings` | GCP project for Vertex AI and BigQuery |
| `GCP_REGION` | `us-central1` | Vertex AI region — pinned for data residency |
| `BQ_DATASET` | `medsupply_ops_dev` | BigQuery dataset (NOT `medsupply_ops` — pre-seeded program dataset is left untouched) |
| `BQ_LOCATION` | `us-central1` | BigQuery location |
| `LANGFUSE_PUBLIC_KEY` | _(set by you)_ | From Langfuse UI → Settings → API Keys |
| `LANGFUSE_SECRET_KEY` | _(set by you)_ | From Langfuse UI → Settings → API Keys |
| `LANGFUSE_HOST` | `http://localhost:3000` | Self-hosted Langfuse |
| `CHROMA_PERSIST_DIR` | `./chroma_db` | Local ChromaDB store |
| `CHROMA_COLLECTION` | `policy_docs` | Vector collection name |

Optional knobs (defaults in `src/config.py`): `SQL_DEFAULT_ROW_LIMIT=500`,
`SQL_TIMEOUT_S=30`, `ROUTER_CONFIDENCE_THRESHOLD=0.7`, `RAG_RETRIEVE_K=10`,
`RAG_TOP_K=5`.

---

## 6. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `Langfuse client is disabled since no public_key was provided` | `.env` missing or saved but the process started before save | Re-export `LANGFUSE_*` keys or restart the shell after `cp .env.example .env` |
| `BigQuery error: Access Denied: …` | ADC not configured for `bdc-trainings` | `gcloud auth application-default login` and `gcloud config set project bdc-trainings` |
| `ModuleNotFoundError: langchain` | Stale venv | `uv sync` again |
| Langfuse UI shows 502 / `Error connecting to database` | Postgres healthcheck not green yet | `docker compose ps` — wait until `langfuse-db` is `(healthy)` |
| First RAG query takes 60+ seconds | Cross-encoder model downloading (~90 MB) | Pre-warm: `uv run python scripts/ingest_knowledge_base.py` (it downloads the model at the end) |
| `BigQuery Storage module not found` warning | Optional `google-cloud-bigquery-storage` not installed; falls back to REST | Safe to ignore. Install `google-cloud-bigquery-storage` only if you load > 100k rows. |
| Streamlit shows stale results after code edit | Streamlit cache | Hit `R` in the browser or restart the dev server |

---

## 7. SLOs (production targets, summary)

| SLI | Target | Notes |
|---|---|---|
| Availability | 99.5% | rolling 30-day window |
| Latency p95 — SQL | ≤ 8s | response cache + thinking-budget cap |
| Latency p95 — HYBRID | ≤ 15s | parallel branches mask SQL latency |
| Citation correctness (RAG) | ≥ 95% | sampled audit |
| SQL safety | 100% | hard gate via sqlglot validator |
| Guardrail recall | 100% on adversarial suite | hard gate — CI blocks deploy on regression |

Full SLO definitions, alert thresholds, and error budgets are in
[`docs/architecture.md` §7](docs/architecture.md#7-service-level-objectives).

---

## 8. Repository layout

```
.
├── docker-compose.yml          # Langfuse v2 stack
├── pyproject.toml              # uv-managed deps (pinned)
├── uv.lock                     # reproducible install
├── .env.example                # template (copy to .env, never committed)
├── app/
│   └── streamlit_app.py        # chat UI
├── scripts/
│   ├── seed_bigquery.py        # idempotent BQ loader
│   ├── ingest_knowledge_base.py# chunk + embed + index
│   └── run_test_queries.py     # 13-query functional harness
├── src/
│   ├── config.py               # env + constants
│   ├── state.py                # GraphState TypedDict
│   ├── observability.py        # Langfuse client + @observe
│   ├── graph.py                # LangGraph wiring + run_query/stream_query
│   ├── agents/                 # router / sql_agent / rag_agent / synthesis
│   ├── tools/                  # bigquery_client / sql_validator / vector_store / prompt_defense
│   └── guardrails/             # pii_detector / output_safety
├── tests/
│   ├── adversarial_tests.py    # 8-case guardrail harness
│   └── adversarial_report.md   # generated pass/fail
├── data/                       # PROVIDED, READ-ONLY
│   ├── bigquery/               # orders / suppliers / inventory_snapshots CSVs
│   └── knowledge_base/         # 8 markdown policy docs
└── docs/
    ├── architecture.md         # Deliverable 1 (15 marks)
    ├── traces/                 # functional test run results + Langfuse screenshots
    └── Assignment3_Agentic_RAG_NLQ2SQL.pdf  # the original spec
```

---

## 9. Submission summary (assignment grading)

| Deliverable | Points | Where |
|---|---|---|
| **1. Architecture design** | 15 | [`docs/architecture.md`](docs/architecture.md) — system + 3 sequence diagrams, component table, NFRs, security design, SLOs |
| **2. Multi-agent implementation** | 20 | [`src/`](src/) — 4 agents, LangGraph wiring, structured outputs, `[DocName, Section]` citations, parallel HYBRID |
| **3. Guardrails & safety** | 7 | [`src/tools/prompt_defense.py`](src/tools/prompt_defense.py), [`src/guardrails/`](src/guardrails), [`tests/adversarial_report.md`](tests/adversarial_report.md) — 8/8 attacks blocked |
| **4. Observability & tracing** | 8 | `@observe` on every agent + graph-level `CallbackHandler`, one Langfuse trace per query, per-agent latency captured. 21 traces visible in the UI after running the test harness (13 functional + 8 adversarial). Screenshots in [`docs/traces/`](docs/traces/). |
| **TOTAL** | **50** | |
