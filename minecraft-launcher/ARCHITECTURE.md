# Architecture

## Android client
- Kotlin and Jetpack Compose for launcher UI.
- App-private SharedPreferences for the first local-profile milestone.
- Profile fields: display name, Minecraft version, loader, performance preset.

## Engine integration boundary
The launcher shell is separated from the game runtime. The next milestone is to integrate a maintained Android Java Edition launcher runtime. Preserve upstream attribution, license notices, and source-distribution obligations.

## Planned modules
- profiles: local profile model and persistence.
- catalog: version metadata and compatibility catalog.
- install: version, loader, mod installation jobs and progress.
- mods: mod and modpack provider adapters.
- runtime: Java runtime selection and engine bridge.
- auth: official account authentication and entitlement checks.
- performance: compatibility-aware optimization recommendations.

## Reliability
Treat downloaded metadata and archives as untrusted. Verify provider URLs, checksums where supplied, file sizes, and compatibility. Never silently replace user files. Keep optimization recommendations opt-in and allow a clean profile without optimization mods.
