"""包的公开入口：用 Qiskit 描述线路，由 FlagQuantum 的 CPU/CUDA 引擎执行。

用户可直接 ``from flagquantum_qiskit import FlagQuantumBackend``。
公开后端、能力契约、错误类型和诊断入口；数值依赖延迟加载。
"""

# 把内部 backend 模块中的类暴露在包顶层，保持用户导入路径简洁。
from ._version import __version__
from .capabilities import capabilities

# 这是适配器版本，不是外部 FlagQuantum 或 Qiskit 的版本。
# 限定 ``from flagquantum_qiskit import *`` 的公开名称。
__all__ = ["FlagQuantumBackend", "AdapterError", "capabilities", "diagnose_environment"]


def __getattr__(name):
    # 延迟导入，依赖损坏时仍可运行诊断命令和查询静态能力。
    if name == "FlagQuantumBackend":
        from .backend import FlagQuantumBackend
        return FlagQuantumBackend
    if name == "AdapterError":
        from .errors import AdapterError
        return AdapterError
    if name == "diagnose_environment":
        from .diagnostics import diagnose_environment
        return diagnose_environment
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
