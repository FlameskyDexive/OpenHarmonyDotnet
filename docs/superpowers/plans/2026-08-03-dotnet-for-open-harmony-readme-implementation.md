# Dotnet for OpenHarmony Root README Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a Chinese-first root README that explains the .NET for OpenHarmony workspace and directs contributors to the correct submodule documentation.

**Architecture:** `README.md` is the workspace entry point. It summarizes the dependency flow and maps each submodule to its responsibility, while each child repository remains the source of detailed build, release, signing, and device-validation instructions.

**Tech Stack:** Markdown, Git submodules, .NET 10 NativeAOT, OpenHarmony Native SDK.

---

## File Structure

- Create: `D:\Engine\OHOS\README.md` - Chinese-first workspace overview, setup guide, compatibility boundaries, workflow, and submodule guidance.
- Read: `D:\Engine\OHOS\.gitmodules` - authoritative submodule path and remote list.
- Read: child-repository `README.md` files - authoritative module-specific commands and constraints.

### Task 1: Write and verify the workspace README

**Files:**
- Create: `D:\Engine\OHOS\README.md`
- Read: `D:\Engine\OHOS\.gitmodules`
- Read: `D:\Engine\OHOS\OpenHarmony.Blazor.Hybrid\README.md`
- Read: `D:\Engine\OHOS\OpenHarmony.NDK.Bindings\README.md`
- Read: `D:\Engine\OHOS\OpenHarmony.NET.Runtime\README.md`
- Read: `D:\Engine\OHOS\PublishAotCross\README.md`

- [ ] **Step 1: Create the README outline**

Add sections for project positioning, dependency flow, workspace modules,
compatibility, prerequisites, submodule initialization, recommended workflow,
submodule collaboration, and troubleshooting.

- [ ] **Step 2: Document only verified workspace facts**

Use `.gitmodules` for the eight direct child repositories. Use module READMEs
for API coverage, RID/ABI mapping, command examples, and API 25 exclusion. Do
not claim that the parent repository has a root solution or a unified build
command.

- [ ] **Step 3: Add local navigation links**

Link every module table entry to that child repository's `README.md`. Link the
first sample publish command to the Blazor Hybrid project and make the command
explicitly target API 26 and the x86_64 emulator ABI.

- [ ] **Step 4: Verify Markdown targets and submodule coverage**

Run from `D:\Engine\OHOS`:

```powershell
$requiredModules = git config -f .gitmodules --get-regexp '^submodule\..*\.path$' |
  ForEach-Object { ($_ -split ' ')[1] }
$readme = Get-Content -Raw -LiteralPath .\README.md
$missingModules = $requiredModules | Where-Object { $readme -notmatch [regex]::Escape($_) }
if ($missingModules) { throw "README is missing submodules: $($missingModules -join ', ')" }
git submodule status
```

Expected: no exception and eight submodule status lines.

- [ ] **Step 5: Inspect the final staged and unstaged changes**

Run from `D:\Engine\OHOS`:

```powershell
git diff -- README.md
git status --short README.md
```

Expected: `README.md` is the only new implementation file; existing staged
submodule associations and unrelated local changes are retained.
