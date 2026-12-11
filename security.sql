-- =====================================================================
-- Expense Tracker: database security
-- Run once in Supabase: Dashboard -> SQL Editor -> New query -> Run.
-- Safe to run again (it drops and recreates its own policies).
-- =====================================================================


-- ---------------------------------------------------------------------
-- 1. Row Level Security: every user sees and changes only their rows
-- ---------------------------------------------------------------------

alter table public.expenses enable row level security;
alter table public.budgets  enable row level security;

-- user_id is filled in by the database from the login token
alter table public.expenses alter column user_id set default auth.uid();
alter table public.budgets  alter column user_id set default auth.uid();

drop policy if exists "expenses_select_own" on public.expenses;
drop policy if exists "expenses_insert_own" on public.expenses;
drop policy if exists "expenses_update_own" on public.expenses;
drop policy if exists "expenses_delete_own" on public.expenses;

create policy "expenses_select_own" on public.expenses
  for select to authenticated
  using ((select auth.uid()) = user_id);

create policy "expenses_insert_own" on public.expenses
  for insert to authenticated
  with check ((select auth.uid()) = user_id);

create policy "expenses_update_own" on public.expenses
  for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);   -- can't hand a row to someone else

create policy "expenses_delete_own" on public.expenses
  for delete to authenticated
  using ((select auth.uid()) = user_id);

drop policy if exists "budgets_select_own" on public.budgets;
drop policy if exists "budgets_insert_own" on public.budgets;
drop policy if exists "budgets_update_own" on public.budgets;
drop policy if exists "budgets_delete_own" on public.budgets;

create policy "budgets_select_own" on public.budgets
  for select to authenticated
  using ((select auth.uid()) = user_id);

create policy "budgets_insert_own" on public.budgets
  for insert to authenticated
  with check ((select auth.uid()) = user_id);

create policy "budgets_update_own" on public.budgets
  for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

create policy "budgets_delete_own" on public.budgets
  for delete to authenticated
  using ((select auth.uid()) = user_id);


-- ---------------------------------------------------------------------
-- 2. Permissions: logged-out visitors get nothing; nobody can edit ids
-- ---------------------------------------------------------------------

revoke all on public.expenses from anon;
revoke all on public.budgets  from anon;

-- Logged-in users may only edit these four columns of an expense.
-- The id and user_id columns can never be changed.
revoke update on public.expenses from authenticated;
grant  update (name, amount, category, date) on public.expenses to authenticated;


-- ---------------------------------------------------------------------
-- 3. Data rules enforced by the database itself
--    NOT VALID = applies to new and edited rows without failing on any
--    old rows that break the rule. See the note at the bottom.
-- ---------------------------------------------------------------------

alter table public.expenses drop constraint if exists expenses_amount_valid;
alter table public.expenses add  constraint expenses_amount_valid
  check (amount > 0 and amount <= 1000000) not valid;

alter table public.expenses drop constraint if exists expenses_name_valid;
alter table public.expenses add  constraint expenses_name_valid
  check (char_length(btrim(name)) between 1 and 100) not valid;

alter table public.expenses drop constraint if exists expenses_category_valid;
alter table public.expenses add  constraint expenses_category_valid
  check (category in ('Food', 'Travel', 'Shopping', 'Education',
                      'Entertainment', 'Bills', 'Health', 'Other')) not valid;

alter table public.expenses drop constraint if exists expenses_date_valid;
alter table public.expenses add  constraint expenses_date_valid
  check (date >= '2000-01-01' and date <= '2100-12-31') not valid;

alter table public.budgets drop constraint if exists budgets_amount_valid;
alter table public.budgets add  constraint budgets_amount_valid
  check (amount > 0 and amount <= 10000000) not valid;

alter table public.budgets drop constraint if exists budgets_month_valid;
alter table public.budgets add  constraint budgets_month_valid
  check (month ~ '^[0-9]{4}-(0[1-9]|1[0-2])$') not valid;


-- ---------------------------------------------------------------------
-- 4. Speed: RLS filters on user_id on every query
-- ---------------------------------------------------------------------

create index if not exists expenses_user_id_idx on public.expenses (user_id);
create index if not exists budgets_user_id_idx  on public.budgets  (user_id);


-- ---------------------------------------------------------------------
-- 5. Check it worked (should show rowsecurity = true for both)
-- ---------------------------------------------------------------------

select tablename, rowsecurity
from pg_tables
where schemaname = 'public' and tablename in ('expenses', 'budgets');


-- ---------------------------------------------------------------------
-- Optional, after the above succeeds: make the rules apply to old rows
-- too. If one of these fails, fix or delete the rows it complains
-- about, then run it again.
-- ---------------------------------------------------------------------
-- alter table public.expenses validate constraint expenses_amount_valid;
-- alter table public.expenses validate constraint expenses_name_valid;
-- alter table public.expenses validate constraint expenses_category_valid;
-- alter table public.expenses validate constraint expenses_date_valid;
-- alter table public.budgets  validate constraint budgets_amount_valid;
-- alter table public.budgets  validate constraint budgets_month_valid;
