-- The people model. Runs unchanged on PostgreSQL and SQLite.
create table if not exists person (
  hibob_id text primary key, first_name text, last_name text, personal_email text, legal_entity text, department text,
  site text, manager_hibob_id text, start_date text, status text, termination_date text
);
create table if not exists job (
  job_id text primary key, title text, department text, legal_entity text, status text, opened_at text, closed_at text, req_id text
);
create table if not exists application (
  application_id text primary key, job_id text, candidate_name text, candidate_email text, stage text, status text
);
create table if not exists offer (
  offer_id text primary key, application_id text, status text, start_date text, employment_type text
);
create table if not exists requisition (
  req_id text primary key, team text, legal_entity text, quarter text, kind text, level integer, annual_budget_eur real,
  target_start text, replaces_hibob_id text, leave_date text, status text, approved_on text
);
create table if not exists survey_segment (segment_id text primary key, name text);
create table if not exists survey_score (round text, segment_id text, score real, responses integer);
create table if not exists issue (
  rule text, key text, legal_entity text, detail text, owner text, fix text, severity text,
  first_seen text, last_seen text, resolved_on text, status text, primary key (rule, key)
);
create index if not exists person_email on person (personal_email);
create index if not exists job_req on job (req_id)
