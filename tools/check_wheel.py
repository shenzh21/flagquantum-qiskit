"""Install a built wheel outside the checkout and verify its public contract.

The temporary venv reuses the caller's installed site-packages via a temporary
path file, but installs the adapter wheel itself without dependencies. This checks package
contents/import origin, not a fresh network installation of all dependencies.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import site
import subprocess
import sys
import tempfile
import venv
import zipfile


SMOKE = r'''
import json, pathlib, sys
from importlib.metadata import version
class NoAer:
    def find_spec(self, fullname, *args):
        if fullname == 'qiskit_aer' or fullname.startswith('qiskit_aer.'):
            raise ImportError('Aer deliberately blocked for core wheel smoke')
sys.meta_path.insert(0, NoAer())
import flagquantum_qiskit as package
from flagquantum_qiskit import FlagQuantumBackend, diagnose_environment
from qiskit import QuantumCircuit, transpile
path = pathlib.Path(package.__file__).resolve()
assert path.is_relative_to(pathlib.Path(sys.prefix).resolve()), (path, sys.prefix)
assert package.__version__ == version('flagquantum-qiskit')
device = sys.argv[1]
backend = FlagQuantumBackend(num_qubits=2, device=device, precision='single')
assert backend.backend_version == package.__version__
qc = QuantumCircuit(2)
qc.h(0); qc.cx(0, 1); qc.measure_all()
compiled = transpile(qc, backend)
assert backend.validate(compiled, shots=64)['valid']
counts = backend.run(compiled, shots=64, seed_simulator=7).result().get_counts()
assert set(counts) <= {'00', '11'} and sum(counts.values()) == 64
qc = QuantumCircuit(1, 1)
qc.x(0); qc.measure(0, 0)
with qc.if_test((qc.clbits[0], True)):
    qc.x(0)
qc.measure(0, 0)
assert backend.run(transpile(qc, backend), shots=3).result().get_counts() == {'0': 3}
report = diagnose_environment(device=device, precision='single')
assert report['ok'], report
print(json.dumps({'version': package.__version__, 'import': str(path), 'counts': counts,
                  'diagnostics': report, 'dynamic_feedback': 'passed', 'aer_import_blocked': True}))
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    wheel = args.wheel.resolve()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    output = args.output or Path(".cache") / f"wheel_check_{stamp}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    # Reserve the path before expensive work; never overwrite historical evidence.
    with output.open("x", encoding="utf-8") as stream:
        stream.write('{}\n')
    report = {"started_utc": stamp, "wheel": wheel.name, "device": args.device,
              "dependency_installation": "reuse caller packages; not a clean dependency download",
              "all_passed": False}
    try:
        report["wheel_sha256"] = hashlib.sha256(wheel.read_bytes()).hexdigest()
        with zipfile.ZipFile(wheel) as archive:
            names = archive.namelist()
            assert all(name.startswith("flagquantum_qiskit/") or ".dist-info/" in name for name in names), names
            assert not any("__pycache__" in name for name in names)
            report["wheel_entries"] = names
        with tempfile.TemporaryDirectory(prefix="fq-wheel-check-") as directory:
            root = Path(directory)
            env = root / "venv"
            venv.EnvBuilder(with_pip=True).create(env)
            executable = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
            # Nested venv --system-site-packages only sees the base interpreter,
            # not the calling venv. Share installed dependency directories only;
            # never add the checkout, upstream source, or editable finder hooks.
            destination = env / ("Lib/site-packages" if sys.platform == "win32" else
                                 f"lib/python{sys.version_info.major}.{sys.version_info.minor}/site-packages")
            dependency_dirs = [p for p in site.getsitepackages() if Path(p).is_dir() and Path(p).name == "site-packages"]
            (destination / "_fq_installed_dependencies.pth").write_text("\n".join(dependency_dirs) + "\n", encoding="utf-8")
            report["reused_dependency_directories"] = dependency_dirs
            subprocess.run([str(executable), "-m", "pip", "install", "--ignore-installed", "--no-deps", str(wheel)],
                           cwd=root, check=True, capture_output=True, text=True, timeout=120)
            process = subprocess.run([str(executable), "-I", "-c", SMOKE, args.device],
                                     cwd=root, capture_output=True, text=True, timeout=120)
            report["stdout"] = process.stdout
            report["stderr"] = process.stderr
            process.check_returncode()
            report["smoke"] = json.loads(process.stdout)
            cli = subprocess.run([str(executable), "-I", "-m", "flagquantum_qiskit", "--capabilities"],
                                 cwd=root, check=True, capture_output=True, text=True, timeout=30)
            assert json.loads(cli.stdout)["adapter_version"] == report["smoke"]["version"]
            command = env / ("Scripts/flagquantum-qiskit.exe" if sys.platform == "win32" else "bin/flagquantum-qiskit")
            console = subprocess.run([str(command), "--capabilities"], cwd=root,
                                     check=True, capture_output=True, text=True, timeout=30)
            assert json.loads(console.stdout)["adapter_version"] == report["smoke"]["version"]
            report["all_passed"] = True
    except Exception as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(output)


if __name__ == "__main__":
    main()
