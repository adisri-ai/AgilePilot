# AgilePilot 🚀

**Production-Grade Multi-Agent Spec-to-Sprint Refinement Platform**

AgilePilot transforms rough Product Requirements Documents (PRDs) into structured, reviewed, and story-pointed Agile backlogs in seconds—complete with live Server-Sent Events (SSE) streaming, Human-in-the-Loop (HITL) editing, and distributed fault tolerance.

---

## 🛠️ Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend & API** | Python 3.12, FastAPI, Pydantic v2, Uvicorn |
| **AI & Multi-Agent Orchestration** | LangGraph, LangChain, Groq (`qwen/qwen3.8-27b` / multi-model routing) |
| **Persistence & State** | PostgreSQL, LangGraph `PostgresSaver`, Redis (Caching, Rate Limiting, Pub/Sub, Queues) |
| **Architecture & Patterns** | Clean / Hexagonal Architecture (Ports & Adapters), Dependency Injection |
| **Security & Auth** | JWT (Access & Refresh Tokens), Multi-Tenant `user:project:run` Checkpoint Scoping |
| **Frontend** | React (JSX), SSE (EventSource) |
| **DevOps & Testing** | Docker Compose, Pytest, `pytest-asyncio`, `httpx` |

---

## 🧠 Multi-Agent Architecture (LangGraph)

AgilePilot orchestrates **5 core agentic workflow patterns** inside a single stateful LangGraph pipeline:

```text
  PRD Input
      │
      ▼
[ decompose_prd ]  ── Sequential Generation (Product Manager Agent)
      │
      ├──► [ qa_review ]        ─┐
      ├──► [ security_review ]   ├── Parallel Fan-Out / Fan-In (Specialist Reviewers)
      └──► [ ux_review ]        ─┘
      │
      ▼
[ poker_debate ]   ── Collaborative Debate & Self-Reflection Consensus Loop
      │               (loops up to `max_debate_rounds` if vote spread > 2 steps)
      ▼
[ approval_gate ]  ── Human-in-the-Loop (HITL) Interrupt Gate
      │               (humans inspect, edit stories/points via PATCH with Optimistic Locking)
      ▼
[ export_stories ] ── Issue Tracker Adapter Export (Hexagonal Port)
```

1. **Sequential Generation (`decompose_prd`):** Breaks raw PRD text into structured `UserStory` objects with acceptance criteria.
2. **Parallel Fan-Out / Fan-In:** Runs **QA**, **Security**, and **UX** specialist reviewer agents concurrently for lower latency and diverse critique.
3. **Collaborative Debate (`poker_debate`):** Agents cast Planning Poker estimates and debate discrepancies across stories.
4. **Self-Reflection / Consensus Loop:** Automatically flags `needs_spike` stories or loops for another debate round when estimation spread exceeds the consensus threshold.
5. **Human-in-the-Loop (HITL) Interrupt Gate:** Pauses graph execution via LangGraph checkpoints so engineers/PMs can edit stories and approve before exporting.

---

## 🏗️ High-Level Design (Scalability & Fault Tolerance)

AgilePilot is built on **Clean / Hexagonal Architecture** so core domain logic and LangGraph nodes stay completely decoupled from external infrastructure (Groq, Postgres, Redis, Issue Trackers).

* **Distributed Persistence & Checkpointing:** Uses PostgreSQL (`PostgresSaver`) for durable LangGraph state, enabling pause/resume HITL workflows across server restarts.
* **Async Background Worker & Dead-Letter Queue (DLQ):** Decouples heavy LLM execution from FastAPI web servers using a Redis-backed job queue (`agilepilot:jobs`). Failed jobs retry up to 3 times before routing to `agilepilot:dlq` for inspection.
* **Real-Time Streaming via Redis Pub/Sub:** Background workers publish node completion events to `run:{run_id}:events`; FastAPI SSE endpoints subscribe and push live updates to React—scaling cleanly across multiple API and worker replicas.
* **Atomic Redis Lua Token Bucket Rate Limiter:** Coordinates RPM limits across concurrent workers using a single-threaded Redis Lua script (preventing race conditions and `429` bursts).
* **Circuit Breaker & Automated Fallback:** Wraps LLM providers in `ResilientLLMAdapter`; after consecutive failures, the circuit opens and routes traffic to a secondary fallback model with zero unhandled crashes.
* **Idempotency Keys (Race-Condition Safe):** `POST /api/v1/runs` enforces `Idempotency-Key` deduplication (PostgreSQL unique constraints in production; thread-safe per-key locking in-memory) so network retries never trigger duplicate LLM runs.
* **Optimistic Concurrency Control (OCC):** `PATCH /api/v1/runs/{run_id}/stories/{story_id}` validates `expected_version` against the current checkpoint version, preventing silent lost updates during concurrent edits (`409 Conflict`).
* **Multi-Tenant Isolation:** JWT authentication scopes every LangGraph checkpoint thread ID to `user_id:project_id:run_id`.

---

## 📊 Verified Benchmarks & Test Suite

Run locally with zero external API keys required for unit, integration, API, and concurrency benchmarks:

| Benchmark / Suite | Result |
| :--- | :--- |
| **Idempotency under Concurrency** (`50` concurrent duplicate `POST /runs`) | **1** unique `run_id` created (**98% / 49 duplicate runs blocked**) |
| **Token Bucket Rate Limiter** (`60`-call burst vs. `25 RPM` cap) | **25** allowed, **35** throttled |
| **Circuit Breaker Failover** (`20` calls during simulated `429` outage) | **0** unhandled crashes (**100%** failed over) |
| **Live E2E Groq Refinement Latency** (`RUN_LIVE_BENCHMARK=1`) | **~`[X]` seconds** per PRD |

---

## 🚀 Quick Start

### 1. Start Infrastructure (PostgreSQL & Redis)
```bash
docker compose up -d
```

### 2. Configure Environment
Create `backend/.env`:
```env
GROQ_API_KEY=your_groq_api_key
CHECKPOINTER_BACKEND=memory   # or "postgres"
RATE_LIMITER_BACKEND=memory   # or "redis"
JWT_SECRET_KEY=replace_with_openssl_rand_hex_32
```

### 3. Run Backend, Worker & Frontend
```bash
# Terminal 1: FastAPI Server
cd backend
uvicorn main:app --reload

# Terminal 2: Async Background Worker (optional, when using Redis)
cd backend
python -m worker

# Terminal 3: React Frontend
cd frontend
npm run dev
```

### 4. Run Tests & Benchmarks
```bash
cd backend

# Zero-dependency unit, integration, API & concurrency benchmarks
pytest -v -s

# Optional: Live Groq E2E latency benchmark
RUN_LIVE_BENCHMARK=1 pytest tests/integration/test_benchmarks.py -v -s
```