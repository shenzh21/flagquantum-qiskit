"""先检查环境与线路，再执行；发生错误时可以读取结构化上下文。"""

from qiskit import QuantumCircuit, transpile
from flagquantum_qiskit import FlagQuantumBackend, AdapterError, diagnose_environment

print(diagnose_environment())
backend = FlagQuantumBackend()
print(backend.capabilities()["features"])
circuit = QuantumCircuit(2, name="bell")
circuit.h(0)
circuit.cx(0, 1)
circuit.measure_all()
compiled = transpile(circuit, backend)
try:
    print(backend.validate(compiled, shots=100))  # 可选；run 本身也完整预检。
    print(backend.run(compiled, shots=100, seed_simulator=7).result().get_counts())
except AdapterError as error:
    print(error.contexts)
    raise
