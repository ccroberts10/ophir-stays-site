-- Signed ski rental waivers (Durango Ski & Patio), one row per renter. Run once in the Supabase SQL editor.
-- Ophir keeps these only until delete_after (the day after checkout); the daily cron deletes them.
create table if not exists waivers (
  id uuid primary key default gen_random_uuid(),
  trip_id uuid not null references trips(id) on delete cascade,
  renter_index int not null,
  renter_name text not null,
  signer_name text not null,
  is_guardian boolean not null default false,
  signature_png text,
  waiver_version text not null,
  ip text, user_agent text,
  signed_at timestamptz not null default now(),
  delete_after timestamptz not null,
  unique (trip_id, renter_index)
);
alter table waivers enable row level security;
grant all on waivers to service_role;
