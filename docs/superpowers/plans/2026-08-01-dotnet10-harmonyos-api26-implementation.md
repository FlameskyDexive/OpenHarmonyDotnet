# .NET 10 HarmonyOS API 26 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build, package, and verify a reproducible .NET 10 NativeAOT runtime and complete generated HarmonyOS NDK bindings for API15/API18/API20/API23/API26 on arm64-v8a devices and x86_64 emulators.

**Architecture:** Keep `runtime-origin` as an immutable upstream mirror at .NET `v10.0.10`, implement the OHOS platform port in `runtime`, generate NDK bindings from versioned SDK manifests, and publish traceable runtime artifacts consumed through `PublishAotCross`. Stock .NET restore RIDs remain `linux-musl-arm64` and `linux-musl-x64`; explicit OpenHarmony properties switch the compiler, sysroot, target triple, link inputs, and HAP staging.

**Tech Stack:** .NET SDK 10.0.301, dotnet/runtime 10.0.10, C# 13, MSBuild, NativeAOT, CMake/Ninja, HarmonyOS Clang/LLD 15.0.4, ClangSharp generator, xUnit, native C/C++ ABI probes, HDC, DevEco/Hvigor.

---

## Execution Contract

Each task is an independently testable feature. Before moving to the next task:

1. Run the task-specific focused tests.
2. Run the affected repository's full available test/build command.
3. Inspect `git diff --check` and `git status --short`.
4. Commit only the files belonging to that feature.
5. Push the feature branch immediately.
6. Record the commit SHA and verification output in this plan's execution log.

Branches:

| Repository | Branch |
| --- | --- |
| `runtime-origin` | no branch changes; read-only tag `v10.0.10` |
| `runtime` | `openharmony/10.0.10-api26` |
| `OpenHarmony.NDK.Bindings` | `openharmony/api26-bindings` |
| `OpenHarmony.NET.Runtime` | `openharmony/dotnet10-api26` |
| `PublishAotCross` | `openharmony/dotnet10-api26` |
| `OpenHarmony.Blazor.Hybrid` | `openharmony/dotnet10-api26-sample` |

The current checkouts are clean dedicated workspace copies. Create/switch feature branches in place and never implement on `main` or `oh_v9.0.2`.

## File Ownership Map

### `runtime`

- `eng/RuntimeIdentifier.props`: MSBuild platform and portable RID calculation.
- `eng/build.sh`, `eng/build.ps1`, `eng/native/gen-buildsys.sh`: OS selection and OHOS toolchain handoff.
- `eng/native/configureplatform.cmake`, `eng/native/configurecompiler.cmake`: target OS/architecture macros and compiler behavior.
- `eng/native/openharmony.cmake`: focused adapter from SDK root/API/ABI to the official OHOS toolchain.
- `eng/openharmony/validate-sdk.ps1`: deterministic SDK/toolchain preflight.
- `eng/openharmony/build-runtime.ps1`: Windows-hosted arm64/x64 build entry point.
- `src/coreclr/nativeaot/Runtime/unix/PalUnix.cpp`: OHOS virtual memory and instruction-cache PAL.
- `src/coreclr/nativeaot/Runtime/ThunksMapping.cpp`: current .NET10 `HRESULT + out` thunk mapping.
- GC, NUMA, CPU and ICU files: only change when a focused configure/build/runtime test proves the need.

### `OpenHarmony.NDK.Bindings`

- `sdk-manifests/*.json`: exact SDK API/version/release/hash metadata, without SDK headers.
- `tools/BindingGenerator`: SDK discovery, header inventory/diff, Clang response generation, deterministic post-processing.
- `generator-configs/*.json`: per-kit headers, libraries, namespace, symbol filters and availability policy.
- `OpenHarmony.NDK.Bindings/Native.Generated`: generated declarations only.
- `OpenHarmony.NDK.Bindings/Native.Manual`: ownership wrappers, variadic shims and callback lifetime helpers.
- `OpenHarmony.NDK.Bindings/Compatibility`: API availability gates and compatibility surfaces.
- `tests/*`: generator, ABI, symbol, ownership and NativeAOT smoke tests.

### Packaging repositories

- `OpenHarmony.NET.Runtime/tools`: validate and assemble runtime artifacts, manifest, checksums and SBOM.
- `OpenHarmony.NET.Runtime/runtime.targets`: resolve the API15 baseline or explicit split variant.
- `PublishAotCross/package/*.targets`: validate OpenHarmony properties and pass OHOS compiler/linker settings to NativeAOT.
- `OpenHarmony.Blazor.Hybrid`: net10.0 consumer and HAP staging only; it remains an archived sample.

## Task 1: Freeze SDK and Source Baselines

**Files:**
- Create: `OpenHarmony.NDK.Bindings/sdk-manifests/harmonyos-api15.json`
- Create: `OpenHarmony.NDK.Bindings/sdk-manifests/harmonyos-api18.json`
- Create: `OpenHarmony.NDK.Bindings/sdk-manifests/harmonyos-api20.json`
- Create: `OpenHarmony.NDK.Bindings/sdk-manifests/harmonyos-api23.json`
- Create: `OpenHarmony.NDK.Bindings/sdk-manifests/harmonyos-api26.json`
- Create: `OpenHarmony.NDK.Bindings/tools/BindingGenerator/BindingGenerator.csproj`
- Create: `OpenHarmony.NDK.Bindings/tools/BindingGenerator/Sdk/SdkManifest.cs`
- Create: `OpenHarmony.NDK.Bindings/tools/BindingGenerator/Sdk/SdkLocator.cs`
- Create: `OpenHarmony.NDK.Bindings/tests/BindingGenerator.Tests/BindingGenerator.Tests.csproj`
- Create: `OpenHarmony.NDK.Bindings/tests/BindingGenerator.Tests/SdkLocatorTests.cs`
- Modify: `OpenHarmony.NDK.Bindings/OpenHarmony.NDK.Bindings.sln`

- [x] **Step 1: Create all feature branches from their approved baselines**

```powershell
git -C D:\Engine\OHOS\runtime fetch D:\Engine\OHOS\runtime-origin refs/tags/v10.0.10:refs/tags/v10.0.10
git -C D:\Engine\OHOS\runtime switch -c openharmony/10.0.10-api26 v10.0.10
git -C D:\Engine\OHOS\OpenHarmony.NDK.Bindings switch -c openharmony/api26-bindings
git -C D:\Engine\OHOS\OpenHarmony.NET.Runtime switch -c openharmony/dotnet10-api26
git -C D:\Engine\OHOS\PublishAotCross switch -c openharmony/dotnet10-api26
git -C D:\Engine\OHOS\OpenHarmony.Blazor.Hybrid switch -c openharmony/dotnet10-api26-sample
```

Expected: every mutable repository is on the named feature branch and clean.

- [x] **Step 2: Write failing SDK locator tests**

```csharp
[Theory]
[InlineData(15, "15", "5.0.3.135", "Release")]
[InlineData(18, "18", "5.1.0.107", "Release")]
[InlineData(20, "20", "6.0.0.47", "Release")]
[InlineData(23, "23", "6.1.0.32", "Release")]
[InlineData(26, "26.0.0", "26.0.0.25", "Beta")]
public void ResolveNativeSdk_reads_expected_package(int api, string folder, string version, string releaseType)
{
    NativeSdk sdk = SdkLocator.Resolve(_sdkRoot, api);
    Assert.Equal(folder, sdk.FolderName);
    Assert.Equal(version, sdk.PackageVersion);
    Assert.Equal(releaseType, sdk.ReleaseType);
    Assert.True(File.Exists(sdk.ClangPath));
    Assert.True(Directory.Exists(sdk.SysrootPath));
}
```

- [x] **Step 3: Run the test and verify RED**

```powershell
dotnet test .\tests\BindingGenerator.Tests\BindingGenerator.Tests.csproj --filter SdkLocatorTests
```

Expected: compilation fails because `SdkLocator` and `NativeSdk` do not exist.

- [x] **Step 4: Implement immutable manifest and locator types**

```csharp
internal sealed record SdkManifest(
    int ApiLevel,
    string HarmonyVersion,
    string FolderName,
    string PackageVersion,
    string ReleaseType,
    string PackageManifestSha256);

internal sealed record NativeSdk(
    SdkManifest Manifest,
    string RootPath,
    string ClangPath,
    string SysrootPath,
    string ToolchainFile);
```

`SdkLocator.Resolve` must read the SDK's own `native/oh-uni-package.json`, compare API/version/release type and SHA256 with the repository manifest, and reject missing or mismatched SDKs with a path-specific exception.

- [x] **Step 5: Add exact manifests**

Use these verified package-manifest SHA256 values:

```text
API15 0E0DB0B79DF8A26E18B7BD17FCCED06242D66C8315822F4037A357BC211CECC8
API18 16CAC01A0F3829A89353E7117E823DA2A5D4F3BE1E6C3250024409F39F85F987
API20 E7D4E0F7970EC5D8430F2935DC22B31EFFE06D9E8C725A16FF0706F8C60EC22C
API23 475FA68431FCEA117512CCEA5BF303D0FA6BD9A2C2E4C6DCBE6567FD1CED3B44
API26 EE77347D990B6F99C07777993FB372E5FB55AA08E76A4C82E3253F8F9E094B16
```

- [x] **Step 6: Verify GREEN and real SDK discovery**

```powershell
dotnet test .\tests\BindingGenerator.Tests\BindingGenerator.Tests.csproj
dotnet run --project .\tools\BindingGenerator -- verify-sdk --sdk-root C:\Users\Inxep\AppData\Local\OpenHarmony\Sdk --apis 15,18,20,23,26
```

Expected: all tests pass and five SDK rows report matching API, package version, release type, sysroot and toolchain.

- [x] **Step 7: Commit and push**

```powershell
git add sdk-manifests tools tests OpenHarmony.NDK.Bindings.sln
git commit -m "build: freeze HarmonyOS SDK baselines"
git push -u origin openharmony/api26-bindings
```

## Task 2: Establish the .NET 10 Runtime Platform Skeleton

**Files:**
- Create: `runtime/eng/openharmony/validate-sdk.ps1`
- Create: `runtime/eng/openharmony/tests/validate-sdk.Tests.ps1`
- Create: `runtime/eng/openharmony/tests/RuntimeIdentifier.proj`
- Create: `runtime/eng/openharmony/tests/run-toolchain-matrix.ps1`
- Create: `runtime/eng/native/openharmony.cmake`
- Modify: `runtime/eng/OSArch.props`
- Modify: `runtime/eng/RuntimeIdentifier.props`
- Modify: `runtime/eng/build.ps1`
- Modify: `runtime/eng/build.sh`
- Modify: `runtime/eng/native/build-commons.sh`
- Modify: `runtime/eng/native/gen-buildsys.cmd`
- Modify: `runtime/eng/native/gen-buildsys.sh`
- Modify: `runtime/eng/native/configureplatform.cmake`
- Modify: `runtime/eng/native/configurecompiler.cmake`
- Modify: `runtime/eng/Subsets.props`

- [x] **Step 1: Prove the branch baseline**

```powershell
git rev-parse HEAD
git describe --tags --exact-match HEAD
git diff --quiet v10.0.10
```

Expected: `8f030f80c0dd2722eb2f618984e9db6784765963`, tag `v10.0.10`, no diff.

- [x] **Step 2: Write failing Pester preflight tests**

Tests must require:

```powershell
$result.TargetTriple | Should -Be 'aarch64-linux-ohos'
$result.CMakeArch | Should -Be 'arm64-v8a'
$result.ApiLevel | Should -Be 15
{ Resolve-OpenHarmonySdk -ApiLevel 14 } | Should -Throw '*15, 18, 20, 23, 26*'
```

- [x] **Step 3: Run RED**

```powershell
Invoke-Pester .\eng\openharmony\tests\validate-sdk.Tests.ps1
```

Expected: failure because `validate-sdk.ps1` does not exist.

- [x] **Step 4: Implement the SDK preflight and CMake adapter**

The adapter must emit only these mappings:

```text
arm64  -> arm64-v8a -> aarch64-linux-ohos
x64    -> x86_64    -> x86_64-linux-ohos
```

It must pass the official SDK toolchain file, `OHOS_ARCH`, `OHOS_PLATFORM=OHOS`, `OHOS_STL=c++_shared`, `OHOS_COMPATIBLE_SDK_VERSION`, and `CMAKE_SYSROOT`. It must not set `ROOTFS_DIR` to a Linux distribution rootfs.

- [x] **Step 5: Add .NET10 MSBuild/CMake platform flags**

`eng/RuntimeIdentifier.props` must define `TargetsOpenHarmony`, keep `TargetsUnix=true`, and map the internal portable OS to `linux-musl` only for stock asset resolution. CMake must define both `CLR_CMAKE_TARGET_OPENHARMONY` and `TARGET_OPENHARMONY` without pretending the target is Android.

- [x] **Step 6: Verify configuration for both ABIs and all APIs**

```powershell
Invoke-Pester .\eng\openharmony\tests\validate-sdk.Tests.ps1
foreach ($api in 15,18,20,23,26) {
  .\eng\openharmony\validate-sdk.ps1 -SdkRoot C:\Users\Inxep\AppData\Local\OpenHarmony\Sdk -ApiLevel $api -Architecture arm64
  .\eng\openharmony\validate-sdk.ps1 -SdkRoot C:\Users\Inxep\AppData\Local\OpenHarmony\Sdk -ApiLevel $api -Architecture x64
}
```

Expected: ten valid configurations with OHOS triples and no Azure Linux rootfs.

- [x] **Step 7: Commit and push**

```powershell
git add eng
git commit -m "build: add .NET 10 OpenHarmony platform configuration"
git push -u origin openharmony/10.0.10-api26
```

## Task 3: Build NativeAOT Runtime Libraries for arm64-v8a

**Files:**
- Create: `runtime/eng/openharmony/build-runtime.ps1`
- Create: `runtime/eng/openharmony/tests/build-arguments.Tests.ps1`
- Modify only when proven necessary: `runtime/src/coreclr/gc/gcpriv.h`
- Modify only when proven necessary: `runtime/src/coreclr/gc/unix/numasupport.cpp`
- Modify only when proven necessary: `runtime/src/coreclr/gc/vxsort/isa_detection.cpp`
- Modify only when proven necessary: `runtime/src/native/libs/System.Globalization.Native/pal_icushim.c`

- [x] Write failing tests asserting API15 default, arm64 mapping, output path and absence of `ROOTFS_DIR`.
- [x] Run Pester and verify the expected failures.
- [x] Implement `build-runtime.ps1` as a thin, quoted invocation of `build.cmd -subset clr.nativeaotruntime+clr.nativeaotlibs+libs -configuration Release -arch arm64 -cross -os openharmony` plus explicit OHOS SDK properties. Use the explicit NativeAOT subsets because the `clr.aot` alias also builds `clr.alljits`, while CoreCLR/JIT support is outside this phase.
- [x] Run configure-only first and capture every missing symbol/header/library as evidence before adding any workaround.
- [x] Add the smallest guarded GC/NUMA/CPU/ICU changes required by the API15 sysroot; each guard must use `TARGET_OPENHARMONY` and retain existing Linux behavior.
- [x] Build arm64 against API15, then compile-check against API18/API20/API23/API26.

```powershell
.\eng\openharmony\build-runtime.ps1 -Architecture arm64 -ApiLevel 15 -Configuration Release
```

Expected: `artifacts/bin/coreclr/openharmony.arm64.Release/aotsdk` and `net10.0-openharmony-Release-arm64` libraries are produced; `llvm-readobj` reports AArch64 ELF inputs.

- [x] Run `git diff --check`, commit `build: produce OpenHarmony arm64 NativeAOT runtime`, and push.

## Task 4: Implement and Verify .NET10 NativeAOT Thunk/PAL Behavior

**Files:**
- Create: `runtime/src/coreclr/nativeaot/Runtime/tests/OpenHarmonyPalTests.cpp`
- Modify: `runtime/src/coreclr/nativeaot/Runtime/unix/PalUnix.cpp`
- Modify: `runtime/src/coreclr/nativeaot/Runtime/ThunksMapping.cpp`
- Modify if assembly evidence requires it: `runtime/src/coreclr/nativeaot/Runtime/arm64/ThunkPoolThunks.S`

- [x] Write native tests for page alignment, RW-to-RX transitions, cache flush, out-parameter initialization, failure `HRESULT`, and mapping release.
- [x] Run the focused native target and verify RED on the unsupported OHOS path.
- [x] Implement `RhAllocateThunksMapping(void** ppThunksSection)` using the .NET10 signature; return `E_POINTER` for null output, initialize the output to null, and return `E_OUTOFMEMORY` on allocation failure.
- [x] Keep the initial template disabled only where OHOS W^X behavior requires it; do not recreate the invalid `#ifndef TARGET_APPLE || TARGET_OPENHARMONY` expression.
- [x] Use page-aligned `mmap`/`mprotect`, verify `errno`, and call `__builtin___clear_cache` for emitted arm64 code.
- [x] Run the native PAL tests and rebuild the complete arm64 NativeAOT subset.
- [x] Commit `fix: support NativeAOT thunk mappings on OpenHarmony` and push.

## Task 5: Add x86_64 Runtime Support

**Files:**
- Modify: `runtime/eng/openharmony/build-runtime.ps1`
- Create: `runtime/eng/openharmony/tests/x64-runtime.Tests.ps1`
- Modify only if tests prove necessary: `runtime/src/coreclr/nativeaot/Runtime/amd64/*`

- [x] Write a failing test for `x64 -> x86_64 -> x86_64-linux-ohos` and x64 output validation.
- [x] Run RED, implement x64 invocation/output checks, then run GREEN.
- [x] Build API15 x64 and compile-check API18/API20/API23/API26.
- [x] Inspect every produced ELF/object and reject accidental GNU/musl target dependencies.
- [x] Commit `build: add OpenHarmony x86_64 NativeAOT runtime` and push.

## Task 6: Upgrade PublishAotCross to .NET10 and OHOS Triples

**Files:**
- Create: `PublishAotCross/test/PublishAotCross.Tests/PublishAotCross.Tests.csproj`
- Create: `PublishAotCross/test/PublishAotCross.Tests/TargetsTests.cs`
- Modify: `PublishAotCross/package/OpenHarmony.NET.PublishAotCross.targets`
- Modify: `PublishAotCross/package/Crosscompile.targets`
- Modify: `PublishAotCross/package/OpenHarmony.NET.PublishAotCross.nuproj`
- Modify: `PublishAotCross/test/Hello.csproj`
- Modify: `PublishAotCross/global.json`

- [x] Write failing MSBuild tests for default API15, accepted API list, ABI/RID consistency, missing SDK diagnostics, and OHOS target triples.
- [x] Verify RED against the current Linux-only `aarch64-linux-musl`/`x86_64-linux-musl` behavior.
- [x] Implement `OpenHarmonyTarget`, `OpenHarmonySdkRoot`, `OpenHarmonyApiLevel`, `OpenHarmonyAbi`, `OpenHarmonyTargetTriple`, and `OpenHarmonySysroot` properties.
- [x] Set `TargetTriple` to `aarch64-linux-ohos` or `x86_64-linux-ohos`, add `--sysroot`, SDK library paths and required OHOS libraries, while retaining stock restore RIDs.
- [x] Delete reliance on `fakeclang`; invoke the selected SDK `clang.exe`/`clang++.exe`/`ld.lld.exe` explicitly.
- [x] Publish the Hello project for both ABIs against API15 and inspect ELF/dependencies.
- [x] Pack the NuGet package, inspect its file list, commit `feat: publish .NET 10 NativeAOT for OpenHarmony`, and push.

## Task 7: Build Traceable Runtime Artifacts

**Files:**
- Create: `OpenHarmony.NET.Runtime/tools/RuntimePackager/RuntimePackager.csproj`
- Create: `OpenHarmony.NET.Runtime/tools/RuntimePackager/Program.cs`
- Create: `OpenHarmony.NET.Runtime/tests/RuntimePackager.Tests/RuntimePackager.Tests.csproj`
- Create: `OpenHarmony.NET.Runtime/tests/RuntimePackager.Tests/ManifestTests.cs`
- Create: `OpenHarmony.NET.Runtime/schema/runtime-manifest.schema.json`
- Replace: `OpenHarmony.NET.Runtime/runtime.targets`
- Replace: `OpenHarmony.NET.Runtime/runtime.linux-musl-*/runtime.*.targets`

- [x] Write failing tests requiring source commits, SDK hashes, tool versions, ABI, min API15, tested APIs, dependencies, licenses, SBOM path and SHA256 for every file.
- [x] Implement deterministic packaging under `releases/10.0.10-ohos.1/{arm64-v8a,x86_64}`.
- [x] Make `runtime.targets` select by stock RID plus `OpenHarmonyApiLevel`; default to the API15 baseline and fail clearly when a requested split variant is absent.
- [x] Package both runtime outputs, validate JSON schema and recompute every checksum independently.
- [x] Commit `feat: package traceable .NET 10 OpenHarmony runtime` and push.

## Task 8: Generate Reproducible Header and ABI Diffs

**Files:**
- Create: `OpenHarmony.NDK.Bindings/.config/dotnet-tools.json`
- Create: `OpenHarmony.NDK.Bindings/tools/BindingGenerator/Inventory/HeaderInventory.cs`
- Create: `OpenHarmony.NDK.Bindings/tools/BindingGenerator/Diff/ApiDiff.cs`
- Create: `OpenHarmony.NDK.Bindings/tools/BindingGenerator/Generation/ResponseFileWriter.cs`
- Create: `OpenHarmony.NDK.Bindings/tests/BindingGenerator.Tests/HeaderInventoryTests.cs`
- Create: `OpenHarmony.NDK.Bindings/tests/BindingGenerator.Tests/ApiDiffTests.cs`

- [x] Write failing deterministic-order and added/removed/changed header tests using fixture SDK trees.
- [x] Implement normalized relative paths, content SHA256, API availability and architecture-neutral filtering.
- [x] Pin the selected ClangSharp generator tool in `dotnet-tools.json` and record its resolved version in generated metadata.
- [x] Generate API13 historical input when available and API15/18/20/23/26 inventory/diff reports.
- [x] Run generation twice and require byte-identical output plus `git diff --exit-code`.
- [x] Commit `feat: add reproducible HarmonyOS NDK inventory` and push.

## Task 9: Generate Foundation Bindings

**Files:**
- Create: `OpenHarmony.NDK.Bindings/generator-configs/foundation.json`
- Create: `OpenHarmony.NDK.Bindings/OpenHarmony.NDK.Bindings/Native.Generated/Foundation/*`
- Create: `OpenHarmony.NDK.Bindings/OpenHarmony.NDK.Bindings/Native.Manual/HiLog/*`
- Create: `OpenHarmony.NDK.Bindings/OpenHarmony.NDK.Bindings/Compatibility/ApiAvailability.cs`
- Create: `OpenHarmony.NDK.Bindings/tests/OpenHarmony.NDK.Bindings.Tests/Foundation/*`
- Replace overlapping existing files under `HiLog`, `Core_File_Kit`, and `display_manager` only after generated tests pass.

- [x] Write failing layout/signature tests for HiLog, file URI/share/I/O/environment, rawfile, resource manager, display/window/native buffer and native image declarations.
- [x] Generate declarations from API26 while annotating first availability from the five-manifest diff.
- [x] Implement a fixed-arity native HiLog shim and managed safe wrapper; never expose a variadic P/Invoke.
- [x] Verify `char`, `_Bool`, `size_t`, opaque handle, enum and callback mappings against native probes.
- [x] Regenerate twice, run all managed tests and NativeAOT compile smoke.
- [x] Commit `feat: generate foundation HarmonyOS NDK bindings` and push.

## Task 10: Generate IPC, Node-API, Component and Input Bindings

**Files:**
- Create: `OpenHarmony.NDK.Bindings/generator-configs/ipc-node.json`
- Create: `OpenHarmony.NDK.Bindings/generator-configs/component-input.json`
- Create generated/manual/test files for `IPCKit`, `napi`, `node_api`, `ace`, `multimodalinput`, `inputmethod`, and XComponent APIs.
- Replace overlapping legacy `IPC_Kit`, `node_api`, `ace`, and `input_method` files after parity checks.

- [x] Write failing tests for IPC parcel ownership, remote-object lifetime, N-API callbacks, XComponent callbacks, input event unions and unmanaged Cdecl function pointers.
- [x] Generate API26 declarations and compatibility gates for API15/18/20/23.
- [x] Add manual lifetime holders that keep delegates and native contexts alive until unregister/dispose.
- [x] Run ABI probes, callback round trips and NativeAOT compile tests for both ABIs.
- [x] Commit `feat: generate IPC and component NDK bindings` and push.

## Task 11: Generate ArkUI and Versioned Function Tables

**Files:**
- Create: `OpenHarmony.NDK.Bindings/generator-configs/arkui.json`
- Create: `OpenHarmony.NDK.Bindings/OpenHarmony.NDK.Bindings/Native.Generated/ArkUI/*`
- Create: `OpenHarmony.NDK.Bindings/OpenHarmony.NDK.Bindings/Native.Manual/ArkUI/*`
- Create: `OpenHarmony.NDK.Bindings/tests/OpenHarmony.NDK.Bindings.Tests/ArkUI/*`
- Replace overlapping legacy `arkui` files after parity checks.

- [x] Write failing tests for every API26 ArkUI versioned function table size, field offset, nullable callback and accessibility structure.
- [x] Generate raw tables without flattening versions.
- [x] Add a manual negotiated-view wrapper that checks table version and field availability before invocation.
- [x] Run API15/18/20/23/26 layout probes and NativeAOT callback smoke.
- [x] Commit `feat: generate versioned ArkUI NDK bindings` and push.

## Task 12: Cover the Remaining Public API26 NDK Kits

**Files:**
- Create generator configs and generated/manual/test directories for each remaining API26 public kit discovered in `native/sysroot/usr/include` and backed by a public SDK library.
- Create: `OpenHarmony.NDK.Bindings/generator-configs/public-kits.json`
- Create: `OpenHarmony.NDK.Bindings/tests/BindingGenerator.Tests/PublicKitCoverageTests.cs`

- [x] Write a failing coverage test that compares the checked-in public-kit allowlist against SDK header roots and exported SDK libraries; exclusions must contain a concrete reason such as C++-only, platform libc/kernel, Khronos external API, or no public link library.
- [x] Generate groups in bounded commits: security/data; database/network; multimedia/camera/audio; graphics/Vulkan; devices/USB/HID/DDK; system/services/web/telephony/location.
- [x] For every group, run deterministic regeneration, symbol resolution, ABI layout and NativeAOT compile tests before commit/push.
- [x] Finish only when the coverage test reports zero unexplained API26 public headers and libraries.

Commit format for each group:

```text
feat(bindings): add API26 <group> NDK kits
```

## Task 13: Add Cross-API Native/Managed ABI Probes

**Files:**
- Create: `OpenHarmony.NDK.Bindings/tests/AbiProbe.Native/CMakeLists.txt`
- Create: `OpenHarmony.NDK.Bindings/tests/AbiProbe.Native/abi_probe.c`
- Create: `OpenHarmony.NDK.Bindings/tests/AbiProbe.Managed/AbiProbe.Managed.csproj`
- Create: `OpenHarmony.NDK.Bindings/tests/AbiProbe.Managed/Program.cs`
- Create: `OpenHarmony.NDK.Bindings/tools/run-abi-matrix.ps1`

- [x] Write failing managed comparisons using deliberately mismatched fixture probe JSON.
- [x] Emit native `sizeof`, `_Alignof`, `offsetof`, enum, bitmask and callback facts as canonical JSON.
- [x] Compare managed `Unsafe.SizeOf`, field offsets and function pointer behavior to native output.
- [x] Compile the native probe for five APIs and two ABIs.
- [x] Run the x86_64 probe in an API26 emulator and compare the captured layout JSON against managed layouts.
- [ ] Run the arm64 probe on an API26 device when a target is available.
- [x] Commit `test: verify HarmonyOS NDK ABI matrix` and push.

## Task 14: Upgrade the Blazor Hybrid HAP Sample

**Files:**
- Modify: `OpenHarmony.Blazor.Hybrid/Src/Entry/Entry.csproj`
- Modify: `OpenHarmony.Blazor.Hybrid/Src/BlazorApp/BlazorApp.csproj`
- Modify: `OpenHarmony.Blazor.Hybrid/OHOS_Project/build-profile.json5`
- Modify: `OpenHarmony.Blazor.Hybrid/OHOS_Project/entry/src/main/cpp/CMakeLists.txt`
- Create: `OpenHarmony.Blazor.Hybrid/Src/Entry/RuntimeSmoke.cs`
- Create: `OpenHarmony.Blazor.Hybrid/Src/Entry/RuntimeSmokeTests.cs`
- Modify: `OpenHarmony.Blazor.Hybrid/README.md`

- [x] Write smoke guards for runtime startup, GC, threads, files, network, ICU, HiLog, IPC and one native callback binding.
- [x] Upgrade to net10.0 and exact package/runtime artifact versions.
- [x] Add API15/API18/API20/API23/API26 product profiles and preserve both ABI filters.
- [x] Publish both ABIs and stage libraries into `libs/{abi}` for all five APIs.
- [x] Build unsigned debug HAPs, install and launch through HDC on API15/API20/API26 x86_64 emulators.
- [x] Capture x86_64 pass/fail logs containing runtime/artifact/bindings commits and API/ABI.
- [ ] Build signed debug HAPs and install/launch on both API26 targets when signing material and an arm64 device are available. API26 x86_64 signed acceptance is complete in `OpenHarmony.Blazor.Hybrid` commit `408e2a3`; arm64 remains blocked on hardware.
- [ ] Capture the corresponding API26 arm64 pass/fail log.
- [x] Commit the host-verified HAP acceptance workflow and push.

## Task 15: CI, Release Metadata and Final Acceptance

**Files:**
- Create/modify `.github/workflows` in each mutable repository for its owned build/test/package job.
- Create: `OpenHarmony.NET.Runtime/release/README.md`
- Create: `OpenHarmony.NET.Runtime/release/10.0.10-ohos.1/manifest.json`
- Create: `OpenHarmony.NET.Runtime/release/10.0.10-ohos.1/sbom.spdx.json`
- Create: `OpenHarmony.NET.Runtime/release/10.0.10-ohos.1/SHA256SUMS`

- [x] Add source-integrity and SDK-manifest verification jobs.
- [x] Add binding regenerate/diff, managed tests, native ABI compile and symbol checks.
- [x] Add runtime/toolchain and sample publish matrices for API15/18/20/23/26 and arm64/x86_64.
- [x] Add HAP/device jobs on labeled self-hosted runners; neither ABI may be released without runtime evidence.
- [x] Publish API26 Beta artifacts only to preview/rc; stable remains gated on a stable API26 SDK.
- [x] Run the full requirement audit from the design document and record authoritative evidence for every completion criterion.
- [x] Commit and push CI/release changes in each owning repository.

## Final Verification Commands

```powershell
dotnet test D:\Engine\OHOS\OpenHarmony.NDK.Bindings\OpenHarmony.NDK.Bindings.sln
dotnet test D:\Engine\OHOS\PublishAotCross\PublishAotCross.sln
dotnet test D:\Engine\OHOS\OpenHarmony.NET.Runtime\OpenHarmony.NET.Runtime.sln

D:\Engine\OHOS\runtime\eng\openharmony\build-runtime.ps1 -Architecture arm64 -ApiLevel 15 -Configuration Release
D:\Engine\OHOS\runtime\eng\openharmony\build-runtime.ps1 -Architecture x64 -ApiLevel 15 -Configuration Release

D:\Engine\OHOS\OpenHarmony.NDK.Bindings\tools\run-abi-matrix.ps1 -Apis 15,18,20,23,26 -Abis arm64-v8a,x86_64

& 'C:\Users\Inxep\AppData\Local\OpenHarmony\Sdk\26.0.0\toolchains\hdc.exe' list targets
```

Completion requires fresh evidence from a connected arm64 real device and x86_64 emulator. A successful host build alone cannot satisfy the goal.

## Execution Log

Append one row after each tested commit and push:

| Task | Repository | Commit | Verification | Push |
| --- | --- | --- | --- | --- |
| 1 | `OpenHarmony.NDK.Bindings` | `217f672` | 7/7 tests; Release solution build; five real SDK manifests verified | `origin/openharmony/api26-bindings` |
| 2 | `runtime` | `f1ac909f8df` | 10/10 Pester/MSBuild tests; 10/10 real SDK/ABI toolchain ELF builds; shell/XML syntax | `origin/openharmony/10.0.10-api26` |
| 3 | `runtime` | `11f583aeb06` | Pester 34/34; PowerShell 5.1 syntax; API15/API18/API20/API23/API26 arm64 builds and ELF/runtime verification; API15 x64 build verified; pinned ICU/OpenSSL provenance | `origin/openharmony/10.0.10-api26` |
| 4 | `runtime` | `6a1936b44ad` | NativeAOT thunk/PAL Pester 2/2; final clean API15 arm64/x64 builds; provenance sourceCommit matches and sourceDirty=false; full Pester 34/34 | `origin/openharmony/10.0.10-api26` |
| 5 | `runtime` | `a9c01b20cc8` | x64 regression test; API15 arm64/x64 clean rebuilds; 36/36 Pester; both verifiers report x86_64/AArch64 ELF and final sourceCommit with sourceDirty=false | `origin/openharmony/10.0.10-api26` |
| 6 | `PublishAotCross` | `196f456` (feature `0b047c9`) | .NET10 projects; OpenHarmony API/ABI/triple/sysroot/Clang/LLD contract; 3/3 xUnit; nuproj build; API15 arm64 and API26 x64 MSBuild property evaluation | `origin/openharmony/dotnet10-api26` |
| 6 | `PublishAotCross` | `30e334f` | .NET10 linker ordering on Windows; SDK llvm PATH injection; unavailable GSS shim/linker argument removal; unsupported zlib debug compression disabled; 4/4 xUnit; API15 arm64/x86_64 sample publishes | `origin/openharmony/dotnet10-api26` |
| 7 | `OpenHarmony.NET.Runtime` | `c98add3` | RuntimePackager; ABI-rooted API15 baseline package for arm64-v8a/x86_64; API15/18/20/23/26 manifest; SDK/dependency/license/SBOM metadata; 2/2 xUnit; real 350 MB package checksum verification; API26 arm64 and API15 x64 targets evaluation | `origin/openharmony/dotnet10-api26` |
| 7 | `OpenHarmony.NET.Runtime` | `7625c72` | Runtime target consumption contract corrected to `runtime-pack/native` for framework `.a` libraries; 3/3 RuntimePackager tests | `origin/openharmony/dotnet10-api26` |
| 8 | `OpenHarmony.NDK.Bindings` | `c817b36` | Header inventory/API diff/response-file tooling; ClangSharp pin; API15/18/20/23/26 real SDK inventory; deterministic API26 regeneration; 9/9 tests; diff counts recorded | `origin/openharmony/api26-bindings` |
| 9 | `OpenHarmony.NDK.Bindings` | `033cc54` | API26 Foundation config and generated/manual declarations for HiLog, File URI, rawfile/resource manager, native buffer/image; API15/18/20/23/26 availability gate; net10.0 library/Demo; 12/12 solution tests | `origin/openharmony/api26-bindings` |
| 10 | `OpenHarmony.NDK.Bindings` | `d3b787f` | API26 IPC/Node-API/XComponent/Input configs and fixed-pointer declarations; parcel SafeHandle; delegate lifetime holders; 6/6 focused and 15/15 full solution tests | `origin/openharmony/api26-bindings` |
| 11 | `OpenHarmony.NDK.Bindings` | `393ef1b` | API26 ArkUI module query and versioned node API prefix; accessibility Rect/Range/Grid/GridItem layouts; 8/8 focused and 17/17 full solution tests | `origin/openharmony/api26-bindings` |
| 12 | `OpenHarmony.NDK.Bindings` | `c512211` | API26 public-kit allowlist and coverage scanner; 98 discovered roots, 81 covered, 18 reasoned exclusions, 0 missing/unexplained; 18/18 full solution tests | `origin/openharmony/api26-bindings` |
| 13 | `OpenHarmony.NDK.Bindings` | `a5b13de` | Native/managed ABI probe and matrix script; API15/18/20/23/26 x arm64-v8a/x86_64 SDK Clang object compilation; managed compare self-check; 18/18 solution tests | `origin/openharmony/api26-bindings` |
| 14 | `OpenHarmony.Blazor.Hybrid` | `1e2163e` (feature `392e1d0`) | net10.0 sample; API15/18/20/23/26 publish profiles; API15 arm64-v8a and x86_64 NativeAOT publishes; API26 x86_64 profile publish; Entry.so/wwwroot staging; standard profile discovery; submodules pinned to API26 branches; no device connected | `origin/openharmony/dotnet10-api26-sample` |
| 15 | `OpenHarmony.NDK.Bindings` | `5ce4d64` | CI source integrity; five SDK manifests; deterministic generation; 18/18 tests; 10/10 native ABI probe matrix | `origin/openharmony/api26-bindings` |
| 15 | `runtime` | `6f7be164715` | Windows PowerShell 5.1 Pester 36/36; API15/18/20/23/26 x arm64/x64 toolchain CMake smoke | `origin/openharmony/10.0.10-api26` |
| 15 | `PublishAotCross` | `94e69fb` | 4/4 tests; NuGet build; API15 arm64 and API26 x86_64 NativeAOT ELF verification; CI workflow | `origin/openharmony/dotnet10-api26` |
| 15 | `OpenHarmony.NET.Runtime` | `b2be629` | 4/4 tests; 1022 package files and hashes; SPDX/checksums; API26 Beta stable gate; dual-device evidence gate | `origin/openharmony/dotnet10-api26` |
| 15 | `OpenHarmony.NDK.Bindings` | `2b68d3c` | IPC message option ABI regression failed before fix; full solution 19/19 after Pack=4/timeout/reserved correction | `origin/openharmony/api26-bindings` |
| 15 | `OpenHarmony.NET.Runtime` | `e13ef07` | Regenerated manifest/SPDX/checksums against bindings `2b68d3c`; 4/4 tests; 1022 generated package files reverified | `origin/openharmony/dotnet10-api26` |
| 15 | `OpenHarmony.Blazor.Hybrid` | `959be2f` | 10/10 NativeAOT and 10/10 CMake link matrix; API15 arm64/API26 x86_64 republish after native IPC callback; ELF/embedded SHA checks; YAML/signing/HDC-script contract tests | `origin/openharmony/dotnet10-api26-sample` |
| 15 | `OpenHarmony.Blazor.Hybrid` | `fc1633a` | DevEco Hvigor API26 HAP build passed after replacing ArkTS `any`/implicit-any NAPI declarations with explicit callback and response types; source contract and `git diff --check` passed; unsigned HAP generated locally | `origin/openharmony/dotnet10-api26-sample` |
| 15 | `OpenHarmony.Blazor.Hybrid` | `c058d65` | Device workflow validates DevEco SDK parent layout (`default/sdk-pkg.json`, `default/openharmony`, `default/hms`); PowerShell preflight and workflow/README contract checks passed | `origin/openharmony/dotnet10-api26-sample` |
| 15 | `runtime` | `76bde136efa` | Emulated TLS enabled for OpenHarmony NativeAOT; 37/37 Pester; clean API15 arm64/x64 builds; clean API26 x64 build and runtime verifier | `origin/openharmony/10.0.10-api26` |
| 15 | `OpenHarmony.NET.Runtime` | `ee65d55` | Runtime package provenance regenerated from `76bde136efa`; 4/4 tests; API15/18/20/23/26 dual-ABI release verification | `origin/openharmony/dotnet10-api26` |
| 14 | `OpenHarmony.Blazor.Hybrid` | `bf9bdeb` | NativeAOT loader resolves `Entry.so` from its installed sibling path; Pester 3/6 compatibility; API15/API20/API26 x86_64 unsigned HAP install, launch and commit-bound smoke evidence pass | `origin/openharmony/dotnet10-api26-sample` |
| 15 | `OpenHarmony.Blazor.Hybrid` | `5e342db` | Signed HAP verification runs before every HDC command; official SDK26 `verify-app`/`verify-profile`; CMS SID resolves exactly one signer; exported-chain membership and complete SPKI identity enforced; schema v2 SHA-256 evidence and non-sensitive CI allowlist; Windows PowerShell/Pester 3.4 10/10; PowerShell 7/Pester 6.0.1 10/10; Release build 0 warnings/errors; genuine signed HAP PASS; genuine unsigned HAP rejected before HDC; SnakeYAML parse, secret scan, `git diff --check`, specification review and security review pass | `origin/openharmony/dotnet10-api26-sample` |
| 15 | `OpenHarmony.Blazor.Hybrid` | `a4c0bd6` | Device acceptance is fail-closed against HDC exit-0 semantic errors; clean uninstall/install and HiLog reset success required; HAP verify/install/hash use one private read-only snapshot; smoke binds sample commit, run ID and the unique launched bundle PID; schema v3 records producer/signature-policy/HDC/Java provenance and private manifest commitment without target/PID disclosure; stale PASS outputs cleared before all validation and workflow checkout; verifier-controlled raw output is excluded from exceptions/CI console; Windows PowerShell/Pester 3.4 12/12; PowerShell 7/Pester 6.0.1 12/12; Release build 0 warnings/errors; SnakeYAML and PowerShell syntax, `git diff --check`, correctness review and security review pass | `origin/openharmony/dotnet10-api26-sample` |
| 15 | `OpenHarmony.Blazor.Hybrid` | `6ef96f9` | Device acceptance queries `bm dump -a` before uninstall; an exact absent bundle records `already-absent` without calling uninstall, an installed bundle still requires exact uninstall success, and malformed/semantic-error query output fails closed; raw bundle inventory remains private and public evidence binds a normalized absence attestation; Windows PowerShell/Pester 3.4 12/12; PowerShell 7/Pester 6.0.1 12/12; Release build 0 warnings/errors; SnakeYAML and PowerShell syntax, `git diff --check`, and scoped correctness/security review pass | `origin/openharmony/dotnet10-api26-sample` |
| 15 | `OpenHarmony.Blazor.Hybrid` | `408e2a3` | Fresh signed HAP `9ccd371a...cca5ea` passed official SDK26 signature/profile/CMS-signer policy before HDC on API26 x86_64; bundle absence was proven from `bm dump -a`, install/launch succeeded semantically, one new bundle PID was observed, and current source/run-bound NativeAOT smoke passed startup/GC/thread/file/network/ICU/HiLog/IPC/callback; schema v3 public evidence and normalized smoke committed without target/PID/raw certificate/profile/verifier/HDC/HiLog data; public/private hash binding checks, field allowlist/privacy scan, QA evidence review, and security review pass | `origin/openharmony/dotnet10-api26-sample` |

## Requirement Audit

| Requirement | Evidence | Conclusion |
| --- | --- | --- |
| .NET 10 source baseline | `runtime-origin` and `runtime` both contain tag `v10.0.10` at `8f030f80c0dd2722eb2f618984e9db6784765963`; runtime CI verifies the tag is an ancestor | PASS |
| Minimum HarmonyOS API | HAP `compatibleSdkVersion` is `5.0.3(15)`; profiles exist for API15, API18, API20, API23 and API26 | PASS |
| NativeAOT API/ABI matrix | Sample host matrix passed 10/10 (five APIs x arm64-v8a/x86_64); runtime and CMake toolchain matrices passed | PASS |
| Bindings API26 coverage | API26 public-kit scanner reports 98 roots, 81 covered, 18 reasoned exclusions, 0 unexplained; managed solution and native ABI probes pass | PASS |
| Runtime/package traceability | Runtime package has 1022 files with regenerated manifest, SPDX and SHA256 checksums; dependency commits are pinned in the sample | PASS |
| Host HAP compilation | DevEco Hvigor 6.26.2 with DevEco SDK parent `C:\Program Files\Huawei\DevEco Studio\sdk` produces `entry-default-unsigned.hap`; ArkTS compile and native/resource/package tasks pass | PASS (unsigned host artifact) |
| Signed HAP installation and runtime smoke | `OpenHarmony.Blazor.Hybrid` commit `408e2a3` records schema v3 API26 x86_64 evidence for official SDK26 HAP/profile/CMS-signer verification, exact HAP/source/run binding, semantic install/launch, unique PID binding and all NativeAOT smoke flags; API26 arm64 remains unavailable | PARTIAL; x86_64 PASS, arm64 BLOCKED |
| API26 arm64 device evidence | HDC has three x86_64 emulators but no arm64 target | BLOCKED |
| API26 x86_64 emulator evidence | `OpenHarmony.Blazor.Hybrid` commit `408e2a3` contains fresh signed schema v3 acceptance evidence: API26/x86_64, HAP `9ccd371a...cca5ea`, source `a4c0bd61...`, official signature/profile/CMS signer policy, semantic install/launch, unique PID binding and all smoke flags PASS | PASS |
| Per-feature commit/push contract | Every completed repository feature is recorded in the execution log with a pushed commit; all mutable repositories are clean | PASS |

## Current Acceptance Block

- Host-side API15/API18/API20/API23/API26 and arm64-v8a/x86_64 NativeAOT, CMake, runtime, binding, package, and unsigned Hvigor HAP checks pass.
- HDC currently exposes three x86_64 emulators: API15 at `127.0.0.1:5555`, API26 at `127.0.0.1:5557`, and API20 at `127.0.0.1:5559`.
- Unsigned HAP install/launch/runtime smoke passes on all three emulators with evidence under `OpenHarmony.Blazor.Hybrid/artifacts/device-evidence`; the API26 x86_64 native ABI probe also matches managed layouts.
- No `HARMONYOS_SIGNING_CONFIG_JSON` is present in the current environment, and the user profile scan found no HarmonyOS cert/profile/keystore material. The Android debug keystore is not a valid substitute.
- No arm64 HDC target is connected. Therefore signed HAP acceptance and the final API26 dual-ABI device gate remain open until signing material and an API26 arm64 device are supplied.
