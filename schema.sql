-- Needed for the no-overlap booking rule
create extension if not exists btree_gist;

create table users (
  id uuid primary key default gen_random_uuid(),
  name text,
  email text unique not null,
  password_hash text not null,
  role text not null check (role in ('owner', 'driver')),
  created_at timestamptz default now()
);

create table spots (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references users(id) on delete cascade,
  title text not null,
  address text,
  lat double precision not null,
  lng double precision not null,
  price_per_hour numeric not null check (price_per_hour >= 0),
  created_at timestamptz default now()
);

create table availability (
  id uuid primary key default gen_random_uuid(),
  spot_id uuid not null references spots(id) on delete cascade,
  starts_at timestamptz not null,
  ends_at timestamptz not null,
  check (ends_at > starts_at)
);

create table bookings (
  id uuid primary key default gen_random_uuid(),
  spot_id uuid not null references spots(id),
  driver_id uuid not null references users(id),
  plate_number text not null,
  time_range tstzrange not null,
  status text not null default 'confirmed'
    check (status in ('confirmed', 'cancelled')),
  qr_token text unique not null,
  checked_in_at timestamptz,
  created_at timestamptz default now(),
  -- Prevents two active bookings for the same spot from overlapping
  exclude using gist (spot_id with =, time_range with &&)
    where (status = 'confirmed')
);