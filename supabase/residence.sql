-- Ophir Residence: member homes and owner stays. Run once in the Supabase SQL editor.
create table if not exists res_homes (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  token text unique not null default encode(gen_random_bytes(18), 'hex'),  -- the owner's private calendar link
  name text not null,            -- e.g. "The Henry home"
  address text,
  owners text,                   -- first names for the greeting, e.g. "Ashley and Dan"
  email text,                    -- one or more, comma separated
  phone text,
  plan text not null default 'residence',
  notes text,
  active boolean not null default true
);
create table if not exists res_stays (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  home_id uuid not null references res_homes(id) on delete cascade,
  arrive date not null,
  depart date not null,
  arrive_time text,
  travel text,
  guests text,
  requests jsonb not null default '{}',
  notes text,
  status text not null default 'new'   -- new, confirmed, cancelled
);
create index if not exists res_stays_home on res_stays(home_id, arrive);
alter table res_homes enable row level security;
alter table res_stays enable row level security;
