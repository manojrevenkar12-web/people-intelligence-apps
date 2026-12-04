import type { Report, OrgSide } from "../../shared/types";
import { num } from "../../shared/format";
import p from "../../shared/panel.module.css";

const ROWS: { key: keyof OrgSide; label: string; d?: number }[] = [
  { key: "managers", label: "Managers", d: 0 },
  { key: "span_median", label: "Median span of control", d: 1 },
  { key: "managers_with_1_or_2", label: "Managers of one or two people", d: 0 },
  { key: "managers_over_10", label: "Managers of more than ten", d: 0 },
  { key: "layers_max", label: "Deepest reporting line (layers)", d: 0 },
  { key: "top_level_roots", label: "Separate top-level trees", d: 0 },
];

export function OrgDesign({ report }: { report: Report }) {
  const { before, after } = report.org;
  return (
    <div className={p.panel}>
      <p className={p.lede}>
        What-if at year end: fold the acquired entities' small teams into the core functions. The spans and layers come from
        the reporting lines in HiBob, not from a slide.
      </p>
      <table className={p.table}>
        <thead><tr><th>Across {num(before.people)} people</th><th className={p.r}>Today</th><th className={p.r}>After integration</th></tr></thead>
        <tbody>
          {ROWS.map((r) => (
            <tr key={r.key}>
              <td>{r.label}</td>
              <td className={p.r}>{num(before[r.key], r.d)}</td>
              <td className={`${p.r} ${p.strong}`}>{num(after[r.key], r.d)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
