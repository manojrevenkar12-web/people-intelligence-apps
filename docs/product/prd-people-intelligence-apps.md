# PRD: People Intelligence Apps

## Problem

A group that grew by acquisition runs one People function across four legal entities and four systems: HiBob
(HRIS), Ashby (ATS), Peakon (engagement) and an FP&A headcount sheet. Nothing keeps them in step, so People Ops
re-types every hire, reconciles by spreadsheet once a month, and finds most errors when payroll or an employee does.
FP&A and People argue about headcount because each counts differently. Calibration rests on ratings from managers
who use the scale differently. And People colleagues who want to automate their own work have no safe way to do it.

## Users and the job each one hires the apps for

| User | Job |
|---|---|
| People Ops | Know every morning which records are wrong, who fixes them and how; never type a hire twice |
| People Partners | See the real reporting lines and spans of their area; route calibration cases with reasons |
| Workforce Planners and FP&A | One quarter-end headcount number per team that both trust, and why it differs from plan |
| Director People Strategy & Insights | A roadmap of People products ranked by measured value, with build-vs-buy |
| People colleagues who build | Ship an n8n workflow without a ticket, knowing which data and decisions need whom |

## Success metrics (measured in the held-out years; see the README)

- People-data issue-days per year, and days an error stays wrong.
- Hours of People Ops and FP&A time spent reconciling, re-keying and reporting.
- Quarter-end headcount error per team and per entity.
- Calibration: committee cases per cycle, ratings changed, and (in the simulation only) agreement with true performance.
- Adoption: builder manifests submitted, share of them self-serve, time from request to live.

Guardrail metrics: false alarms per week (each costs review time), ratings changed without a committee seeing why
(must be zero), workflows live that the kit would block (must be zero).

## Non-goals

- Replacing HiBob, Ashby or Peakon. The apps read them, write back only through confirmed drafts.
- Automated decisions about people. The assistant proposes; the committee decides.
- Individual-level engagement or sick-leave monitoring. The kit blocks it.

## Risks and how the design answers them

| Risk | Answer |
|---|---|
| Alert fatigue from false alarms | Owner and fix on every issue; issues resolve themselves when the data is fixed; precision tracked |
| The assistant is trusted blindly | It moves ratings only by a manager's estimated leniency and sends every large gap to people, with the reason |
| Works council and DPO object late | High-risk uses (performance evaluation, candidate selection) are routed to them by the kit before build |
| Vendor APIs change | Connectors map fields in one place (`connectors/normalise.py`); a test checks the HTTP path equals the direct path |

## Open questions for discovery

- Which HiBob fields do People Partners correct most often today? (Prioritises the next checks.)
- Does Ashby's native HiBob integration already cover onboarding prefill for all entities? If yes, enable it and drop ours.
- What committee capacity per cycle is acceptable? (Sets `calibration.flag_gap`.)
