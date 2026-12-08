# STROMX APP STUDIO

Mobile-first starter project for a cloud-based, multi-language app builder.

## Included in this starter
- Responsive dashboard and project workspace
- Ready-made UI templates (HTML app, dashboard, login)
- Monaco code editor loaded from CDN
- Project file editing and local browser preview for HTML projects
- FastAPI backend with project/template APIs
- Cloud code execution through an external sandbox provider for supported languages
- Docker Compose deployment

## Important limitations
This is a deployable MVP, not yet a public production cloud build platform.
A generic service cannot turn arbitrary code in every language into an Android APK.
Each language/framework needs a suitable toolchain and build recipe. Android/Flutter/
React Native/Unreal/Unity builds require large SDK images, signing configuration,
separate resource limits, and dedicated workers. Do not treat those targets as
available until their toolchains and end-to-end tests are implemented.

## Run locally
Requirements: Docker Engine + Docker Compose.

```bash
docker compose up --build
```

Open http://localhost:8000

## Initial build targets
- `html`: packages HTML/CSS/JS project files as a ZIP
- `node`: runs npm install + npm run build when package.json exists
- `python`: syntax-checks Python source files
- `java`: compiles a simple source tree when a JDK is available in the worker image

## Production checklist
- Use PostgreSQL + object storage for durable projects and artifacts.
- Add per-user quotas, billing/limits, audit logs and rate limits before public launch.
- Run build workers in dedicated isolated machines/containers with no host mounts,
  no secrets, strict CPU/RAM/time limits, and controlled network access.
- Never expose the Docker socket to the public API service.
- Add malware scanning, dependency allowlists, build log redaction and cleanup.
- Use HTTPS and private artifact URLs.

## Supabase Auth and permanent project storage

1. Create a Supabase project and apply
   `supabase/migrations/20261204000100_user_projects_and_private_storage.sql`
   in its SQL Editor. The migration creates `public.studio_projects`, which is the
   table used by the backend.
2. Configure the Auth site URL as the Render app URL and enable email/password sign-in.
3. Add Render variables `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` from
   Supabase project settings. Never use a service-role key in browser code or this API.
4. Redeploy Render. New accounts may need email confirmation before first sign-in.

The API validates each bearer token against Supabase Auth and makes database calls
with that user's token. Row Level Security restricts each user to rows where
`auth.uid()` equals `user_id`. Project source files are stored in the
`studio_projects.files` JSONB column and survive Render restarts. A private
`project-archives` bucket is provisioned with per-user folder policies.

Old filesystem-only projects are not automatically migrated; export or recreate
them before retiring the old deployment.
