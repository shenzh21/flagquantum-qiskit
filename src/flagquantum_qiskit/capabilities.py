"""无需导入数值引擎的兼容契约；Target 仍负责 Qiskit 编译能力声明。"""

from ._version import __version__

REQUIRED_VERSIONS = {"qiskit": "==2.6.2", "flagquantum": "==0.3.1", "torch": ">=2.11,<2.15"}
OPTIONAL_VERSIONS = {"qiskit-aer": "==0.18.4"}
ISSUE = "https://github.com/shenzh21/flagquantum-qiskit/issues/1"


def capabilities():
    """返回新的 JSON 字典；描述实现范围，不表示当前设备已通过实测。"""
    return {
        "schema_version": 1, "adapter_version": __version__,
        "interface": "Qiskit BackendV2 / JobV1 / Result", "method": "statevector",
        "devices": ["cpu", "cuda", "cuda:N"], "precisions": ["single", "double"],
        "dependencies": dict(REQUIRED_VERSIONS), "optional_dependencies": dict(OPTIONAL_VERSIONS),
        "statuses": {
            "supported": "Supported within documented inputs and numerical/statistical tolerances.",
            "extension": "Intentional behavior beyond the reference; not exact Aer equivalence.",
            "known_difference": "Observed reference difference; excluded from equality promises.",
            "known_issue": "An intended workflow is incomplete; use the documented restriction.",
            "unsupported": "Rejected or not exposed; never silently replaced with another engine.",
        },
        "features": {
            "backend_job_result": {"status": "supported", "scope": "Synchronous run, batches, counts, memory; completed jobs only."},
            "parameter_binds": {"status": "supported", "scope": "One mapping per circuit; equal-length sequences paired by index, not Cartesian product."},
            "save_statevector": {"status": "supported", "scope": "Full-register permutations accepted; output uses submitted physical qubit order, not final_layout."},
            "probabilities_expectation": {"status": "supported", "scope": "save_probabilities, save_probabilities_dict, Pauli save_expval; documented aggregation modes."},
            "dynamic_control": {"status": "supported", "scope": "Measurement/reset, if/for/while/switch, Bool/Uint expressions; bounded loops."},
            "noise": {"status": "supported", "scope": "Documented local Kraus channels and readout; compare channels/distributions, not seeded trajectories."},
            "primitives_v2": {"status": "supported", "scope": "Qiskit BackendSamplerV2 / BackendEstimatorV2 wrappers; Estimator uses sampling."},
            "correlated_readout": {"status": "extension", "scope": "Consecutive measurements grouped for joint readout; differs from Aer 0.18.4 instruction matching."},
            "initialize_phase": {"status": "known_difference", "scope": "Noncanonical full/partial initialize may differ from Aer in global phase; amplitude equality not promised there."},
            "pershot_save_length": {"status": "known_difference", "scope": "Records executed visits; Aer static optimizations may compress identical saves."},
            "set_statevector_transpile": {"status": "known_issue", "scope": "Canonical full register only. Use routing_method='none' without reordered initial_layout; default permutation elimination can change semantics.", "issue": ISSUE},
            "statevector_input": {"status": "supported", "scope": "Canonical full set_statevector, Initialize and UnitaryGate; finite/normalized/unitary input required."},
            "classical_layout": {"status": "unsupported", "scope": "Loose, overlapping and noncontiguous classical-register layouts."},
            "classical_variables": {"status": "unsupported", "scope": "Store/standalone Var, Float/Duration and stretches."},
            "other_methods": {"status": "unsupported", "scope": "Density-matrix evolution, stabilizer, tensor-network, distributed execution, autodiff."},
            "asynchronous_jobs": {"status": "unsupported", "scope": "Cancellation, background queues and cloud services."},
        },
        "semantics": {
            "qubit_order": "Qiskit LSB at public boundaries; no automatic inverse layout.",
            "randomness": "Local seed reproducibility within a fixed environment, not Aer/CPU/GPU identical shots.",
            "fallback": "None: numerical execution uses real FlagQuantum only.",
            "preflight": "Prepares representations but does not evolve/sample. Runtime budgets and OOM remain possible.",
        },
    }
