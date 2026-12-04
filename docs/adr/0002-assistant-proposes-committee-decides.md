# 2. The calibration assistant proposes, the committee decides

## Context
Managers use the rating scale differently. Rescaling every manager to the company's spread removes leniency but also
punishes a team that is genuinely strong. Using AI on performance evaluation is high-risk under the EU AI Act and
needs the works council under BetrVG §87(1) no. 6.

## Decision
The assistant reads each review note into an evidence score and estimates a manager's leniency from the gap between
their ratings and their own reports' evidence, shrunk toward zero for small teams. Ratings move only by that gap, and
every review whose rating and evidence differ by 1.5 points or more goes to the committee with the reason.

## Consequences
The committee sees about one review in eight. No rating changes without a person seeing why. The measured numbers use
an offline reader; swapping in a model reader is one setting, after the works council has agreed.
