-- Run once in Supabase: SQL Editor -> New query -> paste -> Run
create table if not exists public.reports (
  id bigint generated always as identity primary key,
  report_id text, text text not null, channel text, district text, has_photo text,
  department text, urgent text, dept_confidence text, urgency_score text,
  urgency_reasons text, route text, route_reasons text,
  status text default 'قيد الدراسة',        -- عاجل | قيد الدراسة | منتهي
  final_department text, final_urgent text,  -- employee's final decision (becomes new training data)
  created_at text
);
alter table public.reports enable row level security;
-- Demo policy: the app uses the anon key. For production use the service_role key on a server instead.
create policy "demo full access" on public.reports for all using (true) with check (true);
