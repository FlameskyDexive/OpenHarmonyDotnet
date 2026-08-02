# .NET 10 HarmonyOS API 26 适配设计

状态：已获需求方认可的设计基线

日期：2026-08-01

## 1. 目标

将当前面向 HarmonyOS、基于 .NET 9 的运行时和 API13 NDK 绑定，升级为可追溯的 .NET 10 + HarmonyOS 7 API26 方案，覆盖：

- arm64-v8a 真实设备；
- x86_64 模拟器；
- API15、API18、API20、API23、API26 的编译和兼容验证；
- NativeAOT 应用发布、HAP 集成和端到端样例；
- OpenHarmony NDK 绑定的可复现生成、ABI 验证和逐步扩展。

本设计先固化边界、源版本、接口和验收规则，详细实施任务在用户审阅本文件后另行生成。

## 2. 范围与非目标

### 2.1 本期范围

1. `runtime-origin` 固定到官方 .NET 10.0.10 源码快照。
2. 在 `runtime` 中建立 .NET 10 的 HarmonyOS API26 平台移植分支。
3. 让 NativeAOT 能使用 HarmonyOS NDK sysroot、Clang/LLD 和真实目标 triple 完成交叉链接。
4. 将 `OpenHarmony.NDK.Bindings` 改造成“生成层 + 手工修正层 + 兼容层 + ABI 测试”的绑定工程。
5. 让 `OpenHarmony.NET.Runtime` 成为带源码、SDK、工具链、依赖和校验信息的可追溯产物仓库。
6. 升级 `PublishAotCross` 为 .NET 10 应用侧入口，并以 Blazor Hybrid 样例完成 HAP 端到端验证。

### 2.2 非目标

- 本期不实现 CoreCLR/JIT/Host 在 HarmonyOS 上的完整适配；这作为后续独立项目。
- 不把 HarmonyOS SDK 头文件直接提交到仓库；仓库只保存 SDK manifest、哈希、许可和生成配置。
- 不把旧 .NET 9 patchset 机械 cherry-pick 到 .NET 10；所有变更按功能在新源码结构中重做和复核。
- 不以 API26 为唯一运行时构建基线；默认使用 API15 最低兼容基线，API18/API20/API23/API26 用于编译和运行回归。

## 3. 仓库职责与固定基线

| 仓库 | 职责 | 本期基线 |
| --- | --- | --- |
| `runtime-origin` | 官方 .NET Runtime 只读镜像 | tag `v10.0.10`，commit `8f030f80c0dd2722eb2f618984e9db6784765963` |
| `runtime` | HarmonyOS 平台移植 | 新分支 `openharmony/10.0.10-api26`，从上述 commit 建立 |
| `OpenHarmony.NDK.Bindings` | NDK 绑定生成、手工修正、兼容层和 ABI 测试 | 保留 API13 历史基线；主线扩展 API15/API18/API20/API23/API26 |
| `OpenHarmony.NET.Runtime` | Runtime/NativeAOT/依赖产物和 provenance | 由固定 runtime、绑定、SDK 和工具链构建产生 |
| `PublishAotCross` | 应用侧 .NET10 NativeAOT 交叉编译入口 | 重新验证 .NET10 NativeAOT 的 MSBuild 私有钩子 |
| `OpenHarmony.Blazor.Hybrid` | 可运行的端到端消费者样例 | 升级到 net10.0，保持归档属性，固定依赖版本 |
| `core-origin` | 现有 .NET Core 源码参考 | 不作为本期 Runtime 源版本 |

`runtime-origin` 不放 HarmonyOS 定制代码；所有平台差异集中在 `runtime`，以便定期从同一官方快照审计差异。不能使用本地正在移动的 `origin/release/10.0` 作为可复现基线。

## 4. 已确认的 HarmonyOS SDK 事实

本地 SDK 根目录：

```text
C:\Users\Inxep\AppData\Local\OpenHarmony\Sdk
```

HarmonyOS 版本与 API 映射按本项目目标定义为：

| HarmonyOS | API |
| --- | --- |
| 5.0 | 15 |
| 5.1 | 18 |
| 6.0 | 20 |
| 7 | 26 |

当前已安装目录和 manifest：

| API | SDK 目录 | 发布信息 |
| --- | --- | --- |
| 15 | `15` | Release `5.0.3.135` |
| 18 | `18` | Release `5.1.0.107` |
| 20 | `20` | Release `6.0.0.47` |
| 23 | `23` | Release `6.1.0.32` |
| 26 | `26.0.0` | Beta `26.0.0.25` |

API26 native manifest：

```text
C:\Users\Inxep\AppData\Local\OpenHarmony\Sdk\26.0.0\native\oh-uni-package.json
```

API26 toolchain 已确认：

- `CMAKE_SYSTEM_NAME=OHOS`；
- `OHOS_ARCH` 支持 `arm64-v8a`、`x86_64`；
- 目标 triple 分别为 `aarch64-linux-ohos`、`x86_64-linux-ohos`；
- sysroot 位于 `native/sysroot`，包含两个目标架构的库目录；
- Clang 为 HarmonyOS 提供的 LLVM/Clang 15.0.4 系列；
- `OHOS_COMPATIBLE_SDK_VERSION` 用于启用 API 可用性检查。

API13 仍保留为历史差分基线；API15、API18、API20、API23、API26 是当前维护和验证目标。五个目标 API 的 native SDK 均已安装；CI 仍需通过受控 SDK 缓存复现这些版本。API26 仍是 Beta，因此首批产物只能进入 preview/rc 通道，不能在 SDK 本身稳定前标记为 stable。

## 5. Runtime 设计

### 5.1 平台配置

将 HarmonyOS 配置接入 .NET 10 的现有 RuntimeIdentifier、CMake 和 native build 流程，避免散落的环境变量判断。需要定义的逻辑概念包括：

- 目标 RID 仍使用 stock `linux-musl-arm64` / `linux-musl-x64` 以获取 .NET SDK 的 NativeAOT 资产；
- `OpenHarmonyTarget=true` 负责切换到 OHOS 编译、链接和文件布局；
- `OpenHarmonyApiLevel` 默认 15，可显式选择 15、18、20、23、26；
- `OpenHarmonyAbi` 只接受 `arm64-v8a`、`x86_64`；
- SDK 根目录、toolchain 文件、Clang/LLD 路径均支持显式覆盖，并记录到产物 manifest。

API 可用性检查必须在编译阶段生效，缺少 SDK、架构、sysroot 或关键库时应在链接前预检失败。

### 5.2 旧适配的迁移原则

现有 .NET 9 分支有 19 个文件的 HarmonyOS patchset，包含平台检测、GC/NUMA workaround、CPU/vxsort、ICU 路径、NativeAOT PAL/thunk、RID 图和构建脚本。迁移时按以下顺序处理：

1. 先对照 .NET 10 文件结构重建构建入口和平台检测。
2. 对每个旧 workaround 写出触发条件、解决的 API/ABI 问题和现今是否仍成立。
3. 删除已被 .NET 10 上游修复或会产生错误平台判断的逻辑。
4. 保留的 workaround 必须有 API15/API18/API20/API23/API26 或 arm64/x86_64 的回归测试。

已知需要重点复核的缺陷包括：旧 `gen-buildsys.sh` 中的 toolchain 参数、错误的 `#ifndef TARGET_APPLE || TARGET_OPENHARMONY` 条件，以及仅适用于某一架构的 thunk 汇编。

### 5.3 NativeAOT/PAL

以 .NET 10 的 `PalUnix.cpp`、`RhAllocateThunksMapping` 和当前 NativeAOT PAL 接口为准重写 HarmonyOS 分支。重点验证：

- `HRESULT + out` 形式的 thunk 分配接口；
- `mmap`、`mprotect`、W^X 权限切换、页大小和指令缓存刷新；
- arm64 与 x86_64 的 thunk/异常/栈回溯行为；
- `dlopen`/符号解析及系统库依赖；
- GC、线程、信号、文件、时间、ICU 和网络初始化。

不能以“能生成 ELF”作为通过条件；至少要完成 NativeAOT smoke app 的设备/模拟器启动和真实绑定调用。

## 6. NDK Bindings 设计

### 6.1 工程分层

建议采用以下逻辑结构：

```text
sdk-manifests/
tools/BindingGenerator/
generator-configs/
Native.Generated/
Native.Manual/
Compatibility/
tests/AbiProbe.Native/
tests/AbiProbe.Managed/
tests/RuntimeSmoke/
```

API15/API18/API20/API23/API26 头文件来自本地或 CI 配置的 SDK，不提交进仓库。manifest 记录 SDK 版本/build、来源、许可、哈希和头文件根路径；生成器版本通过 `dotnet-tools.json` 固定。

生成流程使用 Clang AST/ClangSharp 风格的解析和 response file，生成结果必须可复现：同一 manifest、生成器和配置重新生成后，工作树不能出现差异。

### 6.2 ABI 规则

所有映射必须有明确规则和测试，禁止仅凭 C# 默认类型猜测：

- `char` 按头文件语义明确映射为 `sbyte` 或 `byte`；
- `size_t` -> `nuint`，`intptr_t` -> `nint`；
- `_Bool` 显式验证大小和返回值；
- opaque handle 使用不透明句柄类型，不把指针误当结构体；
- union 使用显式布局并提供读取辅助 API；
- callback 固定 unmanaged Cdecl/平台要求的调用约定；
- 每个返回指针记录所有权、释放函数和生命周期；
- HiLog 等 variadic API 通过 native shim 或安全的定长封装暴露，不直接生成不安全的可变参数 P/Invoke；
- 对 `llibohenvironment.so` 等可疑库名进行头文件、导出符号和目标 SDK 三方核对。

### 6.3 分阶段模块

1. M1：HiLog、Core File、Display；
2. M2：IPC、Node-API；
3. M3：XComponent、Input 及回调；
4. M4：ArkUI、版本化函数表、可访问性；
5. M5：其余公开 NDK kits。

API13 的现有手写绑定不直接作为 API26 真相源，只作为差异和回归参考。生成层、手工修正层、兼容层必须分开，以便 SDK 更新后定位变化。

## 7. 产物与应用集成

### 7.1 Runtime artifact

默认版本格式：

```text
10.0.10-ohos.1
10.0.10-ohos.1-api18
10.0.10-ohos.1-api20
10.0.10-ohos.1-api23
10.0.10-ohos.1-api26
```

默认包以 API15 为最低兼容基线；只有 ABI 探针或系统依赖证明无法兼容时才发布 api18/api20/api23/api26 变体。产物仓库布局：

```text
releases/10.0.10-ohos.1/
  arm64-v8a/runtime-pack/
  arm64-v8a/nativeaot/
  x86_64/runtime-pack/
  x86_64/nativeaot/
  manifest.json
  sbom.spdx.json
  SHA256SUMS
```

manifest 必须包含：runtime-origin commit、runtime commit、bindings commit、.NET SDK、Clang/LLD、CMake/Ninja、SDK 版本和哈希、目标 triple、最低/已验证 API、ABI、native 依赖、许可证及生成时间。

### 7.2 PublishAotCross

应用侧入口示例：

```powershell
dotnet publish `
  -r linux-musl-arm64 `
  -p:OpenHarmonyTarget=true `
  -p:OpenHarmonyApiLevel=26 `
  -p:OpenHarmonyAbi=arm64-v8a
```

`PublishAotCross` 负责 .NET10 NativeAOT 的交叉编译参数、OHOS sysroot/toolchain、运行时产物和 binding shim 的 staging；`OpenHarmonyApiLevel` 默认 15，示例显式选择 API26。DevEco/Hvigor 负责 HAP 模块配置、签名和最终打包。

保留 stock RID 是为了适配 .NET 8+ 的精简 RID 图；自定义 `openharmony-*` RID 不作为 stock SDK restore 的前提。实际链接目标由 `OpenHarmonyTarget` 和架构属性决定。

### 7.3 HAP 和 Blazor 样例

Blazor Hybrid 样例升级到 net10.0，固定所有 runtime、bindings 和 PublishAotCross 版本，使用 API15/API18/API20/API23/API26 profile 进行端到端验证。HAP 的 native 目录按 `libs/{abi}` 组织，不能把 `compatibleSdkVersion` 永久写死为 26；最低兼容 profile 应能表达 API15。

样例需覆盖：安装、启动、UI、日志、文件、线程、网络、ICU、IPC、NativeAOT 绑定调用，以及 arm64 真机和 x86_64 模拟器两条路径。

## 8. 测试和发布门槛

CI 矩阵：

```text
SDK API: 15, 18, 20, 23, 26
ABI:     arm64-v8a, x86_64
```

### 8.1 源和生成

- upstream commit、runtime commit、bindings commit 全部固定；
- SDK manifest、许可证和哈希齐全；
- 绑定重新生成后 `git diff --exit-code`；
- 生成器、Clang、CMake、Ninja 版本可复现。

### 8.2 ABI 和链接

原生 probe 与托管 probe 成对执行，检查：

- `sizeof`、`alignof`、`offsetof`；
- 枚举、bitmask、错误码；
- pointer/handle/union/bool/char/size_t；
- callback 调用约定和回调生命周期；
- 导出符号、依赖 `.so`、未解析符号和目标 triple。

### 8.3 运行时与 HAP

- API15、API18、API20、API23、API26 均完成编译和运行回归；
- arm64 必须在真实设备安装和启动；
- x86_64 必须在模拟器安装和启动；
- NativeAOT smoke app 执行至少一个真实 NDK 绑定调用；
- Runtime 和 HAP 启动、GC、线程、mmap/mprotect、文件、网络、ICU、异常路径通过；
- 任何 ABI 失败都阻止该 ABI 发布。

## 9. CI、版本通道和回滚

CI 分为源完整性、绑定生成、交叉编译/ABI、设备回归、HAP 端到端五类作业。SDK 可由受控缓存或自托管 runner 提供，版本和哈希必须进入 manifest，不能依赖开发机未声明的全局安装。

发布通道：

- `preview`：允许 API26 Beta SDK；
- `rc`：代码、ABI 和产物格式冻结，完整矩阵通过；
- `stable`：API26 SDK 本身达到正式稳定条件后启用。

当 API26 SDK 发生 ABI 或系统库不兼容时，保留已发布包，重新生成 API15 基线或独立 api18/api20/api23/api26 变体；禁止静默覆盖已有版本。

## 10. 分阶段里程碑

- **M0 基线冻结**：锁定 upstream/runtime/bindings/SDK/工具链和 manifest 格式。
- **M1 .NET10 arm64**：冻结 API15/API18 SDK manifest 和测试环境，完成 runtime 平台骨架、NativeAOT、API15 基线和 arm64 真机 smoke。
- **M2 x86_64**：完成第二架构、模拟器 smoke 和双架构 ABI 差异修正。
- **M3 Bindings 生成链**：建立 API26 manifest、生成器、M1 模块和 ABI probe。
- **M4 Bindings 扩展**：完成 IPC/Node-API、XComponent/Input、ArkUI 等分阶段模块。
- **M5 应用集成**：升级 PublishAotCross 和 Blazor HAP 样例，验证 API15/API18/API20/API23/API26。
- **M6 发布自动化**：产物、SBOM、许可证、哈希、preview/rc/stable 通道和回滚。
- **M7 稳定化**：处理设备差异、SDK 变更和剩余公开 NDK kits。

## 11. 完成定义

本期方案完成必须同时满足：

1. .NET10 固定源版本可重建；
2. Runtime 在 arm64 真机和 x86_64 模拟器上通过 NativeAOT 端到端验证；
3. Bindings 生成可复现，ABI probe 通过；
4. API15/API18/API20/API23/API26 均有编译和运行证据；
5. HAP 样例可安装、启动并调用真实绑定；
6. 产物可反查全部源码、SDK、工具链、依赖和哈希；
7. API26 Beta 状态在发布通道和文档中明确标识。

## 12. 参考资料

- [.NET 支持策略](https://dotnet.microsoft.com/en-us/platform/support/policy)
- [.NET 10 下载](https://dotnet.microsoft.com/en-us/download/dotnet/10.0)
- [HarmonyOS 发布信息](https://developer.huawei.com/consumer/cn/information/releases)
- [HarmonyOS 7 API26 Developer Beta1](https://developer.huawei.com/consumer/cn/activity/developerbeta/harmonyos-developer-beta-7-1)
- [HarmonyOS 构建 profile 与 ABI](https://developer.huawei.com/consumer/cn/doc/harmonyos-guides-V5/ide-hvigor-build-profile-V5)
- [.NET RID catalog](https://learn.microsoft.com/en-us/dotnet/core/rid-catalog)
- [ClangSharp](https://github.com/dotnet/ClangSharp)
- [NativeAOT interop](https://learn.microsoft.com/en-us/dotnet/core/deploying/native-aot/interop)
