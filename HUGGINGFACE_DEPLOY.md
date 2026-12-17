# Deploy online (free, works from Italy) — Hugging Face Spaces

This gives you all three: a **public URL**, a **password**, and **live LLM
readings** (OpenAI) — on a free Space, no credit card, no region restriction.

## One-time setup (about 10 minutes, all in the browser)

1. Make a free account at **https://huggingface.co/join**.

2. Create a Space: **https://huggingface.co/new-space**
   - **Owner**: you
   - **Space name**: `media-arts-interpret`
   - **License**: any
   - **SDK**: choose **Docker** → **Blank**  *(Docker is free on Spaces and lets
     the app build the frontend; if you prefer, "Gradio"/"Python" also works with
     the files here, but Docker is the most reliable for this app)*
   - **Hardware**: CPU basic (free)
   - **Visibility**: Private (recommended) or Public
   - Click **Create Space**.

3. Add your secrets: in the Space, **Settings ▸ Variables and secrets ▸ New secret**:
   - `OPENAI_API_KEY` = your `sk-...` key
   - `AI_PROVIDER` = `openai`
   - `LENS_MODEL` = `gpt-4.1-mini`
   - `SITE_PASSWORD` = a password of your choice  *(the site will ask for it;
     username is `visitor`)*

4. Point the Space at this repo's code. Easiest: in the Space's **Files** tab,
   upload the repo (or connect it). The Space needs, at its root:
   - `Dockerfile`  (already in this repo root)
   - and the `backend/` and `frontend/` folders.

   The repo's root `Dockerfile` already builds the frontend and runs the backend
   on `$PORT`, which Spaces sets. Nothing else to configure.

5. The Space builds automatically (a few minutes). When it says **Running**, open
   the Space URL. It will prompt for the `SITE_PASSWORD`. After that, the
   catalogue, visualisation and **live OpenAI critical readings** are available.

## Notes

- **Free Spaces sleep after ~48 h idle** and wake on the next visit (first load
  after a nap takes a few seconds).
- The LLM readings generate **on demand** on the Space's servers (which can reach
  OpenAI) and are cached.
- To change the password or key later: edit the secret in **Settings** and the
  Space restarts.
- No local install, no SSH tunnel, no Render region issue.

## Why this instead of the others

| Host | Works from Italy | Free | Can call OpenAI | Password |
|---|---|---|---|---|
| GitHub Pages | yes | yes | **no** (static) | PageCrypt |
| GitHub Actions | yes | yes | **no** (blocked) | — |
| Render (your acct) | **region blocked** | yes | yes | yes |
| **Hugging Face Spaces** | **yes** | **yes** | **yes** | **yes** |
