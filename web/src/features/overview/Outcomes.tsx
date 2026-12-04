import type { Report } from "../../shared/types";
import { num, pct } from "../../shared/format";
import styles from "./Outcomes.module.css";

/** The handful of outcomes a Director of People Strategy would report upward, each as before → after. */
export function Outcomes({ report }: { report: Report }) {
  const sq = report.summary.status_quo;
  const ai = report.summary.apps_ai;
  const passed = report.contract.filter((c) => c.passed).length;
  const rows = [
    { what: "Days people data is wrong, per year", before: num(sq.issue_days), after: num(ai.issue_days) },
    { what: "People Ops and FP&A hours on reconciling and reporting", before: num(sq.hours), after: num(ai.hours) },
    { what: "Quarter-end headcount miss per team", before: num(sq.workforce_team_mae, 2), after: num(ai.workforce_team_mae, 2) },
    { what: "Ratings agree with true performance (rank correlation)", before: num(sq.calibration_spearman, 2), after: num(ai.calibration_spearman, 2) },
    { what: "Promotion list that is right", before: pct(sq.promotion_precision), after: pct(ai.promotion_precision) },
  ];
  return (
    <section className={styles.wrap} aria-labelledby="outcomes-h">
      <h2 id="outcomes-h" className={styles.h}>What changed</h2>
      <dl className={styles.list}>
        {rows.map((r) => (
          <div key={r.what} className={styles.row}>
            <dt>{r.what}</dt>
            <dd>
              <span className={styles.before}>{r.before}</span>
              <span aria-hidden="true" className={styles.arrow}>to</span>
              <span className={styles.after}>{r.after}</span>
            </dd>
          </div>
        ))}
      </dl>
      <p className={styles.note}>
        {passed} of {report.contract.length} pre-registered claims hold on the held-out years.
      </p>
    </section>
  );
}
