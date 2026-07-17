# Hosting the dashboard

[`index.html`](index.html) is a **single self-contained static file** — no server,
no build step, no external libraries, fonts, or network calls (the only `http`
string in it is the SVG XML namespace, not a request). Every pricing model runs
in the browser, so any static host works. This project ships wired for **GitHub
Pages**; other hosts are one-liners at the bottom.

---

## GitHub Pages — recommended (automatic deploy)

This repo includes [`.github/workflows/pages.yml`](../.github/workflows/pages.yml).
It re-checks the pricing core against the QuantLib benchmarks (`node web/_selftest.mjs`)
and then publishes the `web/` folder — so a broken model never reaches the live
site, and every push updates it.

**One-time setup:**

1. Push the repo to GitHub (if you haven't yet):
   ```bash
   git add .
   git commit -m "Equity option pricing engine"
   # create an empty repo on github.com first, then:
   git remote add origin https://github.com/<you>/equity-option-pricer.git
   git branch -M main
   git push -u origin main
   ```
2. On GitHub: **Settings → Pages → Build and deployment → Source: _GitHub Actions_.**
3. That's it. The workflow runs on the next push (or trigger it now from the
   **Actions** tab → *Deploy dashboard to GitHub Pages* → **Run workflow**).

Your site goes live at **`https://<you>.github.io/equity-option-pricer/`** and
redeploys automatically whenever you change anything under `web/`. Put that URL
on your résumé — it reads as your own project, on your own GitHub.

---

## GitHub Pages — no-Actions alternative (serve a folder)

Prefer zero workflow files? GitHub Pages can serve straight from a branch folder.
Copy the page into `/docs` and point Pages at it:

```bash
mkdir -p docs && cp web/index.html docs/index.html
git add docs && git commit -m "Add Pages site" && git push
```

On GitHub: **Settings → Pages → Source: _Deploy from a branch_ → `main` / `/docs` → Save.**
Same public URL as above. Re-copy `web/index.html → docs/index.html` whenever you
update the dashboard (the Actions method above does this for you).

---

## Other static hosts (all free)

| Host | How | Best for |
|---|---|---|
| **Netlify Drop** | Drag the `web/` folder onto <https://app.netlify.com/drop> | A link in 2 minutes, no git |
| **Vercel** | Import the repo at <https://vercel.com>; preset **Other**, no build command, output dir `web` | Custom domain + auto-deploy |
| **Cloudflare Pages** | Import at <https://pages.cloudflare.com>; build command empty, root `web` | Custom domain + auto-deploy |
| **Surge** | `npm i -g surge && cd web && surge` | One command from the terminal |

---

## Preview locally first

```bash
cd web
python -m http.server 8080
# open http://localhost:8080  (index.html is served by default)
```

Or just double-click `index.html` — it runs straight from `file://` too.
