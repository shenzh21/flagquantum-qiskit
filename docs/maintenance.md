# 安装排错、依赖升级与发布

## 用户排错顺序

1. `python -m flagquantum_qiskit`：确认 Python、源码/发行版本和实际导入位置。发现旧 wheel，使用当前解释器重新 `pip install .`；开发用 `pip install -e ".[test]"`。
2. CUDA 请求用 `--device cuda:0 --precision single`。如果不可用，按 GPU.md 选择 CUDA Torch 与 Windows Triton，不以 nvidia-smi 的版本栏代替真实执行。
3. `backend.validate(compiled, ...)`：按 `AdapterError.contexts` 定位哪个实验/嵌套指令失败。先绑定参数，标准门外操作先按 Target 转译；不支持指令不能通过改名绕过。
4. set 位序错误：回到**原始**线路，使用 `routing_method="none"` 且不指定非平凡 initial_layout。它不是一般硬件路由建议。
5. 预检通过后仍可能出现动态循环预算、输出预算、显存或 FQ 内核错误。减少具体任务规模或修复依赖；工具不会偷偷回退 CPU。

## 支持范围与升级门槛

| 项目 | 安装约束 | 实测基线 |
| --- | --- | --- |
| Python | >=3.10,<3.13 | Windows 3.11 |
| Qiskit | 2.6.2 | 2.6.2 |
| FlagQuantum | 0.3.1 | 官方 wheel 0.3.1；私有入口有运行时版本保护 |
| Torch | >=2.11,<2.15 | CPU 2.14.1+cpu；CUDA 2.11.0+cu128 |
| 可选 Aer | 0.18.4 | 噪声/保存对象与独立测试参考 |
| Windows Triton | 手动安装匹配版 | 3.6.0.post26；仅 CUDA single 必需 |

安装范围与已验收组合不同。升级时不先扩大版本范围再期待测试发现问题：先在独立环境确认 wheel 可安装、导入与公开/私有签名，运行完整 CPU 回归、目标 GPU 回归以及目录外 wheel smoke；逐项检查 Target、严格导入、端序、相位、经典控制、噪声和保存行为。特别核查 `fq_ops.py` 私有入口及 `engine.py` 的官方整体执行入口。保留新旧报告与失败证据，确认后再修改约束与诊断、能力契约；不改上游安装文件。

## 自动测试与发布流程

- `.github/workflows/cpu.yml`：push/PR/手动触发，Windows/Python 3.11，明确 CPU Torch，完整 tests，构建并目录外安装验证。使用只读仓库权限，不自动发布包。
- GPU：独立本机环境，执行同一全套测试；只统计实际 CUDA 的用例，不把 CPU 跳过算作 GPU 成功。不能用无 GPU 的 CI 证明 CUDA 能力。
- `_version.py` 是版本唯一来源，setuptools 动态读取；Backend、Python 包和安装 metadata 必须一致。API/语义变化需写 CHANGELOG；依赖更新按上面的门槛。
- README/CONTRACT/COMPATIBILITY 更新后再构建。`python tools/check_wheel.py <wheel>` 在临时 venv 内安装适配器、从包目录外测试 Bell/动态反馈/CLI/版本，复用当前依赖，不冒称从零依赖安装。
- 每次验收使用时间戳 JSON/XML；报告中记录实际版本、导入路径、源码散列、失败/跳过及设备。历史报告只读，当前结论应指向新的记录。
- 发布前核对干净 Git 差异、完整验证结果、wheel SHA256 与已知限制；用户明确要求后再提交/推送或发 Release。本轮没有自动发 PyPI、tag 或 Release。

## 变更时至少检查什么

| 改动 | 必须关注 |
| --- | --- |
| 新门/状态/控制指令 | Target 可生成、validate 可解释、真实 FQ 执行、独立参考、嵌套和排列组合 |
| 结果与噪声 | 位序/测量映射、相位或分布契约、batch/memory/save 聚合 |
| 环境或依赖 | 诊断失败模式、无 fallback、CPU/GPU 代表用例、安装包导入 |
| 文档/报告 | 当前与历史分开、链接有效、报告不覆写、不把工作流配置称为已运行 |

GitHub 工作流结构参考 [官方 Python 构建与测试文档](https://docs.github.com/en/actions/tutorials/build-and-test-code/python)。后续首次远端执行失败应保留日志，不能用本机通过代替远端成功。
