import type { Report } from "../../shared/types";
import { eur, num } from "../../shared/format";
import p from "../../shared/panel.module.css";

export function Roadmap({ report }: { report: Report }) {
  const rows = [...report.roadmap].sort((a, b) => b.rice - a.rice);
  return (
    <div className={p.panel}>
      <p className={p.lede}>
        Ranked by RICE, with impact taken from the value measured on the held-out years. Build and buy are three-year costs;
        vendor prices are category assumptions, not quotes.
      </p>
      <table className={p.table}>
        <thead>
          <tr><th>Product</th><th className={p.r}>Value a year</th><th className={p.r}>RICE</th><th className={p.r}>Build, 3 yrs</th><th className={p.r}>Buy, 3 yrs</th><th>Call</th></tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <td>{r.name}</td>
              <td className={p.r}>{r.value_eur_per_year > 0 ? eur(r.value_eur_per_year) : <span className={p.muted}>not measured</span>}</td>
              <td className={`${p.r} ${p.strong}`}>{num(r.rice)}</td>
              <td className={p.r}>{eur(r.build_3y_eur)}</td>
              <td className={p.r}>{eur(r.buy_3y_eur)}</td>
              <td className={r.choice === "build" ? p.pine : undefined}>{r.choice}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
