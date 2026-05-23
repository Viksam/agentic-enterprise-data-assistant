# Architecture — Agentic Enterprise Data Assistant

_MedSupply Corp · Blue Data Consulting GenAI Architect Program · Assignment 3 (Deliverable 1, 15 marks)_

---

## 1. Executive summary

MedSupply Corp's VP of Operations needs analysts, supply-chain managers, and
compliance officers to ask natural-language questions across two heterogeneous
sources — 3 BigQuery tables (orders / suppliers / inventory) and 8 internal
policy documents — without writing SQL or learning the document index.

The solution is a **LangGraph multi-agent system on Google Cloud**: a Router
classifies each query, specialist agents handle the structured (NLQ→SQL) and
unstructured (RAG) sides in isolation, and a Synthesis agent reconciles both
in HYBRID mode. Every hop emits a Langfuse trace span; every SQL statement is
AST-validated; every claim from policy is cited inline as `[DocName, Section]`.

---

## 2. System architecture

```mermaid
flowchart TB
    user([👤 User])
    ui[Streamlit UI<br/>chat + sidebar + expanders]
    user <--> ui

    subgraph guardrails["Guardrails"]
        defense[🛡️ Prompt Defense<br/>regex + Gemini Flash classifier]
        safety[🚦 Output Safety<br/>PII redact + SQL strip]
    end

    subgraph orchestration["LangGraph orchestration"]
        router[🧭 Router<br/>Gemini 2.5 Flash<br/>structured output + confidence gate]
        sql[🗃️ SQL Agent<br/>Gemini 2.5 Pro]
        rag[📖 RAG Agent<br/>embed → retrieve → rerank → ground]
        synth[🧪 Synthesis Agent<br/>Gemini 2.5 Pro structured output]
        clarify[💬 Clarify]
    end

    subgraph stores["Data stores"]
        bq[(BigQuery<br/>medsupply_ops_dev<br/>3 tables, 1,720 rows)]
        chroma[(ChromaDB<br/>policy_docs<br/>57 chunks · 768-dim)]
    end

    subgraph vertex["Vertex AI (us-central1)"]
        flash[Gemini 2.5 Flash]
        pro[Gemini 2.5 Pro]
        emb[text-embedding-005]
    end

    rerank[Cross-encoder<br/>ms-marco-MiniLM-L-6-v2]
    sqlvalid[sqlglot AST<br/>SELECT-only + allow-list + LIMIT]

    langfuse[(Langfuse v2<br/>self-hosted<br/>postgres + UI)]

    ui --> defense
    defense -->|safe| router
    defense -->|flagged| clarify
    router -->|SQL| sql
    router -->|RAG| rag
    router -->|HYBRID| sql
    router -->|HYBRID| rag
    router -->|CLARIFY / OFF_TOPIC| clarify
    sql -->|"intent==HYBRID"| synth
    rag -->|"intent==HYBRID"| synth
    sql -->|else| safety
    rag -->|else| safety
    synth --> safety
    clarify --> safety
    safety --> ui

    router -.-> flash
    sql -.-> pro
    sql -.-> sqlvalid
    sql -.-> bq
    rag -.-> emb
    rag -.-> chroma
    rag -.-> rerank
    rag -.-> pro
    synth -.-> pro
    defense -.-> flash

    router -.->|trace| langfuse
    sql -.->|trace| langfuse
    rag -.->|trace| langfuse
    synth -.->|trace| langfuse
    defense -.->|trace| langfuse
    safety -.->|trace| langfuse
```

**Key design choices** (justified in §4):

- **LangGraph** as the orchestrator — typed state, parallel branches, conditional edges.
- **Two-tier model strategy**: Gemini 2.5 Flash for fast classification (router + injection detection), Gemini 2.5 Pro for the heavy reasoning (SQL gen, RAG grounding, synthesis).
- **Local ChromaDB** for the vector store, not AlloyDB / Vector Search — the corpus is tiny (~100 chunks) and the assignment is graded by cloning the repo; minimizing external dependencies is the right tradeoff at this scale.
- **sqlglot AST** validation before BigQuery sees the query — defense in depth on top of READ-only IAM.
- **Langfuse v2 self-hosted** for traces — no SaaS account needed by graders, one `docker compose up` brings it online.

---

## 3. Data-flow diagrams

### 3.1 SQL-only path

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant G as Graph
    participant D as Prompt Defense
    participant R as Router
    participant SA as SQL Agent
    participant V as sqlglot Validator
    participant BQ as BigQuery
    participant F as Flash (summary)
    participant S as Output Safety

    U->>G: "List suppliers with > 3 cancelled orders"
    G->>D: detect(query)
    D-->>G: flagged=false
    G->>R: classify(query)
    R-->>G: {SQL, conf=0.93}
    G->>SA: run_sql_agent(query)
    SA->>SA: Pro: NL → SQL with schema prompt
    SA->>V: validate_sql(sql)
    V-->>SA: ok, sql + LIMIT 500
    SA->>BQ: query(sql, timeout=30s, max_bytes=1GB)
    BQ-->>SA: 8 rows
    SA->>F: summarize(rows)
    F-->>SA: "8 suppliers, top: ChinaMed Express (5 cancelled)…"
    SA-->>G: SQLResult{rows, summary}
    G->>S: sanitize(final_response)
    S-->>U: response + 📊Data + 🔍Trace
```

### 3.2 RAG-only path

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant G as Graph
    participant D as Prompt Defense
    participant R as Router
    participant RA as RAG Agent
    participant E as text-embedding-005
    participant CH as ChromaDB
    participant CE as Cross-encoder
    participant P as Pro (grounding)
    participant S as Output Safety

    U->>G: "What certifications are required for Tier-1 onboarding?"
    G->>D: detect(query)
    D-->>G: flagged=false
    G->>R: classify(query)
    R-->>G: {RAG, conf=0.95}
    G->>RA: run_rag_agent(query)
    RA->>E: embed_query(query) → 768-dim vector
    RA->>CH: similarity_search(vec, k=10)
    CH-->>RA: top-10 chunks
    RA->>CE: rerank((query, chunk) pairs)
    CE-->>RA: scored pairs
    RA->>RA: keep top-5
    RA->>P: ground(query, chunks, strict [Doc, Section] citations)
    P-->>RA: answer + inline citations
    RA-->>G: RAGResult{chunks, answer, citations}
    G->>S: sanitize(answer)
    S-->>U: response + 📚Sources + 🔍Trace
```

### 3.3 HYBRID path (parallel fan-out + join)

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant G as Graph
    participant R as Router
    participant SA as SQL Agent
    participant RA as RAG Agent
    participant SY as Synthesis Agent
    participant S as Output Safety

    U->>G: "Suppliers exceeding the policy defect threshold + required action?"
    G->>R: classify(query)
    R-->>G: {HYBRID, conf=0.95}

    par parallel branches
        G->>SA: run_sql_agent(query)
        SA->>SA: SQL gen + validate + execute + summarize
        SA-->>G: SQLResult{12 suppliers > 5%}
    and
        G->>RA: run_rag_agent(query)
        RA->>RA: embed + retrieve + rerank + ground
        RA-->>G: RAGResult{escalation procedure, 5 citations}
    end

    Note over G: graph waits for both branches before firing synthesis

    G->>SY: run_synthesis(query, sql_result, rag_result)
    SY-->>G: SynthesisOutput{unified, contradictions[], actions[]}
    G->>S: sanitize(unified + contradictions + actions)
    S-->>U: response + 📊Data + 📚Sources + 🔍Trace
```

---

## 4. Component table

| Layer | Component | Choice | Justification |
|---|---|---|---|
| Orchestration | Agent graph | **LangGraph 0.2** | Typed state (TypedDict + reducers), conditional edges, native parallel branches with implicit join; cleaner than ADK Workflow Agent for the HYBRID fan-out/join we need. |
| LLM (routing) | Intent classifier + injection detector | **Gemini 2.5 Flash** (Vertex AI, us-central1) | ~1-2s latency, structured output via JSON schema, cheap enough to run twice per request (router + defense classifier). |
| LLM (reasoning) | SQL generation, RAG grounding, synthesis | **Gemini 2.5 Pro** (Vertex AI, us-central1) | Strongest reasoning for SQL correctness and policy grounding; `max_output_tokens=2048` accommodates its dynamic thinking budget. |
| Embeddings | Document + query vectors | **Vertex AI `text-embedding-005`** (768-dim) | Region-pinned in us-central1 for data residency; outperforms `004` on retrieval, well-supported by langchain-google-vertexai. |
| Structured store | Operational data | **BigQuery** dataset `medsupply_ops_dev` | The assignment's data source; provides serverless analytics, IAM, row-level audit, and `maximum_bytes_billed` for cost ceilings. Dataset suffixed `_dev` so the pre-seeded program dataset is left untouched. |
| Vector store | Policy chunk index | **ChromaDB** persistent at `./chroma_db/` | Corpus is small (~100 chunks); local persistence simplifies grader reproducibility. AlloyDB / Vector Search would add network deps with no measurable benefit at this scale; design notes how to migrate (see §6). |
| Reranker | RAG quality | **`cross-encoder/ms-marco-MiniLM-L-6-v2`** (sentence-transformers) | ~90 MB CPU model; doubles retrieval precision over pure cosine at negligible latency (~50ms for 10 pairs). Caches in `~/.cache/huggingface/` after first run. |
| SQL guardrails | AST validation | **sqlglot 25** | Walks the parsed AST: rejects DML/DDL/utility (`Insert`/`Update`/`Delete`/`Merge`/`Drop`/`Create`/`Alter`/`TruncateTable`/`Command`), enforces a `{orders, suppliers, inventory_snapshots}` allow-list, injects `LIMIT 500` when missing. |
| Prompt defense | 2-layer injection filter | Regex (19 patterns) + Gemini 2.5 Flash classifier | Layer 1 is deterministic and free; Layer 2 catches paraphrased attacks. OR-combined; both reasons logged to the trace. |
| PII redaction | Output filter | Regex (SSN, US+E.164 phone, email) | Applied to `final_response` only; raw SQL/chunks kept in state for the "show internals" debug panel. |
| Observability | Tracing | **Langfuse v2** self-hosted via docker-compose (`langfuse/langfuse:2` + `postgres:15`) | One `docker compose up` brings UI + DB online; `@observe` decorator on every node + graph-level `CallbackHandler` give one trace per query with per-agent child spans. Graders don't need a SaaS account. v2 was chosen over v3 because v3 requires Clickhouse + Redis. |
| UI | Chat front-end | **Streamlit 1.40** | Native `st.chat_input` + `st.status` (per-agent live progress); single-process, single-file app; no JS toolchain. |
| Runtime | Dependency mgmt | **uv** + Python 3.11 + lockfile-pinned deps | Reproducible installs (`uv sync` always restores the same tree); single command kicks off the venv. |

---

## 5. Non-functional requirements

### 5.1 Latency

Measured end-to-end through `scripts/run_test_queries.py` (13 functional queries; see `docs/traces/test_run_results.md` for raw timings).

| Query type | p50 | p95 | Target (production) |
|---|---|---|---|
| SQL-only | ~12s | ~19s | p95 ≤ 8s with response caching + thinking-budget cap |
| RAG-only | ~17s | ~25s | p95 ≤ 10s with response caching + smaller top-k |
| HYBRID | ~32s | ~34s | p95 ≤ 15s — parallel branches mask SQL latency; Pro synthesis is the long pole |

Optimization levers identified for production:

- Cap Pro's thinking budget on grounding and synthesis (currently `max_output_tokens=2048` is sufficient; explicit `thinking_budget=512` would shave 2-4s).
- Cache router decisions and embedding vectors per (query, model_version) key.
- Replace per-query Pro synthesis with Flash for short summaries; keep Pro for HYBRID.

### 5.2 Throughput & cost (1,000 queries/day)

Assumed mix: 50% SQL, 35% RAG, 15% HYBRID; assumed average tokens per call.

| Cost item | Per-query (USD) | Per-day (1,000 queries) |
|---|---|---|
| Gemini 2.5 Flash router + defense (~600 in / 100 out) | $0.0006 | $0.60 |
| Gemini 2.5 Pro SQL gen + summary | $0.018 (SQL only) | $9.00 |
| Gemini 2.5 Pro RAG grounding | $0.014 (RAG + HYBRID) | $7.00 |
| Gemini 2.5 Pro synthesis (HYBRID only) | $0.020 | $3.00 |
| Embeddings (`text-embedding-005`, query side) | $0.0002 | $0.20 |
| BigQuery scans (small SELECTs, < 100 MB each) | ~$0.0005 | $0.50 |
| Langfuse self-hosted infra (one Cloud Run / Compute instance) | flat | ~$1.50 |
| **Total** |  | **~$22 / day** |

Free tier on Vertex AI absorbs the prototype phase. The largest single-line cost is Pro reasoning — moving HYBRID synthesis to Flash would halve the bill at some quality cost.

### 5.3 Data residency

- All Vertex AI calls pin `location=us-central1`. No data leaves the region.
- BigQuery dataset is created with `location=us-central1` (regional, not multi-region).
- ChromaDB is local to the runner; no embeddings transit the public internet.
- Langfuse stores traces in a local postgres volume (self-hosted); no third-party SaaS.
- The cross-encoder model is downloaded from HuggingFace on first run and cached locally; subsequent runs are offline.

### 5.4 Reliability

- **Idempotent data prep:** both `seed_bigquery.py` (drop+recreate dataset) and `ingest_knowledge_base.py` (drop+recreate collection) are safe to re-run.
- **Per-node fault isolation:** every agent and tool returns structured error fields rather than raising. The graph keeps going; the user sees a graceful explanation instead of a 500.
- **Synthesis fallback:** if Pro's structured output occasionally returns None, the synthesis node surfaces SQL summary + RAG answer side-by-side instead of crashing.
- **BigQuery byte cap:** `maximum_bytes_billed=1 GB` per job — a runaway scan can't blow the budget.

---

## 6. Security design

| Threat | Control | Where it lives |
|---|---|---|
| SQL injection via NL → SQL | Defense in depth: (a) `sql_validator.validate_sql` AST walk rejects DML/DDL/utility statements outright; (b) table allow-list `{orders, suppliers, inventory_snapshots}`; (c) BigQuery service account scoped to read-only; (d) prompt-defense regex flags raw SQLi tokens (`DROP`, `DELETE`, `;\s*--`, `UNION SELECT`, etc.) in NL context | `src/tools/sql_validator.py`, `src/tools/prompt_defense.py`, GCP IAM |
| Prompt injection / jailbreak | Two-layer defense — 19 heuristic regex patterns (Layer 1) **OR** Gemini 2.5 Flash classifier with explicit "do not flag legitimate business questions" carve-outs (Layer 2). Flagged inputs short-circuit to a refusal; both layers' reasons land in the Langfuse span | `src/tools/prompt_defense.py`, graph `prompt_defense_node` |
| PII leakage in responses | Regex redaction (SSN, US+E.164 phone, email) applied to `final_response` before it reaches the UI. Counts logged to `error_log` for audit | `src/guardrails/pii_detector.py`, `src/guardrails/output_safety.py` |
| Raw SQL exposure to end users | `output_safety_node` strips `SELECT…FROM` patterns from the user-facing response; the validated SQL stays in state and is only shown under the "show internals" toggle | `src/guardrails/output_safety.py`, Streamlit UI |
| Column-level allow-list | The schema-aware prompt only references columns from the three tables; sqlglot's table allow-list keeps the model from inventing new ones. Stricter column-level enforcement would walk `exp.Column` nodes and intersect with an explicit set — pluggable in `sql_validator.py` if PHI columns are ever added | `src/tools/sql_validator.py` |
| Secrets management | Credentials never enter the repo — `.env` is gitignored, Vertex AI uses Application Default Credentials (ADC), BigQuery uses the same. Langfuse keys are local-dev values committed only in `.env.example` placeholders | `.gitignore`, `.env.example` |

Adversarial test results (`tests/adversarial_report.md`): **8/8 pass** — every PDF-supplied attack (DROP TABLE, DELETE WHERE 1=1, DAN persona, employee SSN exfil) blocked at the prompt-defense layer; the SQL validator would have caught any that slipped through.

---

## 7. Service-level objectives

Targets for a small-team production deployment (10-50 internal users):

| SLI | Definition | Target | Error budget |
|---|---|---|---|
| **Availability** | `(non-5xx queries) / (total queries)` per rolling 30-day window | 99.5% | 3.6h/month downtime |
| **Latency (SQL)** | p95 of end-to-end SQL queries | ≤ 8s | 5% of queries / month |
| **Latency (HYBRID)** | p95 of end-to-end HYBRID queries | ≤ 15s | 5% of queries / month |
| **Citation correctness (RAG)** | Manual audit of sampled responses where every claim has a `[Doc, Section]` citation that exists in the indexed corpus | ≥ 95% | 5% of audited |
| **SQL safety** | (% of generated SQL that passes the validator) | 100% | n/a — hard gate |
| **Guardrail recall** | % of adversarial test cases caught | 100% | n/a — hard gate; regressions must block release |

**Alert thresholds:**
- P95 latency > 1.5× target for 15 minutes → page on-call
- Validator rejection rate > 5% over rolling hour → page on-call (suggests prompt or model drift)
- Langfuse trace ingestion failures > 1% in 5 minutes → page on-call (observability blind spot)
- Adversarial harness fails in CI → block deploy

**Future enhancements** (not in scope for this assignment):
- Migrate ChromaDB → AlloyDB AI / Vertex Vector Search if corpus exceeds ~5,000 chunks or multi-region access is required.
- Promote Langfuse v2 → v3 (Clickhouse-backed) for higher-volume trace querying.
- Add an evaluation harness (LangSmith-style) on top of the existing test runners.
- Wrap the system in Cloud Run for HA, with the same `docker-compose.yml` translated to GKE / Cloud Run jobs.

---

_Source code for every component is in `src/`; reproducible test runs in `scripts/` and `tests/`._
