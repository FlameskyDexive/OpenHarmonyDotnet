# OpenHarmony API 13-24 And 26 Compatibility Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Release a clean-source .NET 10 NativeAOT OpenHarmony runtime that supports build APIs 13-24 and 26, verifies x86_64 compatibility on simulators first, and is ready for deferred arm64 API 24 device acceptance.

**Architecture:** The API 13 runtime is the ABI baseline for both `arm64-v8a` and `x86_64`. A versioned manifest maps every supported build API to either that baseline or an explicitly distinct binary; consumers use the manifest through NuGet build-transitive targets, never a developer-local `releases/` directory. The simulator matrix executes every `buildApi <= deviceApi` pair, excluding API 25, while arm64 receives the same build/package checks and waits only for physical-device execution.

**Tech Stack:** .NET 10 NativeAOT, C++/CMake/Ninja, PowerShell 7 and Windows PowerShell 5.1, MSBuild, DevEco/Hvigor, HDC, xUnit, Pester, NuGet, SPDX, SHA-256.

---

## Fixed Contract

- Supported APIs: `13,14,15,16,17,18,19,20,21,22,23,24,26`.
- Unsupported API: `25`. Every resolver must reject it with an explicit message.
- ABI/RID mapping: `arm64-v8a -> linux-musl-arm64`; `x86_64 -> linux-musl-x64`.
- `buildApi` is the target SDK/HAP API, `runtimeBaselineApi` is the runtime binary API, and `deviceApi` is the API read from HDC. Persist all three values in public evidence.
- The API 13 runtime is an alias target for all supported APIs until a test proves a distinct runtime is required. The manifest, not path guessing, performs selection.
- Generated runtime payloads remain ignored by Git. The source, release metadata, SBOM, checksums, provenance, package recipes, and CI definitions are committed and pushed before packaging.
- The existing dirty runtime changes are release blocking. Commit `numasupport.cpp`, NativeAOT thunk sources, their tests, and the API catalog changes before generating a release. Do not package a `sourceDirty=true` binary.
- API 26 is preview/RC only while its installed SDK is Beta.

## Repository And File Map

### `D:\Engine\OHOS\runtime`

- Modify: `eng/openharmony/validate-sdk.ps1`
- Modify: `eng/openharmony/build-runtime.ps1`
- Modify: `eng/openharmony/OpenHarmonyBuild.psm1`
- Modify: `eng/openharmony/tests/validate-sdk.Tests.ps1`
- Modify: `eng/openharmony/tests/build-runtime.Tests.ps1`
- Modify: `eng/openharmony/tests/platform-config.Tests.ps1`
- Modify: `eng/openharmony/tests/nativeaot-thunks.Tests.ps1`
- Modify: `src/coreclr/gc/unix/numasupport.cpp`
- Modify: `src/coreclr/nativeaot/Runtime/Full/CMakeLists.txt`
- Modify: `src/coreclr/nativeaot/Runtime/arm64/ThunkPoolThunks.S`
- Modify: `src/coreclr/nativeaot/Runtime/amd64/ThunkPoolThunks.S`
- Create: `eng/openharmony/sdk-catalog.json`
- Create: `eng/openharmony/tests/sdk-catalog.Tests.ps1`
- Create: `eng/openharmony/run-runtime-matrix.ps1`

### `D:\Engine\OHOS\OpenHarmony.NDK.Bindings`

- Modify: `OpenHarmony.NDK.Bindings/Compatibility/ApiAvailability.cs`
- Modify: `tools/BindingGenerator/Program.cs`
- Modify: `tools/run-abi-matrix.ps1`
- Modify: `tests/OpenHarmony.NDK.Bindings.Tests/ApiAvailabilityTests.cs`
- Create: `sdk-manifests/harmonyos-api13.json` through `harmonyos-api24.json`, omitting 25.
- Create: `sdk-manifests/harmonyos-api26.json` only if the existing file cannot be extended without losing reproducibility.
- Create: `tests/OpenHarmony.NDK.Bindings.Tests/SdkCatalogTests.cs`

### `D:\Engine\OHOS\PublishAotCross`

- Modify: `package/Crosscompile.targets`
- Modify: `README.md`
- Modify: `test/PublishAotCross.Tests/PublishAotCross.Tests.csproj`
- Modify: `test/PublishAotCross.Tests/*Tests.cs`
- Create: `package/OpenHarmonySdkResolver/OpenHarmonySdkResolver.csproj`
- Create: `package/OpenHarmonySdkResolver/Program.cs`
- Create: `package/OpenHarmonySdkResolver/OpenHarmonySdkResolution.cs`

### `D:\Engine\OHOS\OpenHarmony.NET.Runtime`

- Modify: `runtime.targets`
- Modify: `runtime.linux-musl-arm64.microsoft.dotnet.ilcompiler/runtime.arm64.targets`
- Modify: `runtime.linux-musl-x64.microsoft.dotnet.ilcompiler/runtime.x64.targets`
- Modify: `tools/RuntimePackager/Program.cs`
- Modify: `schema/runtime-manifest.schema.json`
- Modify: `tools/verify-release.ps1`
- Modify: `tools/export-release-metadata.ps1`
- Modify: `tests/RuntimePackager.Tests/ManifestTests.cs`
- Create: `tools/RuntimePackager/RuntimeCompatibility.cs`
- Create: `tests/RuntimePackager.Tests/RuntimeCompatibilityTests.cs`
- Create: `buildTransitive/OpenHarmony.NET.Runtime.props`
- Create: `buildTransitive/OpenHarmony.NET.Runtime.targets`
- Create: `pack/OpenHarmony.NET.Runtime.NativeAot.arm64-v8a.nuspec`
- Create: `pack/OpenHarmony.NET.Runtime.NativeAot.x86_64.nuspec`
- Create: `release/10.0.10-ohos.2-preview.1/manifest.json`
- Create: `release/10.0.10-ohos.2-preview.1/sbom.spdx.json`
- Create: `release/10.0.10-ohos.2-preview.1/SHA256SUMS`

### `D:\Engine\OHOS\OpenHarmony.Blazor.Hybrid`

- Modify: `Src/Entry/Entry.csproj`
- Modify: `OHOS_Project/build-profile.json5`
- Modify: `tools/run-device-acceptance.ps1`
- Modify: `tools/run-device-acceptance.Tests.ps1`
- Modify: `README.md`
- Create: `tools/openharmony-api-matrix.json`
- Create: `tools/build-hap-matrix.ps1`
- Create: `tools/run-simulator-compatibility.ps1`
- Create: `tools/run-arm64-readiness.ps1`
- Create: `tools/SimulatorCompatibility.Tests.ps1`
- Create: `tests/XEngine.ConsumerFixture/XEngine.ConsumerFixture.csproj`
- Create: `tests/XEngine.ConsumerFixture/Program.cs`

## Task 1: Establish A Single API Catalog And Prove SDK Discovery

**Files:**
- Create: `runtime/eng/openharmony/sdk-catalog.json`
- Create: `runtime/eng/openharmony/tests/sdk-catalog.Tests.ps1`
- Modify: `runtime/eng/openharmony/validate-sdk.ps1`
- Modify: `runtime/eng/openharmony/tests/validate-sdk.Tests.ps1`

- [ ] **Step 1: Write failing catalog tests before changing the resolver.**

```powershell
$supported = 13..24 + 26
$catalog = Get-Content "$PSScriptRoot\..\sdk-catalog.json" -Raw | ConvertFrom-Json
$catalog.supportedApis | Should -Be $supported
$catalog.supportedApis | Should -Not -Contain 25
& "$PSScriptRoot\..\validate-sdk.ps1" -SdkRoot $TestDrive -ApiLevel 25 -Architecture x64 |
    Should -Throw '*API 25 is intentionally unsupported*'
```

- [ ] **Step 2: Run the new tests and verify the current hard-coded API15/18/20/23/26 resolver fails.**

Run:

```powershell
Invoke-Pester eng/openharmony/tests/sdk-catalog.Tests.ps1 -Output Detailed
```

Expected: FAIL because no catalog exists and API 13/14 are not accepted.

- [ ] **Step 3: Add an explicit catalog; do not infer SDK compatibility from emulator images.**

Create `sdk-catalog.json` with this semantic shape. Each entry is filled only from
the selected native SDK's `oh-uni-package.json` and has the SHA-256 of that file.

```json
{
  "schemaVersion": 1,
  "supportedApis": [13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 26],
  "excludedApis": { "25": "No supported OpenHarmony SDK or system image is available." },
  "packages": []
}
```

`-WriteCatalog` fills `packages` from actual native manifests before review.
Replace the existing `$apiFolders` table in `validate-sdk.ps1` with catalog lookup.
Resolve `$SdkRoot/$sdkFolderName/native`, require its manifest API/version/release
type/hash to match the catalog, and return `ManifestSha256` in the SDK object.
The error for a missing native package must name the API and expected folder; it
must not probe `C:\Users\Inxep\AppData\Local\Huawei\Sdk\system-image`.

- [ ] **Step 4: Add deterministic catalog generation and validate it against installed native SDKs.**

Add a `-WriteCatalog` mode to `validate-sdk.ps1` that scans only
`$SdkRoot/*/native/oh-uni-package.json`, rejects duplicate API manifests, sorts
by integer API, and writes ASCII JSON. Use it only to refresh a reviewable file;
normal builds read the checked-in catalog.

Run:

```powershell
.\eng\openharmony\validate-sdk.ps1 -SdkRoot $env:LOCALAPPDATA\OpenHarmony\Sdk -WriteCatalog
Invoke-Pester eng/openharmony/tests/sdk-catalog.Tests.ps1,eng/openharmony/tests/validate-sdk.Tests.ps1 -Output Detailed
```

Expected: every supported API resolves exactly one native SDK; API25 is rejected.
Do not continue until API13-24/26 native SDKs are discoverable. Current system
images prove emulator availability, not compile-SDK availability.

- [ ] **Step 5: Commit and push the catalog contract.**

```powershell
git -C D:\Engine\OHOS\runtime add eng/openharmony/sdk-catalog.json eng/openharmony/validate-sdk.ps1 eng/openharmony/tests/sdk-catalog.Tests.ps1 eng/openharmony/tests/validate-sdk.Tests.ps1
git -C D:\Engine\OHOS\runtime commit -m "build: catalog OpenHarmony API 13-24 and 26 SDKs"
git -C D:\Engine\OHOS\runtime push origin openharmony/10.0.10-api26
```

## Task 2: Commit The Existing API24 Crash Fixes With A Working Test Baseline

**Files:**
- Modify: the six existing dirty runtime source/test files listed in the file map.

- [ ] **Step 1: Preserve the red/green evidence for the two device crash causes.**

The NUMA test requires all Linux NUMA sections to exclude `TARGET_OPENHARMONY`.
The thunk test requires OpenHarmony to compile static thunk pools, reserve
`THUNKS_MAP_SIZE` data storage, and use the OpenHarmony arm64 address sequence.

```powershell
Invoke-Pester eng/openharmony/tests/nativeaot-thunks.Tests.ps1 -Output Detailed
```

Expected: 3 passed.

- [ ] **Step 2: Repair the legacy Pester suite before treating it as a release gate.**

Convert all remaining `Should Be`, `Should Match`, and `Should Not Match` uses in
`eng/openharmony/tests` to dashed Pester syntax. Move helper functions referenced
from `It` blocks into `BeforeAll`/`InModuleScope` so Pester 5 and 6 can discover
them. Pin the supported Pester version in `eng/openharmony/tests/README.md` and
make the CI invocation import that version explicitly.

Run:

```powershell
rg -n 'Should (Be|Match|Not)' eng/openharmony/tests
Invoke-Pester eng/openharmony/tests -Output Detailed -PassThru
```

Expected: the search has no results and all tests pass under the pinned Pester.

- [ ] **Step 3: Rebuild the existing API23 arm64 case from a clean source tree.**

```powershell
git -C D:\Engine\OHOS\runtime diff --check
D:\Engine\OHOS\runtime\eng\openharmony\build-runtime.ps1 -SdkRoot $env:LOCALAPPDATA\OpenHarmony\Sdk -ApiLevel 23 -Architecture arm64 -Configuration Release
```

Expected: zero build errors and generated provenance reports `sourceDirty=false`.

- [ ] **Step 4: Commit and push the crash fixes separately from catalog expansion.**

```powershell
git -C D:\Engine\OHOS\runtime add src/coreclr/gc/unix/numasupport.cpp src/coreclr/nativeaot/Runtime/Full/CMakeLists.txt src/coreclr/nativeaot/Runtime/arm64/ThunkPoolThunks.S src/coreclr/nativeaot/Runtime/amd64/ThunkPoolThunks.S eng/openharmony/tests/nativeaot-thunks.Tests.ps1 eng/openharmony/tests/platform-config.Tests.ps1 eng/openharmony/tests
git -C D:\Engine\OHOS\runtime commit -m "fix: support OpenHarmony API24 NativeAOT startup"
git -C D:\Engine\OHOS\runtime push origin openharmony/10.0.10-api26
```

Do not add `docs/superpowers/` from the runtime worktree unless it is deliberately
reviewed as runtime-owned documentation.

## Task 3: Produce Isolated Per-API Runtime Evidence And An API13 Baseline

**Files:**
- Modify: `runtime/eng/openharmony/build-runtime.ps1`
- Modify: `runtime/eng/openharmony/OpenHarmonyBuild.psm1`
- Create: `runtime/eng/openharmony/run-runtime-matrix.ps1`
- Modify: `runtime/eng/openharmony/tests/build-runtime.Tests.ps1`

- [ ] **Step 1: Write failing tests for API-specific artifact roots.**

```powershell
$invocation = Get-OpenHarmonyBuildInvocation -ApiLevel 14 -Architecture x64 -Configuration Release
$invocation.ArtifactsRoot | Should -Match 'artifacts\\openharmony\\api14\\x64\\Release'
$invocation.ProvenancePath | Should -Match 'api14.*runtime-build-provenance.json'
```

- [ ] **Step 2: Change the build entry point so one API cannot overwrite another.**

Add `-ArtifactsRoot` to `build-runtime.ps1`, defaulting to:

```text
artifacts/openharmony/api13/x64/Release
```

Pass the root to the native/runtime build through its supported artifacts option,
then write provenance only below that root. Include `buildApi`, `sdkFolder`,
`sdkPackageVersion`, `sdkManifestSha256`, `runtimeBaselineApi`, `sourceCommit`,
and `sourceDirty`.

- [ ] **Step 3: Implement a matrix runner with stop-on-first-failure behavior.**

`run-runtime-matrix.ps1` accepts `-Apis`, `-Architectures`, and `-Configuration`.
Its defaults are exactly the supported APIs and `arm64,x64`; it rejects API25
before calling `build-runtime.ps1`. It emits one JSON summary per API/ABI with
the build exit code, ELF triple, unresolved symbols, and provenance hash.

- [ ] **Step 4: Run the build matrix in two phases.**

First run `-ConfigureOnly` for all 26 API/ABI compile pairs. Then build API13 for
both ABIs and all x64 APIs. Build all arm64 APIs as readiness work.

```powershell
.\eng\openharmony\run-runtime-matrix.ps1 -SdkRoot $env:LOCALAPPDATA\OpenHarmony\Sdk -Apis 13..24,26 -Architectures arm64,x64 -ConfigureOnly
.\eng\openharmony\run-runtime-matrix.ps1 -SdkRoot $env:LOCALAPPDATA\OpenHarmony\Sdk -Apis 13..24,26 -Architectures x64
.\eng\openharmony\run-runtime-matrix.ps1 -SdkRoot $env:LOCALAPPDATA\OpenHarmony\Sdk -Apis 13..24,26 -Architectures arm64
```

Expected: 26 configure summaries, 13 x64 build summaries, and 13 arm64 readiness
summaries, each with clean source provenance.

- [ ] **Step 5: Commit and push.**

```powershell
git -C D:\Engine\OHOS\runtime add eng/openharmony/build-runtime.ps1 eng/openharmony/OpenHarmonyBuild.psm1 eng/openharmony/run-runtime-matrix.ps1 eng/openharmony/tests/build-runtime.Tests.ps1
git -C D:\Engine\OHOS\runtime commit -m "build: isolate OpenHarmony runtime API matrix artifacts"
git -C D:\Engine\OHOS\runtime push origin openharmony/10.0.10-api26
```

## Task 4: Extend Binding SDK Metadata And Availability To The Same API Set

**Files:**
- Modify/create the binding files in the repository map.

- [ ] **Step 1: Add failing availability tests.**

```csharp
[Theory]
[InlineData(13)] [InlineData(14)] [InlineData(24)] [InlineData(26)]
public void SupportedApis_include_each_release_target(int api) =>
    Assert.True(ApiAvailability.IsSupported(api));

[Fact]
public void Api25_is_explicitly_rejected() =>
    Assert.False(ApiAvailability.IsSupported(25));
```

- [ ] **Step 2: Add one checked-in native SDK manifest per supported API.**

Each JSON document records API, folder name, native manifest SHA-256, package
version, release type, sysroot hash, toolchain hash, and header inventory hash.
Generate it from the exact SDK consumed by Task 1. Never derive it from a system
image's `sdk-pkg.json`.

- [ ] **Step 3: Replace all five-API constants with the ordered supported set.**

`ApiAvailability.SupportedApis` and BindingGenerator's `verify-sdk` usage text
must contain `13..24,26`. API 25 errors use the sentence `API 25 is intentionally
unsupported because no compatible SDK/image is available.`

- [ ] **Step 4: Run binding generation and ABI compilation for every supported API/ABI.**

```powershell
dotnet test D:\Engine\OHOS\OpenHarmony.NDK.Bindings\OpenHarmony.NDK.Bindings.sln
D:\Engine\OHOS\OpenHarmony.NDK.Bindings\tools\run-abi-matrix.ps1 -Apis 13..24,26 -Abis arm64-v8a,x86_64
```

Expected: generated source is deterministic, API25 is absent, and all native ABI
probe objects compile. x86 execution happens later in the simulator task.

- [ ] **Step 5: Commit and push.**

```powershell
git -C D:\Engine\OHOS\OpenHarmony.NDK.Bindings add sdk-manifests OpenHarmony.NDK.Bindings/Compatibility/ApiAvailability.cs tools/BindingGenerator tests tools/run-abi-matrix.ps1
git -C D:\Engine\OHOS\OpenHarmony.NDK.Bindings commit -m "feat: support OpenHarmony API 13-24 and 26 bindings"
git -C D:\Engine\OHOS\OpenHarmony.NDK.Bindings push origin openharmony/api26-bindings
```

## Task 5: Make PublishAotCross Resolve Real SDK Packages Instead Of Folder Guesses

**Files:**
- Create/modify the PublishAotCross files in the repository map.

- [ ] **Step 1: Write resolver tests using temporary SDK folder layouts.**

Create test folders named `5.0.1`, `5.0.2`, and `26.0.0`, each containing a
minimal `native/oh-uni-package.json`. Verify resolution is based on the manifest
API, not folder name; verify duplicate API manifests and API25 cause failures.

```csharp
Assert.Equal("5.0.2", ResolveSdk(root, 14).FolderName);
Assert.Throws<InvalidOperationException>(() => ResolveSdk(root, 25));
```

- [ ] **Step 2: Implement `OpenHarmonySdkResolver`.**

The resolver scans only `$OpenHarmonySdkRoot/*/native/oh-uni-package.json`,
selects exactly one manifest with matching `apiVersion`, validates `sysroot`,
`llvm/bin/clang(.exe)`, `llvm/bin/ld.lld(.exe)`, and
`build/cmake/ohos.toolchain.cmake`, then writes an MSBuild props file containing
`OpenHarmonySdkFolder`, `OpenHarmonyNativeRoot`, and the SHA-256 calculated from
the selected manifest. Tests read that props file and compare every property to
the temporary SDK fixture that produced it.

- [ ] **Step 3: Call the resolver before `SetupOSSpecificProps`.**

Replace `Crosscompile.targets`' current `OpenHarmonySdkFolder` API number mapping
with an `Exec` call to the resolver and `Import` the generated props file. Update
the validator's allowed set to the 13 supported APIs and retain explicit ABI
validation. The target fails before NativeAOT setup when resolution fails.

- [ ] **Step 4: Verify API13/API14/x64 and API13/API14/arm64 property evaluation.**

```powershell
dotnet test D:\Engine\OHOS\PublishAotCross\PublishAotCross.sln
dotnet msbuild D:\Engine\OHOS\OpenHarmony.Blazor.Hybrid\Src\Entry\Entry.csproj /t:PrepareForBuild /p:OpenHarmonyTarget=true /p:OpenHarmonyApiLevel=13 /p:OpenHarmonyAbi=x86_64 /p:OpenHarmonySdkRoot=$env:LOCALAPPDATA\OpenHarmony\Sdk
```

Expected: the generated props references a verified API13 native SDK, never an
emulator system image.

- [ ] **Step 5: Commit and push.**

```powershell
git -C D:\Engine\OHOS\PublishAotCross add package README.md test
git -C D:\Engine\OHOS\PublishAotCross commit -m "feat: resolve OpenHarmony API 13-24 and 26 SDKs"
git -C D:\Engine\OHOS\PublishAotCross push origin openharmony/dotnet10-api26
```

## Task 6: Package API13 Baseline Runtimes As Immutable Third-Party Assets

**Files:**
- Create/modify the OpenHarmony.NET.Runtime files in the repository map.

- [ ] **Step 1: Write failing manifest v2 tests.**

```csharp
Assert.Equal(13, manifest.RuntimeBaselineApi);
Assert.Equal(new[] { 13,14,15,16,17,18,19,20,21,22,23,24,26 }, manifest.SupportedApis);
Assert.Equal("alias", manifest.Resolve(14, "x86_64").CompatibilityKind);
Assert.Throws<ArgumentOutOfRangeException>(() => manifest.Resolve(25, "x86_64"));
```

- [ ] **Step 2: Introduce a versioned compatibility manifest.**

Set `schemaVersion` to 2. Add top-level `runtimeBaselineApi`, `supportedApis`,
and per-entry `buildApi`, `runtimeApi`, `compatibilityKind`, `provenanceSha256`,
and `sourceDirty`. Generate one entry for every supported API and ABI. The first
release creates 26 alias entries pointing to the two API13 payload roots. A
distinct entry is legal only when `runtimeApi == buildApi` and it has a separate
file list and provenance.

- [ ] **Step 3: Refuse dirty or incomplete package inputs.**

`RuntimePackager` must read per-API provenance and throw when `sourceDirty` is
true, when `buildApi` is not supported, or when the build's SDK manifest hash does
not match catalog metadata. Delete/recreate only the version being built and never
mutate a previous version.

- [ ] **Step 4: Build NuGet packages with `buildTransitive` selection.**

The arm64 and x64 packages contain the selected `runtime-pack`, `manifest.json`,
and targets. On `PrepareForBuild`, targets load/validate the manifest entry for
`OpenHarmonyApiLevel` and ABI. They error if the package's manifest lacks the API
or contains a dirty provenance. They must not fall back to the old
`runtime.linux-musl-*.9.0.0` layout when `OpenHarmonyTarget=true`.

- [ ] **Step 5: Package from clean runtime commits and verify all artifacts.**

```powershell
dotnet test D:\Engine\OHOS\OpenHarmony.NET.Runtime\OpenHarmony.NET.Runtime.sln
$runtimeCommit = git -C D:\Engine\OHOS\runtime rev-parse HEAD
$bindingsCommit = git -C D:\Engine\OHOS\OpenHarmony.NDK.Bindings rev-parse HEAD
dotnet run --project D:\Engine\OHOS\OpenHarmony.NET.Runtime\tools\RuntimePackager\RuntimePackager.csproj -- --source-root D:\Engine\OHOS\runtime\artifacts\openharmony --output-root D:\Engine\OHOS\OpenHarmony.NET.Runtime --version 10.0.10-ohos.2-preview.1 --runtime-commit $runtimeCommit --bindings-commit $bindingsCommit --api-levels 13,14,15,16,17,18,19,20,21,22,23,24,26 --architectures arm64,x64
D:\Engine\OHOS\OpenHarmony.NET.Runtime\tools\verify-release.ps1 -MetadataRoot D:\Engine\OHOS\OpenHarmony.NET.Runtime\release\10.0.10-ohos.2-preview.1 -GeneratedReleaseRoot D:\Engine\OHOS\OpenHarmony.NET.Runtime\releases\10.0.10-ohos.2-preview.1 -Channel preview -Api26ReleaseType Beta
```

Expected: no dirty provenance, two payload roots, 26 explicit mappings, packages,
manifest, SBOM, and checksums with matching SHA-256 values.

- [ ] **Step 6: Commit metadata and package recipes, publish payloads as CI/release assets.**

```powershell
git -C D:\Engine\OHOS\OpenHarmony.NET.Runtime add runtime.targets runtime.linux-musl-arm64.microsoft.dotnet.ilcompiler runtime.linux-musl-x64.microsoft.dotnet.ilcompiler tools schema tests buildTransitive pack release/10.0.10-ohos.2-preview.1
git -C D:\Engine\OHOS\OpenHarmony.NET.Runtime commit -m "feat: package API13 baseline OpenHarmony NativeAOT runtime"
git -C D:\Engine\OHOS\OpenHarmony.NET.Runtime push origin openharmony/dotnet10-api26
```

Do not `git add releases/`; upload its NuGet packages and archive as immutable
release assets tied to this commit.

## Task 7: Build All API-Specific HAPs And Embed Complete Evidence Metadata

**Files:**
- Create/modify the Blazor Hybrid files in the repository map.

- [ ] **Step 1: Write failing tests for the API matrix and public evidence fields.**

```powershell
$matrix = Get-Content .\tools\openharmony-api-matrix.json -Raw | ConvertFrom-Json
$matrix.supportedApis | Should -Be @(13..24 + 26)
$matrix.supportedApis | Should -Not -Contain 25
$evidence.buildApi | Should -Be 14
$evidence.runtimeBaselineApi | Should -Be 13
$evidence.deviceApi | Should -Be 26
```

- [ ] **Step 2: Add the checked-in HAP API matrix.**

Each entry contains `api`, `sdkFolder`, `compatibleSdkVersion`, and the exact
DevEco product name. Include API13 through API24 and API26. Omit API25. Use
product-specific `compatibleSdkVersion`; do not retain the current universal
`5.0.3(15)` value when building an API13 or API14 HAP.

- [ ] **Step 3: Implement `build-hap-matrix.ps1`.**

For each matrix entry and ABI, it performs: clean publish with the released
runtime package, ELF/target-triple/import verification, Hvigor signed HAP build,
and an archive SHA-256 check that confirms the packaged `Entry.so` equals the
stripped library. Output layout is:

```text
artifacts/hap-matrix/api13/x86_64/entry-default-signed.hap
artifacts/hap-matrix/api13/x86_64/build-metadata.json
```

The metadata records all four repository commits plus the resolved runtime manifest
entry and its `runtimeBaselineApi`.

- [ ] **Step 4: Make device acceptance compatibility-aware.**

Rename the old ambiguous `ApiLevel` evidence semantics to `buildApi`, preserve
`deviceApi`, add `runtimeBaselineApi`, and make the HDC script accept an optional
`-ExpectedRuntimeBaselineApi`. It must still independently verify signer/profile,
HAP snapshot, semantic HDC output, launched PID, and smoke record.

- [ ] **Step 5: Build the full arm64 and x64 HAP readiness matrix.**

```powershell
.\tools\build-hap-matrix.ps1 -Apis 13..24,26 -Abis arm64-v8a,x86_64 -RuntimeVersion 10.0.10-ohos.2-preview.1
```

Expected: 26 signed HAPs, each carrying a hash-matched `Entry.so`, and no runtime
payload read from an ignored local staging directory.

- [ ] **Step 6: Commit and push.**

```powershell
git -C D:\Engine\OHOS\OpenHarmony.Blazor.Hybrid add Src/Entry OHOS_Project tools README.md tests/XEngine.ConsumerFixture
git -C D:\Engine\OHOS\OpenHarmony.Blazor.Hybrid commit -m "feat: build OpenHarmony API13-24 and 26 compatibility HAPs"
git -C D:\Engine\OHOS\OpenHarmony.Blazor.Hybrid push origin openharmony/dotnet10-api26-sample
```

Exclude crash dumps and generated HAPs from the commit.

## Task 8: Complete x86_64 Emulator Compatibility Acceptance

**Files:**
- Create: `OpenHarmony.Blazor.Hybrid/tools/run-simulator-compatibility.ps1`
- Create: `OpenHarmony.Blazor.Hybrid/tools/SimulatorCompatibility.Tests.ps1`
- Modify: `OpenHarmony.Blazor.Hybrid/tools/run-device-acceptance.ps1`

- [ ] **Step 1: Write matrix-selection tests.**

```powershell
$pairs = Get-CompatibilityPairs -Apis @(13,14,26)
$pairs | Should -Contain ([pscustomobject]@{ BuildApi = 13; DeviceApi = 26 })
$pairs | Should -Not -Contain ([pscustomobject]@{ BuildApi = 26; DeviceApi = 13 })
$pairs | Where-Object { $_.BuildApi -eq 25 -or $_.DeviceApi -eq 25 } | Should -BeNullOrEmpty
```

- [ ] **Step 2: Implement HDC target discovery and emulator lifecycle checks.**

Map each HDC target to `deviceApi` and x86_64 ABI using `param get`; reject USB
devices, offline targets, duplicate device APIs, or a target whose reported API
does not match the assigned matrix row. Start missing virtual devices through the
DevEco emulator configuration, then poll HDC until the API and ABI are correct.

- [ ] **Step 3: Execute the lower-triangular 91-case matrix.**

For each `buildApi <= deviceApi` pair from the supported set, install the x86_64
HAP, cold launch, wait for the PID-bound smoke record, verify UI home content,
navigate to Counter, and verify `0 -> 1`. Reinstall before each pair. Persist a
single normalized public record per pair and raw HDC/HiLog in controlled local
private evidence.

```powershell
$runId = 'api13-api26-x64-' + (Get-Date -Format yyyyMMddTHHmmssZ)
.\tools\run-simulator-compatibility.ps1 -Apis 13..24,26 -Abi x86_64 -EvidenceRunId $runId
```

Expected: 91 `PASS` public evidence records. The API26 row contains all 13 HAP
build APIs, satisfying the high-version compatibility requirement; API13 proves
the lowest HAP can self-host.

- [ ] **Step 4: Rerun the public test suite and publish sanitized evidence.**

```powershell
Invoke-Pester .\tools\run-device-acceptance.Tests.ps1, .\tools\SimulatorCompatibility.Tests.ps1 -Output Detailed
```

Commit only normalized JSON summaries, aggregate hash indexes, and screenshots
without device identifiers. HAPs, profiles, raw HiLog, certificates, and raw HDC
output stay out of Git.

## Task 9: Prove XEngine-Style Clean Consumption

**Files:**
- Create: `OpenHarmony.Blazor.Hybrid/tests/XEngine.ConsumerFixture/*`
- Modify: `OpenHarmony.NET.Runtime/README.md`
- Modify: `OpenHarmony.NET.Runtime/release/README.md`

- [ ] **Step 1: Create the consumer fixture with no project references to runtime source.**

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <RuntimeIdentifier>linux-musl-x64</RuntimeIdentifier>
    <PublishAot>true</PublishAot>
    <OpenHarmonyTarget>true</OpenHarmonyTarget>
    <OpenHarmonyApiLevel>13</OpenHarmonyApiLevel>
    <OpenHarmonyAbi>x86_64</OpenHarmonyAbi>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="OpenHarmony.NET.Runtime.NativeAot.x86_64" Version="10.0.10-ohos.2-preview.1" />
    <PackageReference Include="OpenHarmony.NET.PublishAotCross" Version="42.42.42-dev" />
  </ItemGroup>
</Project>
```

- [ ] **Step 2: Add tests that reject local source/artifact leaks.**

The fixture restore uses a temporary NuGet source containing only released package
assets. Its binlog and generated props must not contain `D:\Engine\OHOS\runtime`,
`OpenHarmony.NET.Runtime\releases`, or any project reference to runtime source.

- [ ] **Step 3: Publish API13 and API26 for x86_64, then arm64.**

```powershell
$packageFeed = (Resolve-Path .\artifacts\nuget-feed).Path
dotnet restore .\tests\XEngine.ConsumerFixture\XEngine.ConsumerFixture.csproj --source $packageFeed
dotnet publish .\tests\XEngine.ConsumerFixture\XEngine.ConsumerFixture.csproj -p:OpenHarmonyApiLevel=13 -p:OpenHarmonyAbi=x86_64
dotnet publish .\tests\XEngine.ConsumerFixture\XEngine.ConsumerFixture.csproj -p:OpenHarmonyApiLevel=26 -p:OpenHarmonyAbi=x86_64
dotnet publish .\tests\XEngine.ConsumerFixture\XEngine.ConsumerFixture.csproj -p:OpenHarmonyApiLevel=13 -p:OpenHarmonyAbi=arm64-v8a
dotnet publish .\tests\XEngine.ConsumerFixture\XEngine.ConsumerFixture.csproj -p:OpenHarmonyApiLevel=26 -p:OpenHarmonyAbi=arm64-v8a
```

Expected: all four NativeAOT publishes resolve immutable packages and emit the
correct OHOS ELF target triples.

## Task 10: Hold And Execute arm64 API24 Device Acceptance

**Files:**
- Create: `OpenHarmony.Blazor.Hybrid/tools/run-arm64-readiness.ps1`
- Modify: `OpenHarmony.Blazor.Hybrid/tools/run-device-acceptance.ps1`

- [ ] **Step 1: Implement readiness without a device.**

`run-arm64-readiness.ps1` verifies all 13 arm64 HAP hashes, signature policy,
manifest entry/provenance cleanliness, ELF ABI, absence of forbidden NUMA imports,
and static thunk layout. It writes `status: READY_FOR_DEVICE`, never `PASS`.

- [ ] **Step 2: Trigger only when a connected arm64 HDC target reports API24.**

```powershell
$arm64Target = (& 'C:\Program Files\Huawei\DevEco Studio\sdk\default\openharmony\toolchains\hdc.exe' list targets | Select-String 'USB\s+Connected' | ForEach-Object { ($_ -split '\s+')[0] } | Select-Object -First 1)
if ([string]::IsNullOrWhiteSpace($arm64Target)) { throw 'No connected arm64 USB HDC target is available.' }
.\tools\run-device-acceptance.ps1 -Abi arm64-v8a -HapPath .\artifacts\hap-matrix\api13\arm64-v8a\entry-default-signed.hap -ApiLevel 13 -DeviceApiLevel 24 -ExpectedRuntimeBaselineApi 13 -Target $arm64Target -EvidenceRunId api13-on-api24-arm64-$(Get-Date -Format yyyyMMddTHHmmssZ)
.\tools\run-device-acceptance.ps1 -Abi arm64-v8a -HapPath .\artifacts\hap-matrix\api14\arm64-v8a\entry-default-signed.hap -ApiLevel 14 -DeviceApiLevel 24 -ExpectedRuntimeBaselineApi 13 -Target $arm64Target -EvidenceRunId api14-on-api24-arm64-$(Get-Date -Format yyyyMMddTHHmmssZ)
```

Expected: both HAPs install, cold-start, pass smoke and Counter interaction with
no `cppcrash`. These two cases are the hard downward-compatibility release gate.

- [ ] **Step 3: Complete the remaining device-valid rows.**

Run build APIs `15..24` on API24, preserving one normalized evidence file per
pair. API26 is not installed on API24 because a higher target API is outside the
OS compatibility direction.

## Task 11: Publish, Verify, And Record Release State

**Files:**
- Modify: CI workflow files in each owning repository.
- Modify: release notes in `OpenHarmony.NET.Runtime` and `OpenHarmony.Blazor.Hybrid`.

- [ ] **Step 1: Add CI tiers.**

| Tier | Trigger | Required work |
| --- | --- | --- |
| PR | every source change | catalog validation, source tests, API13/API26 x64 HAP smoke, package consumer fixture. |
| Nightly | scheduled/self-hosted | all 26 runtime builds, all 26 HAP builds, 91 x86_64 compatibility cases. |
| Device-ready | manual when phone connected | arm64 readiness plus API13/14 on API24 first, then API15-24. |
| Release | tagged preview/RC | clean provenance, all nightly evidence, package/SBOM/checksum verification, XEngine fixture, and current device evidence. |

- [ ] **Step 2: Enforce commit and provenance linkage.**

Every evidence aggregate includes runtime, bindings, PublishAotCross, runtime
package, and sample commits; it also contains HAP SHA-256, manifest SHA-256,
`buildApi`, `runtimeBaselineApi`, `deviceApi`, ABI, and test result. CI fails if
any value is `unknown`, dirty, missing, or points at an ignored local artifact.

- [ ] **Step 3: Execute release verification before publishing.**

```powershell
git -C D:\Engine\OHOS\runtime status --porcelain
git -C D:\Engine\OHOS\OpenHarmony.NDK.Bindings status --porcelain
git -C D:\Engine\OHOS\PublishAotCross status --porcelain
git -C D:\Engine\OHOS\OpenHarmony.NET.Runtime status --porcelain
git -C D:\Engine\OHOS\OpenHarmony.Blazor.Hybrid status --porcelain
D:\Engine\OHOS\OpenHarmony.NET.Runtime\tools\verify-release.ps1 -MetadataRoot D:\Engine\OHOS\OpenHarmony.NET.Runtime\release\10.0.10-ohos.2-preview.1 -GeneratedReleaseRoot D:\Engine\OHOS\OpenHarmony.NET.Runtime\releases\10.0.10-ohos.2-preview.1 -Channel preview -Api26ReleaseType Beta
```

Expected: every source worktree is clean apart from intentionally ignored outputs,
release metadata matches assets, and API25 is absent from code, manifest, and
evidence matrices.

## Final Acceptance Checklist

- [ ] Native SDK manifests for API13-24/26 are present, hashed, and verified; API25 is rejected.
- [ ] Runtime crash fixes are committed, pushed, cleanly rebuilt, and provenance no longer reports `sourceDirty=true`.
- [ ] All 26 runtime ABI/API builds and 26 signed HAP builds succeed.
- [ ] The 91-case x86_64 simulator matrix passes and API26 runs every supported target HAP.
- [ ] The clean XEngine-style consumer restores only released packages and publishes API13/API26 for both ABIs.
- [ ] arm64 readiness passes before hardware is connected.
- [ ] Once API24 arm64 is connected, API13 and API14 HAPs pass cold start, smoke, and Counter interaction; API15-24 then pass.
- [ ] Release metadata, SBOM, checksums, package assets, normalized evidence, and every source commit are immutable and mutually linked.
