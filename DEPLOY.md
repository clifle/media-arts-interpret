# Deploying the platform online

The app is packaged to deploy as **one public web service** (the FastAPI backend
serves both the API and the built React frontend). It needs **no database** — it
uses the built-in NetworkX graph and an in-memory vector store, and the catalogue
data is committed in `backend/data/`. It runs with **no API key** (offline
fallbacks); add an OpenAI key later for real AI lens readings.

## Easiest: Render (free, one file, no CLI) — recommended

1. Open https://render.com and sign in with GitHub.
2. **New ▸ Blueprint**, choose the repo `clifle/media-arts-interpret`.
3. Render reads `render.yaml`, shows one web service. Click **Apply**.
4. Wait for the first build (a few minutes). You get a public URL like
   `https://media-arts-interpret.onrender.com`. Open it — that's the app.
5. (Optional) Service ▸ **Environment** ▸ add `AI_PROVIDER=openai` and
   `OPENAI_API_KEY=sk-...`, then redeploy, for generated lens readings.

> Free Render services sleep when idle and take ~30s to wake on the next visit.

## Alternative: any Docker host (Railway, Fly.io, a VPS, Google Cloud Run)

The root `Dockerfile` builds the frontend and serves everything on `$PORT`:

```bash
docker build -t media-arts-interpret .
docker run -p 8000:8000 media-arts-interpret      # http://localhost:8000
```

- **Railway**: New Project ▸ Deploy from GitHub repo; it detects the Dockerfile.
- **Fly.io**: `fly launch` (uses the Dockerfile), then `fly deploy`.
- **Cloud Run**: `gcloud run deploy --source .`

## With Neo4j + Qdrant (optional, full stack)

Use `docker-compose.yml` (brings up Neo4j + Qdrant + backend + frontend):

```bash
cp .env.example .env     # optional: set OPENAI_API_KEY, AI_PROVIDER=openai
docker compose up --build
```

## What I cannot do for you

Creating the hosting account and clicking **Apply/Deploy** requires logging into
your own account — that step is yours. Everything else (build config, data,
Dockerfile, health check) is prepared so the deploy is a few clicks.
