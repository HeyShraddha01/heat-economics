# Instructions: Building "Where Heat Meets Women's Work"

This file is your map: everything you need to build the project end to end. That means locally first, then in Snowflake, then as public web content anyone can open. Read it once top to bottom, then work through it phase by phase.

**What you're building:** a heat-exposure index for women workers in India, by state and district. It combines heat (days and warm nights), women's work (PLFS survey microdata, MGNREGA, the Time Use Survey) and adaptive capacity (power reliability). It's delivered as a tested data pipeline, an interactive dashboard and a two-page policy brief.

**Key documents in this repo:**
| File | What it's for |
|---|---|
| `heat_economics.md` | The original project idea and research |
| `docs/thesis_outline.md` | The full write-up outline: why, what, how, technology choices and why |
| `docs/ui_design_directives.md` | Exactly how the dashboard should look and behave |
| `docs/build_prompt.md` | A one-shot prompt for an AI coding agent to build alongside you |
| `docs/claims_register.csv` | Every outside number we quote, and whether it has been verified |
| `docs/adr/0001-phase0-spikes.md` | Feasibility checks: what works and what needed a fallback |
| `README.md` | Quick start |

---

## 0. Today: put it on GitHub before anything else

Do this first, today, before you change a single line.

```bash
cd heat_economics
git init
git status                 # CHECK: no data/, *.duckdb, CPERV1/CHHV1 files, .venv/ or keys listed
git add .
git commit -m "chore: initial project scaffold, plan, docs and tested core"
gh repo create heat-economics --private --source=. --push   # or create it on github.com and push
```

- **Start private.** Make it public only once you've checked that nothing sensitive is in the history (see §6).
- **Install the pre-commit hooks** so mistakes are caught before they're committed:
  ```bash
  .venv/bin/pip install pre-commit   # or: uv pip install pre-commit
  .venv/bin/pre-commit install
  .venv/bin/pre-commit run --all-files
  ```
  The hooks run lint checks, look for secrets, and **refuse any data or PLFS microdata file**.

---

## 1. What you need installed

| Tool | Version | Why |
|---|---|---|
| macOS/Linux terminal | – | Everything runs from here |
| [uv](https://docs.astral.sh/uv/) | latest | Creates the Python 3.11 environment |
| Python | 3.11 (uv installs it) | Ingestion, analysis, tests |
| Node.js + npm | 20+ | The Next.js web app |
| git + GitHub CLI (`gh`) | latest | Version control |
| Snowflake CLI (`snow`) | 3.26+ | Snowflake deploys (Phase 3) |
| openssl | any | Generating the Snowflake key pair |

**Accounts:**
- GitHub.
- microdata.gov.in: free registration, for PLFS data.
- Snowflake trial: **don't start it until Phase 3**, because the 30-day clock starts at sign-up.
- A static host for the public site: Cloudflare Pages, Netlify, Vercel or GitHub Pages, all free.

---

## 2. Phase 1: build and test locally (weeks 1–3)

### 2.1 Set up and check that everything is green
```bash
make setup             # Python 3.11 venv + dbt + test deps
make build             # synthetic fixture → DuckDB → dbt models + data tests
make test              # unit + integration tests
make test-slow         # confidence-interval coverage simulation (~30 s)
make transpile-check   # proves the SQL will also run on Snowflake
```
- **Expected result:** every check passes (48 tests at the time of writing).
- **The core already works:** weights, labour-status rules, survey estimates with error margins, and the heat index. It's all tested on synthetic data with known answers.
- **If anything fails here, stop and fix it first.**

### 2.2 Get the data (you do these by hand)
1. **PLFS 2025 unit-level data:**
   - Register at microdata.gov.in and download the calendar-year 2025 files (`CPERV1.txt`, `CHHV1.txt`) and the layout workbook.
   - Put them in `data/raw/plfs/`. **Never commit them, share them or upload them anywhere.** The terms of use forbid redistribution.
2. **Grid-India daily reports:** check whether `report.grid-india.in` opens from your network. If not, the plan falls back to CEA monthly data, which is fine.
3. **Everything else downloads by script:** NASA POWER, IMD, WorldPop, geoBoundaries, LGD codes, MGNREGA, CEA.

### 2.3 Build the rest, with an AI agent if you like
- Open Claude Code (or a similar agent) in the repo root and paste everything below the line in `docs/build_prompt.md`.
- It splits the work into 10 workstreams in 4 waves:
  1. Data ingestion and geography.
  2. The heat/grid and women's-work tables.
  3. The index and validation.
  4. The web app, the Snowflake port and the write-up.
- The agent asks you for the human-only steps above when it needs them.
- **Your job:**
  - Review each wave's report.
  - Run the checks yourself.
  - Commit each piece of work (see §6).
  - Never accept a "fix" that loosens a test.

### 2.4 Run the feasibility checks first (days 1–4)
- Fill in each row of `docs/adr/0001-phase0-spikes.md` as you go.
- Each check has a pass rule and a fallback. If a check fails, take the fallback and write down why; don't quietly change the plan.

### 2.5 Gate before Snowflake
Only move on when all of these are true:
- `make build test transpile-check` passes.
- The benchmark checks reproduce the official PLFS figures within ±0.5 percentage points (female LFPR 15+ is 40.0%), or a note explains that PLFS data is still pending.
- The local web app shows all 4 views (`make web-dev`).

---

## 3. Phase 2: Snowflake (week 4; the 30-day trial starts here)

### 3.1 Sign up
- Create a Snowflake trial and **choose Standard edition**: credits go further.
- Pick a commercial AWS/Azure/GCP region close to India, such as AWS Mumbai, if offered.

### 3.2 Create a key pair (never commit it)
```bash
mkdir -p ~/.snowflake && cd ~/.snowflake
openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out heat_rsa_key.p8 -nocrypt
openssl rsa -in heat_rsa_key.p8 -pubout -out heat_rsa_key.pub
```
- In a Snowflake worksheet, run `ALTER USER <you> SET RSA_PUBLIC_KEY='<contents of .pub, without the header/footer lines>';`.
- Keep the private key **outside the repo**. `.gitignore` also blocks `snowflake/*.p8`.

### 3.3 Set environment variables (in your shell, not in a file you commit)
```bash
export SNOWFLAKE_ACCOUNT=<org-account>
export SNOWFLAKE_USER=<you>
export SNOWFLAKE_PRIVATE_KEY_PATH=~/.snowflake/heat_rsa_key.p8
```

### 3.4 Build in Snowflake
```bash
make sf-bootstrap   # role, X-Small warehouse (AUTO_SUSPEND=60), resource monitor (150 credits), DB + schemas + stage
make sf-load        # local raw tables → parquet → PUT/COPY, row counts checked
make sf-build       # same dbt models, target=sf
make sf-parity      # DuckDB vs Snowflake results must match
make sf-rebuild     # proves a full rebuild from scratch works with one command
```
**Cost guard:**
- Expect under 30 credits in total.
- Check usage daily; `docs/cost_log.csv` records it.
- Never pick a warehouse bigger than X-Small.
- Nothing should be left running.

### 3.5 What Snowflake can't do on a trial
- Snowflake App Runtime (to host the Next.js app) and Container Services are **not available on trial accounts**.
- So during the trial the app runs on your laptop in `snowflake` mode, connected with your key pair, and the public gets the static snapshot (Phase 3).
- If you later get a paid account, `web/app.yml` is ready: `snow app deploy` publishes it for signed-in Snowflake users. Set `auto_suspend_secs: 300` and suspend the app after demos, because it bills for every hour it's up.

---

## 4. Phase 3: public web content (week 5)

The public site is a **static export** of the Next.js app. It reads data files exported from the final tables, so it costs nothing to run and stays up after the trial ends.

```bash
make sf-snapshot          # Snowpark exports the final tables as JSON/parquet → web/public/data/<version>/
cd web
npm ci
npm run test              # Vitest data-contract tests
npm run build             # Next.js static export (out/)
npx playwright test       # smoke test: all views load, no console errors
```

**Deploy `web/out/`** to one host:
- **Cloudflare Pages / Netlify / Vercel:** connect the GitHub repo, set the build command to `cd web && npm ci && npm run build` and the output directory to `web/out`.
- **GitHub Pages:** a GitHub Actions workflow that builds and publishes `web/out`.

**Before you publish, check:**
- [ ] Every headline number has a claim ID. Every quoted figure is marked `verified` in `docs/claims_register.csv`, or is shown as "Unverified".
- [ ] No placeholder or "Illustrative data" labels remain where real data now exists.
- [ ] Hidden low-sample values are hatched, never shown as 0.
- [ ] Wording describes association, not cause. The banned-word lint passes.
- [ ] No microdata in `web/public/data/`: only aggregated, published-rule-compliant estimates.

Then finish the two-page brief (`docs/brief/`), fill in the [PENDING] sections of `docs/thesis_outline.md` from the final tables, and update the README with the live link.

---

## 5. Daily routine
1. `git pull`, then start a branch: `git switch -c feat/<thing>`.
2. Build a small piece, then run `make build test transpile-check`.
3. Commit (see below). Push. Open a PR, even to yourself, and let CI run.
4. Update the ADR or claims register if you learned something or verified a number.
5. In Snowflake weeks: check credits, and make sure nothing is left running.

---

## 6. GitHub hygiene: check everything in today, then commit as you build

- **Commit early and often:**
  - One logical change per commit.
  - Several commits a day is normal. Never end a day with uncommitted work.
- **Use clear, conventional messages:**
  - `feat: add NASA POWER regional ingest with cache`
  - `fix: apply PLFS MULT/100 final weight`
  - `test: add CI coverage simulation for ratio estimator`
  - `docs: record Grid-India spike result in ADR`
  - `chore: bump dbt to 1.12`
- **Use branches and PRs:**
  - Work on `feat/...` or `fix/...` branches, merge to `main` via PR, and keep `main` always green.
  - Protect `main` on GitHub (Settings → Branches → require status checks).
- **Never commit:**
  - `data/` or anything under it, `*.duckdb`, PLFS files (`CPERV1`, `CHHV1`).
  - Snowflake keys (`*.p8`), `.env`, passwords or tokens.
  - `.venv/`, `node_modules/`, `web/out/`, `dbt/target/`.
  - `.gitignore` and the pre-commit hooks already block these. **Don't bypass them with `--no-verify`.**
- **Check before every commit:** run `git status` and `git diff --staged`. Read what you're about to commit.
- **If something sensitive slips in:**
  - Stop and don't push.
  - If it's already pushed, rotate the secret immediately (generate a new Snowflake key), then remove it from the history with `git filter-repo` before making the repo public.
- **Tag milestones:**
  - `git tag v0.1-local-green`, `v0.2-snowflake-parity`, `v1.0-public`, and push the tags.
  - Each public snapshot records its git commit, so any published number can be traced back to the exact code.
- **Make the repo public only after:**
  - a final scan (`.venv/bin/pre-commit run --all-files`, plus `git log -p | grep -iE "password|secret|BEGIN PRIVATE"` returning nothing);
  - the README, licence and data-terms note are in place.

---

## 7. If you get stuck
| Problem | What to do |
|---|---|
| A test fails after your change | Read the assertion, then fix the code, not the test. Run `make test` again |
| `make transpile-check` fails | You used Snowflake- or DuckDB-only SQL (IFF, NVL, PIVOT, `::`, ST_*). Rewrite it in the portable form |
| PLFS weights look unexpected | Apply the official README rule `MULT / 100`. Do not change it to target an external population total; investigate source fields and benchmark estimates instead. Record any verified findings in the ADR |
| Grid-India is unreachable | Use the CEA monthly fallback, then note it in the ADR and as a caveat in the brief |
| A district has too few women sampled | That's expected. The index falls back to NSS region or state, and the UI shows why |
| Snowflake credits are rising | Suspend the warehouse, check `METERING_HISTORY`, confirm AUTO_SUSPEND=60 |
| The agent wants to "simplify" by skipping a check | Say no. The hard rules in `docs/build_prompt.md` apply to it too |

---

## 8. Finish line
- [ ] Local pipeline green; every validation check computed (pass or fail, honestly reported)
- [ ] Snowflake rebuild runs with one command, with parity proven and credits logged
- [ ] Public site live with the latest snapshot
- [ ] Two-page brief written; thesis outline filled in with real results
- [ ] Repo public (after the hygiene scan), tagged `v1.0-public`, README linking to the site

Do it, Shraddha. You got this.

Lots of love 
  - Shreya Grace K
