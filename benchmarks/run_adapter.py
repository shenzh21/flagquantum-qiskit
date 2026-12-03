"""Measure the actual Qiskit -> adapter -> FQ -> Result path with stage timings.

This is an instrumented adapter benchmark, not a pure kernel benchmark or an
Aer speed comparison. State preparation, Python control and sampling remain
inside their real execution paths. CUDA boundaries synchronize explicitly.
"""

import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import statistics
import time
from unittest.mock import patch

import torch
from qiskit import QuantumCircuit, transpile
from flagquantum_qiskit import FlagQuantumBackend, __version__
from flagquantum_qiskit import engine
from flagquantum_qiskit.trajectory import Execution


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--precision", choices=("single", "double"), default="double")
    parser.add_argument("--qubits", type=int, default=8)
    parser.add_argument("--shots", type=int, default=128)
    parser.add_argument("--warmups", type=int, default=1)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not 2 <= args.qubits <= 20 or args.warmups < 0 or args.repeats < 1:
        parser.error("qubits must be 2..20; warmups>=0 and repeats>=1")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    output = args.output or Path("benchmarks/results") / f"adapter_{stamp}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        stream.write('{}\n')
    report = {"schema": "adapter_timing_v1", "started_utc": stamp,
              "adapter_version": __version__,
              "versions": {name: version(name) for name in ("qiskit", "flagquantum", "torch")},
              "configuration": {key: value for key, value in vars(args).items() if key != "output"},
              "scope": "Instrumented full user workflow. No Aer comparison or peak-memory measurement. Not a published benchmark suite.",
              "stages": {"prepare_ms": "Shared preflight/conversion/noise preparation",
                         "execute_ms": "Real FQ execution including sampling and Python trajectory control; not kernel-only",
                         "other_run_ms": "Residual Result/Job construction and dispatch, including timing wrapper overhead",
                         "transpile_ms": "Qiskit transpile only; input circuit construction excluded"},
              "cases": [], "completed": False, "all_passed": False}
    try:
        backend = FlagQuantumBackend(num_qubits=args.qubits, device=args.device, precision=args.precision)
        def sync():
            if args.device.startswith("cuda"):
                torch.cuda.synchronize(torch.device(args.device))

        fast = QuantumCircuit(args.qubits, name="ghz_terminal")
        fast.h(0)
        for i in range(1, args.qubits):
            fast.cx(0, i)
        fast.measure_all()
        dynamic = QuantumCircuit(args.qubits, args.qubits, name="feedback_reset")
        dynamic.x(0)
        dynamic.measure(0, 0)
        with dynamic.if_test((dynamic.clbits[0], True)):
            dynamic.x(0)
        dynamic.measure(range(args.qubits), range(args.qubits))

        for circuit in (fast, dynamic):
            row = {"name": circuit.name, "runs": [], "passed": False}
            report["cases"].append(row)
            for iteration in range(args.warmups + args.repeats):
                measured = {}
                def timer(key, function):
                    def timed(*a, **kw):
                        sync()
                        started = time.perf_counter()
                        try:
                            return function(*a, **kw)
                        finally:
                            sync()
                            measured[key] = measured.get(key, 0.0) + (time.perf_counter() - started) * 1000
                    return timed
                sync()
                start = time.perf_counter()
                compiled = transpile(circuit, backend, seed_transpiler=7)
                measured["transpile_ms"] = (time.perf_counter() - start) * 1000
                # Local, serial instrumentation; no patched implementation is shipped in the package.
                with patch.object(backend, "_prepare", timer("prepare_ms", backend._prepare)), \
                     patch.object(engine, "execute", timer("execute_ms", engine.execute)), \
                     patch.object(Execution, "execute", timer("execute_ms", Execution.execute)):
                    sync()
                    run_start = time.perf_counter()
                    counts = backend.run(compiled, shots=args.shots, seed_simulator=7).result().get_counts()
                    sync()
                    measured["run_ms"] = (time.perf_counter() - run_start) * 1000
                measured["total_ms"] = (time.perf_counter() - start) * 1000
                measured["other_run_ms"] = measured["run_ms"] - measured["prepare_ms"] - measured["execute_ms"]
                allowed = {"0" * args.qubits, "1" * args.qubits} if circuit is fast else {"0" * args.qubits}
                assert sum(counts.values()) == args.shots and set(counts) <= allowed, counts
                if iteration >= args.warmups:
                    row["runs"].append(measured)
            row["median_ms"] = {key: statistics.median(run[key] for run in row["runs"]) for key in measured}
            row["passed"] = True
        report["completed"] = report["all_passed"] = True
    except Exception as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(output)


if __name__ == "__main__":
    main()
