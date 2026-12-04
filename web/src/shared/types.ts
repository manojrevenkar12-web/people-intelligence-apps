export type Design = "status_quo" | "apps_rules" | "apps_ai";

export interface KindStats { defects: number; issue_days: number; caught_by_check: number }

export interface DesignSummary {
  label: string;
  issue_days: number;
  issue_eur: number;
  defects: number;
  days_per_defect: number;
  false_alarms: number;
  by_kind: Record<string, KindStats>;
  workforce_team_mae: number;
  workforce_entity_error: number;
  workforce_group_error: number;
  calibration_spearman: number;
  promotion_precision: number;
  ratings_changed: number;
  committee_cases: number;
  reviews: number;
  hours: number;
}

export interface OrgSide {
  people: number; managers: number; span_median: number; managers_with_1_or_2: number;
  managers_over_10: number; layers_max: number; top_level_roots: number;
}

export interface BuilderRow { name: string; lane: string; reasons: string[]; steps: string[]; owner: string; builder: string }

export interface RoadmapRow {
  id: string; name: string; value_eur_per_year: number; reach: number; impact: number; confidence: number;
  effort_weeks: number; rice: number; build_3y_eur: number; buy_3y_eur: number; buy_category: string;
  choice: string; value_3y_eur: number; pays_back: boolean;
}

export interface ContractRow { id: string; owner: string; claim: string; value: number | null; against: number | null; passed: boolean }

export interface QuarterRow { quarter: string; team_mae: number; entity_abs_error: number; group_error: number; group_truth: number }

export interface Report {
  seeds: number[];
  world: { people_end: number; hires: number; leavers: number };
  designs: Design[];
  summary: Record<Design, DesignSummary>;
  checks: { precision: number; recall: number; flags: number; false_flags: number; benign_flagged: number };
  reader_accuracy: number;
  org: { before: OrgSide; after: OrgSide };
  builder: BuilderRow[];
  roadmap: RoadmapRow[];
  contract: ContractRow[];
  quarters: Record<Design, QuarterRow[][]>;
  kinds: Record<string, string>;
}
