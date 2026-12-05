# Android build environment audit

Date: Phase 16.

## Detected components

- OS: Windows (Git Bash). User: Administrateur.
- Java/JDK: 26.0.1 (Oracle, `C:\Program Files\Common Files\Oracle\Java\javapath`). Note: Ren'Py 8.5.1 historically targets JDK 8/17; JDK 26 may be too new for RAPT. Recommend installing JDK 17 LTS alongside and pointing `JAVA_HOME` to it for Android builds. Do not replace the existing JDK.
- Android SDK: `C:\Users\Administrateur\Android\Sdk`
  - platforms: android-35, android-36
  - build-tools: 34.0.0, 35.0.0 (aapt, aapt2, apksigner, zipalign)
  - platform-tools: adb 1.0.41 (37.0.3)
  - cmdline-tools, emulator, ndk, licenses, system-images present
- Ren'Py SDK: 8.5.1.25123106 at `C:\Users\Administrateur\Desktop\rnpy-sdk-8.5.1-isolated\renpy-8.5.1-sdk`
- RAPT: NOT installed (no `rapt` directory found). The Ren'Py Launcher downloads it on first Android build (requires network).
- Disk space: ~16 GB free on C:.

## Environment variables

- `ANDROID_HOME` / `ANDROID_SDK_ROOT`: not set. Set them to `C:\Users\Administrateur\Android\Sdk` before building.
- `JAVA_HOME`: not set. Set to a JDK 17 installation for RAPT compatibility.

## Recommended setup steps (not yet executed)

1. Install JDK 17 (Eclipse Temurin or Oracle) if not present; verify `java -version`.
2. Set `ANDROID_HOME=C:\Users\Administrateur\Android\Sdk` and `JAVA_HOME=...JDK17`.
3. Add platform-tools and build-tools to PATH.
4. Launch Ren'Py Launcher, select the synthetic project, choose "Android" build; let it download RAPT.
5. Generate a debug keystore (keytool) for local testing only; never commit it.

## Compatibility with Ren'Py 8.5.1

- Ren'Py 8.5.1 supports Android via RAPT. Build-tools 34/35 and platforms 35/36 are newer than the typical RAPT baseline; may require RAPT update. Test with platform 35 first.
- JDK 26 may break RAPT (Gradle/old tooling). Use JDK 17.

## Limitations

- No RAPT installed yet; no Android APK has been built in this phase.
- No device (TECNO Camon 40) is connected/verified here.
- Network access for RAPT download not tested.
