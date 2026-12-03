"""保留 QiskitError 兼容性，同时给调用者可读取的失败阶段和位置。"""

from contextlib import contextmanager
from qiskit.exceptions import QiskitError


class AdapterError(QiskitError):
    """contexts 按外层实验到内层指令排列，索引从 0 开始；保留异常链。"""

    def __init__(self, message, contexts):
        self.reason = message
        self.contexts = contexts
        where = " -> ".join(
            ", ".join(f"{key}={value!r}" for key, value in context.items())
            for context in contexts
        )
        super().__init__(f"[{where}] {message}")

    def __reduce__(self):
        # Exception's default reducer only passes args (the formatted text),
        # while our constructor also needs the structured location context.
        # Tracebacks/causes remain process-local, as with standard exceptions.
        return type(self), (self.reason, self.contexts)


@contextmanager
def error_context(stage, **location):
    """补充上下文但继续抛出错误，不捕获 KeyboardInterrupt/SystemExit。"""
    context = {"stage": stage, **location}
    try:
        yield
    except AdapterError as exc:
        raise AdapterError(exc.reason, [context, *exc.contexts]) from exc
    except Exception as exc:
        raise AdapterError(str(exc), [context]) from exc
