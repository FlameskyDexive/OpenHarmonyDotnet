# .NET 10 OpenHarmony API 13-26 Compatibility And Distribution Design

Status: scope confirmed

Date: 2026-08-02

## Goal

Deliver a .NET 10 NativeAOT runtime that a pure .NET consumer, including XEngine,
can acquire as a versioned artifact and use for OpenHarmony API 13-24 and API 26.
API 25 is deliberately outside the supported set because neither an SDK nor a
system image is available. The first release gate is x86_64 simulator coverage;
arm64-v8a is built, packaged, and link-verified now, then receives device runtime
acceptance when an arm64 device is connected.

The supported API set is:

```text
13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 26
```

## Facts And Constraints

- `C:\Users\Inxep\AppData\Local\Huawei\Sdk\system-image` contains x86 system
  images for API 13-24 and API 26. It is an emulator image store, not a NativeAOT
  compile SDK.
- Native/ETS compile SDK discovery currently finds only API 15, 18, 20, 23, and
  26. A build for any other API must fail before compilation until a native package
  with `native/oh-uni-package.json`, sysroot, LLVM, CMake, and the OHOS toolchain
  is registered in the configured SDK root. System images must never be accepted
  as a substitute.
- The API 24 arm64 device is the mandatory compatibility target for API 13 and
  API 14 HAPs. It is currently offline, so device execution is a deferred release
  gate, not a reason to claim success.
- The API 26 x86_64 emulator is the mandatory high-version compatibility target
  for every supported HAP target API.
- Existing `releases/` payloads are intentionally ignored by Git. The current
  manual API 23 arm64 copy has `sourceDirty=true` provenance while tracked release
  metadata still describes an API 15 baseline. It is invalid as a third-party
  delivery artifact and must be regenerated from committed source.

## Compatibility Contract

Three values are distinct and must be recorded in every build, package, HAP, and
acceptance evidence:

| Value | Meaning | Example |
| --- | --- | --- |
| `buildApi` | Native SDK and HAP product API used to compile the consumer | `14` |
| `runtimeBaselineApi` | Lowest SDK API used to build the runtime binary selected by the consumer | `13` |
| `deviceApi` | Operating-system API reported by HDC at execution time | `24` |

`OpenHarmonyApiLevel` remains the consumer-facing build API. The generated
runtime package adds `OpenHarmonyRuntimeBaselineApi`; it defaults to 13 and is
selected through a manifest mapping rather than a path convention. A consumer
does not infer compatibility by looking at directory names.

The default runtime binary is built against API 13 for each ABI. A package entry
for every supported API points to that baseline with `compatibilityKind: "alias"`
when its file digest is identical. A separate API-specific binary may be emitted
only after an ABI, system-library, or runtime test proves the API 13 binary cannot
work for that target; its entry uses `compatibilityKind: "distinct"` and contains
its own provenance and hashes. There is no silent fallback.

This combines a stable third-party contract with a small artifact surface:

```text
consumer buildApi -> manifest entry for buildApi -> baseline alias or distinct pack
                                              -> ABI-specific NativeAOT SDK/framework/native inputs
```

## Repository Responsibilities

| Repository | Responsibility |
| --- | --- |
| `runtime` | SDK catalog discovery, API 13 baseline runtime, platform fixes, and build provenance. |
| `OpenHarmony.NDK.Bindings` | Per-API native SDK manifests, generated/compatibility declarations, ABI probes, and API availability. |
| `OpenHarmony.NET.Runtime` | Artifact staging, manifest schema, checksums, SBOM, signed release archives/NuGet packages, and consumer verification. |
| `PublishAotCross` | Validates the complete supported API set and selects the correct OHOS SDK folder/toolchain. |
| `OpenHarmony.Blazor.Hybrid` | Deterministic consumer fixture, one HAP product/profile per API, simulator matrix runner, and arm64 readiness/device acceptance. |
| XEngine (external consumer) | Uses released package IDs only; it never references a local `releases/` directory or source checkout. |

The existing uncommitted runtime NUMA and static-thunk fixes are release-blocking
source changes. They must be committed, tested, and pushed in `runtime` before a
new package is built. The current manual HAP and local runtime copies are useful
diagnostics, not release inputs.

## Distribution Contract For XEngine

Runtime payloads remain out of Git because each ABI pack is hundreds of megabytes.
Git contains the packager source, immutable manifest, SPDX SBOM, checksums,
provenance policy, and release notes. CI produces immutable assets for one
version, for example `10.0.10-ohos.2-preview.1`:

```text
OpenHarmony.NET.Runtime.NativeAot.arm64-v8a.10.0.10-ohos.2-preview.1.nupkg
OpenHarmony.NET.Runtime.NativeAot.x86_64.10.0.10-ohos.2-preview.1.nupkg
openharmony-runtime-10.0.10-ohos.2-preview.1-manifest.json
openharmony-runtime-10.0.10-ohos.2-preview.1-sbom.spdx.json
openharmony-runtime-10.0.10-ohos.2-preview.1-SHA256SUMS
```

The ABI-specific NuGet package contains `buildTransitive` targets and its runtime
pack. It exposes `OpenHarmonyApiLevel`, validates that value against the manifest,
then selects the recorded alias or distinct entry. XEngine chooses its ABI with an
explicit package reference and can restore from an internal feed or GitHub
Packages. A clean-room consumer fixture restores only these published packages,
sets `OpenHarmonyTarget=true`, and produces a NativeAOT ELF; that fixture is the
release proof for the XEngine consumption contract.

Every release asset is keyed by exact runtime, bindings, PublishAotCross, packager,
and SDK-manifest commits. Releasing a different file under an existing version is
forbidden. API 26 remains preview or RC while the installed API 26 SDK is Beta.

## Test Architecture

### SDK And Build Gates

1. Discover and hash the native package for each supported API. Missing API 13,
   API 14, or any intermediary native SDK is a clear preflight failure; it cannot
   be hidden by an emulator image.
2. Compile the NativeAOT runtime and toolchain smoke for each supported API and
   both ABIs. Stage each output under an API-qualified location so later builds
   cannot overwrite its provenance.
3. Build the API 13 baseline pack per ABI and compare every target API against it.
   Emit an alias entry only after ELF dependencies, symbol policy, and runtime
   smoke agree.
4. Regenerate bindings manifests and ABI probes for the same API set. The generator
   and compatibility layer reject API 25.

### Simulator Gates

The API list contains 13 values, so the full lower-triangular x86_64 compatibility
matrix contains 91 cases. For each pair where `buildApi <= deviceApi`, build the
HAP with the first API and install it on the second API's emulator. Each case
verifies signature, fresh install, cold launch, process survival, runtime smoke,
and a minimal UI interaction. The 13 API 26 cases are the mandatory high-version
gate and API 13 is the mandatory lowest-version self-host gate.

Pull requests run host contracts plus API 13 and API 26 smoke. Nightly CI runs the
91-case simulator matrix. A preview/RC release requires all 91 cases plus an
independent clean-room restore/publish from the released x86_64 NuGet package.

### arm64-v8a Gates

Before hardware is connected, CI builds, ELF-verifies, packages, signs, and
hash-verifies all 13 arm64 HAPs. It also validates that each release manifest entry
has a committed, clean-source provenance. This is readiness evidence only.

Once the API 24 physical device is connected, it must run API 13 and API 14 HAPs
first. Those two are the hard downward-compatibility gate. The release runner then
executes every supported build API no greater than 24 on that device. The evidence
records `buildApi=13|14`, `runtimeBaselineApi=13`, and `deviceApi=24` separately.

## Completion Criteria

The compatibility release is complete only when all of these hold:

1. Every supported API has an authentic native SDK manifest and a system-image
   catalog entry, while API 25 is rejected consistently.
2. All runtime, bindings, package, and PublishAotCross source changes are committed
   and pushed to their owning repositories before packaging.
3. The release manifest resolves every supported API and ABI to an explicit alias
   or distinct binary with clean-source provenance and SHA-256 records.
4. API 26 x86_64 executes all 13 target HAPs and the full 91-case x86_64 matrix
   passes on the installed simulator images.
5. A clean XEngine-style consumer restores the released package rather than local
   source/artifacts and produces a NativeAOT output for both ABIs.
6. After device connection, API 24 arm64 runs API 13 and API 14 HAPs without a
   crash; the remaining supported API <= 24 device cases then pass.
