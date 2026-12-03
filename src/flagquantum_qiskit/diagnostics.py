"""安装/运行前诊断。默认不探测 CUDA，不演化量子线路，不修改环境。"""

import argparse
from importlib import metadata
import json
import platform
import sys

from ._version import __version__
from .capabilities import REQUIRED_VERSIONS, OPTIONAL_VERSIONS, capabilities


def diagnose_environment(*, device="cpu", precision="double"):
    """ok 仅表示前置条件通过，不等于数值验收；返回 JSON 可序列化报告。"""
    report = {
        "schema_version": 1, "adapter_version": __version__,
        "python": platform.python_version(), "platform": platform.platform(),
        "package_path": __file__, "requested": {"device": device, "precision": precision},
        "dependencies": {}, "errors": [], "warnings": [], "execution_tested": False,
    }
    if not (3, 10) <= sys.version_info[:2] < (3, 13):
        report["errors"].append("Python must be >=3.10,<3.13; the validated baseline is Windows/Python 3.11.")
    try:
        from packaging.specifiers import SpecifierSet
        from packaging.version import Version
    except ImportError:
        SpecifierSet = Version = None
        report["errors"].append("packaging is missing; reinstall the package with its dependencies.")
    for name, spec in {**REQUIRED_VERSIONS, **OPTIONAL_VERSIONS}.items():
        optional = name in OPTIONAL_VERSIONS
        try:
            installed = metadata.version(name)
        except metadata.PackageNotFoundError:
            installed = None
        try:
            compatible = bool(installed and SpecifierSet and Version(installed) in SpecifierSet(spec))
        except (ValueError, TypeError):
            # Broken distribution metadata is exactly what diagnostics must
            # report, rather than crashing before producing its JSON output.
            compatible = False
        report["dependencies"][name] = {"installed": installed, "required": spec, "optional": optional, "compatible": compatible}
        if not compatible and not (optional and installed is None):
            report["warnings" if optional else "errors"].append(
                f"{name}: found {installed or 'not installed'}, expected {spec}. Install the documented dependency profile."
            )
    try:
        report["installed_distribution_version"] = metadata.version("flagquantum-qiskit")
        if report["installed_distribution_version"] != __version__:
            report["warnings"].append("Source and installed distribution versions differ; reinstall this checkout before release verification.")
    except metadata.PackageNotFoundError:
        report["installed_distribution_version"] = None
        report["warnings"].append("Adapter metadata is missing; install the package instead of injecting source paths.")
    if not report["errors"]:
        try:
            # 与 run 共用预检；后端导入还检查固定 FQ 私有数值入口。
            from .backend import FlagQuantumBackend
            backend = FlagQuantumBackend(device=device, precision=precision)
            report["normalized_device"] = backend.options.device
            if isinstance(device, str) and device.startswith("cuda"):
                import torch
                from .validation import normalize_device
                resolved = normalize_device(device)
                report["normalized_device"] = resolved
                report["cuda"] = {"runtime": torch.version.cuda, "device": torch.cuda.get_device_name(resolved)}
                try:
                    import triton
                    report["cuda"]["triton"] = getattr(triton, "__version__", "unknown")
                except ImportError:
                    report["cuda"]["triton"] = None
                    if precision == "single":
                        raise ImportError("Triton was discoverable but could not be imported; install the documented Triton profile.")
        except Exception as exc:
            report["errors"].append(f"{type(exc).__name__}: {exc}")
    if platform.system() != "Windows" or sys.version_info[:2] != (3, 11):
        report["warnings"].append("Outside the locally validated Windows/Python 3.11 baseline.")
    report["ok"] = not report["errors"]
    report["next_step"] = "Run a real Bell circuit and relevant regression tests; prerequisite checks do not prove kernel/JIT compatibility."
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--precision", choices=("single", "double"), default="double")
    parser.add_argument("--capabilities", action="store_true", help="Print static capabilities without loading numerical dependencies")
    args = parser.parse_args(argv)
    result = capabilities() if args.capabilities else diagnose_environment(device=args.device, precision=args.precision)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
