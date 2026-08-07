# Deployment Guide

This document covers two things: running Eval Spine **locally**, and deploying the
**dashboard/API** to **Vercel**.

> **Read this first:** Vercel is a serverless platform built for short-lived HTTP
> requests. Vercel Hobby-tier functions time out at **10 seconds** (Pro: 60s,
> Enterprise: up to 900s). A full evaluation run — 35 examples × 2 LLM calls each
> (agent + judge) — realistically takes **1-5+ minutes**. That means:
>
> - ✅ **Deploy to Vercel:** the read-only dashboard and JSON API (`GET /`, `GET /runs/*`,
>   `GET /api/v1/*`) — viewing results of runs that already happened.
> - ❌ **Don't run evaluations on Vercel:** `eval-spine ci-gate` / `eval-spine run-eval`
>   / `POST /api/v1/runs` will very likely time out on Vercel. Keep running evaluations
>   in **GitHub Actions** (already set up in `.github/workflows/eval-gate.yml`) or on a
>   normal VM/server — both write to the same Postgres database Vercel reads from.

---

## Part 1 — Run Locally

### 1. Prerequisites

- Python 3.11 or newer (`python3 --version`)
- PostgreSQL 14+ — either installed locally, or via Docker (recommended)
- An Anthropic API key and/or OpenAI API key
- `git` (optional, if you're not just unzipping the folder)

### 2. Unzip / clone the project

```bash
unzip eval-spine.zip
cd eval-spine
```

### 3. Create a virtual environment and install the package

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install --upgrade pip
pip install -e ".[dev]"          # installs eval-spine + dev/test tools
```

This registers the `eval-spine` CLI command inside your venv.

### 4. Start PostgreSQL

**Option A — Docker (fastest):**

```bash
docker run --name eval-spine-pg \
  -e POSTGRES_USER=eval_user \
  -e POSTGRES_PASSWORD=eval_password \
  -e POSTGRES_DB=eval_spine \
  -p 5432:5432 -d postgres:16
```

**Option B — a Postgres you already have:** just create a database and user, and use
its connection string in step 5.

### 5. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and set at minimum:

```bash
DATABASE_URL=postgresql://eval_user:eval_password@localhost:5432/eval_spine
ANTHROPIC_API_KEY=sk-ant-...          # or OPENAI_API_KEY, matching JUDGE_PROVIDER
JUDGE_PROVIDER=anthropic
JUDGE_MODEL=claude-sonnet-4-6
AGENT_PROVIDER=anthropic
AGENT_MODEL=claude-sonnet-4-6
```

### 6. Initialize the database and seed the golden dataset

```bash
eval-spine init-db
eval-spine seed-dataset
```

You should see: `Seeded 35 golden dataset examples.`

### 7. Run the test suite (optional, but confirms your setup is healthy)

```bash
pytest tests/ -v
```

All 27 tests should pass — they use an in-memory SQLite DB, so they run even without
Postgres up.

### 8. Run an evaluation

```bash
eval-spine run-eval --label "local-test"
```

This calls your configured agent + judge models across all 35 examples and prints a
summary (accuracy, intent accuracy, average score, hallucination rate).

### 9. Launch the dashboard

```bash
uvicorn eval_spine.api.main:app --reload
```

Open **http://localhost:8000** — you'll see the run you just created. Click into it for
the per-example breakdown. API docs are at **http://localhost:8000/api/docs**.

### 10. (Optional) Try the deployment gate locally

```bash
eval-spine ci-gate --label "pre-deploy-check"
echo $?      # 0 = passed, 1 = blocked
```

---

## Part 2 — Deploy the Dashboard to Vercel

### Step 0 — What you'll need

- A [Vercel](https://vercel.com) account
- A **cloud-hosted Postgres** database reachable from the internet (Vercel functions
  are stateless and can't use a `localhost` database). Easiest free options:
  - [Neon](https://neon.tech) (serverless Postgres, generous free tier)
  - [Supabase](https://supabase.com)
  - Vercel's own **Vercel Postgres** (Storage tab in your Vercel project)
- The [Vercel CLI](https://vercel.com/docs/cli): `npm install -g vercel`

The project already includes everything Vercel needs:
- `api/index.py` — imports the FastAPI `app` as the serverless entrypoint
- `vercel.json` — routes all requests to that entrypoint
- `.vercelignore` — keeps tests/venv/etc. out of the deployment bundle
- `requirements.txt` — Vercel's Python runtime installs from this automatically

### Step 1 — Point the project at your cloud Postgres

Create a database on Neon/Supabase/Vercel Postgres and copy its connection string
(looks like `postgresql://user:pass@host:5432/dbname?sslmode=require`).

### Step 2 — Seed that database

Run this **from your local machine** (not Vercel) — it only needs to happen once,
against the same `DATABASE_URL` you'll give Vercel:

```bash
DATABASE_URL="postgresql://user:pass@host:5432/dbname?sslmode=require" eval-spine init-db
DATABASE_URL="postgresql://user:pass@host:5432/dbname?sslmode=require" eval-spine seed-dataset
```

### Step 3 — Log in and link the project

```bash
cd eval-spine
vercel login
vercel link          # follow prompts to create/select a Vercel project
```

### Step 4 — Set environment variables on Vercel

Either via CLI:

```bash
vercel env add DATABASE_URL production
vercel env add ANTHROPIC_API_KEY production
vercel env add OPENAI_API_KEY production
vercel env add JUDGE_PROVIDER production
vercel env add JUDGE_MODEL production
vercel env add AGENT_PROVIDER production
vercel env add AGENT_MODEL production
```

...or in the Vercel dashboard: **Project → Settings → Environment Variables**, and add
the same keys from your `.env` file. (The dashboard/API only *reads* existing runs, so
technically it doesn't need the LLM keys to render pages — but set them anyway if you
plan to use `POST /api/v1/runs` for small/quick manual test runs.)

### Step 5 — Deploy

```bash
vercel --prod
```

Vercel will build using `vercel.json`, install `requirements.txt`, and deploy
`api/index.py` as a Python serverless function. You'll get a URL like
`https://eval-spine.vercel.app`.

### Step 6 — Verify

- `https://<your-app>.vercel.app/health` → `{"status": "ok", ...}`
- `https://<your-app>.vercel.app/` → dashboard, showing runs seeded/created via GitHub
  Actions or your local machine
- `https://<your-app>.vercel.app/api/docs` → Swagger UI

### Step 7 — Keep evaluations running in GitHub Actions, gated before deploy

Your GitHub Actions workflow (`.github/workflows/eval-gate.yml`) should point at the
**same cloud Postgres** (set `DATABASE_URL` as a GitHub Actions secret instead of using
the ephemeral `postgres:16` service container) so that runs created by CI show up in
your live Vercel dashboard:

```yaml
env:
  DATABASE_URL: ${{ secrets.DATABASE_URL }}   # your Neon/Supabase URL, not the local service container
```

Then wire actual deployment (e.g. `vercel --prod --token=$VERCEL_TOKEN`) into the
`deploy` job, which only runs `if: needs.evaluate.result == 'success'` — i.e., Vercel
deployment itself becomes gated on the evaluation passing.

### Notes & gotchas

- **Cold starts**: serverless functions spin down when idle; the first request after a
  while may take a couple seconds longer.
- **Connection pooling**: serverless functions can open many short-lived DB
  connections. Neon/Supabase both support pooled connection strings (often on a
  different port, e.g. `...-pooler.../...`) — use the pooled URL for `DATABASE_URL` in
  Vercel to avoid exhausting your Postgres connection limit.
- **`POST /api/v1/runs` on Vercel**: fine for a tiny smoke test (a handful of examples),
  but do not rely on it for full 35-example runs — use GitHub Actions or a real server
  for that.
