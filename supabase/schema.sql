-- Queen's Gambit Trainer: account sync.
-- Run all of this once in a NEW Supabase project: SQL Editor -> New query -> paste -> Run. Safe to run again.
-- One row per person holding their training progress. Row-level security means each signed-in person can
-- read and change only their own row; the public "anon" key on its own can read nothing.

create table if not exists public.qg_progress (
  user_id    uuid primary key default auth.uid() references auth.users(id) on delete cascade,
  data       jsonb not null,
  updated_at timestamptz not null default now()
);

-- about 2 MB per person: drills, records and a few hundred of your own games with their analysis
alter table public.qg_progress drop constraint if exists qg_progress_size;
alter table public.qg_progress add constraint qg_progress_size check (octet_length(data::text) <= 2000000);

alter table public.qg_progress enable row level security;

drop policy if exists "read own progress"   on public.qg_progress;
drop policy if exists "add own progress"    on public.qg_progress;
drop policy if exists "change own progress" on public.qg_progress;
drop policy if exists "delete own progress" on public.qg_progress;
create policy "read own progress"   on public.qg_progress for select to authenticated using (auth.uid() = user_id);
create policy "add own progress"    on public.qg_progress for insert to authenticated with check (auth.uid() = user_id);
create policy "change own progress" on public.qg_progress for update to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "delete own progress" on public.qg_progress for delete to authenticated using (auth.uid() = user_id);

revoke all on public.qg_progress from anon;
grant select, insert, update, delete on public.qg_progress to authenticated;

-- keep updated_at honest whatever the app sends
create or replace function public.qg_touch() returns trigger language plpgsql as $$
begin new.updated_at := now(); return new; end $$;
drop trigger if exists qg_touch on public.qg_progress;
create trigger qg_touch before insert or update on public.qg_progress for each row execute function public.qg_touch();

-- "Delete my account" in the app: removes the sign-in and, through the cascade above, the progress row
create or replace function public.delete_my_account()
returns void
language sql
security definer
set search_path = public, auth
as $$
  delete from auth.users where id = auth.uid();
$$;
revoke all on function public.delete_my_account() from public, anon;
grant execute on function public.delete_my_account() to authenticated;
