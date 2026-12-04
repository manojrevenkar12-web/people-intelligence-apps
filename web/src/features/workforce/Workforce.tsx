import type { Report, QuarterRow } from "../../shared/types";
import { Bar } from "../../shared/Bar";
import { num, quarterLabel } from "../../shared/format";
import p from "../../shared/panel.module.css";

function meanByQuarter(runs: QuarterRow[][]): { quarter: string; mae: number; group: number }[] {
  if (!runs.length) return [];
  return runs[0].map((q, i) => ({
    quarter: q.quarter,
    mae: runs.reduce((s, r) => s + r[i].team_mae, 0) / runs.length,
    group: runs.reduce((s, r) => s + r[i].group_error, 0) / runs.length,
  }));
}

export function Workforce({ report }: { report: Report }) {
  const plan = meanByQuarter(report.quarters.status_quo ?? []);
  const funnel = meanByQuarter(report.quarters.apps_ai ?? []);
  const max = Math.max(...plan.map((q) => q.mae), ...funnel.map((q) => q.mae));
  if (!plan.length) return <p className={p.lede}>No quarter-end forecasts in this report.</p>;
  return (
    <div className={p.panel}>
      <p className={p.lede}>
        How far each forecast lands from the true quarter-end headcount, per team, averaged over the held-out years. The FP&A
        method takes the plan at face value; the funnel forecast counts candidates by stage and days left, with rates learned
        from the app's own snapshots.
      </p>
      <div>
        {plan.map((q, i) => (
          <div key={q.quarter} className={p.barRow}>
            <span>{quarterLabel(q.quarter)}</span>
            <span style={{ display: "flex", flexDirection: "column", gap: 2 }}>
              <Bar value={q.mae} max={max} tone="before" label={`FP&A plan off by ${num(q.mae, 2)} per team`} />
              <Bar value={funnel[i]?.mae ?? 0} max={max} tone="after" label={`Funnel forecast off by ${num(funnel[i]?.mae ?? 0, 2)} per team`} />
            </span>
            <span className={p.v}>
              <span className={p.muted}>{num(q.mae, 2)}</span> <span className={`${p.strong} ${p.pine}`}>{num(funnel[i]?.mae ?? 0, 2)}</span>
            </span>
          </div>
        ))}
      </div>
      <p className={p.lede}>
        For the whole group the picture flips: the plan's misses per team partly cancel out, so its group total is off by{" "}
        {num(report.summary.status_quo.workforce_group_error, 1)} heads against {num(report.summary.apps_ai.workforce_group_error, 1)} for
        the funnel. Use the funnel for team and entity planning, and keep the plan's total as the budget line.
      </p>
    </div>
  );
}
