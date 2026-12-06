-- The Bridge: tables for saved conversations and projects.
-- Run this once in Supabase: SQL Editor > New query > paste > Run.
--
-- The app reaches these tables with the secret service key only, from the
-- server, and filters every query by the signed-in person's Google ID.
-- Row-level security is on with no policies, so the public (anon) key can't
-- read or change anything.

create table if not exists projects (
  id uuid primary key default gen_random_uuid(),
  user_id text not null,
  name text not null,
  created_at timestamptz not null default now()
);

create table if not exists conversations (
  id uuid primary key,
  user_id text not null,
  project_id uuid references projects(id) on delete set null,
  title text not null default 'Conversation',
  province text,
  karen boolean not null default false,
  messages jsonb not null default '[]'::jsonb,
  updated_at timestamptz not null default now()
);

create index if not exists projects_user on projects (user_id);
create index if not exists conversations_user on conversations (user_id, updated_at desc);

alter table projects enable row level security;
alter table conversations enable row level security;

-- A private bucket for the files people attach (letters, notices, photos).
insert into storage.buckets (id, name, public)
values ('uploads', 'uploads', false)
on conflict (id) do nothing;

-- Community stories: shared anonymously. No user id, name, email or IP is
-- stored. Stories are checked (and made anonymous) by the app before they're
-- added; three reports set hidden = true.
create table if not exists community_posts (
  id uuid primary key,
  created_at timestamptz not null default now(),
  area text not null,
  province text,
  title text not null,
  story text not null,
  outcome text,
  helpful integer not null default 0,
  reports integer not null default 0,
  hidden boolean not null default false
);

create index if not exists community_posts_recent on community_posts (hidden, created_at desc);

alter table community_posts enable row level security;
