import type { Report } from "../../shared/types";
import { Bar } from "../../shared/Bar";
import { num, pct } from "../../shared/format";
import styles from "./Ledger.module.css";

/** Days each kind of error stays wrong in a year: status quo against the nightly checks. */
export function Ledger({ report }: { report: Report }) {
  const sq = report.summary.status_quo.by_kind;
  const ai = report.summary.apps_ai.by_kind;
  const kinds = Object.keys(report.kinds).sort((a, b) => (sq[b]?.issue_days ?? 0) - (sq[a]?.issue_days ?? 0));
  const max = Math.max(...kinds.map((k) => sq[k]?.issue_days ?? 0));
  return (
    <section className={styles.wrap} aria-labelledby="ledger-h">
      <div className={styles.head}>
        <h2 id="ledger-h">Days wrong, by kind of error</h2>
        <p>
          The nightly checks catch {pct(report.checks.recall)} of the errors they cover, and {pct(report.checks.precision)} of
          what they flag is real. Each issue arrives with its owner and the fix.
        </p>
        <div className={styles.key} aria-hidden="true">
          <span><i className={styles.swBefore} /> Spreadsheets and payroll checks</span>
          <span><i className={styles.swAfter} /> Nightly sync and checks</span>
        </div>
      </div>
      <ol className={styles.rows}>
        {kinds.map((k, i) => {
          const b = sq[k]?.issue_days ?? 0;
          const a = ai[k]?.issue_days ?? 0;
          const uncaught = (ai[k]?.caught_by_check ?? 0) === 0;
          return (
            <li key={k} className={styles.row}>
              <span className={styles.label}>
                {report.kinds[k]}
                {uncaught && <em className={styles.tag}>no check can see it</em>}
              </span>
              <span className={styles.bars}>
                <Bar value={b} max={max} tone="before" label={`${num(b)} days before`} delay={i * 0.04} />
                <Bar value={a} max={max} tone="after" label={`${num(a)} days with the apps`} delay={0.25 + i * 0.04} />
              </span>
              <span className={styles.nums}>
                <span className={styles.b}>{num(b)}</span>
                <span className={styles.a}>{num(a)}</span>
              </span>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
