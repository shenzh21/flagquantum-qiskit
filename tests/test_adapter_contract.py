"""用户接口契约：预检不执行、诊断可恢复、转译产物和错误位置可解释。"""

import json
import os
import pickle
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest
import torch
from qiskit import QuantumCircuit, transpile
from qiskit.circuit import Instruction, Parameter
from qiskit.exceptions import QiskitError
from qiskit_aer import AerSimulator
from qiskit_aer.library import SaveStatevector

import flagquantum_qiskit
from flagquantum_qiskit import AdapterError, FlagQuantumBackend, capabilities, diagnose_environment
from flagquantum_qiskit import engine, fq_ops
from flagquantum_qiskit.trajectory import Execution


def test_capabilities_are_independent_and_do_not_probe_cuda(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Capability queries must not initialize CUDA")
    monkeypatch.setattr(torch.cuda, "is_available", forbidden)
    backend = FlagQuantumBackend(num_qubits=3)
    report = backend.capabilities()
    assert report["limits"]["num_qubits"] == 3
    assert set(report["target_operations"]) == set(backend.target.operation_names)
    assert report["features"]["correlated_readout"]["status"] == "extension"
    assert report["features"]["set_statevector_transpile"]["status"] == "known_issue"
    report["features"]["save_statevector"]["status"] = "broken"
    assert capabilities()["features"]["save_statevector"]["status"] == "supported"
    json.dumps(report)


def test_validate_uses_run_preparation_without_quantum_execution(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Validation must not evolve or sample")
    monkeypatch.setattr(engine, "execute", forbidden)
    monkeypatch.setattr(Execution, "execute", forbidden)
    monkeypatch.setattr(fq_ops, "zero", forbidden)
    monkeypatch.setattr(fq_ops, "gate", forbidden)
    angle = Parameter("a")
    fast = QuantumCircuit(2, name="bound")
    fast.ry(angle, 0)
    fast.measure_all()
    dynamic = QuantumCircuit(1, 1, name="feedback")
    dynamic.h(0)
    dynamic.measure(0, 0)
    with dynamic.if_test((dynamic.clbits[0], True)):
        dynamic.x(0)
    dynamic.save_statevector()
    backend = FlagQuantumBackend()
    defaults = dict(backend.options)
    state = torch.random.get_rng_state().clone()
    report = backend.validate([fast, dynamic], parameter_binds=[{angle: [0, 1]}, {}], shots=3)
    assert [r["path"] for r in report["experiments"]] == ["terminal_sampling", "terminal_sampling", "trajectory"]
    assert report["valid"] and not report["execution_tested"]
    assert dict(backend.options) == defaults
    assert torch.equal(state, torch.random.get_rng_state())
    assert fast.num_parameters == 1


def test_batch_is_fully_preflighted_and_errors_have_nested_location(monkeypatch):
    first = QuantumCircuit(1)
    first.measure_all()
    broken = QuantumCircuit(1, 1, name="bad_batch")
    with broken.if_test((broken.clbits[0], True)):
        broken.append(Instruction("unsupported_custom", 1, 0, []), [0])
    monkeypatch.setattr(engine, "execute", lambda *a: pytest.fail("First experiment ran before batch validation"))
    backend = FlagQuantumBackend()
    errors = []
    for method in (backend.validate, backend.run):
        with pytest.raises(AdapterError) as caught:
            method([first, broken], shots=1)
        error = caught.value
        assert isinstance(error, QiskitError)
        assert error.__cause__ is not None
        assert error.contexts[0]["experiment"] == 1
        assert error.contexts[0]["circuit"] == "bad_batch"
        assert [c["operation"] for c in error.contexts if "operation" in c] == ["if_else", "unsupported_custom"]
        assert error.contexts[-1]["qubits"] == [0]
        errors.append(error.reason)
    assert errors[0] == errors[1]


def test_execution_error_preserves_stage_and_cause(monkeypatch):
    circuit = QuantumCircuit(1, name="engine_failure")
    circuit.measure_all()
    def fail(*args):
        raise RuntimeError("kernel failed")
    monkeypatch.setattr(engine, "execute", fail)
    with pytest.raises(AdapterError, match="kernel failed") as caught:
        FlagQuantumBackend().run(circuit)
    assert caught.value.contexts[0]["stage"] == "execution"
    assert caught.value.contexts[0]["circuit"] == "engine_failure"
    assert isinstance(caught.value.__cause__, RuntimeError)


def test_cpu_diagnostics_does_not_probe_cuda(monkeypatch):
    monkeypatch.setattr(torch.cuda, "is_available", lambda: pytest.fail("CPU diagnostics probed CUDA"))
    report = diagnose_environment()
    assert report["ok"], report
    assert report["execution_tested"] is False
    assert report["dependencies"]["flagquantum"]["installed"] == "0.3.1"
    assert "cuda" not in report


def test_diagnostics_fails_for_incompatible_dependency(monkeypatch):
    from flagquantum_qiskit import diagnostics
    original = diagnostics.metadata.version
    monkeypatch.setattr(diagnostics.metadata, "version", lambda name: "99.0" if name == "flagquantum" else original(name))
    report = diagnostics.diagnose_environment()
    assert not report["ok"]
    assert any("flagquantum" in message for message in report["errors"])


@pytest.mark.parametrize("dependency", ["torch", "qiskit-aer"])
def test_diagnostics_reports_corrupt_version_metadata(monkeypatch, dependency):
    from flagquantum_qiskit import diagnostics
    original = diagnostics.metadata.version
    monkeypatch.setattr(diagnostics.metadata, "version", lambda name: "corrupt-version" if name == dependency else original(name))
    report = diagnostics.diagnose_environment()
    assert report["dependencies"][dependency]["compatible"] is False
    messages = report["warnings"] if dependency == "qiskit-aer" else report["errors"]
    assert any(dependency in message for message in messages)
    assert report["ok"] is (dependency == "qiskit-aer")
    json.dumps(report)


def test_adapter_error_can_cross_a_serialization_boundary():
    backend = FlagQuantumBackend()
    with pytest.raises(AdapterError) as caught:
        backend.validate(QuantumCircuit(1), unsupported_option=True)
    original = caught.value
    restored = pickle.loads(pickle.dumps(original))
    assert isinstance(restored, QiskitError)
    assert restored.reason == original.reason
    assert restored.contexts == original.contexts
    assert str(restored) == str(original)


def test_optional_aer_absence_is_not_an_environment_error(monkeypatch):
    from flagquantum_qiskit import diagnostics
    original = diagnostics.metadata.version
    def installed(name):
        if name == "qiskit-aer":
            raise diagnostics.metadata.PackageNotFoundError(name)
        return original(name)
    monkeypatch.setattr(diagnostics.metadata, "version", installed)
    report = diagnostics.diagnose_environment()
    assert report["ok"], report
    assert report["dependencies"]["qiskit-aer"]["installed"] is None


def test_cli_can_report_missing_dependencies_without_site_packages():
    # -S 移除依赖，只提供被测包自身；模拟新环境漏装依赖，不运行其他源码。
    env = dict(os.environ, PYTHONPATH=str(Path(flagquantum_qiskit.__file__).resolve().parents[1]))
    process = subprocess.run([sys.executable, "-S", "-m", "flagquantum_qiskit"],
                             env=env, capture_output=True, text=True, timeout=30)
    assert process.returncode == 1, process.stderr
    report = json.loads(process.stdout)
    assert not report["ok"] and not report["execution_tested"]
    process = subprocess.run([sys.executable, "-S", "-m", "flagquantum_qiskit", "--capabilities"],
                             env=env, capture_output=True, text=True, timeout=30)
    assert process.returncode == 0, process.stderr
    assert json.loads(process.stdout)["adapter_version"] == flagquantum_qiskit.__version__


@pytest.mark.parametrize("optimization", [None, 0, 1, 2, 3])
@pytest.mark.parametrize("device,precision", [("cpu", "double"), ("cpu", "single"), ("cuda:0", "double"), ("cuda:0", "single")])
def test_transpiled_permuted_saves_match_submitted_physical_state(optimization, device, precision):
    if device.startswith("cuda") and not torch.cuda.is_available():
        pytest.skip("Actual CUDA device required")
    backend = FlagQuantumBackend(num_qubits=2, device=device, precision=precision)
    circuit = QuantumCircuit(2)
    # 非对称复态可以发现错误的 qargs/LSB/最终 layout 重排。
    circuit.initialize(np.array([1, 2j, 3, -4j]) / np.sqrt(30))
    circuit.save_statevector(label="before")
    circuit.swap(0, 1)
    circuit.save_statevector(label="middle")
    circuit.swap(0, 1)
    circuit.save_statevector(label="after")
    kwargs = {} if optimization is None else {"optimization_level": optimization}
    compiled = transpile(circuit, backend, seed_transpiler=7, **kwargs)
    backend.validate(compiled, shots=1)
    actual = backend.run(compiled, shots=1).result().data()
    reference = AerSimulator(method="statevector").run(compiled, shots=1).result().data()
    for key in ("before", "middle", "after"):
        np.testing.assert_allclose(np.asarray(actual[key]), np.asarray(reference[key]),
                                   atol=2e-6 if precision == "single" else 1e-11, rtol=0)


def test_reversed_nested_pershot_conditional_save_and_partial_rejection():
    body = QuantumCircuit(2, 1)
    body.append(SaveStatevector(2, label="nested", pershot=True, conditional=True), [1, 0])
    from qiskit.circuit import IfElseOp
    circuit = QuantumCircuit(2, 1)
    circuit.x(0)
    circuit.append(IfElseOp((circuit.clbits[0], False), body), [1, 0], [0])
    values = FlagQuantumBackend().run(circuit, shots=2).result().data()["nested"]["0x0"]
    assert len(values) == 2
    for value in values:
        np.testing.assert_array_equal(np.asarray(value), [0, 1, 0, 0])
    partial = QuantumCircuit(2)
    partial.append(SaveStatevector(1), [0])
    with pytest.raises(AdapterError, match="all qubits exactly once"):
        FlagQuantumBackend().validate(partial)


@pytest.mark.parametrize("optimization", [0, 1, 2, 3])
def test_set_state_preserves_protection_and_documented_workflow(optimization):
    backend = FlagQuantumBackend(num_qubits=2)
    circuit = QuantumCircuit(2)
    circuit.x(0)
    circuit.swap(0, 1)
    circuit.set_statevector([0, 1, 0, 0])
    circuit.measure_all()
    compiled = transpile(circuit, backend, optimization_level=optimization)
    if optimization >= 2:
        with pytest.raises(AdapterError, match="ORIGINAL circuit.*routing_method"):
            backend.validate(compiled)
    else:
        assert backend.run(compiled, shots=3).result().get_counts() == {"01": 3}
    safe = transpile(circuit, backend, optimization_level=optimization, routing_method="none")
    assert backend.run(safe, shots=3).result().get_counts() == {"01": 3}
