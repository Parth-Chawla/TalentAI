# TalentAI — AI-Powered Talent Discovery (100% Free Stack)

**Zero cost.** Runs entirely on your machine.

| Component | Tool | Cost |
|-----------|------|------|
| LLM (parsing + scoring) | Ollama + llama3.2 | Free |
| Embeddings | Ollama + nomic-embed-text | Free |
| Web search | DuckDuckGo (no key needed) | Free |
| Vector DB | PostgreSQL + pgvector | Free |
| Frontend | Next.js 14 | Free |
| Backend | FastAPI | Free |

---

## System Requirements

| Resource | Minimum | Recommended |
|----------|---------|-------------|
| RAM | 8 GB | 16 GB |
| Disk | 5 GB free | 10 GB free |
| CPU | 4 cores | 8 cores |
| GPU | Not required | NVIDIA (faster) |

> llama3.2 (3B) needs ~2.5 GB RAM. nomic-embed-text needs ~500 MB.

---

## Option A — Docker (easiest, everything automatic)

### 1. Install Docker
https://docs.docker.com/get-docker/

### 2. Clone & configure

```bash
git clone <repo-url>
cd talent-platform

cp backend/.env.example backend/.env
# .env is already configured for Docker — no changes needed to start
# Optionally set SECRET_KEY to something random
```

### 3. Start everything

```bash
docker-compose up --build
```

This will:
1. Start PostgreSQL with pgvector
2. Start Ollama server
3. **Auto-download** `llama3.2` (~2 GB) and `nomic-embed-text` (~274 MB)
4. Start the FastAPI backend (tables created automatically)
5. Start the Next.js frontend

**First run takes 5-15 minutes** while models download. Subsequent starts are instant.

### 4. Open the app

```
http://localhost:3000        ← App
http://localhost:8000/docs   ← API docs
http://localhost:11434       ← Ollama API
```

### GPU acceleration (optional)

If you have an NVIDIA GPU, uncomment the `deploy:` block in `docker-compose.yml` under the `ollama` service. Inference will be 5-10x faster.

---

## Option B — Local dev (no Docker)

### Step 1 — Install Ollama

**Mac:**
```bash
curl -fsSL https://ollama.com/install.sh | sh
# Or: brew install ollama
```

**Linux:**
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

**Windows:**
Download from https://ollama.com/download

### Step 2 — Pull the models

```bash
ollama pull llama3.2          # ~2 GB — the LLM for parsing + scoring
ollama pull nomic-embed-text  # ~274 MB — embeddings
ollama serve                  # starts on http://localhost:11434
```

Verify: `curl http://localhost:11434/api/tags`

### Step 3 — PostgreSQL with pgvector

**Mac:**
```bash
brew install postgresql@16
brew services start postgresql@16
# pgvector via extension:
git clone --branch v0.7.0 https://github.com/pgvector/pgvector.git
cd pgvector && make && make install && cd ..
# Create DB:
psql postgres -c "CREATE USER talent WITH PASSWORD 'talent123';"
psql postgres -c "CREATE DATABASE talentdb OWNER talent;"
```

**Ubuntu/Debian:**
```bash
sudo apt install -y postgresql-16 postgresql-16-pgvector
sudo systemctl start postgresql
sudo -u postgres psql -c "CREATE USER talent WITH PASSWORD 'talent123';"
sudo -u postgres psql -c "CREATE DATABASE talentdb OWNER talent;"
```

**Windows:**
- Install PostgreSQL 16: https://www.postgresql.org/download/windows/
- Install pgvector: https://github.com/pgvector/pgvector#windows
- Create DB via pgAdmin or psql

### Step 4 — Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env — set DATABASE_URL to use localhost:
# DATABASE_URL=postgresql+asyncpg://talent:talent123@localhost:5432/talentdb
# OLLAMA_BASE_URL=http://localhost:11434   ← already correct

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Step 5 — Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local
npm run dev
```

Open `http://localhost:3000`

---

## How It Works

```
User types natural language query
            │
            ▼
  ┌─────────────────────┐
  │  1. Parse with       │  llama3.2 via Ollama
  │     llama3.2         │  Extracts: title, skills,
  │                      │  location, experience
  └──────────┬──────────┘
             │
     ┌───────┴────────┐
     ▼                ▼
┌──────────┐   ┌─────────────────────┐
│ 2. DB    │   │ 3. DuckDuckGo        │
│ vector   │   │    search (free)     │
│ search   │   │    5 queries         │
│ pgvector │   │    concurrently      │
└────┬─────┘   └──────────┬──────────┘
     │                    │
     │          ┌─────────▼──────────┐
     │          │ 4. Parse profiles   │
     │          │ Extract: name,      │
     │          │ skills, location    │
     │          │ Save to PostgreSQL  │
     │          │ Embed with nomic    │
     │          └─────────┬──────────┘
     │                    │
     └──────────┬─────────┘
                ▼
  ┌─────────────────────────┐
  │ 5. Score with llama3.2  │  Scores 0-100 per candidate
  │    concurrently          │  with human-readable reason
  └──────────┬──────────────┘
             ▼
  ┌─────────────────────────┐
  │ 6. Sort & return         │  Ranked list, top matches first
  └─────────────────────────┘
```

---

## Models Used

| Model | Size | Purpose |
|-------|------|---------|
| `llama3.2` | ~2 GB | JSON parsing, candidate scoring |
| `nomic-embed-text` | ~274 MB | 768-dim semantic embeddings |

Want faster inference? Swap `llama3.2` for `llama3.2:1b` (1B params, ~800 MB) in `.env`:
```env
OLLAMA_LLM_MODEL=llama3.2:1b
```

Want better quality? Use `mistral` or `llama3.1:8b` (needs ~8 GB RAM).

---

## API Reference

### `POST /api/search/`
```json
{
  "query": "Find AI Engineers in India with Python and LangChain experience",
  "max_results": 20,
  "include_realtime": true
}
```

### `GET /api/candidates/`
Returns all stored candidates. `?skip=0&limit=50`

### `GET /api/candidates/count`
```json
{ "count": 42 }
```

### `POST /api/auth/register`
```json
{ "email": "...", "password": "...", "full_name": "...", "company": "..." }
```

### `POST /api/auth/login`
```json
{ "email": "...", "password": "..." }
```

---

## Troubleshooting

**Ollama connection refused**
```bash
# Make sure Ollama is running:
ollama serve
# Check it's up:
curl http://localhost:11434/api/tags
```

**Model not found error**
```bash
ollama pull llama3.2
ollama pull nomic-embed-text
```

**DuckDuckGo returning no results**
- DDG has rate limits. Wait 30s and retry, or run fewer concurrent queries.
- Tip: searches with very specific queries work better than broad ones.

**pgvector extension missing**
```sql
-- Connect to talentdb:
psql -U talent -d talentdb
CREATE EXTENSION IF NOT EXISTS vector;
```

**Very slow responses**
- Normal on CPU-only — llama3.2 takes 10-30s per inference on CPU
- Use `llama3.2:1b` for faster (less accurate) responses
- Add GPU for 5-10x speedup

**Out of memory**
- Use `llama3.2:1b` instead of `llama3.2`
- Close other apps
- Add swap space on Linux: `sudo fallocate -l 4G /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile`

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_LLM_MODEL` | `llama3.2` | Model for parsing + scoring |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` | Model for embeddings |
| `SERPAPI_KEY` | `` | Optional extra search (100/mo free) |
| `DATABASE_URL` | — | Async PostgreSQL URL |
| `SECRET_KEY` | change-me | JWT signing key |
