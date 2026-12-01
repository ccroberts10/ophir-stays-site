-- Ski gear intake from /gear. Run once in the Supabase SQL editor.
create table if not exists gear_requests (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  name text not null, email text not null, phone text,
  dates text, address text, arrival text, ski_days text, notes text,
  skiers jsonb not null default '[]',
  status text not null default 'new'
);
alter table gear_requests enable row level security;
