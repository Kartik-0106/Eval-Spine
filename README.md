# 🧬 Eval Spine — AI Evaluation Harness

**Eval Spine** is a production-ready evaluation harness ("eval spine") that automatically
scores an AI customer-support agent against a curated golden dataset before every
deployment, and **blocks the CI/CD pipeline** if quality drops below a configurable bar.

It answers one question, continuously and automatically: *"Is this version of our agent
good enough to ship?"*

```
Golden Dataset (Postgres) ──▶ Evaluation Engine ──▶ LLM-as-a-Judge (Pydantic AI)
        ▲                            │                         │
        │                            ▼                         ▼
   35 curated examples        Runs agent-under-test    Structured JudgeVerdict
                                      │                 (accuracy, correctness,
                                      ▼                  helpfulness, tone,
                            Aggregate Metrics            hallucination)
                                      │
                    ┌─────────────────┼─────────────────┐
                    ▼                                    ▼
           FastAPI Dashboard                    Deployment Gate (CLI)
        (visualize runs & results)         avg score ≥ 8/10 → CI passes
                                            avg score < 8/10 → CI blocked
```

---

## Table of Contents

1. [Features](#features)
2. [Architecture](#architecture)
3. [Project Layout](#project-layout)
4. [Quickstart](#quickstart)
5. [Configuration](#configuration)
6. [Golden Dataset](#golden-dataset)
7. [LLM-as-a-Judge](#llm-as-a-judge)
8. [Evaluation Engine & Metrics](#evaluation-engine--metrics)
9. [Deployment Gate](#deployment-gate)
10. [Dashboard & API](#dashboard--api)
11. [CI/CD Integration (GitHub Actions)](#cicd-integration-github-actions)
12. [Testing](#testing)
13. [Extending Eval Spine](#extending-eval-spine)
14. [Troubleshooting](#troubleshooting)

> **Running locally or deploying to Vercel?** See [`DEPLOYMENT.md`](./DEPLOYMENT.md) for
> a full step-by-step guide, including Vercel-specific setup (`vercel.json`,
> `api/index.py`) and important caveats about running LLM evaluations on serverless
> functions.

---

## Features

- ✅ **Golden Dataset** — 35 curated, realistic customer-support conversations stored in
  PostgreSQL, each with a customer message, correct intent, ideal reply, and expected
  structured output.
- ✅ **LLM-as-a-Judge** — Claude or GPT scores every agent response on **accuracy,
  correctness, helpfulness, tone, and hallucination**, returning a strictly-typed
  `JudgeVerdict` via **Pydantic AI** (no free-text parsing, no guesswork).
- ✅ **Evaluation Engine** — async orchestration that runs the agent-under-test across
  the full dataset with bounded concurrency, retries, and per-example failure isolation.
- ✅ **Rich Metrics** — overall accuracy, intent-classification accuracy, average LLM
  score, hallucination rate, failed-response count, and run-over-run trend data.
- ✅ **Deployment Gate** — a single, explicit policy (`avg score ≥ 8/10`, hallucination
  rate capped, intent accuracy floor) that returns a machine-checkable pass/fail.
- ✅ **FastAPI Dashboard** — a server-rendered dashboard plus a full JSON API for run
  history, per-example results, and trend charts.
- ✅ **GitHub Actions Integration** — a ready-to-use workflow that seeds the dataset,
  runs the full evaluation, and **fails the pipeline** if the gate doesn't pass.
- ✅ **Clean Architecture** — config, db, schemas, dataset, agent, judge, engine, gate,
  and API are all independent, testable modules with a single responsibility each.
- ✅ **27 unit tests**, structured logging, typed configuration, and a pluggable
  `SupportAgent` interface so you can swap in your real production agent.

---

## Architecture

Eval Spine follows a layered, dependency-inverted design:

| Layer | Module | Responsibility |
|---|---|---|
| Configuration | `eval_spine.config` | Typed, validated settings from env vars (`pydantic-settings`) |
| Persistence | `eval_spine.db` | SQLAlchemy models + session management (PostgreSQL) |
| Data contracts | `eval_spine.schemas` | Pydantic models for golden examples, judge output, metrics |
| Golden Dataset | `eval_spine.golden_dataset` | Seed data + idempotent DB loader |
| Agent under test | `eval_spine.agent` | `SupportAgent` protocol + default LLM-backed implementation |
| Judge | `eval_spine.judge` | Pydantic AI–powered LLM-as-a-Judge |
| Engine | `eval_spine.engine` | Orchestration (`EvaluationEngine`) + pure metric math (`metrics_calculator`) |
| Gate | `eval_spine.gate` | Deployment pass/fail policy, used by both CLI and API |
| API | `eval_spine.api` | FastAPI app: JSON API + HTML dashboard |
| CLI | `eval_spine.cli` | `eval-spine` command used interactively and by CI |

The **Evaluation Engine** depends only on the `SupportAgent` protocol, not any concrete
LLM client — so plugging in your *real* production agent (an internal API, a LangGraph
app, a RAG pipeline, etc.) is a one-class swap in `eval_spine/agent/target_agent.py`.

---

## Project Layout

```
eval-spine/
├── src/eval_spine/
│   ├── config.py                 # Settings (pydantic-settings)
│   ├── logging_config.py         # Structured logging setup
│   ├── cli.py                    # `eval-spine` CLI entrypoint
│   ├── db/
│   │   ├── models.py             # SQLAlchemy ORM models
│   │   └── session.py            # Engine/session management
│   ├── schemas/
│   │   ├── golden_dataset.py     # GoldenExampleSchema (I/O)
│   │   ├── judge.py              # JudgeVerdict (Pydantic AI output_type)
│   │   └── metrics.py            # API/response schemas
│   ├── golden_dataset/
│   │   ├── seed_data.py          # 35 curated examples
│   │   └── loader.py             # Idempotent seed/load into Postgres
│   ├── agent/
│   │   └── target_agent.py       # SupportAgent protocol + LLM-backed impl
│   ├── judge/
│   │   └── llm_judge.py          # Pydantic AI judge agent
│   ├── engine/
│   │   ├── evaluation_engine.py  # Orchestration
│   │   └── metrics_calculator.py # Pure aggregate-metric functions
│   ├── gate/
│   │   └── deployment_gate.py    # Pass/fail policy
│   └── api/
│       ├── main.py               # FastAPI app factory
│       ├── routes/
│       │   ├── health.py
│       │   ├── evaluations.py    # JSON API
│       │   └── dashboard.py      # HTML dashboard
│       └── templates/            # Jinja2 templates
├── tests/                        # 27 unit tests (pytest)
├── scripts/
│   ├── init_db.py                # DB init + seed convenience script
│   └── run_local_dashboard.sh    # Local dev server
├── .github/workflows/eval-gate.yml  # CI evaluation + deployment gate
├── pyproject.toml
├── requirements.txt
├── .env.example
└── README.md
```

---

## Quickstart

### 1. Prerequisites

- Python 3.11+
- PostgreSQL 14+ (or use the `docker run` snippet below)
- An Anthropic and/or OpenAI API key

### 2. Install

```bash
git clone <this-repo> eval-spine && cd eval-spine
python -m venv .venv && source .venv/bin/activate
pip install -e .
```

### 3. Start PostgreSQL (skip if you already have one)

```bash
docker run --name eval-spine-pg -e POSTGRES_USER=eval_user \
  -e POSTGRES_PASSWORD=eval_password -e POSTGRES_DB=eval_spine \
  -p 5432:5432 -d postgres:16
```

### 4. Configure

```bash
cp .env.example .env
# then edit .env: set ANTHROPIC_API_KEY / OPENAI_API_KEY, DATABASE_URL, etc.
```

### 5. Initialize the database and seed the golden dataset

```bash
eval-spine init-db
eval-spine seed-dataset
```

### 6. Run an evaluation

```bash
eval-spine run-eval --label "manual-test"
```

You'll see a summary like:

```
----------------------------------------------------------------------
Evaluation Run: 3f9a... (label=manual-test)
Agent model: claude-sonnet-4-6  |  Judge model: claude-sonnet-4-6
Total examples:       35
Overall accuracy:     91.43%
Intent accuracy:      94.29%
Average LLM score:    8.62 / 10
Hallucination rate:   2.86%
Failed responses:     3 / 35
----------------------------------------------------------------------
```

### 7. Launch the dashboard

```bash
uvicorn eval_spine.api.main:app --reload
# open http://localhost:8000
```

### 8. Enforce the deployment gate locally

```bash
eval-spine ci-gate --label "pre-deploy-check"
echo $?   # 0 = gate passed, 1 = gate blocked
```

---

## Configuration

All configuration lives in environment variables (see `.env.example`), loaded via
`eval_spine.config.Settings` (pydantic-settings). Key groups:

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `postgresql://eval_user:eval_password@localhost:5432/eval_spine` | Postgres connection string |
| `JUDGE_PROVIDER` / `JUDGE_MODEL` | `anthropic` / `claude-sonnet-4-6` | LLM-as-a-Judge model |
| `AGENT_PROVIDER` / `AGENT_MODEL` | `anthropic` / `claude-sonnet-4-6` | Agent-under-test model (if using the default LLM-backed agent) |
| `MIN_AVERAGE_SCORE` | `8.0` | Deployment gate: minimum average judge score (0-10) |
| `MAX_HALLUCINATION_RATE` | `0.05` | Deployment gate: maximum allowed hallucination rate |
| `MIN_INTENT_ACCURACY` | `0.85` | Deployment gate: minimum intent-classification accuracy |
| `EVAL_CONCURRENCY` | `5` | Max concurrent judge calls during a run |

All values are validated at startup (e.g. `MIN_AVERAGE_SCORE` must be in `[0, 10]`,
rate/accuracy fields must be fractions in `[0, 1]`) — invalid config fails fast.

---

## Golden Dataset

35 hand-curated customer-support conversations live in
`src/eval_spine/golden_dataset/seed_data.py`, spanning: billing, refunds, shipping,
account access, technical issues, cancellations, product questions, complaints, and
feature requests — at `easy`, `medium`, and `hard` difficulty.

Each record (`GoldenExampleSchema`) contains:

```python
GoldenExampleSchema(
    external_id="CS-001",
    customer_message="I was charged twice for my subscription this month...",
    correct_intent="billing_duplicate_charge",
    ideal_reply="I'm sorry for the trouble — I can see the duplicate charge...",
    expected_structured_output={"action": "issue_refund", "priority": "high"},
    category="billing",
    difficulty="easy",
)
```

Seeding is **idempotent**: `eval-spine seed-dataset` upserts by `external_id`, so you can
safely edit `seed_data.py` and re-run it — existing records update in place, no
duplicates. To extend the dataset, add more `GoldenExampleSchema` entries to the list
and re-seed.

---

## LLM-as-a-Judge

`eval_spine.judge.llm_judge.LLMJudge` wraps a **Pydantic AI** `Agent` configured with
`output_type=JudgeVerdict`, so the judge model's output is *guaranteed* to be valid,
strictly-typed JSON — no manual parsing, no silent format drift.

`JudgeVerdict` (`eval_spine/schemas/judge.py`):

```python
class JudgeVerdict(BaseModel):
    accuracy_score: float        # 0-10
    correctness_score: float     # 0-10
    helpfulness_score: float     # 0-10
    tone_score: float            # 0-10
    hallucination_detected: bool
    predicted_intent_match: bool
    reasoning: str
```

- `overall_score` is a weighted composite (accuracy 35%, correctness 30%, helpfulness
  20%, tone 15%) — this weighting reflects that a friendly but *wrong* answer is worse
  than a correct but slightly blunt one.
- A `model_validator` **caps** `accuracy_score`/`correctness_score` at 4.0 whenever
  `hallucination_detected=True`, guarding against judge inconsistency (an LLM
  occasionally scoring a fabrication highly on "accuracy" by mistake).
- Switch providers with `JUDGE_PROVIDER=openai` / `JUDGE_MODEL=gpt-4o` — Pydantic AI
  handles the provider-specific plumbing.

---

## Evaluation Engine & Metrics

`EvaluationEngine.run()` (`eval_spine/engine/evaluation_engine.py`):

1. Loads every `GoldenExample` from Postgres.
2. Creates an `EvaluationRun` row (tracks label, models used, start time).
3. For each example, concurrently (bounded by `EVAL_CONCURRENCY`):
   - Calls the agent-under-test (`SupportAgent.respond`).
   - Sends the candidate + reference to the `LLMJudge`.
   - Persists an `EvaluationResult` row with all five scores + reasoning.
   - **Agent or judge failures are captured as failed results**, not crashes — one bad
     example never aborts the whole run.
4. Computes aggregate metrics (`metrics_calculator.compute_aggregate_metrics`, a pure
   function with no I/O — fully unit-tested) and writes them onto the `EvaluationRun`.

**Metrics produced per run:**

| Metric | Meaning |
|---|---|
| `overall_accuracy` | Fraction of examples that "passed" (no hallucination + score ≥ 6) |
| `intent_accuracy` | Fraction where the agent's predicted intent matched the golden intent |
| `average_llm_score` | Mean of the composite judge score (0-10) across all examples |
| `hallucination_rate` | Fraction of responses the judge flagged as hallucinating |
| `failed_count` | Count of examples that did not pass |

Trend data (`GET /api/v1/trends`) lets you plot these metrics run-over-run to catch
regressions before they compound.

---

## Deployment Gate

`eval_spine.gate.deployment_gate.evaluate_gate()` is the single source of truth for
"is this good enough to ship?" — used identically by the CLI (`eval-spine ci-gate`) and
the API (`GET /api/v1/runs/{id}/gate`), so there is never a mismatch between what CI
enforces and what the dashboard reports.

**All three checks must pass:**

```python
average_llm_score      >= MIN_AVERAGE_SCORE       # default 8.0 / 10
hallucination_rate      <= MAX_HALLUCINATION_RATE   # default 5%
intent_accuracy        >= MIN_INTENT_ACCURACY      # default 85%
```

`eval-spine ci-gate` runs the full evaluation and **exits with status code `1`** if the
gate fails — this is what makes it CI-blocking.

---

## Dashboard & API

Run `uvicorn eval_spine.api.main:app --reload` and visit `http://localhost:8000`.

- **`/`** — latest run summary, gate status, and full run history.
- **`/runs/{run_id}`** — per-example breakdown: every score, hallucination flags, and
  the judge's reasoning for each result, sorted worst-first so regressions jump out.
- **`/api/docs`** — interactive OpenAPI docs (Swagger UI) for the JSON API.

**JSON API** (`/api/v1/...`):

| Endpoint | Description |
|---|---|
| `GET /api/v1/runs` | List all evaluation runs (summary) |
| `GET /api/v1/runs/{id}` | Full metrics for one run |
| `GET /api/v1/runs/{id}/results` | Every per-example result for a run |
| `GET /api/v1/runs/{id}/gate` | Deployment gate decision for a run |
| `GET /api/v1/trends?limit=20` | Time-series metrics across recent runs |
| `GET /api/v1/golden-dataset` | The current golden dataset |
| `POST /api/v1/runs?label=...` | Trigger a new evaluation run (blocking; see docstring) |

---

## CI/CD Integration (GitHub Actions)

`.github/workflows/eval-gate.yml` runs on every push/PR to `main` and before deploy:

1. Spins up an ephemeral PostgreSQL service container.
2. Installs the package and runs the unit test suite (`pytest`).
3. Lints with `ruff` (non-blocking).
4. Initializes the schema and seeds the golden dataset.
5. Runs `eval-spine ci-gate --label "$GITHUB_SHA"` — the full evaluation + gate check.
6. If the gate step fails, the job fails, and the downstream `deploy` job (which
   `needs: evaluate`) **never runs** — deployment is blocked.

**Required repository secrets:** `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` (only the one
matching your configured `JUDGE_PROVIDER`/`AGENT_PROVIDER` is strictly required).

Add real deployment steps (Docker build/push, `kubectl apply`, `flyctl deploy`, etc.) in
the `deploy` job — it's stubbed out and only runs when `evaluate` succeeds.

---

## Testing

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

27 tests cover:

- `metrics_calculator` — aggregate math (accuracy, intent accuracy, hallucination rate,
  rounding) against hand-computed expected values.
- `JudgeVerdict` — composite score weighting, hallucination score-capping, `passed`
  logic, and Pydantic validation boundaries.
- `deployment_gate` — every pass/fail branch, including a regression test for a
  `0.0 or default` falsy-value bug (a real bug caught and fixed during development —
  see `test_gate_passes_with_zero_hallucination_rate`).
- `golden_dataset` — dataset integrity (≥30 examples, unique IDs, required fields) and
  idempotent seed/upsert behavior against a real (in-memory SQLite) database.
- `config` — settings validation boundaries.

Tests use an in-memory SQLite database for speed; application code is dialect-agnostic
(pure SQLAlchemy Core/ORM), so this doesn't hide Postgres-specific issues in practice —
CI additionally runs everything against a real ephemeral Postgres container.

---

## Extending Eval Spine

**Plug in your real production agent** — implement the `SupportAgent` protocol:

```python
from eval_spine.schemas.metrics import AgentOutput

class MyProductionAgent:
    def respond(self, customer_message: str) -> AgentOutput:
        # call your real agent/API here
        return AgentOutput(response_text=..., predicted_intent=..., structured_output=...)
```

Then pass it explicitly: `EvaluationEngine(session, agent=MyProductionAgent())`, or swap
the `get_agent()` factory in `eval_spine/agent/target_agent.py`.

**Add more golden examples** — append `GoldenExampleSchema` entries to
`golden_dataset/seed_data.py` and re-run `eval-spine seed-dataset`.

**Tighten or loosen the gate** — adjust `MIN_AVERAGE_SCORE`, `MAX_HALLUCINATION_RATE`,
`MIN_INTENT_ACCURACY` in `.env` / CI secrets — no code changes needed.

**Swap the judge model/provider** — set `JUDGE_PROVIDER=openai` and `JUDGE_MODEL=gpt-4o`
(or any Pydantic-AI-supported model string).

---

## Troubleshooting

- **`sqlite3.OperationalError: no such table`** — you called engine/loader code without
  `init_db()` first; the CLI and API call it automatically, direct scripts must call it
  explicitly.
- **`ValidationError` on Settings** — check `.env` against `.env.example`; numeric
  thresholds must be within documented ranges (scores 0-10, rates 0-1).
- **Gate always blocked despite good scores** — double-check `MAX_HALLUCINATION_RATE`
  and `MIN_INTENT_ACCURACY` aren't set too strictly for your agent's current maturity;
  the gate is deliberately conservative by default.
- **Anthropic/OpenAI auth errors in CI** — confirm the relevant API key secret is set in
  your repository's Actions secrets and matches `JUDGE_PROVIDER`/`AGENT_PROVIDER`.
