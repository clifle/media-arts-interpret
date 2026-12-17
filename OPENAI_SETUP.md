# Connecting the OpenAI API — making the Critical Reading generate for real

Right now the nine critical-reading cells show **structured offline drafts** (the
framework, questions, required fields and risks are all real; the interpretive
prose is stubbed). To get fully written readings you connect an OpenAI key. You
have an OpenAI key already — here is exactly what to do.

The code is already wired: the engine reads `OPENAI_API_KEY` and `AI_PROVIDER`
from the environment and switches from the offline `fake` provider to OpenAI
automatically. **You never put the key in the code or commit it.**

---

## Option A — Bake real readings into the public site (recommended)

This regenerates `catalogue.json` with real OpenAI-written readings, then the
static GitHub Pages site serves them (no server, no key needed by visitors).

On your computer:

```bash
git clone https://github.com/clifle/media-arts-interpret.git
cd media-arts-interpret/backend

python3.11 -m venv .venv && source .venv/bin/activate
pip install -e ".[ai]"            # installs the openai client too

# set your key for THIS shell only (do not commit it)
export OPENAI_API_KEY="sk-...your key..."
export AI_PROVIDER=openai
export LENS_MODEL=gpt-4o-mini      # or gpt-4o for richer readings

# regenerate the catalogue with real readings (172 eligible works × 9 cells)
python -m app.platform.export_static --out ../frontend/public/catalogue.json
```

Then publish:

```bash
cd ..
git add frontend/public/catalogue.json
git commit -m "Regenerate critical readings with OpenAI"
git push          # GitHub Actions redeploys the site automatically
```

- Cost: ~172 works × 9 cells ≈ 1,550 short completions. With `gpt-4o-mini`
  that is a few US dollars; `gpt-4o` costs more. Set `LENS_MODEL` to control it.
- It is a one-off: once baked, the site serves the text to everyone for free.
- To redo only when content changes, just rerun the two commands above.

## Option B — Run the live backend (readings generated on demand + real Qdrant)

Use this if you want on-demand generation, Excel upload, and real vector search.

```bash
cd media-arts-interpret
cp .env.example .env
# edit .env:
#   OPENAI_API_KEY=sk-...
#   AI_PROVIDER=openai
#   LENS_MODEL=gpt-4o-mini
#   QDRANT_ENABLED=true     (optional; needs a Qdrant instance)
docker compose up --build
# backend on :8000, Qdrant on :6333
```

The API endpoint `GET /api/artworks/{id}/critical-reading` then returns
OpenAI-written readings, and `GET /api/search?q=...` uses OpenAI embeddings +
Qdrant.

---

## Where the key is read (for reference, nothing to change)

- `backend/app/platform/lens_engine.py` → `get_llm()` picks OpenAI when
  `AI_PROVIDER=openai` and `OPENAI_API_KEY` is set, else the offline `fake`.
- `backend/app/platform/embeddings.py` → same switch for embeddings
  (`text-embedding-3-small`) and Qdrant.
- `backend/.env` is git-ignored; never commit your key.

## Security

- Keep the key in your shell/`.env` only; both are ignored by git.
- If a key is ever exposed, rotate it in the OpenAI dashboard.
- The public static site contains only the generated **text**, never the key.
