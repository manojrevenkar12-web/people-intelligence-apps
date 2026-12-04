import type { Report } from "../../shared/types";
import { Bar } from "../../shared/Bar";
import { num, pct } from "../../shared/format";
import p from "../../shared/panel.module.css";

export function Calibration({ report }: { report: Report }) {
  const s = report.summary;
  const rows = [
    { label: "Raw manager ratings", v: s.status_quo.calibration_spearman, tone: "before" as const, changed: 0 },
    { label: "Every manager rescaled to the company spread", v: s.apps_rules.calibration_spearman, tone: "before" as const, changed: s.apps_rules.ratings_changed },
    { label: "Evidence assistant, committee decides", v: s.apps_ai.calibration_spearman, tone: "ai" as const, changed: s.apps_ai.ratings_changed },
  ];
  return (
    <div className={p.panel}>
      <p className={p.lede}>
        Rank correlation between final ratings and true performance. The assistant reads each review note into evidence, estimates
        a manager's leniency from the gap between their ratings and their own reports' evidence, and sends large gaps to the
        committee with the reason. It reads {pct(report.reader_accuracy)} of statements exactly right; managers use words it does not know.
      </p>
      <div>
        {rows.map((r, i) => (
          <div key={r.label} className={p.barRow}>
            <span>{r.label}</span>
            <Bar value={r.v} max={1} tone={r.tone} label={`${r.label}: ${num(r.v, 3)}`} delay={i * 0.06} />
            <span className={`${p.v} ${p.strong}`}>{num(r.v, 3)}</span>
          </div>
        ))}
      </div>
      <table className={p.table}>
        <thead>
          <tr><th>Per year</th><th className={p.r}>Rescaling</th><th className={p.r}>Assistant</th></tr>
        </thead>
        <tbody>
          <tr><td>Ratings changed</td><td className={p.r}>{num(s.apps_rules.ratings_changed)}</td><td className={p.r}>{num(s.apps_ai.ratings_changed)}</td></tr>
          <tr><td>Reviews sent to the committee with a reason</td><td className={p.r}>0</td><td className={p.r}>{num(s.apps_ai.committee_cases)} of {num(s.apps_ai.reviews)}</td></tr>
          <tr><td>Promotion list that is truly top fifth</td><td className={p.r}>{pct(s.apps_rules.promotion_precision)}</td><td className={p.r}>{pct(s.apps_ai.promotion_precision)}</td></tr>
        </tbody>
      </table>
    </div>
  );
}
