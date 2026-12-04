import { useState } from "react";
import { AnimatePresence, MotionConfig, motion } from "framer-motion";
import { useReport } from "../shared/useReport";
import type { Report } from "../shared/types";
import { num } from "../shared/format";
import { Outcomes } from "../features/overview/Outcomes";
import { Contract } from "../features/overview/Contract";
import { Ledger } from "../features/integrity/Ledger";
import { Workforce } from "../features/workforce/Workforce";
import { Calibration } from "../features/calibration/Calibration";
import { OrgDesign } from "../features/org/OrgDesign";
import { Builder } from "../features/builder/Builder";
import { Roadmap } from "../features/roadmap/Roadmap";
import styles from "./App.module.css";

const TABS = [
  { id: "workforce", label: "Workforce plan", View: Workforce },
  { id: "calibration", label: "Calibration", View: Calibration },
  { id: "org", label: "Org design", View: OrgDesign },
  { id: "builder", label: "Builder kit", View: Builder },
  { id: "roadmap", label: "Roadmap", View: Roadmap },
  { id: "contract", label: "Eval contract", View: Contract },
] as const;

type TabId = (typeof TABS)[number]["id"];

export function App({ url }: { url?: string }) {
  const [state, retry] = useReport(url);
  return (
    <MotionConfig reducedMotion="user">
      <div className={styles.page}>
        <header className={styles.header}>
          <h1>People Intelligence</h1>
          {state.status === "ready" && <Subtitle report={state.report} />}
        </header>
        {state.status === "loading" && <Loading />}
        {state.status === "error" && (
          <div role="alert" className={styles.message}>
            <h2>The report did not load</h2>
            <p>{state.message}. Run <code>pia report</code> to write web/public/data/report.json, then try again.</p>
            <button className={styles.button} onClick={retry}>Try again</button>
          </div>
        )}
        {state.status === "empty" && (
          <div className={styles.message}>
            <h2>No held-out results yet</h2>
            <p>Run <code>pia dev</code>, <code>pia heldout</code> and <code>pia report</code> to measure the apps.</p>
          </div>
        )}
        {state.status === "ready" && <Console report={state.report} />}
      </div>
    </MotionConfig>
  );
}

function Subtitle({ report }: { report: Report }) {
  return (
    <p>
      Held-out: {report.seeds.length} simulated years of a group of about {num(report.world.people_end)} people across four
      legal entities, measured against a truth the apps never see.
    </p>
  );
}

function Loading() {
  return (
    <div className={styles.skeleton} aria-busy="true" aria-label="Loading the report">
      <div className={styles.skLeft}>{Array.from({ length: 5 }, (_, i) => <span key={i} />)}</div>
      <div className={styles.skRight}>{Array.from({ length: 8 }, (_, i) => <span key={i} />)}</div>
    </div>
  );
}

function Console({ report }: { report: Report }) {
  const [tab, setTab] = useState<TabId>("workforce");
  const active = TABS.find((t) => t.id === tab)!;
  return (
    <main className={styles.main}>
      <div className={styles.top}>
        <Outcomes report={report} />
        <Ledger report={report} />
      </div>
      <section className={styles.apps}>
        <div role="tablist" aria-label="Apps" className={styles.tabs}>
          {TABS.map((t) => (
            <button
              key={t.id}
              role="tab"
              id={`tab-${t.id}`}
              aria-selected={t.id === tab}
              aria-controls={`panel-${t.id}`}
              className={styles.tab}
              onClick={() => setTab(t.id)}
            >
              {t.label}
              {t.id === tab && <motion.span layoutId="tab-underline" className={styles.underline} />}
            </button>
          ))}
        </div>
        <AnimatePresence mode="wait" initial={false}>
          <motion.div
            key={tab}
            role="tabpanel"
            id={`panel-${tab}`}
            aria-labelledby={`tab-${tab}`}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0, transition: { duration: 0.22, ease: [0.2, 0, 0, 1] } }}
            exit={{ opacity: 0, transition: { duration: 0.12 } }}
          >
            <active.View report={report} />
          </motion.div>
        </AnimatePresence>
      </section>
    </main>
  );
}
