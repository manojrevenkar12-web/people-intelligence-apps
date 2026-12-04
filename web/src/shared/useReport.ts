import { useCallback, useEffect, useState } from "react";
import type { Report } from "./types";

export type ReportState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "empty" }
  | { status: "ready"; report: Report };

export function useReport(url = "./data/report.json"): [ReportState, () => void] {
  const [state, setState] = useState<ReportState>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let live = true;
    setState({ status: "loading" });
    fetch(url)
      .then(async (r) => {
        if (!r.ok) throw new Error(`report.json returned ${r.status}`);
        const data = (await r.json()) as Partial<Report>;
        if (!live) return;
        if (!data.summary || !data.designs?.length) setState({ status: "empty" });
        else setState({ status: "ready", report: data as Report });
      })
      .catch((e: unknown) => live && setState({ status: "error", message: e instanceof Error ? e.message : String(e) }));
    return () => { live = false; };
  }, [url, attempt]);

  const retry = useCallback(() => setAttempt((a) => a + 1), []);
  return [state, retry];
}
