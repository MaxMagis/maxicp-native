import ctypes
from pathlib import Path


# --------------------------------------------------
# Load native library
# --------------------------------------------------

_dll_path = Path(__file__).parent / "native" / "maxicp_native.dll"
_lib = ctypes.CDLL(str(_dll_path))


# --------------------------------------------------
# GraalVM isolate
# --------------------------------------------------

_lib.graal_create_isolate.argtypes = [
    ctypes.c_void_p,
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(ctypes.c_void_p),
]
_lib.graal_create_isolate.restype = ctypes.c_int

_lib.graal_tear_down_isolate.argtypes = [ctypes.c_void_p]
_lib.graal_tear_down_isolate.restype = ctypes.c_int


# --------------------------------------------------
# MaxiCP ABI
# --------------------------------------------------

_lib.maxicp_solver_create.argtypes = [ctypes.c_void_p]
_lib.maxicp_solver_create.restype = ctypes.c_longlong

_lib.maxicp_solver_destroy.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
]
_lib.maxicp_solver_destroy.restype = ctypes.c_int

_lib.maxicp_intvar.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
    ctypes.c_int,
    ctypes.c_int,
]
_lib.maxicp_intvar.restype = ctypes.c_int

_lib.maxicp_boolvar.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
]
_lib.maxicp_boolvar.restype = ctypes.c_int

# Search variables
_lib.maxicp_add_search_var.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
    ctypes.c_int,
]
_lib.maxicp_add_search_var.restype = ctypes.c_int

for _name in [
    "maxicp_eq_const",
    "maxicp_ne_const",
    "maxicp_le_const",
    "maxicp_ge_const",
]:
    _fn = getattr(_lib, _name)
    _fn.argtypes = [
        ctypes.c_void_p,
        ctypes.c_longlong,
        ctypes.c_int,
        ctypes.c_int,
    ]
    _fn.restype = ctypes.c_int

for _name in [
    "maxicp_eq_var",
    "maxicp_ne_var",
    "maxicp_le_var",
    "maxicp_ge_var",
]:
    _fn = getattr(_lib, _name)
    _fn.argtypes = [
        ctypes.c_void_p,
        ctypes.c_longlong,
        ctypes.c_int,
        ctypes.c_int,
    ]
    _fn.restype = ctypes.c_int

_lib.maxicp_solve.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
]
_lib.maxicp_solve.restype = ctypes.c_int

_lib.maxicp_solve_limit.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
    ctypes.c_longlong,
]
_lib.maxicp_solve_limit.restype = ctypes.c_int

_lib.maxicp_optimize.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
    ctypes.c_int,
    ctypes.c_int,
]
_lib.maxicp_optimize.restype = ctypes.c_int

_lib.maxicp_optimize_limit.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_longlong,
]
_lib.maxicp_optimize_limit.restype = ctypes.c_int

_lib.maxicp_value.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
    ctypes.c_int,
]
_lib.maxicp_value.restype = ctypes.c_int


# --------------------------------------------------
# Array / linear constraint ABI
# --------------------------------------------------

_IntPtr = ctypes.POINTER(ctypes.c_int)

_lib.maxicp_sum_eq.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
    _IntPtr,
    ctypes.c_int,
    ctypes.c_int,
]
_lib.maxicp_sum_eq.restype = ctypes.c_int

for _name in [
    "maxicp_linear_eq",
    "maxicp_linear_le",
    "maxicp_linear_ge",
]:
    _fn = getattr(_lib, _name)
    _fn.argtypes = [
        ctypes.c_void_p,
        ctypes.c_longlong,
        _IntPtr,
        _IntPtr,
        ctypes.c_int,
        ctypes.c_int,
    ]
    _fn.restype = ctypes.c_int

_lib.maxicp_all_different.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
    _IntPtr,
    ctypes.c_int,
]
_lib.maxicp_all_different.restype = ctypes.c_int

# Table
_lib.maxicp_table.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
    ctypes.POINTER(ctypes.c_int),
    ctypes.c_int,
    ctypes.POINTER(ctypes.c_int),
    ctypes.c_int,
]
_lib.maxicp_table.restype = ctypes.c_int


# --------------------------------------------------
# Boolean / reification ABI
# --------------------------------------------------

for _name in [
    "maxicp_is_eq_const",
    "maxicp_is_le_const",
]:
    _fn = getattr(_lib, _name)
    _fn.argtypes = [
        ctypes.c_void_p,
        ctypes.c_longlong,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
    ]
    _fn.restype = ctypes.c_int

_lib.maxicp_not.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
    ctypes.c_int,
    ctypes.c_int,
]
_lib.maxicp_not.restype = ctypes.c_int

for _name in [
    "maxicp_and",
    "maxicp_or",
]:
    _fn = getattr(_lib, _name)
    _fn.argtypes = [
        ctypes.c_void_p,
        ctypes.c_longlong,
        ctypes.c_int,
        _IntPtr,
        ctypes.c_int,
    ]
    _fn.restype = ctypes.c_int

for _name in [
    "maxicp_is_linear_eq",
    "maxicp_is_linear_le",
]:
    _fn = getattr(_lib, _name)
    _fn.argtypes = [
        ctypes.c_void_p,
        ctypes.c_longlong,
        ctypes.c_int,
        _IntPtr,
        _IntPtr,
        ctypes.c_int,
        ctypes.c_int,
    ]
    _fn.restype = ctypes.c_int


# --------------------------------------------------
# Isolate lifecycle (module-level singleton)
# --------------------------------------------------

_isolate = ctypes.c_void_p()
_thread = ctypes.c_void_p()

_rc = _lib.graal_create_isolate(
    None,
    ctypes.byref(_isolate),
    ctypes.byref(_thread),
)

if _rc != 0:
    raise RuntimeError(
        f"graal_create_isolate failed with code {_rc}"
    )


# --------------------------------------------------
# Exceptions
# --------------------------------------------------

class MaxiCPError(Exception):
    pass


# --------------------------------------------------
# Variable handle
# --------------------------------------------------

class IntVar:
    __slots__ = ("_solver", "_id")

    def __init__(self, solver, var_id):
        self._solver = solver
        self._id = var_id

    @property
    def id(self):
        return self._id

    def value(self):
        return self._solver.value(self)


# --------------------------------------------------
# Solver
# --------------------------------------------------

class MaxiCP:
    # Result codes (must match NativeMaxiCPSolver.java)
    RESULT_UNSAT = 0
    RESULT_COMPLETE = 1
    RESULT_TIMEOUT_WITH_SOLUTION = 2
    RESULT_TIMEOUT_NO_SOLUTION = 3

    def __init__(self):
        self._thread = _thread
        self._solver_id = _lib.maxicp_solver_create(
            self._thread
        )

        if self._solver_id <= 0:
            raise MaxiCPError(
                "Failed to create MaxiCP solver"
            )

        self._closed = False

    # --------------------------------------------------
    # Lifecycle
    # --------------------------------------------------

    def close(self):
        if self._closed:
            return

        result = _lib.maxicp_solver_destroy(
            self._thread,
            self._solver_id,
        )

        if result != 0:
            raise MaxiCPError(
                "Failed to destroy MaxiCP solver"
            )

        self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def _check_open(self):
        if self._closed:
            raise MaxiCPError(
                "Solver has been closed"
            )

    def _check_var(self, var):
        if not isinstance(var, IntVar):
            raise TypeError(
                "Expected an IntVar, got "
                f"{type(var).__name__}"
            )

        if var._solver is not self:
            raise ValueError(
                "Variable belongs to a different solver"
            )

    # --------------------------------------------------
    # Variable creation
    # --------------------------------------------------

    def int_var(self, lb, ub):
        self._check_open()

        var_id = _lib.maxicp_intvar(
            self._thread,
            self._solver_id,
            int(lb),
            int(ub),
        )

        if var_id < 0:
            raise MaxiCPError(
                "Failed to create int variable"
            )

        return IntVar(self, var_id)

    def bool_var(self):
        self._check_open()

        var_id = _lib.maxicp_boolvar(
            self._thread,
            self._solver_id,
        )

        if var_id < 0:
            raise MaxiCPError(
                "Failed to create bool variable"
            )

        return IntVar(self, var_id)

    # --------------------------------------------------
    # Search variables
    # --------------------------------------------------

    def add_search_var(self, var):
        self._check_open()
        self._check_var(var)

        rc = _lib.maxicp_add_search_var(
            self._thread,
            self._solver_id,
            var._id,
        )

        if rc != 0:
            raise MaxiCPError(
                "Failed to register search variable"
            )

    # --------------------------------------------------
    # Constant constraints
    # --------------------------------------------------

    def eq(self, var, value):
        self._check_var(var)
        self._call(
            _lib.maxicp_eq_const,
            var._id,
            int(value),
        )

    def ne(self, var, value):
        self._check_var(var)
        self._call(
            _lib.maxicp_ne_const,
            var._id,
            int(value),
        )

    def le(self, var, value):
        self._check_var(var)
        self._call(
            _lib.maxicp_le_const,
            var._id,
            int(value),
        )

    def ge(self, var, value):
        self._check_var(var)
        self._call(
            _lib.maxicp_ge_const,
            var._id,
            int(value),
        )

    # --------------------------------------------------
    # Variable-vs-variable constraints
    # --------------------------------------------------

    def eq_var(self, x, y):
        self._check_var(x)
        self._check_var(y)
        self._call(
            _lib.maxicp_eq_var,
            x._id,
            y._id,
        )

    def ne_var(self, x, y):
        self._check_var(x)
        self._check_var(y)
        self._call(
            _lib.maxicp_ne_var,
            x._id,
            y._id,
        )

    def le_var(self, x, y):
        self._check_var(x)
        self._check_var(y)
        self._call(
            _lib.maxicp_le_var,
            x._id,
            y._id,
        )

    def ge_var(self, x, y):
        self._check_var(x)
        self._check_var(y)
        self._call(
            _lib.maxicp_ge_var,
            x._id,
            y._id,
        )

    # --------------------------------------------------
    # Array / linear constraints
    # --------------------------------------------------

    def sum_eq(self, variables, rhs):
        ids = self._ids_of(variables)
        arr = (ctypes.c_int * len(ids))(*ids)

        self._call(
            _lib.maxicp_sum_eq,
            arr,
            len(ids),
            int(rhs),
        )

    def linear_eq(self, variables, coefficients, rhs):
        ids, coeffs = self._linear_arrays(
            variables, coefficients
        )

        self._call(
            _lib.maxicp_linear_eq,
            ids,
            coeffs,
            len(ids),
            int(rhs),
        )

    def linear_le(self, variables, coefficients, rhs):
        ids, coeffs = self._linear_arrays(
            variables, coefficients
        )

        self._call(
            _lib.maxicp_linear_le,
            ids,
            coeffs,
            len(ids),
            int(rhs),
        )

    def linear_ge(self, variables, coefficients, rhs):
        ids, coeffs = self._linear_arrays(
            variables, coefficients
        )

        self._call(
            _lib.maxicp_linear_ge,
            ids,
            coeffs,
            len(ids),
            int(rhs),
        )

    def all_different(self, variables):
        ids = self._ids_of(variables)
        arr = (ctypes.c_int * len(ids))(*ids)

        self._call(
            _lib.maxicp_all_different,
            arr,
            len(ids),
        )

    # --------------------------------------------------
    # Table
    # --------------------------------------------------

    def table(self, variables, tuples):
        self._check_open()

        if not tuples:
            raise ValueError(
                "table requires at least one tuple"
            )

        for var in variables:
            self._check_var(var)

        var_count = len(variables)

        for row in tuples:
            if len(row) != var_count:
                raise ValueError(
                    "table tuple width does not match variable count"
                )

        VarArrayType = ctypes.c_int * var_count
        var_ids = VarArrayType(
            *(var._id for var in variables)
        )

        flat = [
            int(value)
            for row in tuples
            for value in row
        ]

        TupleArrayType = ctypes.c_int * len(flat)
        flat_tuples = TupleArrayType(*flat)

        rc = _lib.maxicp_table(
            self._thread,
            self._solver_id,
            var_ids,
            var_count,
            flat_tuples,
            len(tuples),
        )

        if rc != 0:
            raise MaxiCPError(
                "maxicp_table failed"
            )

    # --------------------------------------------------
    # Reification
    # --------------------------------------------------

    def is_eq_const(self, bool_var, var, value):
        self._check_var(bool_var)
        self._check_var(var)

        self._call(
            _lib.maxicp_is_eq_const,
            bool_var._id,
            var._id,
            int(value),
        )

    def is_le_const(self, bool_var, var, value):
        self._check_var(bool_var)
        self._check_var(var)

        self._call(
            _lib.maxicp_is_le_const,
            bool_var._id,
            var._id,
            int(value),
        )

    def not_(self, result, input_):
        self._check_var(result)
        self._check_var(input_)

        self._call(
            _lib.maxicp_not,
            result._id,
            input_._id,
        )

    def and_(self, result, inputs):
        self._check_var(result)
        ids = self._ids_of(inputs)
        arr = (ctypes.c_int * len(ids))(*ids)

        self._call(
            _lib.maxicp_and,
            result._id,
            arr,
            len(ids),
        )

    def or_(self, result, inputs):
        self._check_var(result)
        ids = self._ids_of(inputs)
        arr = (ctypes.c_int * len(ids))(*ids)

        self._call(
            _lib.maxicp_or,
            result._id,
            arr,
            len(ids),
        )

    def is_linear_eq(
        self,
        bool_var,
        variables,
        coefficients,
        rhs,
    ):
        self._check_var(bool_var)
        ids, coeffs = self._linear_arrays(
            variables, coefficients
        )

        self._call(
            _lib.maxicp_is_linear_eq,
            bool_var._id,
            ids,
            coeffs,
            len(ids),
            int(rhs),
        )

    def is_linear_le(
        self,
        bool_var,
        variables,
        coefficients,
        rhs,
    ):
        self._check_var(bool_var)
        ids, coeffs = self._linear_arrays(
            variables, coefficients
        )

        self._call(
            _lib.maxicp_is_linear_le,
            bool_var._id,
            ids,
            coeffs,
            len(ids),
            int(rhs),
        )

    # --------------------------------------------------
    # Solve
    # --------------------------------------------------

    def solve(self, time_limit=None):
        self._check_open()

        if time_limit is None:
            result = _lib.maxicp_solve(
                self._thread,
                self._solver_id,
            )

            if result < 0:
                raise MaxiCPError(
                    "maxicp_solve failed"
                )

            return result == 1

        milliseconds = max(
            0,
            int(float(time_limit) * 1000),
        )

        result = _lib.maxicp_solve_limit(
            self._thread,
            self._solver_id,
            milliseconds,
        )

        if result < 0:
            raise MaxiCPError(
                "maxicp_solve_limit failed"
            )

        return result in (
            self.RESULT_COMPLETE,
            self.RESULT_TIMEOUT_WITH_SOLUTION,
        )

    def solve_limit(self, time_limit_ms):
        """
        Satisfaction-only solve with an explicit millisecond limit.

        Returns the raw four-state result code:
            RESULT_UNSAT                    (0)
            RESULT_COMPLETE                 (1)
            RESULT_TIMEOUT_WITH_SOLUTION    (2)
            RESULT_TIMEOUT_NO_SOLUTION      (3)

        Unlike solve(time_limit=...), this preserves the difference
        between a proven UNSAT answer and a deadline hit.
        """
        self._check_open()

        result = _lib.maxicp_solve_limit(
            self._thread,
            self._solver_id,
            max(0, int(time_limit_ms)),
        )

        if result < 0:
            raise MaxiCPError(
                "maxicp_solve_limit failed"
            )

        return result

    # --------------------------------------------------
    # Optimization
    # --------------------------------------------------

    def minimize(self, objective, time_limit=None):
        return self._optimize(
            objective,
            minimize=True,
            time_limit=time_limit,
        )

    def maximize(self, objective, time_limit=None):
        return self._optimize(
            objective,
            minimize=False,
            time_limit=time_limit,
        )

    def _optimize(
        self,
        objective,
        minimize,
        time_limit=None,
    ):
        self._check_open()
        self._check_var(objective)

        direction = 1 if minimize else 0

        if time_limit is None:
            result = _lib.maxicp_optimize(
                self._thread,
                self._solver_id,
                objective._id,
                direction,
            )
        else:
            milliseconds = max(
                0,
                int(float(time_limit) * 1000),
            )

            result = _lib.maxicp_optimize_limit(
                self._thread,
                self._solver_id,
                objective._id,
                direction,
                milliseconds,
            )

        if result < 0:
            raise MaxiCPError(
                "MaxiCP optimization failed"
            )

        return result

    # --------------------------------------------------
    # Readback
    # --------------------------------------------------

    def value(self, var):
        self._check_var(var)

        result = _lib.maxicp_value(
            self._thread,
            self._solver_id,
            var._id,
        )

        if result == -2_147_483_648:
            raise MaxiCPError(
                "No solution available for variable"
            )

        return result

    # --------------------------------------------------
    # Internal helpers
    # --------------------------------------------------

    def _call(self, fn, *args):
        self._check_open()

        result = fn(
            self._thread,
            self._solver_id,
            *args,
        )

        if result != 0:
            raise MaxiCPError(
                f"{fn.__name__} failed with code {result}"
            )

    def _ids_of(self, variables):
        ids = []

        for var in variables:
            self._check_var(var)
            ids.append(var._id)

        return ids

    def _linear_arrays(self, variables, coefficients):
        variables = list(variables)
        coefficients = list(coefficients)

        if len(variables) != len(coefficients):
            raise ValueError(
                "variables and coefficients must have "
                "the same length"
            )

        if not variables:
            raise ValueError(
                "linear expression must have at least "
                "one term"
            )

        ids = self._ids_of(variables)
        coeffs = [int(c) for c in coefficients]

        return (
            (ctypes.c_int * len(ids))(*ids),
            (ctypes.c_int * len(coeffs))(*coeffs),
        )


# --------------------------------------------------
# Module teardown
# --------------------------------------------------

import atexit


@atexit.register
def _tear_down_isolate():
    try:
        _lib.graal_tear_down_isolate(_thread)
    except Exception:
        pass