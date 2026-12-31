-- Ophir Residence: owner requests made any time from their private page ("Ask Ophir"). Run once in the Supabase SQL editor.
create table if not exists res_asks (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  home_id uuid not null references res_homes(id) on delete cascade,
  category text not null default 'other',  -- house, car, around, outdoors, table, errand, other
  what text not null,
  when_text text,
  urgency text not null default 'week',    -- today, week, whenever
  status text not null default 'new',      -- new, on_it, done, declined
  reply text
);
create index if not exists res_asks_home on res_asks(home_id, created_at desc);
alter table res_asks enable row level security;
