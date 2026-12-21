# Lumos Application Lab

Isolated, reusable application-development laboratory. This branch is separate from the Fichas Lumos runtime.

## Capability order
1. Natural-language brief → new application (primary objective).
2. Existing source repository → inspect, modify, test, rebuild.
3. APK → inspect and recover what is technically recoverable; document gaps.

## Default technology policy
Python is the default application logic language. For interfaces, prefer HTML5, CSS3 and JavaScript so the UI remains familiar and maintainable. The Android adapter is selected per project:
- `python-webview`: Python application/service with a bundled web frontend in an Android WebView (prototype adapter implemented; emulator/device validation remains).
- `python-kivy`: Python-native UI when a WebView is unsuitable.
- `python-beeware`: evaluate when platform integration justifies it.
- Kotlin/Java or Flutter are optional specialist adapters only when measurable requirements justify them.

The lab must not imply that a scaffold or a passing contract test is an installable APK. Android packaging, emulator validation and physical-device acceptance are separate gates.

## Current vertical slice
A natural-language brief can be represented as a validated JSON project contract. The first generator is deliberately scoped to local note-taking apps and emits a runnable Python + HTML/CSS/JS scaffold, tests and a report of deferred requirements. An Android Chaquopy/WebView prototype can compile this sample into a debug APK; emulator and physical-device acceptance are still pending.

## Operating principles
- ODD: Explore → resolve product uncertainty → size → RED/GREEN/REFACTOR → verify → record evidence.
- Keep `main` untouched; integrate only through reviewed pull requests.
- No real user/customer data, credentials, signing keys, or private APK payloads in source control or public artifacts.
- Record source commit, toolchain, dependencies, artifact digest, and test evidence.
- Build success is not functional acceptance; use unit, integration, UI, emulator, and physical-device tests proportionally.
- Graphify is part of Explore for structural work when available. If unavailable, record that limitation; never claim it ran.

## Status
- [x] Project contract schema v1 (Python-first technology policy).
- [x] Contract validator and automated tests.
- [x] CI workflow to validate a brief and publish a build-plan artifact.
- [x] First Python + HTML/CSS/JS source scaffold generator.
- [x] Generated-project smoke tests in CI.
- [x] Android WebView + embedded Python adapter prototype (Chaquopy); debug APK compilation validated, emulator smoke test pending.
- [ ] Android UI/instrumentation and emulator test harness for generated projects.
- [ ] External-project modification adapter.
- [ ] APK inspection/recovery adapter.

See [ARCHITECTURE.md](ARCHITECTURE.md).

The Android adapter uses Chaquopy to embed Python behind a minimal Java Activity and a bundled WebView UI. The current Android job is a prototype gate; it must pass build and emulator checks before this adapter is considered validated.
