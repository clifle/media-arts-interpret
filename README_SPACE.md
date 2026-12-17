---
title: Media Arts Interpret
emoji: 🎨
colorFrom: red
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# Media Arts · Interpretation Platform

Media-art catalogue (VIDA Art & Artificial Life + Spain-connected works) with a
knowledge graph, semantic search, and a critical-reading engine.

This Space runs the FastAPI backend (which serves the built React frontend) from
the repository's root `Dockerfile` on port 7860.

**Secrets to set** (Settings ▸ Variables and secrets):
- `OPENAI_API_KEY` — your OpenAI key (enables live critical readings)
- `AI_PROVIDER` = `openai`
- `LENS_MODEL` = `gpt-4.1-mini`
- `SITE_PASSWORD` — site password (username `visitor`); omit to make it public

See `HUGGINGFACE_DEPLOY.md` for full steps.

> When you create the Space, replace its auto-generated README.md with this file
> (the front-matter above is what tells Spaces to use Docker on port 7860).
