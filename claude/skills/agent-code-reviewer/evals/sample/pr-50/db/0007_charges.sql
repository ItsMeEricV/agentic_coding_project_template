create table charges (
  id uuid primary key,
  job_id uuid not null unique references jobs (id),
  cents integer not null,
  date_created timestamptz not null default now()
);

alter table jobs add column cancelled_at timestamptz;
