-- Enable UUID extension (required)
create extension if not exists "pgcrypto";

-- =========================
-- USERS
-- =========================
create table if not exists users (
  id uuid primary key default gen_random_uuid(),
  email text unique,
  created_at timestamp with time zone default now(),
  display_name text null
);

-- =========================
-- MEALS
-- =========================
create table if not exists meals (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references users(id) on delete cascade,

  meal_text text not null,
  meal_type text, -- breakfast, lunch, dinner, snack
  meal_time timestamp with time zone default now(),

  created_at timestamp with time zone default now()
);

create index if not exists idx_meals_user_id on meals(user_id);
create index if not exists idx_meals_time on meals(meal_time);

-- =========================
-- MEAL ANALYSIS (AI OUTPUT)
-- =========================
create table if not exists meal_analysis (
  id uuid primary key default gen_random_uuid(),
  meal_id uuid references meals(id) on delete cascade,

  protein text,
  carbs text,
  fat text,

  glycemic_impact text, -- 1 to 10 as text, or legacy low, medium, high
  predicted_spike text,

  suggestions jsonb,

  created_at timestamp with time zone default now()
);

create index if not exists idx_analysis_meal_id on meal_analysis(meal_id);

-- =========================
-- GLUCOSE READINGS
-- =========================
create table if not exists glucose_readings (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references users(id) on delete cascade,
  meal_id uuid references meals(id) on delete set null,

  value numeric not null, -- mg/dL
  context text, -- pre-meal, post-meal, fasting
  recorded_at timestamp with time zone not null,

  created_at timestamp with time zone default now()
);

create index if not exists idx_glucose_user_id on glucose_readings(user_id);
create index if not exists idx_glucose_time on glucose_readings(recorded_at);

-- =========================
-- USER PATTERNS (MOAT)
-- =========================
create table if not exists user_patterns (
  user_id uuid primary key references users(id) on delete cascade,

  avg_spike numeric,
  lunch_avg_spike numeric,
  dinner_avg_spike numeric,

  best_meals jsonb,
  worst_meals jsonb,

  insulin_sensitivity_score numeric,

  updated_at timestamp with time zone default now()
);

-- =========================
-- INSIGHTS
-- =========================
create table if not exists insights (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references users(id) on delete cascade,
  meal_id uuid references meals(id) on delete cascade,

  insight_text text,
  insight_type text, -- warning, optimization, pattern

  created_at timestamp with time zone default now()
);

create index if not exists idx_insights_user_id on insights(user_id);


-- =========================
-- food_patterns (to track patterns related to specific foods across meals)
-- =========================
create table if not exists food_patterns (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references users(id) on delete cascade,

  food_name text,

  total_score numeric default 0,
  count integer default 0,
  avg_score numeric,

  last_updated timestamp with time zone default now()
);

create index if not exists idx_food_user on food_patterns(user_id);



--Supabase enables Row Level Security (RLS) by default sometimes.

--For now (development phase), disable it:

alter table users disable row level security;
alter table meals disable row level security;
alter table meal_analysis disable row level security;
alter table glucose_readings disable row level security;
alter table user_patterns disable row level security;
alter table insights disable row level security;
