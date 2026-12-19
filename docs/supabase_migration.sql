-- Supabase / Postgres migration for Skills Challenge Box (paid, collectible cards).
-- Apply once in the Supabase SQL editor (or psql) against the production project.
-- Safe to re-run: every statement is IF NOT EXISTS / idempotent.

-- ---- users -------------------------------------------------------------
create table if not exists users (
  id            bigint generated always as identity primary key,
  username      text unique not null,
  password      text not null,
  role          text not null default 'student'
);

alter table users add column if not exists owned_cards   jsonb   not null default '[]'::jsonb;
alter table users add column if not exists points         integer not null default 0;
alter table users add column if not exists badges         jsonb   not null default '[]'::jsonb;
alter table users add column if not exists badges_earned  integer not null default 0;
alter table users add column if not exists streak         integer not null default 0;
alter table users add column if not exists last_activity  text;
alter table users add column if not exists skill_progress jsonb   not null default '{}'::jsonb;

-- ---- cards -------------------------------------------------------------
create table if not exists cards (
  id         text primary key,
  skill_name text not null
);

alter table cards add column if not exists price       numeric not null default 0;
alter table cards add column if not exists currency    text    not null default 'OMR';
alter table cards add column if not exists status      text    not null default 'available';
alter table cards add column if not exists holder_id   bigint;
alter table cards add column if not exists created_at  text;
alter table cards add column if not exists acquired_at text;

-- Legacy column from the earlier demo (ownership now lives in holder_id).
alter table cards drop column if exists holder;

create index if not exists cards_skill_idx  on cards (skill_name);
create index if not exists cards_status_idx on cards (status);
