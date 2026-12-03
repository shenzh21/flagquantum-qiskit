# 验证记录

## 0.3.0 发布前复核 — 2026-12-03

追加测试实际发现并修复两项边界问题：损坏的版本 metadata 不再使诊断崩溃；AdapterError 可通过 pickle 保留错误原因和结构化上下文。新增 4 项正式测试（两种 metadata、序列化、可选 Aer 缺失），修复前 3 失败、1 通过，修复后全部通过。

最终完整复跑：**CPU 246 passed、21 CUDA skipped；CUDA 环境 267 passed，其中 21 项实际 CUDA**。最终 wheel 在 CPU 和 CUDA single 下重新隔离安装，目录外核心测试全程禁止导入 Aer，Bell、动态反馈、版本/导入来源和 CLI 均通过。新 wheel 与最终包源码逐字节相符；此前 0.3.0 初轮 wheel/报告另存，不覆写其证据。

[本轮复核记录](tests/results/prepush_validation_20261203T101313.746682Z.json) 包含最终测试和 wheel 报告索引。此处是提交前的本地证据；推送后的自动测试状态见 [GitHub Actions](https://github.com/shenzh21/flagquantum-qiskit/actions)。源码更新不自动创建 PyPI、tag 或 GitHub Release。Issue #1 仅 save 部分修复，set 的保护和其余已知差异仍保留。


## 0.3.0 接口工程化验收 — 2026-12-03

当前本地源码完成能力契约/诊断/预检/错误上下文、全态 save 排列修复、CI 与 wheel 验证入口。版本为 0.3.0，未提交/推送、未发布 Release/PyPI；set 转译语义问题仍保留保护，不能把本次通过解释成 Issue #1 全部修复。

[本轮结构化记录](tests/results/adapter_contract_validation_20261203T095740.543283Z.json) 包含源文件/测试散列、执行命令、报告索引和限制；原有结果/夹具/历史草稿逐字节保持不变。

| 验证 | 结果 |
| --- | --- |
| CPU 全套，Torch 2.14.1+cpu | **242 passed，21 CUDA skipped**；JUnit 时间约 88.99 秒 |
| CUDA 环境全套，Torch 2.11.0+cu128 | **263 passed**；其中 **21 项实际 CUDA**，其余主要 CPU；JUnit 时间约 103.32 秒 |
| CPU 与 CUDA single wheel smoke | 同一 0.3.0 wheel 分别隔离安装，从目录外通过真实 FQ Bell、动态反馈、版本/来源断言与两种 CLI 入口 |
| 新用户示例 | state_output 与 diagnose_and_validate 实际通过 |
| 适配器计时脚本 | CPU double / CUDA single，4 位/16 shots、GHZ 与动态反馈，各预热 1 次、测量 2 次；检查输出通过，不形成性能优劣结论 |
| 其他 | Python 语法、YAML 结构和当前文档链接检查通过；GitHub workflow 尚未远端执行 |

正式测试显式导入工作区 src，未使用旧 CPU wheel 作为被测实现。新 wheel 的 18 个包模块与验收源码逐字节核对；构建复用现有依赖，安装验证仅隔离适配器，不冒称新机器从零依赖安装。wheel 内 README 是构建时快照，本段验收记录于构建后新增，无需为测试数字重建 wheel。

原始报告：[CPU 全套](tests/results/adapter_contract_cpu_20261203T094911.5014916Z.xml)、[CUDA 全套](tests/results/adapter_contract_cuda_20261203T095100.2877670Z.xml)、[CPU 安装](tests/results/adapter_wheel_cpu_20261203T095329.3378374Z.json)、[CUDA 安装](tests/results/adapter_wheel_cuda_20261203T095430.6578131Z.json)。

## 以下为 0.2 历史验证记录


当前源码更新、独立审查后已修复和未修复事项见 [交付整理](docs/delivery-2026-11-23.md)。下方“尚未推送”等状态保留其验收阶段的历史语境；本次提交已纳入相应实现，不重写历史结果。

历史产品验收日期：2026-11-19。Windows / Python 3.11 / Qiskit 2.6.2 / 官方FlagQuantum 0.3.1 Windows ABI3 wheel / Torch 2.14.1+cpu / 测试参考Aer0.18.4。研究源码0.4.0未修改、未注入运行环境。测试时适配器为editable0.2.0；交付wheel另做安装验证。下述190项是历史累计用例，不代表2026-11-23独立仓库整理时重新跑过同一套测试；仓库验证应单列新记录。

## 2026-11-23 阶段二：Windows Triton 默认路线

[原生 Triton 验证报告](tests/results/gpu_triton_validation_2026-11-23.json) 的 `all_passed=true`。独立环境新增 triton-windows 3.6.0.post26，Torch 仍为 2.11.0+cu128；所有 FQ_* 环境覆盖为空，701 个 FQ Python 源文件未改，未使用 fallback。实际执行 Triton JIT、3/8/12 位 single 随机矩阵/CX、20 位 RY/RZ pair 及 RX/RZ loop；最大原始振幅误差 3.18e-7，低于事前 2e-5 阈值。single Bell 4096 shots 为 00=2037、11=2059，pip check 通过。

Windows 移植包来自 triton-lang/triton-windows，不把主线 Linux wheel 描述为支持 Windows，也不通过 FQ[cuda] 自动引入主线包。适配器已恢复 CUDA single/double；默认 CPU/double 不变，缺 Triton 时给出明确依赖诊断。最新两精度适配器回归与 wheel 安装验收已通过，下方 double-only 阶段报告保持原样、单独标识。安装详见 [GPU.md](GPU.md)。

[默认 Triton 适配器验收报告](tests/results/gpu_triton_adapter_validation_2026-11-23.json) 的 `all_passed=true`：CPU 全量 **215 passed、11 CUDA skipped（33.94s）** 的结果经源码/测试哈希匹配后复用；Torch 2.11.0+cu128 / triton-windows 3.6.0.post26 环境另行实际执行全套 **226 passed、0 skipped（41.47s）**，其中 **11 个实际 CUDA 用例**，其余多数默认 CPU。

冻结快照构建 wheel、安装到独立目标目录并从包目录外通过 CUDA single Bell（256 shots：00=132、11=124）和动态反馈（17 shots：10=17）smoke；设备为 cuda:0，pip check 通过。该 wheel SHA256 为 `d4af017575407fc3dcd8257663b19b4c1d1cce2d660e83619046e42a5e4ef254`。这段结果文档补充晚于验证 wheel 快照，没有重测或重建；METADATA 保留构建时 README，当前版本仍为 0.2.0，改动尚未推送。

[公开 benchmark 实例](benchmarks/README.md)的同环境 FQ CPU/GPU single 三例数值也通过，小线路 GPU 仍更慢；它们是独立性能探索，不混入上面的适配器用例数。旧无 Triton 单精度失败及 double-only 验收证据继续保留。

## 2026-11-23 阶段一：double-only 接入验收（历史）

新增设备接入未提交/推送，版本仍为 0.2.0；历史 CPU 报告保持原样。当时冻结源码的 CPU 完整检查为 **214 passed、6 CUDA skipped（33.89s）**；CUDA 环境完整检查为 **220 passed、0 skipped（38.89s）**。其中实际 CUDA 用例为 **6 个**，其余多数默认 CPU；跳过项不能算 GPU 通过。目标环境为 NVIDIA GeForce RTX 5070 Laptop GPU（8 GB）、驱动 573.24；独立环境已安装 Torch 2.11.0+cu128，不替换已有 CPU 环境、不安装 Toolkit 或更新驱动。

[真实 FQ 原生 CUDA probe](tests/results/gpu_native_validation_2026-11-23.json) 已归档：双精度 Bell 2048 shots 与 3/8/12 位随机线路通过，对 Qiskit 最大原始振幅误差 5.93e-16；但单精度因 Triton 路径失败，因此总体 all_passed=false。关闭部分可选优化仍不足以避开单精度 CX 分支，当时适配器暂限 double 并拒绝 CUDA single。适配器双精度范围的独立验收成功，不能据此声称单精度通过或性能提升。安装及限制见 [GPU.md](GPU.md)，公开实例结果见 [benchmarks/README.md](benchmarks/README.md)：同环境 3 例 double 数值通过，小线路 GPU 更慢；NVIDIA 等候选框架未安装/运行。

[适配器 GPU 验收报告](tests/results/gpu_adapter_validation_2026-11-23.json)的 `all_passed=true`：CPU 结果经源码/测试哈希匹配后复用，GPU 环境全量另行实际执行；从冻结快照构建 wheel，安装到独立目标目录并在包目录外完成 CUDA Bell（256 shots：00=132、11=124）与动态反馈（17 shots：10=17）smoke，确认设备 cuda:0；pip check 通过。19 份历史结果保持原样。新验证 wheel SHA256 为 `1672321ec9d6733fec3761557cca533cb33613b82d86983caf5662b4e432a186`。

本段结果说明在验证 wheel 构建后补入；未重跑测试或重建 wheel，METADATA 的 README 是构建时快照。该结论仅对应当时的 double-only 源码/测试快照；恢复两精度后的新验收见上方阶段二。版本仍为 0.2.0，GPU 改动尚未推送。

## 2026-11-23 独立仓库验证

另一次完整验证基于 Git 快照 `c289a6d7eb5da9a3baf9de84b47043092120fc40` 的干净导出目录：**190 passed in 42.29s**，0失败、0错误、0跳过。确认导入干净目录源码后执行测试，再从同一快照构建0.2.0 wheel，安装至独立目标目录并从包目录外运行 Bell 与动态线路 smoke，均成功。复用现有固定版本依赖，不是新平台或从零下载依赖的验证。详细命令、导入来源、源码与 wheel 散列见 [repository_validation_2026-11-23.json](tests/results/repository_validation_2026-11-23.json)。这是新的完整运行，与下方186加针对性回归的历史记录分开；本段文档补充发生在验证构建后，未重建该 wheel，也没有替换本地历史交付包。

## 真实运行结果

- 完整测试：**186 passed in 33.71s**，0失败/0跳过，含全部17条用户QASM回归。
- 随后修正canonical全幅initialize相位：兼容模块 **42 passed in 16.35s**；新增逆序初始化差异特征例 **1 passed in 3.58s**。
- 累计 **190个不同用例通过**。这是完整186加针对性最终回归，不冒称最终版本一次190全量运行。
- `python -m pip check`：No broken requirements found；源码compileall成功。
- 最终0.2 wheel安装后，从包目录外导入确认来自`.venv/Lib/site-packages`；标准Bell（1000shots、seed7）为 `{'00':484,'11':516}`，compiled仍2位。原机器绝对路径保留在历史JSON中，不是复现所需目录。
- wheel目录外动态/reset/save/memory、噪声、parameter_binds、V2 Sampler/Estimator全部smoke通过，Aer.run被禁止；另一个独立子进程完全阻断Aer导入，核心Bell仍通过。当前`.venv`保留wheel安装而非editable。
- wheel包含13个Python模块和4个dist-info文件，无upstream/tests/缓存/venv；METADATA含构建时的0.2 README快照及aer extra，不包含后续文档/主页修改。SHA256为 `6d1576f07571d0aa4700df285b6b8ec78a74186166a95eb7e4ca2421948478a2`。
- 用户17条线路最大精确概率误差 `9.769962616701378e-15`，阈值 `2e-9`；L1阈值 `2e-8`。每条8192shots，统计容差事前设定，未按结果放宽。

完整版本/命令/源码哈希/测试哈希见 [phase2_verification.json](tests/results/phase2_verification.json)，JUnit分别为 [完整测试](tests/results/phase2_pytest.xml)、[相位回归](tests/results/phase2_phase_regression.xml)、[逆序初始化](tests/results/phase2_reverse_initialize.xml)。用户线路细节见 [user_circuits.json](tests/results/user_circuits.json)。

以下为项目根目录中的复现命令，不表示本次文档维护再次执行了测试。测试源码修改前先按README切换为editable；`--no-isolation`构建需要当前环境具备 `setuptools>=77` 与 `wheel`。

```powershell
$reportStamp = [DateTime]::UtcNow.ToString("yyyyMMdd'T'HHmmss.fffffff'Z'")
.venv\Scripts\python.exe -m pytest -q --junitxml="tests/results/pytest_$reportStamp.xml"
.venv\Scripts\python.exe -m pytest tests/test_aer_compatibility.py -q
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe -m build --wheel --no-isolation
```

每次重跑的 JUnit 文件带 UTC 时间戳；用户线路模块另自动生成 `tests/results/user_circuits_<UTC时间戳>.json`（含微秒）。历史 `phase2_pytest.xml` 和 `user_circuits.json` 保留原样。

## 验证覆盖与来源

覆盖基础用户流程、17标准门×2精度、非对称端序与经典映射、多寄存器/重复写位、批次/绑定/memory/seed、输入和默认选项隔离、保存复相位/概率子集/期望/conditional/pershot、initialize三形式/纠缠子集/set_statevector/矩阵门、嵌套经典控制与循环预算、噪声顺序/局部优先/label/读出反馈、V2多PUB及metadata、空输出、保存预算及拒绝路径。

测试显式拦截AerSimulator.run、BasicSimulator与Qiskit Statevector演化入口，观测真实FQ sample及门/测量/reset/Kraus私有kernel调用；Statevector只作测试参考或生产结果容器。Aer在本环境已安装，仅用于扩展对象/局部通道表示和独立对照，不能沿用首版“环境没有Aer”的当前声明。

独立精确参考与统计对照分开：理想振幅含global_phase严格比较；噪声可能采用不同Kraus分解，比较物理密度/分布，不要求每shot纯态或随机序列一致。噪声2048shots的预定familywise Hoeffding容差为0.06750929627442243；这不是精确状态容差。

## 已确认的Aer差异

- [相关读出历史证据](tests/results/aer_correlated_readout_difference.json)：联合矩阵规定01读为10，本工具返回10、Aer返回01。后续装配诊断确认两条measure分别作用于 `[0]`、`[1]`，不命中Aer的 `[0,1]` 规则；本工具主动合并连续测量，属于规则语义扩展，不能据此声称FQ计算更准确。历史JSON原文保留，解释以本段及兼容矩阵的澄清为准。
- [初始化相位历史证据](tests/results/aer_initialize_phase_difference.json)：两边密度误差约1.13e-16，但保存振幅存在整体相位差。后续探针确认Aer预先给initialize向量乘顶层phase：全幅顺序路径替态，逆序/部分路径reset+prepare可能同时保留旧态phase；本工具后者不额外重乘。这是尚未修正的振幅API差异，不能用物理等价宣称完全兼容。
- Aer0.18.4末尾while在默认裁剪下触发Invalid jump destination；直接运行及transpile优化级别0～3均复现。原线路用 `AerSimulator(method="statevector", enable_truncation=False)` 后成功 `{'1':13}`，不是漏调用transpile。历史测试的循环后最终测量保留；工具另有循环终止和超预算测试。

2026-11-20补充诊断使用显式statevector，而非把旧automatic记录重新命名：[三差异检查](tests/results/diagnostics/statevector-differences/results.json)、[相位分支探针](tests/results/diagnostics/statevector-differences/phase_probe.json)、[while调用与测量装配](tests/results/diagnostics/statevector-differences/while_calling.json)。同目录包含原诊断脚本。JSON于仓库整理时逐字节复制，未改写历史结果；需要重跑时先把脚本复制到新的临时目录，它们会在自身目录输出JSON，避免覆盖这些证据。汇报页的 `site/report-assets/trace_bell.py` 亦为当时wheel环境的诊断脚本，其安装方式字段描述当时环境；不要将源码安装后的重跑冒充原记录。

完整边界见 [COMPATIBILITY.md](COMPATIBILITY.md)。以上耗时是单次验证记录，不构成性能结论。

## 用户数据和历史证据

原ZIP：`standalone_random_circuits.zip`，SHA256 `907a493c68b88c8085b9002483a0f5867b8bd1e16571cd05f652e652173aefc6`。仓库内已保留测试所需QASM与manifest，不需要原机器ZIP路径。仅复制数据，未运行外部脚本/QPY，未改原ZIP；逐文件来源见 [PROVENANCE](tests/fixtures/user_circuits/PROVENANCE.json)。

17条原始线路无测量，测试副本添加measure_all。零初态下均为单一基态输出，不能证明任意输入的完整幺正等价；复杂复振幅由其他测试覆盖。0.2已允许无输出线路成功返回空data，不再沿用首版无测量拒绝约束。

0.1历史86+17测试、无Aer环境与wheel报告保存在 `tests/drafts/phase1/` 及SHA256清单；`tests/results/verification_summary.json` 和 `wheel_smoke.json` 是旧版历史，不代表0.2。最终0.2 wheel目录外验证另见 [phase2_wheel_smoke.json](tests/results/phase2_wheel_smoke.json)。
