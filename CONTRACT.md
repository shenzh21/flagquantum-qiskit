# 0.3.0 接口契约

本工具负责把 Qiskit 程序的受支持语义交给真实 FlagQuantum，并按 Qiskit 接口返回结果。它不承诺完整复刻 Aer，不改动上游框架，不静默更换引擎、设备、精度或丢弃指令。

## 能力状态

机器可读入口为 `capabilities()` / `backend.capabilities()`；返回独立 JSON 字典，`schema_version=1`。状态不是运行检测结果。Target 的名称列表仅为编译声明，参数、位数、指令类型、预算与具体组合仍须通过 `validate`。

| 状态 | 承诺 | 代表能力 |
| --- | --- | --- |
| supported | 在已写明输入和容差范围内支持 | Backend/Job/Result、批次/绑定、标准门、控制流、常见局部噪声、V2 包装器、全态 save |
| extension | 有意提供参考之外的行为，不能当成严格 Aer 兼容 | 将连续测量组合应用关联读出误差 |
| known_difference | 已知参考行为差异，相关结论不能宣称完全相等 | 非 canonical initialize 的相位、静态优化下 pershot 长度 |
| known_issue | 预期流程尚不完整，保留保护/临时流程 | set_statevector 在默认转译置换下的语义问题 |
| unsupported | 不开放或执行前拒绝 | 独立经典变量、非标准经典布局、其他模拟算法、多设备、异步取消 |

矩阵的具体范围见 [COMPATIBILITY.md](COMPATIBILITY.md)。任何新增指令必须同时更新 Target、转换/执行、能力契约及对应测试；仅添加名称不能成为“支持”。

## 输入到输出的边界

1. `run` 接受单 QuantumCircuit 或非空 list/tuple；参数绑定逐输入、逐索引配对，不能有未绑定运行参数。先验证整个批次，再执行第一个实验。
2. `run` 不隐式转译。用户可调用 Qiskit `transpile`；已转译线路仍是提交的真实输入，不自动逆转 final_layout。
3. `validate` 与 `run` 共享准备代码，报告顺序与展开后的实验顺序相同。不演化/采样；会检查不可达分支，但动态循环、峰值资源和内核成功只能在运行中确定。
4. `run` 同步完成并返回已完成 Job。重复 `result()` 不重新执行；默认选项、输入线路和全局随机状态不因单次选项覆盖而改变。无测量/save 时不偷偷补测量。
5. 结果保持经典位映射、寄存器分组、线路名称和 metadata。端序只在 Qiskit/FQ 表示边界转换一次；全态 save 按提交线路物理位序，不按保存指令 qargs 排列重新解释振幅。
6. 数值完全由 FQ 负责；Qiskit Statevector 只包装输出或在测试中作为参考，不能成为生产 fallback。噪声通过局部 Kraus 表示转换，不承诺 Aer 相同随机轨迹。

## 错误与诊断

`AdapterError` 继承 `QiskitError`，保留原始原因和 `__cause__`。`contexts` 是由外到内的列表：阶段 `options/input/noise/validation/conversion/instruction/execution`，以及适用的实验索引、线路名、指令索引/名称、外层量子位。所有索引从 0 开始。选项和噪声错误可能没有线路；整体 FQ 快路径运行错误通常只能定位实验，不能伪造失败门的位置。构造/set_options 的参数错误仍可直接为 QiskitError。

`diagnose_environment()` 和 `python -m flagquantum_qiskit` 检查安装、版本与所请求设备的前置条件。默认 CPU 不探测 CUDA。命令输出 JSON，失败退出 1；`--capabilities` 无需导入数值依赖。`ok=true` 不是数值正确性、驱动/JIT 完全兼容或任意平台认证。

## 一致性的含义

- 理想态：独立比较原始复振幅/相位与概率，按精度使用预定容差，不用只比较全局相位对齐掩盖 API 差异。
- 测量与噪声：比较理论分布/通道与固定统计标准，不要求相同 seed 跨引擎或跨设备给出相同 samples。
- 参考只比较同一提交线路的物理态。检验转译正确性时，另外检查原程序的逻辑输出和测量映射，不能只看两引擎都接受 compiled。
- 已知差异单独标记，不降低其余支持项的验收要求。测试通过是对应环境与用例范围的证据，不是形式化证明。

## 已知状态指令限制

0.3.0 修复 full save 的完整排列拒绝问题；缺位仍拒绝。set 仍要求 canonical 全位顺序，不能简单按 qargs 重排数据来猜测原意。对含 set 的原始线路使用 `routing_method="none"`，不要主动重排 initial_layout；已经转译失败的线路不能当成原线路再转译来恢复含义。[Issue #1](https://github.com/shenzh21/flagquantum-qiskit/issues/1) 保持开放，旧研究按当时实现保留。
