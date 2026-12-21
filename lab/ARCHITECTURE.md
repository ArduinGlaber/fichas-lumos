# Laboratory architecture

## Separation of concerns
1. **Brief intake (model-assisted):** convert plain-language requests into a project contract. Ask only for product decisions affecting behavior, privacy, or delivery.
2. **Contract validation:** reject incomplete, contradictory, or unsafe specifications.
3. **Planning:** select platform, stack, modules, dependencies, build steps, tests, and acceptance criteria.
4. **Generation adapter:** create an initial application and maintainable source tree from templates and approved requirements.
5. **Build adapter:** install pinned toolchains and produce reproducible artifacts.
6. **Quality adapter:** run unit/integration tests, static analysis, emulator tests, and physical-device validation when required.
7. **Evidence and delivery:** publish source branch/PR, artifact, SHA-256, test report, and known limitations.

## Priority 1: natural-language application creation
`brief → project contract → plan → generated source → build → automated tests → emulator → APK + source + evidence`

The model interprets intent and makes implementation decisions. The runner performs deterministic validation, building, testing, and evidence preservation. Generated code is not trusted merely because the model produced it.

## Priority 2: existing project modification
Reuse planning, build, test, provenance, and delivery services. Add repository inspection, dependency discovery, architecture mapping, change-impact analysis, branch creation, and regression preservation. Never overwrite the source project or push directly to its protected default branch.

## Priority 3: APK recovery
Identify package metadata, SDK/ABI, frameworks, resources, manifest, native libraries, assets, and bytecode. Recover source selectively where possible, label decompiler output as reconstructed rather than original, and record irrecoverable information. Exclude sensitive assets before publishing artifacts.

## Project contract
The v1 contract is JSON in `lab/PROJECT_SPEC.schema.json`. JSON is the canonical interchange format so model output, CI, generators, and future UI clients share one stable contract. Human-friendly YAML can be added later.

## Initial platform strategy
Android is first because the Fichas Lumos pipeline proves an Ubuntu/KVM emulator path. Generic adapters must not hardwire Fichas package names, source paths, secrets, or test assumptions.

For new Android apps, native Kotlin/Jetpack Compose is the default candidate. Flutter and Python/Kivy are separate adapters, not conditionals scattered through the core. Select the stack from requirements and constraints.

## Security and provenance
- No production signing secrets in CI; use ephemeral test signing until a separately approved release process exists.
- No real customer records in source, fixtures, logs, screenshots, or public artifacts.
- Pin action versions, toolchains, and dependencies before claiming reproducibility.
- Record commit SHA, build environment, dependency lock state, artifact SHA-256, and test outcomes.
- Separate build, test, artifact publication, integration, and production release permissions.