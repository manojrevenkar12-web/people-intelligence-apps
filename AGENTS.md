# AGENTS.md

Rules for anyone, person or agent, changing this repository.

## What this is

People apps for a multi-entity scale-up (HiBob, Ashby, Peakon, an FP&A plan), and the lab that measures them against a
simulated group whose truth the apps cannot see.

## Invariants

1. **Apps read the systems, never the truth.** Everything in `apps/` works on the people model built from vendor
   payloads (`systems/views.py` → `connectors/normalise.py`). Only `lab/` compares with `world/`.
2. **The HTTP path equals the direct path.** The sync over the mock vendor APIs and the lab's direct path give the same
   issues (`tests/test_api_and_n8n.py`).
3. **No rating changes without a person seeing why.** The assistant moves ratings only by estimated leniency and sends
   large gaps to the committee with a reason (`tests/test_apps.py`).
4. **The builder kit blocks what the law blocks.** Health data to a model, automated decisions about people without
   review, candidate data to a non-EU model.
5. **Held-out runs once.** `pia heldout` refuses when `reports/heldout.lock` exists; CI fails if the report or any file
   that decides behaviour changes after it.
6. **Settings live in config.** `config/world.yml` (the simulated group), `config/apps.yml` (the apps), `config/evals.yml`
   (the contract, written after dev and before held-out), `config/intake.yml` (roadmap inputs).
7. **Reports are generated.** README.md, `docs/product/roadmap.md` and `web/public/data/report.json` come from
   `pia report`; CI regenerates the README and fails on a difference.

## Commands

```bash
pip install -e ".[dev]"
pytest -q && ruff check .
pia sync --date 2026-09-30
pia builder
pia dev && pia heldout && pia report && pia check
cd web && npm ci && npm test && npm run build
```
