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

create schema if not exists piggy_private;
revoke all on schema piggy_private from public, anon, authenticated;

create table if not exists piggy_private.finance_coach_usage (
  user_id uuid primary key references auth.users (id) on delete cascade,
  window_start timestamptz not null,
  request_count integer not null check (request_count > 0)
);

alter table piggy_private.finance_coach_usage enable row level security;
revoke all on piggy_private.finance_coach_usage from public, anon, authenticated;

create or replace function public.consume_finance_coach_quota()
returns boolean
language plpgsql
security definer
set search_path = ''
as $$
declare
  caller_id uuid := auth.uid();
  current_window timestamptz := date_trunc('minute', statement_timestamp());
begin
  if caller_id is null then
    return false;
  end if;

  insert into piggy_private.finance_coach_usage (user_id, window_start, request_count)
  values (caller_id, current_window, 1)
  on conflict (user_id) do update
  set window_start = excluded.window_start,
      request_count = case
        when piggy_private.finance_coach_usage.window_start = excluded.window_start
          then piggy_private.finance_coach_usage.request_count + 1
        else 1
      end
  where piggy_private.finance_coach_usage.window_start <> excluded.window_start
     or piggy_private.finance_coach_usage.request_count < 10;

  return found;
end;
$$;

revoke all on function public.consume_finance_coach_quota() from public, anon;
grant execute on function public.consume_finance_coach_quota() to authenticated;
