# STROMX APP STUDIO

Mobile-first starter project for a cloud-based, multi-language app builder.

## Included in this starter
- Responsive dashboard and project workspace
- Ready-made UI templates (HTML app, dashboard, login)
- Monaco code editor loaded from CDN
- Project file editing and local browser preview for HTML projects
- FastAPI backend with project/template APIs
- Build job API and Docker-based isolated build worker design
- Docker Compose deployment

## Important limitations
This is a deployable starter/MVP, not a public production cloud compiler yet.
A generic service cannot turn arbitrary code in every language into an Android APK.
Each language/framework needs a suitable toolchain and build recipe. The included
worker supports a small initial set of build targets and must be hardened, monitored,
and connected to durable storage before accepting public users.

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

Android/Flutter/React Native/Unreal/Unity builds are intentionally marked as
future toolchains. They require large SDK images, signing configuration, and
separate resource limits.

## Production checklist
- Replace demo in-memory project/job storage with PostgreSQL + object storage.
- Add authentication, per-user quotas, billing/limits, audit logs and rate limits.
- Run workers in dedicated isolated machines/containers with no host mounts,
  no secrets, strict CPU/RAM/time limits, and controlled network access.
- Never expose the Docker socket to the public API service.
- Add malware scanning, dependency allowlists, build log redaction and cleanup.
- Use HTTPS and private artifact URLs.
