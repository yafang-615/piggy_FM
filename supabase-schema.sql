create table if not exists public.piggy_user_state (
  user_id uuid primary key references auth.users (id) on delete cascade,
  state jsonb not null,
  updated_at timestamptz not null default now()
);

alter table public.piggy_user_state enable row level security;

revoke all on public.piggy_user_state from anon;
grant select, insert, update on public.piggy_user_state to authenticated;

drop policy if exists "Users can read their own Piggy FM state" on public.piggy_user_state;
create policy "Users can read their own Piggy FM state"
  on public.piggy_user_state
  for select
  to authenticated
  using ((select auth.uid()) = user_id);

drop policy if exists "Users can create their own Piggy FM state" on public.piggy_user_state;
create policy "Users can create their own Piggy FM state"
  on public.piggy_user_state
  for insert
  to authenticated
  with check ((select auth.uid()) = user_id);

drop policy if exists "Users can update their own Piggy FM state" on public.piggy_user_state;
create policy "Users can update their own Piggy FM state"
  on public.piggy_user_state
  for update
  to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);
