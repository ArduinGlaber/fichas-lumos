# Lumos Application Lab

Isolated bootstrap for a reusable application-development laboratory. This directory is on the `lab/natural-language-app-builder` branch and is not part of the Fichas Lumos runtime.

## Capability order
1. Natural-language brief → new application (primary objective).
2. Existing source repository → understand, modify, test, rebuild.
3. APK → inspect and recover what is technically recoverable; document gaps.

## First vertical slice
Turn a general application brief into a machine-readable project contract, validate it, and publish a build-plan artifact through GitHub Actions. This is the control plane for future generation adapters; it does not yet claim to generate a complete app.

Android is the first target. Kotlin/Jetpack Compose is the default candidate for new native Android apps; Python/Kivy remains an important compatibility adapter because of Fichas Lumos.

## Operating principles
- ODD: Explore → resolve product uncertainty → size → RED/GREEN/REFACTOR → verify → record evidence.
- Keep `main` untouched; integrate only through reviewed pull requests.
- No real user/customer data, credentials, signing keys, or private APK payloads in source control or public artifacts.
- Every build records source commit, toolchain, dependencies, artifact digest, and test evidence.
- Build success is not functional acceptance; use unit, integration, UI, emulator, and physical-device tests proportionally.
- Graphify is part of Explore for structural work when available. If unavailable, record that limitation and use other inspection methods; never claim it ran when it did not.

## Status
- [x] Project contract schema v1.
- [x] Contract validator and automated tests.
- [x] CI workflow to validate a brief and publish a build-plan artifact.
- [ ] Natural-language brief → application source generator.
- [ ] Android build adapters and reproducible APK pipeline.
- [ ] UI/instrumentation test harness.
- [ ] External-project adapter.
- [ ] APK inspection/recovery adapter.

See [ARCHITECTURE.md](ARCHITECTURE.md).