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

![People Intelligence console](docs/console.png)

## Results dashboard (held-out, generated)

Held-out: **3 simulated years** (seeds 101, 102, 103) of a group of about 527 people across four legal entities, run once and locked. Settings were chosen on 5 dev years. Every number is measured against the simulation's truth, which none of the apps can see.

| | |
|---|---|
| People-data issue-days | **3,206 → 453** a year (86% fewer) |
| Days an error stays wrong | 42.5 → 6.2 |
| People Ops and FP&A time on this work | **529 → 120 hours** a year |
| Nightly checks | catch 93% of the errors they cover; 78% of what they flag is a real error |
| Quarter-end headcount per team | off by 0.59 → 0.43 heads |
| Whole-group headcount at quarter end | off by 9.3 heads with the plan, 13.0 with the funnel: the plan's team misses partly cancel, so the funnel wins per team but not on the group total |
| Ratings vs true performance | 0.712 raw, 0.746 per-manager rescaling, **0.821** with the evidence assistant |
| Promotion-ready list that is right | 59% → 66% |
| Builder kit | 12 requested workflows sorted into lanes; 2 blocked with the legal reason |
| Eval contract | 9 of 9 checks pass |

### Every design on the held-out years

| | Status quo (spreadsheets, payroll checks, quarterly audit) | People apps, rules only | People apps with the AI review assistant |
|---|---:|---:|---:|
| People-data issue-days in the year | 3,206 | 453 | 453 |
| Days a data error stays wrong, on average | 42.5 | 6.2 | 6.2 |
| Errors still open at year end | 9.0 | 1.3 | 1.3 |
| Cost of those issue-days (assumed rates) | €151,178 | €19,475 | €19,475 |
| False alarms reviewed | 0.0 | 29.0 | 29.0 |
| People Ops and FP&A hours on this work per year | 529 | 94 | 120 |
| Quarter-end headcount error per team (heads) | 0.59 | 0.43 | 0.43 |
| Quarter-end headcount error per entity (heads) | 3.3 | 3.6 | 3.6 |
| Ratings vs true performance (rank correlation) | 0.712 | 0.746 | 0.821 |
| Promotion-ready list that is right | 59% | 60% | 66% |
| Reviews sent to the calibration committee | 0 | 0 | 130 |

### Which errors the nightly checks catch

| Data error | Per year | Caught by a nightly check | Issue-days, status quo | Issue-days, apps |
|---|---:|---:|---:|---:|
| Hire with no HiBob record after the start date | 4.7 | 4.7 | 117 | 10 |
| HiBob start date differs from the signed offer | 10.7 | 10.7 | 318 | 24 |
| Leaver still active after the last day | 4.7 | 4.0 | 165 | 24 |
| Reports still point to a manager who left | 19.0 | 15.0 | 352 | 98 |
| Two active records after a cross-entity transfer | 2.0 | 2.0 | 58 | 4 |
| Approved requisition, no job opened | 4.3 | 4.3 | 199 | 9 |
| Job open without an approved requisition | 17.3 | 15.0 | 1,598 | 210 |
| Survey segment still uses a pre-reorg team name | 11.0 | 11.0 | 348 | 23 |
| Wrong (but active) manager on a new hire | 2.0 | 0.0 | 51 | 51 |

A wrong manager who is still active looks right to every system, so no check sees it; it is found as before, when someone notices.

### Review calibration

The offline evidence reader weighs 74% of review statements exactly right (managers use verbs it does not know). Even so, estimating each manager's leniency from their own reports' evidence moves fewer ratings (304 a year) than rescaling every manager to the company spread (452), and it does not punish a team that is genuinely strong. 130 reviews a year go to the committee with the reason; no rating changes without a person seeing why.

### Org design: integrating the acquired companies (what-if at year end)

| At year end | As is | Integrated |
|---|---:|---:|
| Managers | 86.7 | 64.3 |
| Managers with one or two reports | 25.7 | 5.7 |
| Managers with more than ten | 8.7 | 10.3 |
| Median span | 5.2 | 6.7 |
| Deepest reporting line (layers) | 4.0 | 5.0 |
| Top-level people without a manager in HiBob | 38.0 | 25.3 |

### Builder kit: what People colleagues asked to build

| Workflow a People colleague wants to build | Lane | Why |
|---|---|---|
| Offer letter drafter | People Tech review | handles candidate, compensation |
| Onboarding prefill | People Tech review | writes to a system of record (HiBob or Ashby); handles candidate, compensation |
| Exit interview summariser | People Tech review | handles engagement_free_text |
| Sick-leave pattern alert | Blocked | special-category data (health) would reach a model (GDPR Art. 9); decides about people with no human in the loop (GDPR Art. 22); evaluates or monitors employees: works council agreement (BetrVG §87(1) no. 6) and a DPIA; calls a model outside the internal gateway; only 0 test cases |
| CV screening assistant | Blocked | decides about people with no human in the loop (GDPR Art. 22); candidate data to a model outside the EU without a transfer basis; evaluates or monitors employees: works council agreement (BetrVG §87(1) no. 6) and a DPIA; AI in hiring or performance evaluation is high-risk under the EU AI Act (Annex III); writes to a system of record (HiBob or Ashby); handles candidate; calls a model outside the internal gateway; only 4 test cases |
| Interview kit generator | Self-serve | read-only or low-risk data, internal model or none |
| Review evidence assistant | DPO and works council | evaluates or monitors employees: works council agreement (BetrVG §87(1) no. 6) and a DPIA; AI in hiring or performance evaluation is high-risk under the EU AI Act (Annex III); handles performance |
| Headcount digest for FP&A | Self-serve | read-only or low-risk data, internal model or none |
| Salary benchmark lookup | People Tech review | handles compensation |
| Engagement comment themes | People Tech review | handles engagement_free_text; calls a model outside the internal gateway; free-text results shown for groups smaller than 5 can identify people |
| Manager 1:1 nudger | DPO and works council | evaluates or monitors employees: works council agreement (BetrVG §87(1) no. 6) and a DPIA; handles performance |
| Org chart change log | Self-serve | read-only or low-risk data, internal model or none |

### Roadmap and build-vs-buy (from the measured value)

| Rank | Product | Value per year | RICE | Build, 3 years | Buy, 3 years | Choice | Pays back in 3 years |
|---:|---|---:|---:|---:|---:|---|---|
| 1 | Nightly sync and integrity inbox (HiBob, Ashby, Peakon, FP&A) | €141,383 | 208.0 | €45,000 | €108,000 | build | yes |
| 2 | AI review-evidence assistant for calibration | €2,077 | 18.8 | €36,000 | €78,000 | build | no |
| 3 | Onboarding prefill from accepted offers | €5,396 | 9.0 | €13,500 | €6,000 | buy | yes |
| 4 | Workforce plan with funnel forecast, reconciled with FP&A | €4,620 | 4.2 | €36,000 | €129,000 | build | no |
| 5 | Builder kit (manifest checks and n8n skeletons for People builders) | €0 | 1.5 | €21,000 | nothing to buy | build | no |
| 6 | Org design what-ifs for post-acquisition integration | €0 | 0.6 | €19,500 | €87,000 | build | no |

Value is the held-out saving at €55 per People Ops hour plus avoided issue-days at the assumed daily costs in `config/apps.yml`. Vendor prices are category assumptions in `config/intake.yml`, not quotes.

### Eval contract

| Check | Owner | Claim | Value | Against | |
|---|---|---|---:|---:|---|
| issue_days_cut | People Ops | People apps cut days that people data is wrong by at least 70% against the status quo | 0.141 | 0.300 | pass |
| checks_recall | People Analytics | The eight checks catch at least 85% of the errors they are built for | 0.933 | 0.850 | pass |
| checks_precision | People Ops | At least 60% of flags are real errors, so the inbox stays worth reading | 0.777 | 0.600 | pass |
| forecast_beats_plan | Workforce Planning | The funnel forecast misses quarter-end headcount per team by less than the FP&A plan does | 0.434 | 0.590 | pass |
| evidence_beats_zscore | People Partners | Calibrating on review evidence agrees with true performance better than rescaling ratings | 0.821 | 0.746 | pass |
| evidence_beats_raw | People Partners | Calibrating on review evidence agrees with true performance better than raw ratings | 0.821 | 0.712 | pass |
| promotion_precision | People Partners | More of the people put forward for promotion are truly in the top fifth | 0.662 | 0.595 | pass |
| hours_cut | Director People Strategy & Insights | People Ops and FP&A spend less than 40% of today's hours on reconciling, re-keying and reporting | 0.227 | 0.400 | pass |
| committee_load | People Partners | The committee sees fewer than one review in five, so it can actually read the reasons | 0.136 | 0.200 | pass |

### Dev years (where settings were chosen)

| | Status quo (spreadsheets, payroll checks, quarterly audit) | People apps, rules only | People apps with the AI review assistant |
|---|---:|---:|---:|
| People-data issue-days in the year | 3,333 | 390 | 390 |
| Days a data error stays wrong, on average | 46.4 | 5.7 | 5.7 |
| Errors still open at year end | 9.2 | 0.4 | 0.4 |
| Cost of those issue-days (assumed rates) | €149,290 | €18,144 | €18,144 |
| False alarms reviewed | 0.0 | 25.8 | 25.8 |
| People Ops and FP&A hours on this work per year | 522 | 92 | 117 |
| Quarter-end headcount error per team (heads) | 0.55 | 0.40 | 0.40 |
| Quarter-end headcount error per entity (heads) | 3.6 | 2.7 | 2.7 |
| Ratings vs true performance (rank correlation) | 0.722 | 0.743 | 0.826 |
| Promotion-ready list that is right | 59% | 60% | 69% |
| Reviews sent to the calibration committee | 0 | 0 | 126 |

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
