import type { Report } from "../../shared/types";
import { num } from "../../shared/format";
import p from "../../shared/panel.module.css";

const show = (x: number | null) => (x === null ? "n/a" : Math.abs(x) < 10 ? num(x, 3) : num(x));

export function Contract({ report }: { report: Report }) {
  return (
    <div className={p.panel}>
      <p className={p.lede}>
        Written after the dev years and before the held-out years ran, with thresholds below what dev showed. Each claim has an owner.
      </p>
      <table className={p.table}>
        <thead><tr><th>Claim</th><th>Owner</th><th className={p.r}>Held-out</th><th className={p.r}>Threshold</th><th>Result</th></tr></thead>
        <tbody>
          {report.contract.map((c) => (
            <tr key={c.id}>
              <td>{c.claim}</td>
              <td className={p.muted}>{c.owner}</td>
              <td className={`${p.r} ${p.strong}`}>{show(c.value)}</td>
              <td className={p.r}>{show(c.against)}</td>
              <td className={c.passed ? p.pine : undefined} style={c.passed ? undefined : { color: "var(--alarm)" }}>{c.passed ? "holds" : "fails"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
