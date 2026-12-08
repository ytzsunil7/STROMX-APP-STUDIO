# STROMX APP STUDIO — Native Flutter Android

This is a separate native Flutter application. It does not replace the existing web dashboard or FastAPI backend.

## Features in this starter
- Supabase email/password sign-in and sign-up using the existing public config endpoint.
- Project list and project creation through the existing FastAPI API.
- Multi-file project view and source editing.
- Save source files to the existing user-scoped project API.
- AI project generation through the existing backend endpoint.
- Cloud code execution for languages supported by the backend.

## Build on GitHub
1. Push or merge this folder to the repository.
2. Open **Actions → STROMX Native Flutter Android → Run workflow**.
3. Wait for analysis, tests, APK build and AAB build.
4. Download the `stromx-flutter-android` artifact from the completed run.

The workflow creates the Android platform folder from Flutter tooling at build time, so generated Gradle files do not need to be maintained by hand.

The workflow currently produces **debug** APK and AAB artifacts for testing. A Play Store release AAB requires a release keystore and signing secrets; do not publish the debug bundle.

## Configuration
The app reads `/api/config` from the backend at startup. The backend must have:
- `SUPABASE_URL`
- `SUPABASE_PUBLISHABLE_KEY`

The API base URL defaults to the existing Render service. To override it, pass:
```bash
flutter run --dart-define=STROMX_API_URL=https://your-api.example.com
```

Never put a Supabase service-role key, Gemini API key, or GitHub token in the mobile app. Those remain server-side secrets.

## Local development
Install Flutter stable and Android SDK, then:
```bash
cd mobile
flutter pub get
flutter analyze
flutter test
flutter run
```

## Current limitations
- The backend's current Android project build endpoint accepts HTML projects and dispatches the existing Capacitor APK workflow. This Flutter app's native APK/AAB pipeline is separate and currently manually started from GitHub Actions.
- Debug builds are for device testing, not store release.
- The source editor is a basic mobile editor, not a full Monaco IDE.
