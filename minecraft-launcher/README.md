# STROMX Minecraft Launcher (Android)

Native Android launcher foundation for Minecraft Java Edition profile management.

## Current milestone
- Kotlin + Jetpack Compose dark UI.
- Local profile create/select/delete, stored on-device.
- Per-profile Minecraft version, loader, and performance preset selections.
- GitHub Actions workflow to build a debug APK artifact.

## Planned milestones
1. Integrate a maintained Android Java Edition runtime with all license notices preserved.
2. Connect version metadata and official asset/library downloads.
3. Add compatible Fabric, Forge, NeoForge, and Quilt installation flows.
4. Add mod/modpack discovery with provider terms and compatibility checks.
5. Add opt-in FPS optimization recommendations for the selected version and loader.
6. Add official Microsoft account authentication and supported offline play for previously authenticated users.

## Important boundaries
A local profile is a local launcher configuration, not an authentication bypass. This starter UI does not yet launch Minecraft. Game execution requires an appropriately licensed upstream runtime integration and valid game entitlement. Not every Java Edition version, mod, loader, or modpack works on every Android device. No proprietary Minecraft files are included.

## Build
Open minecraft-launcher/android in Android Studio, or run the GitHub Actions workflow named Build STROMX Minecraft Launcher APK. It uploads a debug APK artifact.

See LICENSING.md before redistributing upstream components.
