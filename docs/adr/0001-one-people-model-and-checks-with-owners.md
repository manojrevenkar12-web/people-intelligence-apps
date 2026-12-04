# 1. One people model, rebuilt nightly, with checks that name an owner and a fix

## Context
HiBob, Ashby, Peakon and the FP&A plan each hold part of the truth about who works where. Errors between them are
found by payroll or by people noticing, weeks later.

## Decision
A nightly n8n job pulls every system through connectors into one model in Postgres and runs checks across them. Each
issue carries an owner (People Ops, People Partner, Talent Acquisition, People Analytics) and a suggested fix, is
upserted by (rule, key) so it keeps its first-seen day, and resolves itself on the first sync where it is gone.

## Consequences
Checks fire on some things that are not errors (an agreed later start, a job opened a little late). The lab counts
those as false alarms and charges their review time, so precision is a measured number, not a promise.
