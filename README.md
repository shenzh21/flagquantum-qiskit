# FlagQuantum Qiskit 适配器

独立的 Qiskit BackendV2 包：Qiskit 表达和转译线路，真实 FlagQuantum 执行量子数值，用户通过 Qiskit Job / Result 读取结果。当前源码版本 **0.3.0**；不是完整 Aer 平替，不注册 `AerSimulator(method="flagquantum")`。

支持 CPU / 单卡 NVIDIA CUDA、单/双精度、批次与参数绑定、测量/reset/控制流、常见噪声、状态与概率保存、通用 V2 primitives。能力的保证范围、差异与拒绝条件见 [接口契约](CONTRACT.md) 和 [兼容细节](COMPATIBILITY.md)。

## 安装并运行

本机验证基线：Windows / Python 3.11 / Qiskit 2.6.2 / FlagQuantum 0.3.1。CPU 使用 Torch 2.14.1+cpu；CUDA 使用 Torch 2.11.0+cu128 与 Windows Triton，见 [GPU 安装](GPU.md)。版本范围不意味着其中每个版本和平台均已验收。

```powershell
git clone https://github.com/shenzh21/flagquantum-qiskit.git
cd flagquantum-qiskit
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install torch==2.14.1+cpu --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\python.exe -m pip install .
.venv\Scripts\python.exe -m flagquantum_qiskit
.venv\Scripts\python.exe examples/bell.py
```

普通安装构建快照，之后修改源码不会自动改变已安装包。开发时用 `pip install -e ".[test]"`。状态保存/设置和 NoiseModel 对象需要 `.[aer]`；Aer 只提供这些对象，不承担生产演化。无需克隆或修改 FlagQuantum 上游源码。

```python
from qiskit import QuantumCircuit, transpile
from flagquantum_qiskit import FlagQuantumBackend

backend = FlagQuantumBackend()  # 默认 CPU / double
circuit = QuantumCircuit(2)
circuit.h(0)
circuit.cx(0, 1)
circuit.measure_all()
compiled = transpile(circuit, backend)
print(backend.run(compiled, shots=1000).result().get_counts())
```

CUDA 显式选择 `FlagQuantumBackend(device="cuda:0", precision="single")`；缺依赖/设备时明确失败，不回退 CPU 或改变精度。小线路没有 GPU 加速保证。

## 查询、预检与排错

```python
from flagquantum_qiskit import capabilities, diagnose_environment, AdapterError

print(capabilities())                 # 静态、JSON 可序列化，不加载数值引擎
print(diagnose_environment())         # 前置依赖检查，不执行量子线路
print(backend.capabilities())         # 还包含实例容量与 Target 指令
try:
    print(backend.validate(compiled, shots=1000))
    result = backend.run(compiled, shots=1000).result()
except AdapterError as error:
    print(error.contexts)             # 阶段、实验、线路及可定位的嵌套指令
    raise
```

`validate` 是可选的，`run` 自身使用同一完整预检；连续调用两者会重复准备。预检不演化/采样，但可能合成指令、构造噪声矩阵并分配内存，不保证实际执行不会超时、超循环预算或 OOM。异常继承 `QiskitError`，保留原异常链。

```powershell
python -m flagquantum_qiskit --capabilities
python -m flagquantum_qiskit --device cuda:0 --precision single
# 安装后也可使用命令 flagquantum-qiskit；诊断失败退出码为 1。
```

诊断可在数值依赖缺失时输出报告；`ok` 只表示前置条件通过。见 [排错与依赖维护](docs/maintenance.md)。

## 已知边界

- **Issue #1 部分修复：**0.3.0 接受全态 save 的完整量子位排列，返回提交线路物理位序，不自动逆转 layout。`set_statevector` 的默认转译问题仍保留保护；对原始线路使用 `transpile(circuit, backend, routing_method="none")`，不设置重排的初始布局。见 [问题记录](https://github.com/shenzh21/flagquantum-qiskit/issues/1) 和 [状态示例](examples/state_output.py)。
- 关联读出分组是明确扩展；非标准顺序/部分 initialize 的全局相位与 Aer 有已知差异；动态保存列表长度按实际访问次数，不保证与 Aer 静态优化一致。
- 不支持 Store/独立经典变量、非标准经典寄存器布局、其他模拟算法、多 GPU、异步队列或取消任务。未知输入明确拒绝。
- 固定环境内可复现 seed；不承诺与 Aer 或 CPU/GPU 逐 shot 相同。数值比较和统计比较使用不同标准。
- 默认容量上限 20 位（可配置 1–24），默认预算 256 MiB；不是实际峰值或多实验总内存的强制配额。

## 开发、验证与发布

```powershell
python -m pip install -e ".[test]"
python -m pip install "setuptools>=77,<82" wheel
$stamp = [DateTime]::UtcNow.ToString("yyyyMMdd'T'HHmmss.fffffff'Z'")
python -m pytest -q --junitxml=".cache/pytest_$stamp.xml"
python -m build --wheel --no-isolation
python tools/check_wheel.py dist/flagquantum_qiskit-0.3.0-py3-none-any.whl
```

CPU CI 在 Windows/Python 3.11 运行正式测试、构建 wheel，并在包目录外验证安装后的真实 FQ Bell/动态反馈、诊断 CLI 与版本一致性。GPU 用本机独立环境另行验收，不能把 CPU 跳过算成通过。每次远端执行状态见 [GitHub Actions](https://github.com/shenzh21/flagquantum-qiskit/actions)，本机实测依据见 [验证记录](VALIDATION.md)；不把 CPU 跳过算作 GPU 成功。

版本单一来源为 `_version.py`；构建包不含测试、研究、缓存或上游源码。`check_wheel.py` 复用现有依赖，只隔离安装适配器，不冒称从零安装全部依赖。每次报告使用新文件，旧证据不改写。完整流程见 [维护指南](docs/maintenance.md) 与 [变更记录](CHANGELOG.md)。

## 导航

| 需要 | 入口 |
| --- | --- |
| 兼容保证、扩展、差异、未支持项 | [CONTRACT.md](CONTRACT.md)、[COMPATIBILITY.md](COMPATIBILITY.md) |
| 使用与诊断示例 | [Bell](examples/bell.py)、[预检](examples/diagnose_and_validate.py)、[状态](examples/state_output.py) |
| 源码组织与数值边界 | [ARCHITECTURE.md](ARCHITECTURE.md)、[ADR-002](ADR-002-basic-aer-compatibility.md) |
| 最新/历史验证、测试导航 | [VALIDATION.md](VALIDATION.md)、[tests/README.md](tests/README.md) |
| 引擎正确性/性能与适配开销 | [benchmarks/README.md](benchmarks/README.md) |
| CUDA 安装与历史实测 | [GPU.md](GPU.md) |
| 旧产品展示与架构图 | [主页](site/index.html)、[汇报](site/report.html)、[架构 SVG](docs/architecture.svg)（CPU 0.2 阶段历史资料） |

仓库：[shenzh21/flagquantum-qiskit](https://github.com/shenzh21/flagquantum-qiskit)。更早审查/交付报告和 `tests/results` 中的 JSON 均描述形成时的快照，不是当前源码自动取得的验收结论。
