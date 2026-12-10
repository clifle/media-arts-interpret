# Deploying the interface online

## Recommended: GitHub Pages (free, static, like clifle.github.io/FOMO-events)

The interface is a **static site** — the whole catalogue (175 artworks, the
knowledge graph, and all 1,750 lens pages) is baked into
`frontend/public/catalogue.json`, so it runs with **no server and no API key**.

A GitHub Actions workflow (`.github/workflows/pages.yml`) builds and publishes it
automatically. One-time setup:

1. In the repo on GitHub: **Settings ▸ Pages ▸ Build and deployment ▸ Source =
   "GitHub Actions"**.
2. That's it — the workflow already ran on push. Your site is at:
   **https://clifle.github.io/media-arts-interpret/**
3. Every future push to `main` rebuilds and redeploys automatically.

To regenerate the baked data after changing the catalogue or lenses:

```bash
cd backend && python -m app.platform.export_static --out ../frontend/public/catalogue.json
```

Build locally to preview the exact static output:

```bash
cd frontend && npm install && npm run build && npm run preview
```

---

## Full dynamic version (optional): one web service with live AI

If you want the **live backend** (Excel upload, real OpenAI lens readings,
Neo4j/Qdrant), deploy the FastAPI app, which also serves the frontend. It needs
**no database** by default (built-in graph + in-memory vectors); the catalogue
data is committed in `backend/data/`. Runs with **no API key** (offline
fallbacks); add an OpenAI key for real AI readings.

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
