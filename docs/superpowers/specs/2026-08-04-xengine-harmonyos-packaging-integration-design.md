# XEngine OpenHarmony Packaging Integration Design

**Date:** 2026-08-04
**Status:** Proposed, design approved in discussion; awaiting written-spec review
**Owners:** OpenHarmony .NET provider and XEngine platform maintainers
**Related repositories:** `D:\Engine\OHOS`, `D:\Engine\XEngine`
**Supersedes:** The unresolved toolchain/runtime assumptions in `D:\Engine\XEngine\docs\superpowers\specs\2026-07-28-harmonyos-platform-support-plan.md`

## 1. Summary

XEngine will add OpenHarmony as a first-class packaging and runtime platform with an editor workflow equivalent to its Android support. A developer will be able to select OpenHarmony in XEngine, configure application and signing settings, export a reproducible Hvigor project, build a signed HAP, build an APP distribution package, and use Build & Run against an emulator or physical device.

The `D:\Engine\OHOS` repository is the platform-provider repository. It will publish versioned, immutable NuGet packages plus one relocatable offline SDK Bundle. XEngine will import that Bundle into a project-relative location and must never depend on an absolute checkout path, a provider submodule, an untracked `releases` directory, or `.so` files copied directly from a developer machine.

The initial supported runtime matrix is:

| Dimension | Policy |
|---|---|
| Minimum API | API 13 |
| Compatible APIs | API 13-24 and API 26 |
| Excluded API | API 25 |
| Installed Native SDK build APIs | 13, 14, 15, 18, 20, 23, 26 |
| Explicit build skips | 16, 17, 19, 21, 22, 24 when no installable Native SDK exists |
| Emulator ABI | `x86_64` |
| Physical-device ABI | `arm64-v8a` |
| Initial form factors | Phone and tablet |
| Graphics backend | Vulkan only |

An API absent from the local SDK manager is not silently treated as unsupported. It remains in the declared compatibility and emulator matrix where an emulator image exists, while native-build coverage is recorded as an explicit, evidence-bearing skip. API 25 is different: it is intentionally rejected by validation and excluded from all supported matrices.

## 2. Goals

1. Provide XEngine with a machine-independent, versioned OpenHarmony toolchain/runtime input.
2. Match the practical Android platform workflow in the XEngine editor:
   - platform card and settings;
   - managed player build;
   - shader and asset packaging;
   - Hvigor project export;
   - signed HAP build;
   - APP distribution build;
   - Build & Run through HDC;
   - emulator and physical-device validation.
3. Support API 13-24 and API 26 through one explicit catalog and compatibility policy.
4. Support both `arm64-v8a` physical devices and `x86_64` emulators.
5. Keep provider artifacts reproducible, verifiable, relocatable, and usable offline after import.
6. Reuse XEngine's established Android pipeline concepts where their contracts are platform-neutral, while implementing OpenHarmony-specific host, packaging, deployment, and diagnostics behavior.
7. Make release support claims depend on automated build, package, emulator, device, graphics, lifecycle, and provenance evidence.

## 3. Non-goals

The first supported release will not include:

- ARMv7;
- OpenGL ES or an automatic Vulkan fallback;
- wearable, TV, automotive, or other non-phone/tablet form factors;
- dynamic-feature or multi-module application delivery;
- an ArkTS game runtime;
- runtime shader compilation on the device;
- direct consumption of provider source trees, submodules, build caches, or locally generated `.so` files;
- automatic installation of SDK versions that the installed SDK manager does not offer;
- API 25 support.

## 4. Verified Baseline

The provider repository already establishes the following baseline:

### 4.1 Runtime packages

- `OpenHarmony.NET.Runtime.NativeAot.arm64-v8a` version `10.0.10-ohos.2-preview.1`;
- `OpenHarmony.NET.Runtime.NativeAot.x86_64` version `10.0.10-ohos.2-preview.1`;
- minimum runtime baseline API 13;
- logical compatibility policy API 13-24 and API 26, with API 25 excluded;
- tracked release metadata, SPDX SBOM, and SHA-256 records.

### 4.2 NativeAOT cross compiler

`OpenHarmony.NET.PublishAotCross` provides OpenHarmony-aware NativeAOT publishing through the official OpenHarmony Clang, LLD, and sysroot using:

- `aarch64-linux-ohos` for `arm64-v8a`;
- `x86_64-linux-ohos` for emulator builds.

### 4.3 Consumer proof

`OpenHarmony.Blazor.Hybrid/tests/XEngine.ConsumerFixture` demonstrates package-only NativeAOT publishing for API 13 and API 26 on both supported ABIs. This proves that XEngine does not need source-project references to build a native managed payload.

### 4.4 SDK catalog and device tooling

The provider already owns:

- the canonical SDK catalog at `runtime/eng/openharmony/sdk-catalog.json`;
- installed-SDK build matrix scripts;
- signing configuration helpers;
- HAP build tooling;
- simulator compatibility execution;
- physical-device acceptance execution;
- normalized evidence aggregation.

### 4.5 Remaining provider work

The following must be productized before XEngine integration is considered stable:

- package `OpenHarmony.NDK.Bindings` as an immutable NuGet artifact;
- add a player-oriented MSBuild SDK package;
- add reusable HAP/APP tooling and Stage application templates;
- publish all artifacts together as one relocatable offline Bundle;
- formalize stable native host/player ABI contracts;
- add APP creation and verification support where the current tooling is HAP-focused;
- produce release-grade emulator, device, graphics, lifecycle, and provenance evidence.

## 5. Key Decisions

### 5.1 Provider packages, XEngine-native pipeline

The chosen approach is versioned provider packages plus a native XEngine platform pipeline.

The provider repository owns the .NET runtime, cross compiler, bindings, template/tooling packages, compatibility catalog, and release evidence. XEngine owns the editor UX, build orchestration, game-player integration, engine platform services, asset/shader production, and user-facing errors.

This keeps the OpenHarmony implementation consistent with XEngine's platform architecture without duplicating or vendoring the runtime toolchain source.

### 5.2 Portable offline SDK Bundle

The release consumed by XEngine is a versioned ZIP artifact, not a checkout path:

```text
OpenHarmony.NET.XEngineSdk-10.0.10-ohos.2-preview.1.zip
  release-manifest.json
  SHA256SUMS
  sbom.spdx.json
  feed/
    OpenHarmony.NET.Runtime.NativeAot.arm64-v8a.*.nupkg
    OpenHarmony.NET.Runtime.NativeAot.x86_64.*.nupkg
    OpenHarmony.NET.PublishAotCross.*.nupkg
    OpenHarmony.NDK.Bindings.*.nupkg
    OpenHarmony.NET.Player.Sdk.*.nupkg
    OpenHarmony.NET.HapTooling.*.nupkg
  templates/
    stage-player/
  schemas/
  licenses/
```

Every path inside the Bundle is relative. Package props, targets, scripts, and manifests must derive paths from their own installed location or from explicit MSBuild/tool arguments. The Bundle must remain functional after extraction to a different drive, user profile, or directory depth.

### 5.3 Two-library player design

The packaged application contains two separately owned native libraries:

- `libxengine_host.so`: built with the OpenHarmony NDK; owns N-API/Stage integration, XComponent, native window lifecycle, input, audio, logging, HDC-visible diagnostics, and dynamic loading of the managed player;
- `libxengine_player.so`: produced by NativeAOT; contains the XEngine runtime and game code and exposes a versioned C ABI.

The split isolates OpenHarmony framework bindings from NativeAOT game code, permits clearer diagnostics, and allows the provider and XEngine layers to evolve under an explicit ABI version.

### 5.4 Vulkan-only initial graphics support

XEngine already uses Vulkan and offline shaders. The OpenHarmony platform will integrate its Vulkan device with `OHNativeWindow` and XComponent lifecycle. Shaders are compiled to SPIR-V during the XEngine build and are never compiled from source on the target device.

## 6. Ownership and Responsibility

| Area | OpenHarmony provider repository | XEngine repository |
|---|---|---|
| Runtime packs | Build, package, sign/hash, publish | Resolve locked package |
| NativeAOT cross compiler | Build and package | Invoke through player SDK |
| NDK bindings | Generate, test, package | Consume from host project |
| API compatibility catalog | Define and publish | Validate configuration against it |
| Stage/Hvigor base template | Provide generic reusable template | Materialize and fill XEngine application data |
| HAP/APP adapters | Provide deterministic command wrappers and verification | Orchestrate from build pipeline |
| Signing schema | Define portable schema and validation | Collect settings and provide secrets at execution time |
| Native host | Supply low-level bindings/template hooks | Implement and own XEngine behavior |
| Managed player | Supply runtime and publishing SDK | Build game/runtime payload |
| Vulkan renderer | Supply platform handles/bindings | Own renderer, swapchain, and recovery behavior |
| Input/audio/VFS/services | Supply binding surface where required | Implement XEngine platform services |
| Editor UX | No ownership | Full ownership |
| Assets and shaders | No ownership | Full ownership |
| Emulator/device execution | Supply HDC/test adapters and evidence schema | Select target, deploy, launch, collect result |
| Release evidence | Provider artifact evidence | Product/player evidence and combined acceptance |

## 7. Provider Artifact Contract

### 7.1 Package set

One provider release consists of six version-aligned NuGet packages:

1. `OpenHarmony.NET.Runtime.NativeAot.arm64-v8a`
2. `OpenHarmony.NET.Runtime.NativeAot.x86_64`
3. `OpenHarmony.NET.PublishAotCross`
4. `OpenHarmony.NDK.Bindings`
5. `OpenHarmony.NET.Player.Sdk`
6. `OpenHarmony.NET.HapTooling`

The release manifest pins the exact package version, file name, SHA-256, target ABI, minimum API, compatible API set, build APIs, excluded APIs, source revision, build ID, license metadata, and SBOM relationship for every entry.

All six packages use one provider release train. A release may not combine arbitrary package versions even when NuGet dependency ranges would technically resolve them.

### 7.2 `OpenHarmony.NET.Player.Sdk`

The player SDK is the supported entry point for building `libxengine_player.so`. It must:

- select the correct runtime package from the requested ABI;
- import the matching cross compiler;
- configure NativeAOT for a shared-library output;
- set the OpenHarmony target triple, sysroot, API level, linker, and runtime properties;
- validate API and ABI before compilation;
- reject API 25 with a stable error code;
- fail if a package version differs from the release manifest;
- emit a machine-readable build receipt containing all resolved inputs;
- expose deterministic output paths and exported-symbol metadata;
- avoid resolving paths from the provider source checkout.

### 7.3 `OpenHarmony.NET.HapTooling`

The packaging tooling package must provide:

- a generic phone/tablet Stage application template;
- Hvigor project generation inputs and schemas;
- HAP build, APP build, clean, sign, verify, install, launch, stop, and log adapters;
- SDK and toolchain discovery rooted at a user-selected or environment-configured OpenHarmony SDK;
- `sdk-catalog.json` as the canonical API policy;
- structured JSON results and stable error identifiers;
- process-tree cancellation and timeouts;
- no embedded signing secrets;
- package-content and ELF verification helpers.

The package may invoke official SDK tools. It must not redistribute Huawei/OpenHarmony SDK files unless their licenses explicitly permit redistribution. The local SDK installation remains an external prerequisite.

### 7.4 Release Bundle import

XEngine imports a provider Bundle into:

```text
XEngine/ThirdParty/OpenHarmonySdk/<release-version>/
```

The exact project-relative root may be configurable, but the committed lock file always points to a relative path. Import performs:

1. ZIP structure validation;
2. release-manifest schema validation;
3. SHA-256 validation of every shipped file;
4. SBOM and license-presence validation;
5. package identity/version consistency validation;
6. extraction to a temporary sibling directory;
7. atomic rename into the final version directory;
8. lock-file update only after all checks pass.

The imported copy is immutable. Updating uses a new version directory and a new lock-file revision rather than mutating an existing version.

### 7.5 Source resolution order

XEngine resolves the provider release in this order:

1. a project-vendored Bundle already matching the lock;
2. a fixed release URL recorded in the lock, downloaded to a cache, verified, then imported project-relative;
3. an explicitly selected local Bundle, verified, then imported project-relative.

There is no fallback to `D:\Engine\OHOS`, `D:\w`, submodule outputs, a NuGet global package cache with an unpinned version, or an arbitrary local `.so`.

### 7.6 Git storage policy

Small manifests, schemas, templates, lock files, checksums, and license texts may be committed normally. Large `.nupkg` and ZIP artifacts use one of:

- Git LFS when the XEngine repository is configured to retain the offline Bundle;
- a pinned provider release URL plus checksum when repository size policy favors external release storage.

Expanded native libraries are never committed as loose files. Generated `bin`, `obj`, Hvigor cache, SDK cache, emulator output, signing output, and runtime `releases` directories remain ignored.

## 8. XEngine Build Architecture

### 8.1 Platform identity

XEngine adds a platform named OpenHarmony with pipeline ID:

```text
xengine.harmonyos
```

The platform participates in the same pipeline discovery, settings persistence, cancellation, progress reporting, and atomic publication mechanisms as Android.

### 8.2 Build profile

The OpenHarmony build profile contains at least:

- bundle/application ID;
- display name, version name, and version code;
- target API and minimum API;
- ABI selection: `arm64-v8a`, `x86_64`, or both where the output format permits it;
- build configuration and managed debugging policy;
- output mode: Export Project, HAP, or APP;
- provider SDK Bundle lock path and version;
- local OpenHarmony SDK root;
- signing profile reference;
- device/emulator selector for Build & Run;
- package permissions and capabilities;
- orientation, window mode, and supported device types;
- icon, splash, and application resources;
- stripping, symbol archive, and diagnostics options.

Secrets such as signing passwords are not serialized into the project profile. The profile stores a credential alias or external secret-provider key.

### 8.3 Pipeline stages

The pipeline is:

```text
Validate
  -> Build Managed Player
  -> Compile Shaders
  -> Package Assets
  -> Generate Hvigor Project
  -> Build HAP or APP
  -> Sign
  -> Verify
  -> Publish Atomically
  -> Deploy and Launch (Build & Run only)
```

Each stage emits structured progress, timing, command receipts with secrets redacted, and diagnostic artifacts. A failed or cancelled stage does not publish a partial final output.

### 8.4 Validation stage

Validation must complete before expensive compilation and report all actionable configuration errors together where possible. It validates:

- provider Bundle and lock integrity;
- package version alignment;
- requested API against the provider catalog;
- explicit rejection of API 25;
- ABI/output compatibility;
- presence and version of required SDK tools;
- availability of the selected native SDK build API;
- emulator/device ABI and API compatibility for Build & Run;
- application ID, version, capabilities, resource paths, and output path;
- signing inputs for signed HAP/APP output;
- sufficient disk space and writable staging/output locations.

When an API has no installable Native SDK, the result is a catalog-driven unsupported-build error. Compatibility tests for an existing emulator image remain available and are recorded independently.

### 8.5 Managed player build

XEngine generates a temporary player project referencing the game, the XEngine runtime, and the locked provider packages. It invokes `OpenHarmony.NET.Player.Sdk` to produce the selected ABI library and build receipt.

The player output is checked for:

- expected ELF architecture;
- stable exported ABI symbols;
- no unresolved or forbidden desktop/Linux dependencies;
- allowed `DT_NEEDED` entries only;
- expected API-level metadata;
- build ID and symbols;
- deterministic receipt references to locked provider artifacts.

### 8.6 Shader and asset packaging

XEngine reuses its platform-neutral asset graph and Vulkan shader pipeline. The OpenHarmony implementation:

- compiles shaders to SPIR-V before packaging;
- validates that no source-only shader reaches the device package;
- emits the normal XEngine asset manifest and content hashes;
- packages immutable game content into `XEnginePak` files under application `rawfile` resources;
- preserves Android-equivalent incremental-build and cache-key semantics where inputs are identical;
- records asset and shader hashes in the build receipt.

### 8.7 Hvigor project generation

The pipeline materializes the provider's generic Stage template into a staging directory, then fills it with:

- normalized `app.json5`, `module.json5`, build profile, and product configuration;
- application resources and permissions;
- the XEngine native host source or prebuilt host output according to the locked build mode;
- `libxengine_player.so` for each requested ABI;
- engine/game asset payload;
- generated C ABI version header;
- signing references that do not contain secrets;
- a project-generation manifest mapping every output to its source/hash.

Export Project stops after generation and validation. Its output must build with the documented official Hvigor command without access to the XEngine or provider source checkout.

### 8.8 HAP, APP, and Build & Run

- **HAP:** build the application module, sign it, verify it, and publish the final package plus receipts.
- **APP:** produce and verify the distribution package analogous to XEngine's Android AAB workflow, with all required signed module artifacts and distribution metadata.
- **Build & Run:** build a HAP for the selected ABI, install or update it with HDC, stop an existing process if required, launch the entry ability, wait for a machine-readable readiness marker, and stream relevant logs into the editor.

Build & Run detects stale or mismatched installed packages and reports whether it performed install, replace, or launch-only behavior.

## 9. Runtime Architecture

### 9.1 Native host responsibilities

`libxengine_host.so` owns all direct OpenHarmony framework integration:

- Stage ability and N-API entry points;
- XComponent registration and callbacks;
- acquisition and release of `OHNativeWindow`;
- Vulkan surface creation inputs;
- lifecycle event collection;
- input collection and normalization;
- native audio stream integration;
- native logging and crash boundary;
- loading, version-checking, and unloading `libxengine_player.so`;
- translation between platform structures and the stable XEngine C ABI.

### 9.2 Player ABI

The first ABI revision exposes functions equivalent to:

```c
uint32_t xengine_player_abi_version(void);
XEnginePlayer* xengine_player_create(const XEngineCreateInfo* info);
void xengine_player_destroy(XEnginePlayer* player);
XEngineResult xengine_player_surface_attach(XEnginePlayer*, const XEngineSurfaceInfo*);
XEngineResult xengine_player_surface_change(XEnginePlayer*, const XEngineSurfaceInfo*);
void xengine_player_surface_detach(XEnginePlayer*);
void xengine_player_foreground(XEnginePlayer*);
void xengine_player_background(XEnginePlayer*);
XEngineResult xengine_player_enqueue_input(XEnginePlayer*, const XEngineInputEvent*);
XEngineResult xengine_player_tick(XEnginePlayer*, uint64_t monotonic_time_ns);
const XEngineError* xengine_player_last_error(XEnginePlayer*);
```

The final names and structs are generated from one versioned ABI header, but the contract must retain these properties:

- fixed-width integer types and explicit structure sizes;
- caller-provided ABI version and structure version checks;
- UTF-8 represented as pointer plus byte length;
- no C++ standard-library types in exported signatures;
- no exception crossing the boundary;
- no ownership ambiguity for buffers or handles;
- stable error codes plus bounded diagnostic text;
- backward-compatible extension through appended fields and structure sizes;
- immediate, clear failure when the host and player major ABI versions differ.

### 9.3 Thread and event model

OpenHarmony UI and framework callbacks enqueue compact events into a bounded native queue. A dedicated XEngine Player thread consumes events serially and owns engine state. Rendering occurs through the engine's existing render-thread model without allowing UI callbacks to mutate renderer state directly.

The steady-state input, lifecycle, tick, and render paths must not allocate managed or native heap memory. Queue overflow has an explicit policy: coalescible move events may be replaced by the newest value; non-coalescible key, button, lifecycle, and surface events must never be silently lost.

### 9.4 Surface and Vulkan lifecycle

The platform layer supports:

- surface attach, size change, detach, and recreation;
- swapchain creation and recreation;
- orientation and window-size changes;
- foreground/background transitions;
- temporary zero-sized surfaces;
- Vulkan surface loss and recoverable device loss;
- teardown ordering that prevents use-after-free across UI, player, and render threads.

The renderer remains behind XEngine's `IGraphicsDevice` abstraction. Platform code may provide handles and lifecycle events but may not issue ad hoc GPU work outside that abstraction.

## 10. Platform Feature Scope

### 10.1 Input

Initial support includes:

- multitouch with stable pointer IDs;
- mouse move, buttons, wheel, and hover where available;
- physical keyboard key and text events;
- back navigation;
- gamepad axes and buttons;
- IME show/hide, composition, commit, and selection behavior needed by XEngine UI;
- focus changes;
- display cutout and safe-area insets.

Events use XEngine's normalized coordinate, key, button, and timestamp conventions. Platform timestamp conversion must remain monotonic.

### 10.2 Audio

The OpenHarmony audio backend provides low-latency native output and handles:

- device and route changes;
- sample-rate and buffer-size negotiation;
- foreground/background suspend and resume;
- interruption handling;
- underrun counters and diagnostics;
- teardown without blocking UI callbacks.

Audio callbacks must avoid allocations, locks with unbounded contention, file I/O, and logging in the hot path.

### 10.3 Files and assets

The XEngine virtual file system maps:

| XEngine location | OpenHarmony location/policy |
|---|---|
| `Bundle` | read-only application `rawfile`/packaged assets |
| `Data` | persistent application data directory |
| `Cache` | application cache directory |
| `Temp` | application temporary directory |

Paths are UTF-8, normalized, sandbox-relative, and never assume Windows path behavior. Packaged data is read through the platform resource APIs or an extracted/cache strategy explicitly managed by the VFS.

### 10.4 System services

Initial parity includes:

- locale, language, timezone, and preferred display metrics;
- monotonic and wall-clock time;
- network reachability;
- sockets, DNS, and TLS through supported runtime/native facilities;
- clipboard text;
- open URL/URI;
- vibration where hardware and permissions allow;
- keep-awake control;
- permission request and result flow;
- memory-pressure notification;
- application version and device/system information with privacy-conscious defaults.

### 10.5 Lifecycle and diagnostics

The host forwards create, foreground, active/inactive, background, destroy, surface, focus, memory-pressure, and configuration-change events in a documented order. Diagnostics include:

- structured editor build logs;
- native host logs with build ID and ABI version;
- managed unhandled-exception capture;
- native crash symbol archives;
- linker map and stripped/unstripped binary mapping;
- startup, frame, audio-underrun, memory, and lifecycle counters;
- HDC log collection for Build & Run and acceptance tests.

## 11. Editor Experience

The OpenHarmony platform card appears alongside Android and other XEngine build targets. It shows:

- provider Bundle version and integrity state;
- local SDK root and detected tool versions;
- target/minimum API;
- output mode;
- ABI;
- signing status;
- selected emulator/device and its API/ABI;
- actionable validation errors.

Commands include Build, Build & Run, Export Project, Reveal Output, Import/Update Provider Bundle, Configure SDK, Configure Signing, and Open Logs. Device selection refreshes through HDC without blocking the editor UI.

Settings use familiar controls: dropdowns for enumerated choices, toggles for binary policies, file/folder pickers for paths, password/credential integration for secrets, and explicit command buttons. Unsupported combinations are disabled with a concrete reason rather than failing late.

No editor field asks for a path to a provider `.so`, submodule, or source checkout.

## 12. Failure Handling and Reproducibility

### 12.1 Atomic output

Every build uses a unique staging sibling under the selected output root. The final output is replaced only after build, signing, verification, and receipt generation succeed. Cancellation or failure preserves diagnostic logs but removes or quarantines incomplete publish output.

### 12.2 Structured errors

Provider tools return stable codes and JSON details. XEngine maps them to user-facing categories including:

- provider Bundle missing/corrupt/version mismatch;
- SDK root or required tool missing;
- API excluded or build SDK unavailable;
- unsupported ABI/device mismatch;
- NativeAOT compile/link/export failure;
- shader or asset packaging failure;
- Hvigor configuration/build failure;
- signing or verification failure;
- HDC connection/install/launch/readiness failure;
- runtime ABI mismatch or startup crash.

Messages include the failing stage, relevant resolved versions, a redacted command receipt, and the next corrective action.

### 12.3 Cancellation

Cancellation terminates the complete process tree for `dotnet`, native compiler/linker, Hvigor, signing tools, and HDC subprocesses. It does not leave a lock that blocks the next editor build.

### 12.4 Reproducibility receipt

Every published artifact includes or is accompanied by a receipt containing:

- XEngine revision and dirty-state marker;
- provider release ID and manifest checksum;
- package checksums;
- SDK/tool versions and selected API;
- ABI and build configuration;
- normalized build settings excluding secrets;
- player/host ELF build IDs;
- shader and asset hashes;
- HAP/APP checksum;
- signing certificate fingerprint, not the secret;
- timestamps clearly separated into reproducible and observational fields.

## 13. Test Strategy

### 13.1 Tests without an installed SDK

Both repositories must run deterministic unit tests for:

- catalog parsing and API 25 rejection;
- package and Bundle manifest validation;
- lock resolution and no-local-fallback behavior;
- profile serialization and secret exclusion;
- Hvigor project generation snapshots;
- ABI header/layout/version checks;
- asset/VFS path mapping;
- structured error mapping;
- command redaction, cancellation, timeout, and atomic publication;
- device selection and compatibility decisions from recorded HDC fixtures.

### 13.2 Provider package consumer matrix

The clean consumer test publishes `libxengine_player.so` for:

| Target API | `arm64-v8a` | `x86_64` |
|---|---:|---:|
| 13 | Required | Required |
| 26 | Required | Required |

The consumer must use only the immutable Bundle feed and must fail if a source-project or absolute provider path appears in the restore graph or build receipt.

### 13.3 Installed Native SDK build matrix

HAP builds are required for every Native SDK API installed and supported on the validation machine:

```text
13, 14, 15, 18, 20, 23, 26
```

APIs `16, 17, 19, 21, 22, 24` are recorded as explicit unavailable-build skips when the SDK manager does not offer them. The evidence must include the SDK manager/catalog observation, not a generic skipped status. API 25 must produce a passing negative test proving rejection.

### 13.4 Emulator compatibility matrix

For available `x86_64` emulator images, test every valid build/runtime pair where the runtime API is greater than or equal to the build API, excluding API 25. Across APIs 13-24 and 26 this is the 91-case lower-triangular compatibility matrix when all images are available.

If an emulator image exists despite its Native SDK not appearing in the installable list, it remains a required runtime target. Missing images are evidence-bearing infrastructure skips and do not change the declared compatibility policy.

Each case must install, launch, reach the readiness marker, render the smoke scene, accept scripted input, validate lifecycle transition, and exit without crash or forbidden loader error.

### 13.5 Physical-device acceptance

`arm64-v8a` acceptance is required on physical devices at API 24 and API 26. API 13 and API 14 player builds first run on the API 24 device to verify forward compatibility, with additional older devices included when available.

Device evidence records model class, OS/API, ABI, build IDs, HAP hash, install/launch results, selected logs, screenshot hashes, and performance counters without retaining personal device identifiers.

### 13.6 Graphics scene matrix

The acceptance player includes deterministic scenes for:

- clear/present and swapchain recreation;
- triangle and indexed geometry;
- textures, mipmaps, sampler modes, and sRGB;
- depth/stencil and blending;
- uniform/storage buffers and descriptor updates;
- render targets and resize;
- orientation change;
- surface detach/reattach;
- representative XEngine UI text and image rendering.

Screenshots are compared to approved references with documented device-tolerant thresholds. A nonblank image alone is insufficient.

### 13.7 Input, audio, VFS, and system acceptance

Automated or instrumented tests cover normalized touch sequences, mouse/keyboard where supported, gamepad, IME, back navigation, focus, audio playback and resume, persistent/cache/temp files, packaged asset reads, networking, clipboard/URL operations where automation permits, permissions, and memory pressure.

### 13.8 Stability and performance gates

Release candidates must pass:

- 20 consecutive cold starts;
- 100 foreground/background cycles;
- 100 surface destroy/recreate cycles;
- a 30-minute representative gameplay soak;
- no steady-state allocations in input/audio/render platform hot paths;
- no increasing native handles, Vulkan resources, player instances, or managed heap trend after stabilization;
- startup, frame-time, memory, and audio-underrun thresholds recorded against an approved baseline.

Performance claims require captured evidence, not code inspection alone.

## 14. Package and Release Verification

Before release, HAP and APP outputs must pass:

- official package verification tools;
- signature and certificate-chain validation;
- package/module identity and version checks;
- expected ABI directory and ELF architecture checks;
- exported player ABI symbol checks;
- ELF `DT_NEEDED` allowlist checks;
- minimum/target API checks;
- no debug-only assets or accidental secrets;
- asset manifest/hash checks;
- release Bundle and final artifact SHA-256 generation;
- SPDX SBOM generation and relationship validation;
- build-ID and symbol-archive correlation;
- source and dependency provenance generation;
- reproducibility comparison for inputs expected to be deterministic.

Signing keys are never stored in the provider Bundle, XEngine project settings, logs, build receipts, or CI artifacts. CI uses an external secret store and ephemeral signing configuration.

## 15. CI and Support Levels

### 15.1 Pull request gates

- unit tests in both repositories;
- Bundle/package schema and checksum tests;
- clean package consumer matrix at API 13/API 26 and both ABIs;
- generated project snapshot and dry-run validation;
- source/path leak and secret scans;
- platform host compile tests for installed representative SDKs.

### 15.2 Nightly gates

- all installed Native SDK build APIs;
- complete available emulator compatibility matrix;
- graphics screenshot matrix;
- lifecycle stress and shortened soak;
- package verification and provenance checks.

### 15.3 Device-ready gates

- physical API 24/API 26 runs;
- input/audio/VFS/system-service acceptance;
- full lifecycle and 30-minute soak;
- release performance baselines.

### 15.4 Release gates

- version-aligned provider packages and Bundle;
- immutable release URL and checksums;
- HAP and APP verification;
- all required emulator/device evidence attached;
- SBOM, licenses, symbols, build IDs, and provenance published;
- XEngine lock updated and clean-machine offline build proven;
- no unresolved required test, only documented infrastructure skips for unavailable SDK/image/device coverage.

Support labels are evidence-based:

- **Experimental:** builds or boots, but full matrix and product acceptance are incomplete;
- **Preview:** package contract is stable and broad automated compatibility evidence exists, but device/performance/release gates are not all complete;
- **Supported:** every required release gate in this design passes.

The first implementation may ship only as Experimental or Preview until the full evidence is obtained. Feature completion alone does not justify the Supported label.

## 16. Candidate Repository Changes

These paths identify intended ownership and integration surfaces. Exact filenames may be adjusted to match repository conventions during implementation.

### 16.1 `D:\Engine\OHOS`

- `OpenHarmony.NDK.Bindings/`: add NuGet packaging, versioning, validation, and package-consumer tests.
- `OpenHarmony.NET.Player.Sdk/`: new MSBuild SDK/package for shared NativeAOT player output.
- `OpenHarmony.NET.HapTooling/`: new package for catalog, schemas, Stage template, Hvigor/sign/verify/HDC adapters.
- `runtime/eng/openharmony/sdk-catalog.json`: remain the authoritative API/build/emulator/exclusion policy.
- `runtime/eng/openharmony/`: extend release, package, APP, verification, and evidence scripts using existing conventions.
- `eng/` or existing release orchestration: add one version-aligned XEngine SDK Bundle target, manifest, checksums, SBOM, licenses, and relocatability tests.
- provider test projects: add clean consumer, ABI, template generation, package content, path leak, and Bundle relocation tests.
- `docs/`: document provider release/import contracts and supported matrices.

The existing ignored/generated `releases` directories remain build outputs. Their contents are published through the release target, not committed as loose files. Submodule gitlink changes are committed only when a provider release intentionally advances the corresponding source revision.

### 16.2 `D:\Engine\XEngine`

- `XEngine.Editor/Projects/Build/`: add OpenHarmony build profile and pipeline using Android's staged/atomic orchestration as a reference.
- `XEngine.Editor/Projects/Build/OpenHarmony/`: add Bundle resolver/importer, SDK/toolchain resolver, player payload builder, asset payload builder, Hvigor generator, package builder, verifier, HDC deployer, and structured diagnostics.
- `XEngine.Editor/Projects/Build/BuildSettings.cs`: add platform identity and persisted OpenHarmony settings.
- editor platform/build settings UI: add OpenHarmony card, validation, signing, Bundle, SDK, API/ABI, output, and device controls.
- `XEngine.Runtime/Platforms/OpenHarmony/`: add platform host/services, lifecycle, input, audio, window/surface, VFS, and diagnostics implementations.
- `XEngine.Runtime.csproj`: add OpenHarmony target properties and `XENGINE_HARMONYOS` conditional compilation.
- native host project under the runtime/platform ownership area: implement `libxengine_host.so` and the versioned ABI header.
- XEngine build/test projects: add resolver, lock, profile, generator, verifier, payload, cancellation, path leak, ABI, and fixture tests parallel to the Android coverage.
- `ThirdParty/OpenHarmonySdk/`: hold imported immutable release data according to the selected Git LFS or pinned-download policy.
- `openharmony-sdk-lock.json`: pin Bundle identity, source URL or vendored location, and checksum.

## 17. Migration from Existing Android and Harmony Planning

The Android pipeline is the behavioral reference for editor workflow, staging, payload collection, shader compilation, project generation, package modes, verification, and atomic publication. OpenHarmony code should extract a platform-neutral helper only when both implementations have a concrete identical contract; otherwise it should remain in the OpenHarmony platform area to avoid weakening Android behavior.

The existing July 28 HarmonyOS plan remains useful for XComponent, Vulkan, input, audio, VFS, and CI concepts. This design replaces its former uncertainty about NativeAOT runtime packs and cross compilation with the now-verified provider package model. It also adds the portable offline Bundle, APP output, explicit API 13-24/API 26 policy, package provenance, and complete emulator/device release gates.

No implementation should copy generated provider `.so` files into XEngine by hand. Migration begins by producing and validating the provider release Bundle, then teaching XEngine to consume that contract.

## 18. Implementation Dependency Order

The design has four ordered delivery blocks:

1. **Provider release contract:** formal bindings package, player SDK, HAP tooling, release manifest, offline Bundle, and relocatability/consumer tests.
2. **XEngine build pipeline:** Bundle resolver, profile/editor integration, NativeAOT payload, assets/shaders, Hvigor export, HAP/APP, signing, verification, and HDC execution.
3. **XEngine runtime platform:** native host, stable ABI, Vulkan surface, lifecycle, input, audio, VFS, system services, and diagnostics.
4. **Compatibility and release evidence:** installed-SDK builds, full available emulator matrix, physical devices, graphics references, stress/performance, security/provenance, and support-level decision.

Each block must have its own focused implementation plan, automated acceptance, commit, and push before work proceeds to the next block. A provider artifact consumed by a later block must be published or represented by an immutable locally built release Bundle with the same manifest/checksum semantics; a source-tree shortcut is not allowed.

## 19. Acceptance Criteria

The integration is complete when all of the following are true:

1. A clean machine can import the locked provider Bundle into XEngine without access to `D:\Engine\OHOS`, `D:\w`, provider submodules, or a prior NuGet cache.
2. XEngine can export a standalone Hvigor project that builds independently using only the imported Bundle and a configured official OpenHarmony SDK.
3. XEngine can build and verify signed HAP and APP outputs from its editor workflow.
4. Build & Run installs, launches, observes readiness, and collects diagnostics on a compatible `x86_64` emulator and `arm64-v8a` physical device.
5. The player renders the deterministic Vulkan scene matrix and passes required input, audio, VFS, system-service, lifecycle, stability, and performance tests.
6. API 13-24 and API 26 behavior follows the catalog, absent Native SDKs are explicit evidence-bearing build skips, installed emulator images are still tested, and API 25 is always rejected.
7. The final packages contain the correct ABI libraries, assets, metadata, signatures, and allowed dependencies with no local path or secret leakage.
8. Provider Bundle, HAP, APP, symbols, SBOM, hashes, build IDs, and provenance are version-aligned and published together.
9. XEngine's Android platform tests remain passing and its behavior is not changed by the new platform.
10. The Support label applied to the release matches the CI, emulator, device, and performance evidence defined in this design.

## 20. Principal Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Provider package versions drift independently | One release manifest, exact versions, restore/build validation |
| Machine-specific paths leak into generated projects | Relocation tests on different roots/drives; receipt/path scans; no fallback paths |
| Native SDK gaps are mistaken for compatibility gaps | Separate build-SDK, runtime-emulator, and support-policy dimensions in catalog/evidence |
| Host/player ABI evolves incompatibly | Versioned header, size/version fields, compatibility tests, immediate startup diagnostics |
| Surface lifecycle races cause crashes or blank frames | Serialized event model, strict ownership, repeated surface/lifecycle stress tests |
| Device behavior differs from emulator | Mandatory API 24/API 26 physical-device gates |
| Hot-path allocations or callback stalls harm game performance | Bounded queues, allocation-free callbacks, captured performance evidence |
| APP workflow differs from HAP assumptions | Separate APP adapter, official verification, distribution-focused acceptance |
| Signing secrets enter logs or artifacts | External secret provider, redaction tests, secret scans, fingerprint-only receipts |
| Large binary artifacts bloat normal Git history | Git LFS or immutable release download; never commit expanded `.so` files |
| Android regressions from premature shared abstractions | Keep platform-specific code isolated until identical contracts are proven by tests |

This design makes the provider release Bundle the only supported bridge between the two repositories. That boundary is the foundation for reproducible multi-machine development and for treating OpenHarmony as a real XEngine target rather than a workstation-specific sample build.
