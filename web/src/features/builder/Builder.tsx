import type { Report } from "../../shared/types";
import styles from "./Builder.module.css";

const LANES: { id: string; title: string; hint: string }[] = [
  { id: "self_serve", title: "Self-serve", hint: "Build it today with the generated n8n skeleton." },
  { id: "people_tech_review", title: "People Tech review", hint: "Sensitive data; a 30-minute review before it goes live." },
  { id: "dpo_and_works_council", title: "DPO and works council", hint: "High-risk under the EU AI Act or co-determination under BetrVG." },
  { id: "blocked", title: "Blocked", hint: "The law does not allow it in this form." },
];

export function Builder({ report }: { report: Report }) {
  if (!report.builder.length)
    return <p>No builder requests yet. Add a manifest to config/builder/requests.yml and run pia builder.</p>;
  return (
    <div className={styles.grid}>
      {LANES.map((lane) => {
        const items = report.builder.filter((b) => b.lane === lane.id);
        return (
          <section key={lane.id} className={`${styles.lane} ${styles[lane.id]}`} aria-labelledby={`lane-${lane.id}`}>
            <h3 id={`lane-${lane.id}`}>{lane.title} <span>{items.length}</span></h3>
            <p className={styles.hint}>{lane.hint}</p>
            {items.length === 0 ? (
              <p className={styles.none}>Nothing in this lane.</p>
            ) : (
              <ul>
                {items.map((b) => (
                  <li key={b.name}>
                    <strong>{b.name}</strong>
                    <span>{b.builder}, for {b.owner}</span>
                    {b.reasons.length > 0 && <span className={styles.reason}>{b.reasons.join("; ")}</span>}
                  </li>
                ))}
              </ul>
            )}
          </section>
        );
      })}
    </div>
  );
}
