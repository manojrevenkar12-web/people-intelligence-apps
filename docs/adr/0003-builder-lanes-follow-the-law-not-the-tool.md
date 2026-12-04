# 3. Builder lanes follow the rules for people data, not the tool

## Context
People colleagues can build workflows in n8n with an LLM in an afternoon. Most are harmless; a few would process
health data, decide about candidates without a person, or monitor employees.

## Decision
Every workflow starts as a manifest (systems, data classes, model and region, decisions about people). The kit sorts
it into self-serve, People Tech review, DPO and works council, or blocked, citing the rule: GDPR Art. 9 and 22, the
EU AI Act Annex III, BetrVG §87(1) no. 6. Workflows that are not blocked get an n8n skeleton with the human-review step
already in place.

## Consequences
Self-serve stays fast for the low-risk majority; the slow lanes are reserved for what the law makes slow.
