# Hosting the dashboard anywhere

`index.html` is a **single self-contained static file** — no server, no build step,
no external libraries, fonts, or network calls (verified: zero `http(s)://`
references). Every pricing model runs in the browser. That means you can host it
on any static-file platform. Pick one:

---

## Option 1 — Netlify Drop (fastest, no account or git needed)

1. Go to <https://app.netlify.com/drop>
2. Drag the **`web/` folder** (the one containing `index.html`) onto the page.
3. You instantly get a public URL like `https://your-name-123.netlify.app`.
4. (Optional) Create a free account to rename it to `equity-option-pricer.netlify.app`
   and keep it permanent, or attach a custom domain.

Best when you want a link in minutes with no setup.

---

## Option 2 — GitHub Pages (best for a portfolio; free, professional URL)

GitHub Pages serves from a branch's **root** or **`/docs`** folder. Easiest path —
give the pricer its own repo:

```bash
cd option-pricing-engine
git init
git add .
git commit -m "Equity option pricing engine"
# create an empty repo on github.com first, then:
git remote add origin https://github.com/<you>/equity-option-pricer.git
git branch -M main
git push -u origin main
```

Then either:

- **Serve `/docs`:** copy the page there so Pages can find it —
  ```bash
  mkdir -p docs && cp web/index.html docs/index.html
  git add docs && git commit -m "Add Pages site" && git push
  ```
  On GitHub: **Settings → Pages → Source: `main` branch, `/docs` folder → Save.**

- Your site goes live at `https://<you>.github.io/equity-option-pricer/`.

Put *that* URL on your résumé — it reads as your own project, on your own GitHub.

---

## Option 3 — Vercel / Cloudflare Pages (git-connected, custom domains)

1. Push the repo (as above).
2. On <https://vercel.com> or <https://pages.cloudflare.com>, "Import" the repo.
3. Framework preset: **None / Other**. Build command: *(leave empty)*.
   Output directory: **`web`** (Vercel) or set the root to `web`.
4. Deploy → you get a `*.vercel.app` / `*.pages.dev` URL, free custom domain support.

---

## Option 4 — Surge.sh (one command)

```bash
npm install --global surge
cd web
surge            # follow the prompt; pick a domain like equity-pricer.surge.sh
```

---

## Preview locally first

```bash
cd web
python -m http.server 8080
# open http://localhost:8080  (index.html is served by default)
```

Or just double-click `index.html` — it also runs straight from `file://`.

---

### Which should you use?

| Goal | Pick |
|---|---|
| A link in 2 minutes, no git | **Netlify Drop** |
| Résumé/portfolio, your own GitHub | **GitHub Pages** |
| Custom domain + auto-deploy on push | **Vercel / Cloudflare Pages** |

All four are free. The file is identical everywhere — nothing about it is tied to
Claude or any single host.
