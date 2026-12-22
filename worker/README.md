# media-arts-interpret — submission Worker

A tiny Cloudflare Worker that lets the static GitHub Pages site save two kinds of
data **into this repository** without exposing any credential in the browser:

- `POST /feedback` — commits a file under `feedback/` and emails you.
- `POST /output` — commits a generated critical-reading text under
  `critical-reading-output/` (filename carries date/hour; body carries the LLM
  model version), and emails you.

The GitHub write token lives **only** as a Worker secret on Cloudflare's edge.
It never ships to the browser, never lands in the repo, and never touches the
static site. The token is a GitHub *fine-grained* token scoped to **Contents:
Read and write on this one repo only**, so the worst case is limited to writing
files in this repo.

## One-time deploy (free tier)

1. Create a Cloudflare account (free) and install Wrangler:
   ```bash
   npm install -g wrangler
   wrangler login
   ```

2. Create a GitHub **fine-grained personal access token**:
   - GitHub ▸ Settings ▸ Developer settings ▸ Fine-grained tokens ▸ Generate new.
   - Repository access: **Only select repositories** → `clifle/media-arts-interpret`.
   - Permissions: **Contents → Read and write** (nothing else).
   - Copy the token (starts with `github_pat_`).

3. (Optional, for email notifications) Create a free [resend.com](https://resend.com)
   account and copy an API key. Without this, submissions still commit to the
   repo; you just won't get an email.

4. From this `worker/` folder:
   ```bash
   cd worker
   wrangler deploy
   wrangler secret put GH_TOKEN        # paste the github_pat_… token
   wrangler secret put OWNER_EMAIL     # your email address
   wrangler secret put RESEND_API_KEY  # optional
   ```

5. `wrangler deploy` prints the Worker URL, e.g.
   `https://media-arts-interpret.<your-subdomain>.workers.dev`.
   Put that URL into the site build as `VITE_SUBMIT_API` (see the frontend
   `.env` / GitHub Actions), then redeploy the site.

## Anti-abuse

The Worker drops requests with a filled honeypot field, requires >2s on the page,
caps bodies at 60 KB, and only accepts the two routes. Tighten further in
Cloudflare (rate limiting / Turnstile) if needed.
