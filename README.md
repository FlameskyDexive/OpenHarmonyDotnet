# Dotnet for OpenHarmony

这是一个面向 OpenHarmony 的 .NET 10 / NativeAOT 开发工作区。它把运行时移植、
OpenHarmony NDK 绑定、运行时 NuGet 包、跨平台发布目标和 Blazor Hybrid HAP 样例
放在同一个父仓库中，通过 Git submodule 固定每个组件的源代码版本。

本仓库的职责是协调组件版本和提供工作区入口；它不是单一的 .NET solution，也没
有一个可以构建全部组件的根命令。每个子模块仍负责自己的构建、测试、发布和设备
验收说明。

## 适用场景

- 为 OpenHarmony Native SDK 生成或维护 .NET NDK bindings。
- 构建并验证面向 OpenHarmony 的 .NET 运行时和 NativeAOT runtime 包。
- 在 Windows 主机上为 OpenHarmony 交叉发布 .NET 10 NativeAOT 应用。
- 构建和验证使用上述组件的 Blazor Hybrid HAP 样例。

## 工作区架构

```text
OpenHarmony Native SDK
        |
        v
OpenHarmony.NDK.Bindings + ClangSharp
        |
        v
runtime (OpenHarmony port) <--- runtime-origin / core-origin (upstream baseline)
        |
        v
OpenHarmony.NET.Runtime (runtime NuGet packages)
        |
        +--> PublishAotCross (MSBuild cross-publish targets)
        |
        v
OpenHarmony.Blazor.Hybrid (NativeAOT HAP sample)
```

`runtime-origin` 和 `core-origin` 用于与 .NET 上游代码比较和同步；可交付的
OpenHarmony 组件在带 `OpenHarmony` 名称的子模块及 `runtime` 中维护。

## 子模块

所有直接子模块及其远程地址由 [.gitmodules](.gitmodules) 管理。父仓库记录每个
子模块的精确提交，而不是自动跟随远程分支。

| 子模块 | 作用 | 入口文档 |
| --- | --- | --- |
| `ClangSharp` | C/C++ API 解析工具；NDK bindings 生成器使用其固定工具版本。 | [README](ClangSharp/README.md) |
| `core-origin` | .NET 上游核心仓库基线，用于参考和比对。 | [README](core-origin/README.md) |
| `runtime-origin` | .NET runtime 上游基线。 | [README](runtime-origin/README.md) |
| `runtime` | 面向 OpenHarmony 的 .NET runtime 源码移植与构建输入。 | [README](runtime/README.md) |
| `OpenHarmony.NDK.Bindings` | OpenHarmony Native SDK 的 .NET 10 bindings、头文件清单和生成工具。 | [README](OpenHarmony.NDK.Bindings/README.md) |
| `OpenHarmony.NET.Runtime` | 将 runtime 构建结果封装为可审计的 OpenHarmony NativeAOT runtime NuGet 包。 | [README](OpenHarmony.NET.Runtime/README.md) |
| `PublishAotCross` | 为 `dotnet publish` 提供 OpenHarmony SDK Clang/LLD 工具链解析与交叉发布目标。 | [README](PublishAotCross/README.md) |
| `OpenHarmony.Blazor.Hybrid` | .NET 10 NativeAOT Blazor Hybrid HAP 样例及设备验收入口。 | [README](OpenHarmony.Blazor.Hybrid/README.md) |

## 当前兼容范围

| 项目 | 当前约束 |
| --- | --- |
| .NET | .NET 10 和 NativeAOT。 |
| OpenHarmony API | 工具链接受 API 13-24 和 API 26；API 25 被明确排除。 |
| runtime 基线 | runtime 包以 API 13 payload 作为兼容基线，并为支持的构建 API 记录映射。 |
| 样例 profile | Blazor Hybrid 样例默认 API 15，另包含 API 18、20、23、26 profile。 |
| 真机 ABI / RID | `arm64-v8a` / `linux-musl-arm64`。 |
| 模拟器 ABI / RID | `x86_64` / `linux-musl-x64`。 |

API level 是构建时选择的 OpenHarmony Native SDK 版本；它不应从 SDK 目录名推断。
发布目标会读取 SDK manifest 并选择与 `OpenHarmonyApiLevel` 匹配的 Native SDK。

## 环境要求

基础开发环境：

- Git，且支持 submodule。
- .NET 10 SDK。
- DevEco Studio 和需要的 OpenHarmony Native SDK API 包。
- 用于构建或安装 HAP 的 Hvigor、Java 和 HDC。

将 SDK 根目录传给构建属性，或在本机设置一个便于复用的变量。例如：

```powershell
$env:OpenHarmonySdkRoot = "$env:LOCALAPPDATA\OpenHarmony\Sdk"
```

该目录应包含已安装 API 的 Native SDK。设备安装和签名验证还需要各子模块文档中
说明的签名配置；证书、profile 和密钥库不得提交到此仓库。

## 初始化工作区

首次克隆时使用递归 submodule 初始化：

```powershell
git clone --recurse-submodules <parent-repository-url>
cd <parent-repository-directory>
```

已克隆父仓库但未拉取子模块时，执行：

```powershell
git submodule sync --recursive
git submodule update --init --recursive
git submodule status
```

最后一条命令应显示本工作区的 8 个直接子模块。`OpenHarmony.Blazor.Hybrid` 内还
包含自己的 `ThirdParty` submodule，因此初始化命令必须保留 `--recursive`。

## 推荐工作流

### 1. 先验证 bindings 和 SDK

在修改 SDK 清单、头文件生成或 NDK bindings 前，先运行 bindings 测试：

```powershell
dotnet test .\OpenHarmony.NDK.Bindings\OpenHarmony.NDK.Bindings.sln
```

SDK 清单、可安装 API 的限制和头文件覆盖策略位于
[OpenHarmony.NDK.Bindings README](OpenHarmony.NDK.Bindings/README.md)。部分 API
没有可安装的独立 Native SDK；系统镜像不能替代编译 SDK。

### 2. 构建和验证 runtime 包

`runtime` 是移植后的源码输入，`OpenHarmony.NET.Runtime` 负责 runtime-pack 的
打包、provenance、manifest、SBOM 和 clean-room 消费验证。修改 runtime 或包逻辑后，
至少运行：

```powershell
dotnet test .\OpenHarmony.NET.Runtime\OpenHarmony.NET.Runtime.slnx
```

生成包、版本号、release 策略以及对 API 13 基线的校验要求，以
[OpenHarmony.NET.Runtime README](OpenHarmony.NET.Runtime/README.md) 为准。

### 3. 发布 NativeAOT 样例

`PublishAotCross` 在 `OpenHarmonyTarget=true` 时使用 OpenHarmony SDK 的
Clang/LLD 工具链。以下命令在 x86_64 模拟器 profile 下发布
[OpenHarmony.Blazor.Hybrid](OpenHarmony.Blazor.Hybrid/README.md) 样例：

```powershell
dotnet publish .\OpenHarmony.Blazor.Hybrid\Src\Entry\Entry.csproj `
  -p:PublishProfile=PublishApi26 `
  -p:OpenHarmonyAbi=x86_64
```

发布结果会被样例工程复制到 HAP 资源目录。HAP 打包、签名、安装、HDC 日志和设备
smoke 验收遵循 [OpenHarmony.Blazor.Hybrid README](OpenHarmony.Blazor.Hybrid/README.md)。
真机发布时将 ABI 改为 `arm64-v8a`，并使用 `linux-musl-arm64` runtime 包。

## 使用子模块的协作方式

父仓库并不吸收子仓库的源代码历史。它只在索引中保存 gitlink，也就是每个子模块
的 commit SHA。因此更新一个组件通常包含两个独立步骤：

1. 在相应子模块中完成修改、测试和提交。
2. 回到父仓库，将该子模块指针加入父仓库提交。

例如，子模块已更新到目标提交后：

```powershell
git add runtime
git diff --cached --submodule=log
```

确认 diff 只包含预期的 `runtime` 提交变更后，再按团队约定创建父仓库提交。若需要
变更子模块远程地址或路径，同时将 `.gitmodules` 加入暂存区。

在开始任何工作前，可查看所有子模块的本地状态：

```powershell
git submodule foreach 'git status --short'
```

子模块中的未提交文件会让父仓库状态显示该子模块已修改，但父仓库不会自动提交这些
文件。先在子模块中处理这些改动，再更新父仓库的 gitlink。

## 常见问题

### `git submodule status` 前有 `-` 或 `+`

- `-` 表示子模块尚未初始化。执行 `git submodule update --init --recursive`。
- `+` 表示当前子模块 HEAD 与父仓库记录的提交不同。若不打算保留该差异，先在子
  模块中检查改动，再执行 `git submodule update --init --recursive` 恢复记录版本。

### 子模块显示已修改

先进入对应目录运行 `git status --short`。常见原因包括生成物、锁文件、崩溃转储或
尚未提交的源代码。父仓库只应记录经过验证的子模块提交指针，不应以根目录提交代替
子模块自身提交。

### 发布被 API 25 拒绝

这是当前工具链的预期行为。选择 API 13-24 或 API 26，并确认对应 Native SDK 已在
`OpenHarmonySdkRoot` 下安装。

### 找不到 OpenHarmony SDK 或工具链

检查 `OpenHarmonySdkRoot` 是否指向 SDK 根目录，而不是某一个 API 目录或模拟器镜像。
具体 SDK manifest、Clang、sysroot 和工具链校验命令参见
[OpenHarmony.NDK.Bindings README](OpenHarmony.NDK.Bindings/README.md) 与
[PublishAotCross README](PublishAotCross/README.md)。

## 进一步阅读

- [OpenHarmony NDK bindings](OpenHarmony.NDK.Bindings/README.md)
- [OpenHarmony runtime 包](OpenHarmony.NET.Runtime/README.md)
- [OpenHarmony PublishAotCross](PublishAotCross/README.md)
- [OpenHarmony Blazor Hybrid 样例](OpenHarmony.Blazor.Hybrid/README.md)
