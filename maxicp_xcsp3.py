
import ctypes
import json
from pathlib import Path


class MaxiCPXCSP3:
    def __init__(self, dll_path=None):
        if dll_path is None:
            dll_path = (
                Path(__file__).resolve().parent
                / "native_xcsp3_v3"
                / "maxicp_xcsp3.dll"
            )

        self.lib = ctypes.CDLL(str(dll_path))
        self._configure_functions()

    def _configure_functions(self):
        lib = self.lib

        lib.graal_create_isolate.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.POINTER(ctypes.c_void_p),
        ]
        lib.graal_create_isolate.restype = ctypes.c_int

        lib.graal_tear_down_isolate.argtypes = [
            ctypes.c_void_p,
        ]
        lib.graal_tear_down_isolate.restype = ctypes.c_int

        lib.maxicp_xcsp3_solve_result.argtypes = [
            ctypes.c_void_p,
            ctypes.c_char_p,
            ctypes.c_int,
        ]
        lib.maxicp_xcsp3_solve_result.restype = ctypes.c_int64

        lib.maxicp_xcsp3_result_json.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int64,
            ctypes.c_void_p,
            ctypes.c_int,
        ]
        lib.maxicp_xcsp3_result_json.restype = ctypes.c_int

        lib.maxicp_xcsp3_result_destroy.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int64,
        ]
        lib.maxicp_xcsp3_result_destroy.restype = ctypes.c_int

    def solve(self, filename, time_limit=10):
        path = Path(filename).resolve()

        if not path.is_file():
            raise FileNotFoundError(path)

        isolate = ctypes.c_void_p()
        thread = ctypes.c_void_p()

        rc = self.lib.graal_create_isolate(
            None,
            ctypes.byref(isolate),
            ctypes.byref(thread),
        )

        if rc != 0:
            raise RuntimeError(f"GraalVM isolate creation failed: {rc}")

        try:
            result_id = self.lib.maxicp_xcsp3_solve_result(
                thread,
                str(path).encode("utf-8"),
                int(time_limit),
            )

            if result_id <= 0:
                raise RuntimeError("MaxiCP XCSP3 resolution failed")

            try:
                required = self.lib.maxicp_xcsp3_result_json(
                    thread, result_id, None, 0
                )

                if required <= 0:
                    raise RuntimeError(f"Invalid result size: {required}")

                buffer = ctypes.create_string_buffer(required)

                written = self.lib.maxicp_xcsp3_result_json(
                    thread, result_id, buffer, required
                )

                if written != required:
                    raise RuntimeError(
                        f"Result copy failed: {written}"
                    )

                return json.loads(buffer.value.decode("utf-8"))

            finally:
                rc = self.lib.maxicp_xcsp3_result_destroy(
                    thread, result_id
                )
                if rc != 0:
                    raise RuntimeError(f"Result cleanup failed: {rc}")

        finally:
            rc = self.lib.graal_tear_down_isolate(thread)
            if rc != 0:
                raise RuntimeError(f"Isolate cleanup failed: {rc}")
