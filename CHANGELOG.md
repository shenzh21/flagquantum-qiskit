# 变更记录

## 0.3.0 — 2026-12-03（源码更新；未发布 PyPI/Release）

- 统一 supported/extension/known_difference/known_issue/unsupported 能力契约，提供静态和后端实例查询。
- 新增 `validate`，与 `run` 共享预检；提供兼容 QiskitError 的分阶段/嵌套指令错误上下文。
- 延迟加载数值依赖，新增环境诊断函数、模块 CLI 和安装命令入口；报告缺依赖、版本和设备问题，损坏的版本 metadata 也返回可读诊断。
- 结构化错误支持 pickle 传递；目录外核心 wheel smoke 完全阻断 Aer 导入，验证可选依赖边界。
- 修复完整排列的 save_statevector 被拒绝；继续返回提交线路物理位序。set 的转译语义问题未修复，保留保护并提供针对性错误提示，Issue #1 不关闭。
- 增加组合契约测试、Windows CPU CI、目录外 wheel 安装验证、用户示例和适配器分阶段耗时脚本。
- 版本统一由 `_version.py` 定义，更新使用入口和维护指南；历史证据不改写。

## 0.2.0 — 历史源码

2026-11-19 基础 Aer 接口适配；2026-11-23 源码提交补充 CUDA single/double、QASMBench、独立审查、混合精度容差及报告时间戳。各阶段 wheel 与能力范围不同，见 [历史验证](VALIDATION.md) 和 [交付记录](docs/delivery-2026-11-23.md)，不能把所有 0.2.0 构建视为相同功能快照。
