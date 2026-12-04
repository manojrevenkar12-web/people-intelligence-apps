# SKILLS.md

## Add an integrity check
1. Add the rule to `RULES` and `check` in `apps/integrity.py` with its owner, fix and severity.
2. If it catches a new kind of error, add the error to `world/company.py` with its rate in `config/world.yml`, and map it
   in `RULE_OF` in `lab/sim.py`.
3. Test that it fires on its error and count its false alarms in `pia dev`.

## Point a connector at a real tenant
Set `HIBOB_URL`, `HIBOB_SERVICE_USER`, `HIBOB_TOKEN`, `ASHBY_URL`, `ASHBY_API_KEY`, `PEAKON_URL`, `PEAKON_TOKEN`, `FPA_URL`
and `PIA_VENDORS=live`. Field differences go in `connectors/normalise.py` only.

## Review a builder request
Add the manifest to `config/builder/requests.yml`, run `pia builder`, read the lane and reasons, and hand the skeleton
from `n8n/generated/` to the builder.

## Re-rank the roadmap
Change `config/intake.yml` (reach, confidence, build and buy options) and run `pia report`; value comes from the
held-out report, not from the file.
