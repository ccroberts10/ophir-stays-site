-- Ophir vendor dispatch: vetted vendors and the jobs Casey posts to them. Run once in the Supabase SQL editor.
create table if not exists vendors (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  name text not null,
  company text,
  email text not null,
  phone text,
  trades text[] not null default '{}',
  active boolean not null default true,
  insured boolean not null default false,
  no_shows int not null default 0,
  notes text,
  token text not null unique
);
create table if not exists jobs (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  status text not null default 'open',      -- open, claimed, done, canceled
  kind text not null default 'fixed',       -- fixed, quote
  trade text not null,
  title text not null,
  details text,
  area text,
  window_text text,
  pay_text text,
  address text,                             -- shown only to the vendor who claims
  access_note text,                         -- shown only to the vendor who claims
  home_id uuid references res_homes(id) on delete set null,
  ask_id uuid references res_asks(id) on delete set null,
  vendor_id uuid references vendors(id) on delete set null,
  claimed_at timestamptz,
  done_at timestamptz,
  done_note text,
  alerted_at timestamptz,
  token text not null unique
);
create index if not exists jobs_status on jobs(status, created_at desc);
alter table vendors enable row level security;
alter table jobs enable row level security;
