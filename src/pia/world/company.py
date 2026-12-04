"""A simulated group with its own truth: people, teams, requisitions, jobs, hires, leavers, transfers, a reorg, reviews.

The world knows what really happened (who works where, from when, how well). The HR systems only show what someone
entered, with the mistakes listed in ``config/world.yml``. Every app is measured against the truth, never against
the systems it reads.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

import numpy as np

from pia.paths import world_config

FIRST = ["Lena", "Jonas", "Mia", "Felix", "Ana", "Luis", "Sofia", "Omar", "Priya", "Tom", "Hannah", "Ravi", "Elif", "Noah", "Clara", "Mateo",
         "Ines", "Karl", "Aylin", "Ben", "Zoe", "Ivan", "Nora", "Leo", "Emma", "Yusuf", "Lea", "Paul", "Maja", "Arjun", "Sara", "Jan", "Laura",
         "Diego", "Ida", "Kai", "Marta", "Ole", "Ella", "Tariq"]
LAST = ["Schmidt", "Garcia", "Kowalski", "Patel", "Novak", "Müller", "Rossi", "Tamm", "Okafor", "Silva", "Weber", "Kaur", "Yilmaz", "Brown",
        "Lehmann", "Martin", "Ivanova", "Fischer", "Lopez", "Sepp", "Becker", "Khan", "Nguyen", "Hoffmann", "Kask", "Santos", "Wagner", "Ali",
        "Meyer", "Jensen"]
LEVEL_COST = {1: 52_000, 2: 64_000, 3: 80_000, 4: 98_000, 5: 125_000, 6: 160_000}


def d(s: str) -> date:
    return date.fromisoformat(s)


def quarter_start(day: date) -> date:
    return date(day.year, 3 * ((day.month - 1) // 3) + 1, 1)


def quarter_end(day: date) -> date:
    qs = quarter_start(day)
    nxt = date(qs.year + (qs.month == 10), (qs.month + 2) % 12 + 1, 1)
    return nxt - timedelta(days=1)


@dataclass
class Team:
    tid: str
    entity: str
    function: str
    name: str
    manager: str | None = None
    parent: str | None = None          # manager of the team's manager (function head)
    renamed: str | None = None         # name after the reorg, if renamed


@dataclass
class Person:
    pid: str
    first: str
    last: str
    personal_email: str
    entity: str
    team: str
    manager: str | None
    level: int
    location: str
    start: date
    end: date | None = None
    employment: str = "employee"
    true_perf: float = 0.0
    hibob_id: str | None = None
    hibob_created: date | None = None
    hibob_start: date | None = None
    hibob_end_entered: date | None = None
    hibob_manager: dict = field(default_factory=dict)   # day -> manager pid as recorded in HiBob (changes over time)
    offer_id: str | None = None
    duplicate_of: str | None = None
    team_hist: dict = field(default_factory=dict)        # day -> team, for moves inside an entity
    transferred_to: str | None = None

    @property
    def name(self) -> str:
        return f"{self.first} {self.last}"

    def active(self, day: date) -> bool:
        return self.start <= day and (self.end is None or day <= self.end)

    def team_at(self, day: date) -> str:
        keys = [k for k in self.team_hist if k <= day]
        return self.team_hist[max(keys)] if keys else self.team

    def hibob_manager_at(self, day: date) -> str | None:
        keys = [k for k in self.hibob_manager if k <= day]
        return self.hibob_manager[max(keys)] if keys else self.manager


@dataclass
class Requisition:
    rid: str
    team: str
    quarter: date
    kind: str                     # growth | backfill
    level: int
    budget: float
    target_start: date
    replaces: str | None = None
    leave_date: date | None = None
    job: str | None = None
    created: date | None = None


@dataclass
class Job:
    jid: str
    team: str
    function: str
    level: int
    opened: date
    rid: str | None
    stages: dict = field(default_factory=dict)   # stage -> day reached
    closed: date | None = None
    outcome: str = "open"         # open | hired | failed
    offer_id: str | None = None
    offer_start: date | None = None
    actual_start: date | None = None
    employment: str = "employee"
    hire_pid: str | None = None


@dataclass
class Defect:
    kind: str
    day: date                     # first day the systems are wrong
    ref: str                      # pid, rid, jid or team id
    benign: bool = False          # looks like an error to a check, but is not one


@dataclass
class World:
    seed: int
    start: date
    year: int
    teams: dict[str, Team]
    people: dict[str, Person]
    reqs: dict[str, Requisition]
    jobs: dict[str, Job]
    defects: list[Defect]
    reviews: list[dict]
    surveys: list[dict]
    survey_map: dict               # team id -> segment name used by the survey tool, by day
    reorg_day: date
    entities: list[dict]

    @property
    def year_start(self) -> date:
        return date(self.year, 1, 1)

    @property
    def year_end(self) -> date:
        return date(self.year, 12, 31)

    def team_name(self, tid: str, day: date) -> str:
        t = self.teams[tid]
        return t.renamed if (t.renamed and day >= self.reorg_day) else t.name

    def headcount(self, day: date, team: str | None = None) -> int:
        return sum(1 for p in self.people.values() if p.employment == "employee" and p.duplicate_of is None and p.active(day)
                   and (team is None or p.team_at(day) == team))


def build(seed: int) -> World:
    cfg = world_config()
    rng = np.random.default_rng(seed)
    start, year = d(cfg["start"]), int(cfg["year"])
    end = date(year, 12, 31)
    reorg_day = d(cfg["reorg_day"])
    funcs = cfg["functions"]
    dp = cfg["defects"]
    teams: dict[str, Team] = {}
    people: dict[str, Person] = {}
    reqs: dict[str, Requisition] = {}
    jobs: dict[str, Job] = {}
    defects: list[Defect] = []
    counters = {"p": 0, "t": 0, "r": 0, "j": 0, "o": 0, "h": 0}

    def nid(k: str, prefix: str) -> str:
        counters[k] += 1
        return f"{prefix}{counters[k]:05d}"

    def new_person(entity: dict, team: str, manager: str | None, level: int, start_day: date, employment="employee") -> Person:
        first, last = rng.choice(FIRST), rng.choice(LAST)
        pid = nid("p", "P")
        p = Person(pid, str(first), str(last), f"{first.lower()}.{last.lower()}.{pid[-4:]}@mail.example", entity["id"], team, manager, level,
                   str(rng.choice(entity["locations"])), start_day, employment=employment, true_perf=float(rng.normal(0, 1)))
        p.team_hist = {start_day: team}
        people[pid] = p
        return p

    def hibob_onboard(p: Person, created: date, start_recorded: date) -> None:
        p.hibob_id = nid("h", "HB")
        p.hibob_created = created
        p.hibob_start = start_recorded
        p.hibob_manager = {created: p.manager}

    # ---- initial org on the start date: entity head, function heads, teams
    team_quality = {}
    for ent in cfg["entities"]:
        head = new_person(ent, "", None, 6, start - timedelta(days=int(rng.integers(400, 2500))))
        hibob_onboard(head, head.start, head.start)
        for fname, f in funcs.items():
            n = max(2, int(round(ent["size"] * f["share"])))
            fhead = new_person(ent, "", head.pid, 5, start - timedelta(days=int(rng.integers(300, 2000))))
            hibob_onboard(fhead, fhead.start, fhead.start)
            n -= 1
            k = 0
            while n > 0:
                size = int(min(n, rng.integers(cfg["team_size"][0], cfg["team_size"][1] + 1)))
                k += 1
                tid = nid("t", "T")
                tname = f"{fname} {k}" if ent["id"] == "core_de" else f"{fname} {k} ({ent['id'].split('_')[0]})"
                teams[tid] = Team(tid, ent["id"], fname, tname, parent=fhead.pid)
                team_quality[tid] = float(rng.normal(0, 0.35))
                lead = new_person(ent, tid, fhead.pid, 4, start - timedelta(days=int(rng.integers(200, 1800))))
                teams[tid].manager = lead.pid
                hibob_onboard(lead, lead.start, lead.start)
                for _ in range(size - 1):
                    m = new_person(ent, tid, lead.pid, int(rng.choice([1, 2, 3], p=[0.3, 0.45, 0.25])), start - timedelta(days=int(rng.integers(30, 1500))))
                    m.true_perf += team_quality[tid]
                    hibob_onboard(m, m.start, m.start)
                n -= size
            fhead.team = next(t for t in teams if teams[t].parent == fhead.pid)
            fhead.team_hist = {fhead.start: fhead.team}
        head.team = next(t for t in teams if teams[t].entity == ent["id"])
        head.team_hist = {head.start: head.team}
    ent_by_id = {e["id"]: e for e in cfg["entities"]}

    # ---- reorg: a share of core teams get new names on the reorg day
    for t in teams.values():
        if t.entity == "core_de" and rng.random() < 0.35:
            t.renamed = f"{t.function} {rng.choice(['Platform', 'Growth', 'Filing', 'Experts', 'Self-Service', 'Partners'])} {t.tid[-2:]}"
    survey_map = {}
    for t in teams.values():
        stale = bool(t.renamed) and rng.random() < dp["stale_survey_mapping"]
        survey_map[t.tid] = {"stale": stale}
        if stale:
            defects.append(Defect("stale_survey_mapping", reorg_day, t.tid))

    def open_job(team: str, level: int, opened: date, rid: str | None) -> Job:
        t = teams[team]
        tto = funcs[t.function]["time_to_offer"]
        j = Job(nid("j", "J"), team, t.function, level, opened, rid)
        jobs[j.jid] = j
        # the hiring timeline: screen, onsite, offer; failures and declines included
        day = opened
        j.stages["applied"] = opened
        while True:
            dur = max(7, int(rng.gamma(3.0, tto / 3.0)))
            if rng.random() < 1 - (1 - cfg["job_fails_to_hire_per_quarter"]) ** (dur / 90):
                j.closed, j.outcome = day + timedelta(days=dur), "failed"
                return j
            j.stages.setdefault("screen", day + timedelta(days=int(dur * 0.3)))
            j.stages.setdefault("onsite", day + timedelta(days=int(dur * 0.65)))
            offer_day = day + timedelta(days=dur)
            if rng.random() < cfg["offer_decline"]:
                day = offer_day + timedelta(days=int(rng.integers(3, 15)))
                continue
            j.stages["offer"] = offer_day
            ent = ent_by_id[t.entity]
            lo, hi = cfg["notice_days"]["uk" if t.entity.endswith("uk") else "de"]
            j.offer_start = offer_day + timedelta(days=int(rng.integers(lo, hi + 1)))
            j.offer_start += timedelta(days=(7 - j.offer_start.weekday()) % 7)        # starts on a Monday
            j.closed, j.outcome = offer_day, "hired"
            j.offer_id = nid("o", "OF")
            j.employment = "contractor" if rng.random() < cfg["contractor_share_of_hires"] else "employee"
            j.actual_start = j.offer_start
            p = new_person(ent, team, t.manager, level, j.actual_start, j.employment)
            p.true_perf += team_quality[team]
            p.offer_id = j.offer_id
            j.hire_pid = p.pid
            if j.employment == "employee":
                created = j.offer_start - timedelta(days=int(rng.integers(3, 20)))
                recorded = j.offer_start
                r = rng.random()
                if r < dp["hire_not_in_hris"]:
                    defects.append(Defect("hire_not_in_hris", j.offer_start, p.pid))
                    created = None
                elif r < dp["hire_not_in_hris"] + dp["start_date_mismatch"]:
                    recorded = j.offer_start + timedelta(days=int(rng.choice([-14, -7, 7, 14, 28])))
                    defects.append(Defect("start_date_mismatch", created, p.pid))
                elif r < dp["hire_not_in_hris"] + dp["start_date_mismatch"] + dp["agreed_start_change"]:
                    new = j.offer_start + timedelta(days=int(rng.choice([7, 14, 21])))
                    p.start = j.actual_start = new
                    recorded = new
                    defects.append(Defect("agreed_start_change", created, p.pid, benign=True))
                if created is not None:
                    hibob_onboard(p, created, recorded)
                if rng.random() < dp["wrong_manager_assigned"] and created is not None:
                    others = [x.manager for x in teams.values() if x.entity == t.entity and x.manager and x.manager != t.manager]
                    if others:
                        p.hibob_manager[created] = str(rng.choice(others))
                        defects.append(Defect("wrong_manager_assigned", created, p.pid))
            return j

    # ---- quarterly plans: growth requisitions per team, with jobs opened (or not)
    q = quarter_start(start)
    while q <= end:
        for t in list(teams.values()):
            ent = ent_by_id[t.entity]
            size = sum(1 for p in people.values() if p.team == t.tid and p.active(q))
            adds = rng.poisson(max(size, 3) * ent["growth"] / 4)
            for _ in range(adds):
                level = int(rng.choice([1, 2, 3, 4], p=[0.25, 0.4, 0.28, 0.07]))
                rid = nid("r", "R")
                target = q + timedelta(days=int(rng.integers(30, 85)))
                reqs[rid] = Requisition(rid, t.tid, q, "growth", level, LEVEL_COST[level], target, created=q)
                if rng.random() < dp["orphan_requisition"]:
                    defects.append(Defect("orphan_requisition", q + timedelta(days=21), rid))
                    continue
                j = open_job(t.tid, level, q + timedelta(days=int(rng.exponential(10))), rid)
                reqs[rid].job = j.jid
            if rng.random() < cfg["unbudgeted_job_per_team_quarter"]:
                j = open_job(t.tid, int(rng.choice([2, 3])), q + timedelta(days=int(rng.integers(0, 60))), None)
                defects.append(Defect("unbudgeted_job", j.opened, j.jid))
        q = quarter_end(q) + timedelta(days=1)

    # ---- attrition, backfills, manager exits and transfers, walked day by day
    hazard = 1 - (1 - cfg["attrition_per_year"]) ** (1 / 365)
    t_hazard = 1 - (1 - cfg["internal_transfer_per_year"]) ** (1 / 365)
    day = start
    while day <= end:
        for p in list(people.values()):
            if p.employment != "employee" or p.duplicate_of or not p.active(day) or p.end is not None or p.level >= 6:
                continue
            if rng.random() < hazard:
                lo, hi = cfg["notice_days"]["uk" if p.entity.endswith("uk") else "de"]
                p.end = day + timedelta(days=int(rng.integers(lo, hi + 1)))
                if p.hibob_id:
                    if rng.random() < dp["leaver_still_active"]:
                        defects.append(Defect("leaver_still_active", p.end + timedelta(days=1), p.pid))
                    else:
                        p.hibob_end_entered = p.end - timedelta(days=int(rng.integers(1, 20)))
                if p.team and rng.random() < 0.85:          # most leavers are backfilled; the req names who leaves and when
                    rid = nid("r", "R")
                    reqs[rid] = Requisition(rid, p.team, quarter_start(day), "backfill", min(p.level, 4), LEVEL_COST[min(p.level, 4)],
                                            p.end + timedelta(days=30), replaces=p.pid, leave_date=p.end, created=day)
                    j = open_job(p.team, min(p.level, 4), day + timedelta(days=int(rng.integers(2, 14))), rid)
                    reqs[rid].job = j.jid
                reports = [r for r in people.values() if r.manager == p.pid and r.end is None and r.pid != p.pid]
                if reports:
                    heads_teams = any(x.parent == p.pid for x in teams.values())
                    successor = p.manager if heads_teams else (teams[p.team].parent if p.team in teams else p.manager)
                    for r in reports:
                        r.manager = successor
                        if r.hibob_id:
                            eff = max(p.end + timedelta(days=1), r.hibob_created or p.end)
                            if rng.random() < dp["manager_not_reassigned"]:
                                defects.append(Defect("manager_not_reassigned", eff, r.pid))
                            else:
                                r.hibob_manager[eff] = successor
                    for x in teams.values():
                        if x.manager == p.pid:
                            x.manager = successor
                        if x.parent == p.pid:
                            x.parent = p.manager
            elif day >= date(year, 1, 1) and rng.random() < t_hazard and p.level < 4 and p.team:
                same = [x for x in teams.values() if x.tid != p.team and x.function == teams[p.team].function and x.manager]
                if not same:
                    continue
                dest = same[int(rng.integers(len(same)))]
                move = day + timedelta(days=int(rng.integers(14, 45)))
                if dest.entity != p.entity:
                    # a cross-entity move ends one contract and starts another
                    p.end = move - timedelta(days=1)
                    p.hibob_end_entered = p.end
                    q2 = new_person(ent_by_id[dest.entity], dest.tid, dest.manager, p.level, move)
                    q2.first, q2.last, q2.personal_email, q2.true_perf = p.first, p.last, p.personal_email, p.true_perf
                    hibob_onboard(q2, move - timedelta(days=5), move)
                    p.transferred_to = q2.pid
                    if rng.random() < dp["duplicate_after_transfer"]:
                        p.hibob_end_entered = None
                        defects.append(Defect("duplicate_after_transfer", move - timedelta(days=5), q2.pid))
                else:
                    p.team_hist[move] = dest.tid
                    p.team, p.manager = dest.tid, dest.manager
                    if p.hibob_id:
                        p.hibob_manager[max(move, p.hibob_created or move)] = dest.manager
        day += timedelta(days=1)

    reviews = _reviews(cfg, rng, people, teams)
    surveys = _surveys(rng, people, teams, start, end)
    return World(seed, start, year, teams, people, reqs, jobs, sorted(defects, key=lambda x: x.day), reviews, surveys, survey_map, reorg_day,
                 cfg["entities"])


# Managers write in their own words: the reader in the calibration app knows the common verbs, not all of these.
POS = [("led", 2), ("shipped", 2), ("delivered", 2), ("owned", 2), ("cut", 2), ("mentored", 1), ("improved", 1), ("resolved", 1),
       ("automated", 2), ("launched", 2), ("drove", 2), ("spearheaded", 2), ("rolled out", 2), ("co-led", 1), ("streamlined", 1)]
NEG = [("missed", -2), ("escalated about", -1), ("needed help with", -1), ("slipped on", -2), ("reopened", -1), ("struggled with", -2),
       ("fell behind on", -2), ("dropped", -2), ("was late with", -1)]
NEUTRAL = ["attended", "participated in", "was present at", "joined"]
OBJECTS = ["the Q2 filing release", "the ELSTER integration fix", "onboarding for two new hires", "the partner payout report",
           "the refund-status page", "a backlog of 40 support tickets", "the HiBob data clean-up", "the year-end tax rules update",
           "the churn analysis", "the accountant matching flow", "on-call for the submission service", "the self-employed launch"]


def _note(rng, perf: float, kmin: int, kmax: int) -> tuple[str, list[int]]:
    """A manager's review note: concrete evidence items whose sign follows true performance, plus filler that sounds
    like evidence but is not (attendance, negated failures). ``labels`` are the true weights of the items."""
    items, labels = [], []
    k = int(rng.integers(kmin, kmax + 1))
    p_pos = 1 / (1 + np.exp(-1.4 * perf))
    for _ in range(k):
        obj = OBJECTS[int(rng.integers(len(OBJECTS)))]
        if rng.random() < 0.18:
            items.append(f"{NEUTRAL[int(rng.integers(len(NEUTRAL)))]} {obj}")
            labels.append(0)
        elif rng.random() < p_pos:
            if rng.random() < 0.15:
                verb, _ = NEG[int(rng.integers(len(NEG)))]
                items.append(f"never {verb} {obj}")
                labels.append(1)
            else:
                verb, w = POS[int(rng.integers(len(POS)))]
                items.append(f"{verb} {obj}")
                labels.append(w)
        else:
            if rng.random() < 0.12:
                verb, _ = POS[int(rng.integers(len(POS)))]
                items.append(f"was expected to have {verb} {obj} but did not")
                labels.append(-1)
            else:
                verb, w = NEG[int(rng.integers(len(NEG)))]
                items.append(f"{verb} {obj}")
                labels.append(w)
    return "; ".join(items).capitalize() + ".", labels


def _reviews(cfg, rng, people, teams) -> list[dict]:
    rc = cfg["reviews"]
    leniency = {}
    out = []
    for day_s in rc["days"]:
        day = d(day_s)
        for p in people.values():
            if p.employment != "employee" or p.duplicate_of or not p.active(day) or (day - p.start).days < 60 or not p.manager:
                continue
            m = p.manager
            if m not in leniency:
                leniency[m] = float(rng.normal(0, rc["manager_leniency_sd"]))
            raw = 3 + 0.9 * p.true_perf + leniency[m] + rng.normal(0, rc["rating_noise_sd"])
            rating = int(np.clip(np.rint(raw), 1, 5))
            note, labels = _note(rng, p.true_perf, *rc["evidence_items"])
            out.append({"cycle": day_s, "pid": p.pid, "manager": m, "team": p.team, "entity": p.entity, "rating": rating, "note": note,
                        "labels": labels, "true_perf": p.true_perf, "leniency": leniency[m]})
    return out


def _surveys(rng, people, teams, start, end) -> list[dict]:
    """Quarterly engagement rounds per team (the survey tool reports by its own segment names)."""
    out = []
    for y in range(start.year, end.year + 1):
        for m in (3, 6, 9, 12):
            day = date(y, m, 15)
            if day < start or day > end:
                continue
            for t in teams.values():
                members = [p for p in people.values() if p.team_at(day) == t.tid and p.active(day) and p.employment == "employee"]
                if len(members) < 3:
                    continue
                base = 7.4 + 0.4 * np.mean([p.true_perf for p in members]) + rng.normal(0, 0.4)
                out.append({"day": day.isoformat(), "team": t.tid, "responses": len(members), "engagement": round(float(np.clip(base, 1, 10)), 1)})
    return out
