# Dotnet for OpenHarmony Root README Design

## Goal

Provide a Chinese-first root `README.md` that lets a developer understand this
workspace, initialize its submodules, and find the correct entry point for a
specific .NET for OpenHarmony task.

## Audience

Developers working on the OpenHarmony .NET 10 and NativeAOT toolchain, package
maintainers, and sample-app contributors. Readers are assumed to be familiar
with the .NET CLI but not with this workspace's repository boundaries.

## Scope

The root README will:

- Describe the repository as a multi-repository workspace connected through
  Git submodules.
- Explain the relationship between the OpenHarmony forked components, their
  upstream baselines, the NDK bindings, runtime packages, cross-publish
  targets, and the Blazor Hybrid sample.
- State the current supported API and ABI/RID boundaries documented by the
  contained modules: API 13 through 24 and API 26, `arm64-v8a` / `linux-musl-arm64`,
  and `x86_64` / `linux-musl-x64`. API 25 is intentionally unsupported.
- Give verified, copyable setup commands for cloning or initializing the
  submodules.
- Describe a high-level workflow from bindings to runtime packages to the
  sample application, with links to the module-specific documentation for
  exact build and device procedures.
- Explain how submodule commits are recorded and how contributors update their
  pointers without accidentally including unrelated child-repository changes.

## Non-goals

The root README will not duplicate module-level release, signing, SDK validation,
or device-attestation procedures. It will not claim that a root-level solution
or a single root build command exists, because the workspace currently has no
such entry point.

## Structure

1. Project positioning and a short dependency flow.
2. Workspace module table with each repository's responsibility and its local
   README link.
3. Compatibility matrix and prerequisite tools.
4. Initial clone and submodule initialization instructions.
5. Recommended development workflow with module-specific commands or links.
6. Submodule collaboration and update guidance.
7. Troubleshooting notes for uninitialized submodules, API 25, SDK paths, and
   local child-repository changes.

## Verification

The documentation implementation will be checked by confirming that every
local Markdown link target exists, every documented submodule path is present
in `.gitmodules`, and the example initialization commands are valid Git
commands for this parent repository.
