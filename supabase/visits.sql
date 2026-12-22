-- Ophir Residence weekly visits: checkers, visit records, and a private photo bucket. Run once in the Supabase SQL editor.
create table if not exists res_checkers (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  name text not null,
  phone text,
  token text unique not null default encode(gen_random_bytes(18), 'hex'),  -- the checker's private link
  active boolean not null default true
);
create table if not exists res_visits (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  home_id uuid not null references res_homes(id) on delete cascade,
  checker_id uuid references res_checkers(id) on delete set null,
  started_at timestamptz not null default now(),
  finished_at timestamptz,
  start_geo jsonb,
  end_geo jsonb,
  readings jsonb not null default '{}',
  items jsonb not null default '{}',
  notes text,
  asks jsonb not null default '[]',
  photos jsonb not null default '[]',
  status text not null default 'open',   -- open, review, sent
  sent_at timestamptz
);
create index if not exists res_visits_home on res_visits(home_id, started_at desc);
alter table res_homes add column if not exists auto_send boolean not null default false;
alter table res_homes add column if not exists access_notes text;
alter table res_checkers enable row level security;
alter table res_visits enable row level security;
insert into storage.buckets (id, name, public) values ('visit-photos', 'visit-photos', false) on conflict (id) do nothing;
