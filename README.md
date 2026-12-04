# people-intelligence-apps

People apps for an AI-native scale-up with three acquisitions: HiBob, Ashby, Peakon and the FP&A headcount plan
synced nightly into one Postgres people model with integrity checks that name an owner and a fix; a workforce plan
that forecasts where each team really lands; an AI review-evidence assistant for calibration that routes gaps to
people instead of changing ratings on its own; org-design what-ifs for integrating acquired companies; and a builder
kit that lets People colleagues ship their own agentic workflows in n8n inside the rules that apply to people data
in Germany (GDPR, the EU AI Act, the works council).

Built as a product, not a demo: every app is measured against a simulated group whose truth the apps cannot see,
three ways (status quo, rules only, rules plus AI), on dev years that chose the settings and held-out years run once
behind a lock. The roadmap and build-vs-buy below are computed from those measurements.



_No held-out results yet: run `pia dev`, `pia heldout`, `pia report`._

## What is in the box

| App | What it does | Where |
|---|---|---|
| Nightly sync and integrity inbox | Pulls HiBob, Ashby, Peakon and the FP&A plan, builds one people model, runs eight checks, upserts issues with an owner and a fix, resolves them when they disappear | `connectors/`, `apps/integrity.py`, `db/`, `n8n/nightly-sync.json` |
| Onboarding prefill | Ashby offer accepted → HiBob draft for People Ops to confirm; contractors skipped | `apps/onboarding.py`, `n8n/ashby-offer-accepted.json` |
| Workforce plan | Quarter-end headcount per team from the funnel (stage, days left, learned from the app's own snapshots), against the FP&A spreadsheet method; weekly digest | `apps/workforce.py`, `n8n/weekly-workforce-digest.json` |
| Review-evidence assistant | Reads review notes, estimates each manager's leniency from their own reports' evidence, flags rating-evidence gaps to the committee with the reason | `apps/calibration.py` |
| Org design | Spans, layers, managers of one or two, and the integration what-if | `apps/orgdesign.py` |
| Builder kit | Manifest checks into four lanes (self-serve, People Tech review, DPO and works council, blocked) and n8n skeletons | `apps/builder.py`, `config/builder/requests.yml`, `n8n/generated/` |
| Roadmap and build-vs-buy | RICE from measured value; three-year build vs buy | `apps/roadmap.py`, `config/intake.yml`, `docs/product/` |

Product documents (problem statements, success metrics, rollout and enablement plan) are in [docs/product](docs/product).

## Limits

- **The company is simulated.** HiBob, Ashby and Peakon are served by mock endpoints in the shape of their public APIs;
  the connectors take real base URLs and credentials from the environment, but they have not been run against a live
  tenant. The error rates, review behaviour and hiring funnel are assumptions in `config/world.yml`.
- **Euros are assumptions.** The cost of an issue-day and the vendor prices in the roadmap are stated rates, not
  measurements; the hours come from per-task minutes in `config/world.yml`.
- **The evidence reader is offline.** Measured numbers use a rule-based reader of review notes; a Claude reader is
  wired in (`reader: claude`) but was not part of the measured runs. Review notes are generated text, simpler than real
  ones.
- **Calibration quality is measured against a simulated true performance,** which real companies never observe. In a
  real rollout the measure is committee agreement and rating stability, plus a works-council-approved audit.

## Run it

```bash
pip install -e ".[dev]"
pytest -q && ruff check .
pia sync --date 2026-09-30            # one nightly sync against the mock vendors into SQLite
pia serve                             # the API; n8n workflows in n8n/ call it via $env.PIA_API
pia builder                           # check the builder intake, write n8n skeletons
pia dev && pia heldout && pia report && pia check
cd web && npm ci && npm test && npm run dev
```

See [AGENTS.md](AGENTS.md) for the invariants and [docs/adr](docs/adr) for the decisions.
