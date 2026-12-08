-- Durable, user-owned projects and private archive bucket.
-- Keep the table name aligned with backend/supabase_store.py.
create table if not exists public.studio_projects (
 id uuid primary key default gen_random_uuid(),
 user_id uuid not null references auth.users(id) on delete cascade,
 name text not null check (char_length(name) between 1 and 60),
 template text not null,
 language text not null,
 files jsonb not null default '{}'::jsonb,
 is_private boolean not null default false,
 is_pinned boolean not null default false,
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now()
);
-- Also repair installations where the table was created before these flags existed.
alter table public.studio_projects
 add column if not exists is_private boolean not null default false,
 add column if not exists is_pinned boolean not null default false;
create index if not exists studio_projects_user_updated_idx
 on public.studio_projects(user_id, is_pinned desc, updated_at desc);
alter table public.studio_projects enable row level security;
grant select,insert,update,delete on public.studio_projects to authenticated;

drop policy if exists "Users can view their own studio projects" on public.studio_projects;
create policy "Users can view their own studio projects" on public.studio_projects
 for select to authenticated using ((select auth.uid())=user_id);
drop policy if exists "Users can create their own studio projects" on public.studio_projects;
create policy "Users can create their own studio projects" on public.studio_projects
 for insert to authenticated with check ((select auth.uid())=user_id);
drop policy if exists "Users can update their own studio projects" on public.studio_projects;
create policy "Users can update their own studio projects" on public.studio_projects
 for update to authenticated using ((select auth.uid())=user_id) with check ((select auth.uid())=user_id);
drop policy if exists "Users can delete their own studio projects" on public.studio_projects;
create policy "Users can delete their own studio projects" on public.studio_projects
 for delete to authenticated using ((select auth.uid())=user_id);

create or replace function public.set_studio_project_updated_at()
returns trigger language plpgsql set search_path='' as $$
begin
 new.updated_at=now();
 return new;
end;
$$;
drop trigger if exists set_studio_projects_updated_at on public.studio_projects;
create trigger set_studio_projects_updated_at before update on public.studio_projects
 for each row execute function public.set_studio_project_updated_at();

insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
values('project-archives','project-archives',false,20971520,array['application/zip'])
on conflict(id) do update set public=false,file_size_limit=20971520,allowed_mime_types=array['application/zip'];

drop policy if exists "Users can read their own project archives" on storage.objects;
create policy "Users can read their own project archives" on storage.objects
 for select to authenticated using(bucket_id='project-archives' and (storage.foldername(name))[1]=(select auth.uid())::text);
drop policy if exists "Users can upload their own project archives" on storage.objects;
create policy "Users can upload their own project archives" on storage.objects
 for insert to authenticated with check(bucket_id='project-archives' and (storage.foldername(name))[1]=(select auth.uid())::text);
drop policy if exists "Users can update their own project archives" on storage.objects;
create policy "Users can update their own project archives" on storage.objects
 for update to authenticated using(bucket_id='project-archives' and (storage.foldername(name))[1]=(select auth.uid())::text)
 with check(bucket_id='project-archives' and (storage.foldername(name))[1]=(select auth.uid())::text);
drop policy if exists "Users can delete their own project archives" on storage.objects;
create policy "Users can delete their own project archives" on storage.objects
 for delete to authenticated using(bucket_id='project-archives' and (storage.foldername(name))[1]=(select auth.uid())::text);
