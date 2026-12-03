"""需要 .[aer]；全态保存按提交线路位序返回，不自动逆转 layout。"""

from qiskit import QuantumCircuit, transpile
import qiskit_aer  # 注册扩展指令；不调用 Aer 执行。
from flagquantum_qiskit import FlagQuantumBackend

backend = FlagQuantumBackend(num_qubits=2)
circuit = QuantumCircuit(2)
circuit.set_statevector([0, 1, 0, 0])
circuit.swap(0, 1)
circuit.save_statevector()
# 含 set 的线路使用受控转译，不额外设置重排的 initial_layout。
compiled = transpile(circuit, backend, routing_method="none")
print(backend.run(compiled, shots=1).result().get_statevector())
