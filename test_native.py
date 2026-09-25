import ctypes
from pathlib import Path


# --------------------------------------------------
# Load native library
# --------------------------------------------------

dll_path = Path(__file__).parent / "native" / "maxicp_native.dll"
lib = ctypes.CDLL(str(dll_path))


# --------------------------------------------------
# GraalVM isolate
# --------------------------------------------------

lib.graal_create_isolate.argtypes = [
    ctypes.c_void_p,
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(ctypes.c_void_p),
]
lib.graal_create_isolate.restype = ctypes.c_int

lib.graal_tear_down_isolate.argtypes = [ctypes.c_void_p]
lib.graal_tear_down_isolate.restype = ctypes.c_int


# --------------------------------------------------
# MaxiCP ABI
# --------------------------------------------------

lib.maxicp_solver_create.argtypes = [ctypes.c_void_p]
lib.maxicp_solver_create.restype = ctypes.c_longlong

lib.maxicp_solver_destroy.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
]
lib.maxicp_solver_destroy.restype = ctypes.c_int

lib.maxicp_intvar.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
    ctypes.c_int,
    ctypes.c_int,
]
lib.maxicp_intvar.restype = ctypes.c_int

for name in [
    "maxicp_eq_const",
    "maxicp_ne_const",
    "maxicp_le_const",
    "maxicp_ge_const",
]:
    fn = getattr(lib, name)
    fn.argtypes = [
        ctypes.c_void_p,
        ctypes.c_longlong,
        ctypes.c_int,
        ctypes.c_int,
    ]
    fn.restype = ctypes.c_int

for name in [
    "maxicp_eq_var",
    "maxicp_ne_var",
    "maxicp_le_var",
    "maxicp_ge_var",
]:
    fn = getattr(lib, name)
    fn.argtypes = [
        ctypes.c_void_p,
        ctypes.c_longlong,
        ctypes.c_int,
        ctypes.c_int,
    ]
    fn.restype = ctypes.c_int

lib.maxicp_solve.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
]
lib.maxicp_solve.restype = ctypes.c_int

lib.maxicp_value.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
    ctypes.c_int,
]
lib.maxicp_value.restype = ctypes.c_int


# --------------------------------------------------
# Array / linear constraint ABI
# --------------------------------------------------

IntPtr = ctypes.POINTER(ctypes.c_int)

lib.maxicp_sum_eq.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
    IntPtr,
    ctypes.c_int,
    ctypes.c_int,
]
lib.maxicp_sum_eq.restype = ctypes.c_int

for name in [
    "maxicp_linear_eq",
    "maxicp_linear_le",
    "maxicp_linear_ge",
]:
    fn = getattr(lib, name)
    fn.argtypes = [
        ctypes.c_void_p,
        ctypes.c_longlong,
        IntPtr,
        IntPtr,
        ctypes.c_int,
        ctypes.c_int,
    ]
    fn.restype = ctypes.c_int

lib.maxicp_all_different.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
    IntPtr,
    ctypes.c_int,
]
lib.maxicp_all_different.restype = ctypes.c_int


# --------------------------------------------------
# Boolean / reification ABI
# --------------------------------------------------

lib.maxicp_boolvar.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
]
lib.maxicp_boolvar.restype = ctypes.c_int

for name in [
    "maxicp_is_eq_const",
    "maxicp_is_le_const",
]:
    fn = getattr(lib, name)
    fn.argtypes = [
        ctypes.c_void_p,
        ctypes.c_longlong,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
    ]
    fn.restype = ctypes.c_int

lib.maxicp_not.argtypes = [
    ctypes.c_void_p,
    ctypes.c_longlong,
    ctypes.c_int,
    ctypes.c_int,
]
lib.maxicp_not.restype = ctypes.c_int

for name in [
    "maxicp_and",
    "maxicp_or",
]:
    fn = getattr(lib, name)
    fn.argtypes = [
        ctypes.c_void_p,
        ctypes.c_longlong,
        ctypes.c_int,
        IntPtr,
        ctypes.c_int,
    ]
    fn.restype = ctypes.c_int

for name in [
    "maxicp_is_linear_eq",
    "maxicp_is_linear_le",
]:
    fn = getattr(lib, name)
    fn.argtypes = [
        ctypes.c_void_p,
        ctypes.c_longlong,
        ctypes.c_int,
        IntPtr,
        IntPtr,
        ctypes.c_int,
        ctypes.c_int,
    ]
    fn.restype = ctypes.c_int


# --------------------------------------------------
# Create isolate
# --------------------------------------------------

isolate = ctypes.c_void_p()
thread = ctypes.c_void_p()

rc = lib.graal_create_isolate(
    None,
    ctypes.byref(isolate),
    ctypes.byref(thread),
)

assert rc == 0

print("Native Image isolate created")


# --------------------------------------------------
# Solver 1
#
# x in 0..10
# y in 0..10
# x = y
# x >= 7
# --------------------------------------------------

s1 = lib.maxicp_solver_create(thread)
assert s1 > 0

x1 = lib.maxicp_intvar(thread, s1, 0, 10)
y1 = lib.maxicp_intvar(thread, s1, 0, 10)

assert x1 >= 0
assert y1 >= 0

assert lib.maxicp_eq_var(thread, s1, x1, y1) == 0
assert lib.maxicp_ge_const(thread, s1, x1, 7) == 0

r1 = lib.maxicp_solve(thread, s1)

assert r1 == 1

vx1 = lib.maxicp_value(thread, s1, x1)
vy1 = lib.maxicp_value(thread, s1, y1)

print("solver 1:", vx1, vy1)

assert vx1 == vy1
assert vx1 >= 7


# --------------------------------------------------
# Solver 2
#
# a in 0..10
# b in 0..10
# a != b
# a <= 2
# b >= 8
# --------------------------------------------------

s2 = lib.maxicp_solver_create(thread)
assert s2 > 0
assert s2 != s1

a = lib.maxicp_intvar(thread, s2, 0, 10)
b = lib.maxicp_intvar(thread, s2, 0, 10)

assert lib.maxicp_ne_var(thread, s2, a, b) == 0
assert lib.maxicp_le_const(thread, s2, a, 2) == 0
assert lib.maxicp_ge_const(thread, s2, b, 8) == 0

r2 = lib.maxicp_solve(thread, s2)

assert r2 == 1

va = lib.maxicp_value(thread, s2, a)
vb = lib.maxicp_value(thread, s2, b)

print("solver 2:", va, vb)

assert va != vb
assert va <= 2
assert vb >= 8


# --------------------------------------------------
# Solver 1 must still be usable after Solver 2
# --------------------------------------------------

r1_again = lib.maxicp_solve(thread, s1)

assert r1_again == 1

vx1_again = lib.maxicp_value(thread, s1, x1)
vy1_again = lib.maxicp_value(thread, s1, y1)

print("solver 1 again:", vx1_again, vy1_again)

assert vx1_again == vy1_again
assert vx1_again >= 7


# --------------------------------------------------
# Solver 3: persistent inconsistency
#
# z in 0..10
# z = 3
# z = 4
#
# Posting z = 4 should mark the model inconsistent,
# not produce an ABI error.
# --------------------------------------------------

s3 = lib.maxicp_solver_create(thread)
assert s3 > 0

z = lib.maxicp_intvar(thread, s3, 0, 10)
assert z >= 0

assert lib.maxicp_eq_const(thread, s3, z, 3) == 0

# Contradictory constraint.
# This should still be a successful API call.
assert lib.maxicp_eq_const(thread, s3, z, 4) == 0

r3 = lib.maxicp_solve(thread, s3)

print("solver 3 inconsistent:", r3)

assert r3 == 0

# Once inconsistent, adding another constraint must
# not turn this into an API failure.
assert lib.maxicp_ge_const(thread, s3, z, 0) == 0

r3_again = lib.maxicp_solve(thread, s3)

print("solver 3 again:", r3_again)

assert r3_again == 0


# --------------------------------------------------
# Solver 4: array / linear constraints
#
# x, y, z in 0..10
# x + y + z = 10
# 2*x - y = 1
# x + 2*y <= 8
# x + y >= 4
# allDifferent(x, y, z)
# --------------------------------------------------

s4 = lib.maxicp_solver_create(thread)
assert s4 > 0
assert s4 not in (s1, s2, s3)

x = lib.maxicp_intvar(thread, s4, 0, 10)
y = lib.maxicp_intvar(thread, s4, 0, 10)
z = lib.maxicp_intvar(thread, s4, 0, 10)

assert x >= 0
assert y >= 0
assert z >= 0

vars_xyz = (ctypes.c_int * 3)(x, y, z)
vars_xy = (ctypes.c_int * 2)(x, y)

assert lib.maxicp_sum_eq(
    thread,
    s4,
    vars_xyz,
    3,
    10,
) == 0

coeff_eq4 = (ctypes.c_int * 2)(2, -1)
assert lib.maxicp_linear_eq(
    thread,
    s4,
    vars_xy,
    coeff_eq4,
    2,
    1,
) == 0

coeff_le4 = (ctypes.c_int * 2)(1, 2)
assert lib.maxicp_linear_le(
    thread,
    s4,
    vars_xy,
    coeff_le4,
    2,
    8,
) == 0

coeff_ge4 = (ctypes.c_int * 2)(1, 1)
assert lib.maxicp_linear_ge(
    thread,
    s4,
    vars_xy,
    coeff_ge4,
    2,
    4,
) == 0

assert lib.maxicp_all_different(
    thread,
    s4,
    vars_xyz,
    3,
) == 0

r4 = lib.maxicp_solve(thread, s4)

print("solver 4 result:", r4)

assert r4 == 1

vx4 = lib.maxicp_value(thread, s4, x)
vy4 = lib.maxicp_value(thread, s4, y)
vz4 = lib.maxicp_value(thread, s4, z)

print("solver 4:", vx4, vy4, vz4)

assert vx4 + vy4 + vz4 == 10
assert 2 * vx4 - vy4 == 1
assert vx4 + 2 * vy4 <= 8
assert vx4 + vy4 >= 4
assert len({vx4, vy4, vz4}) == 3

print("MaxiCP array/linear constraints validated")


# --------------------------------------------------
# Solver 5: Boolean/reification regression
# --------------------------------------------------

s5 = lib.maxicp_solver_create(thread)
assert s5 > 0
assert s5 not in (s1, s2, s3, s4)

x5 = lib.maxicp_intvar(thread, s5, 0, 10)
y5 = lib.maxicp_intvar(thread, s5, 0, 10)

# Force the intended integer solution.
assert lib.maxicp_eq_const(thread, s5, x5, 4) == 0
assert lib.maxicp_eq_const(thread, s5, y5, 2) == 0


# --------------------------------------------------
# Reified primitive comparisons
#
# b_eq <=> x == 4       -> true
# b_le <=> y <= 1       -> false
# --------------------------------------------------

b_eq = lib.maxicp_boolvar(thread, s5)
b_le = lib.maxicp_boolvar(thread, s5)

assert b_eq >= 0
assert b_le >= 0

assert lib.maxicp_is_eq_const(
    thread, s5, b_eq, x5, 4
) == 0

assert lib.maxicp_is_le_const(
    thread, s5, b_le, y5, 1
) == 0


# --------------------------------------------------
# NOT
#
# b_not <=> NOT b_le    -> true
# --------------------------------------------------

b_not = lib.maxicp_boolvar(thread, s5)

assert lib.maxicp_not(
    thread, s5, b_not, b_le
) == 0


# --------------------------------------------------
# AND
#
# b_and <=> b_eq AND b_not
# -> true AND true
# -> true
# --------------------------------------------------

b_and = lib.maxicp_boolvar(thread, s5)

and_inputs = (ctypes.c_int * 2)(
    b_eq,
    b_not,
)

assert lib.maxicp_and(
    thread,
    s5,
    b_and,
    and_inputs,
    2,
) == 0


# --------------------------------------------------
# OR
#
# b_or <=> b_le OR b_eq
# -> false OR true
# -> true
# --------------------------------------------------

b_or = lib.maxicp_boolvar(thread, s5)

or_inputs = (ctypes.c_int * 2)(
    b_le,
    b_eq,
)

assert lib.maxicp_or(
    thread,
    s5,
    b_or,
    or_inputs,
    2,
) == 0


# --------------------------------------------------
# Reified linear equality
#
# 2*x + y == 10
# 2*4 + 2 == 10
# -> true
# --------------------------------------------------

b_lin_eq = lib.maxicp_boolvar(thread, s5)

xy5 = (ctypes.c_int * 2)(x5, y5)
coeff_eq5 = (ctypes.c_int * 2)(2, 1)

assert lib.maxicp_is_linear_eq(
    thread,
    s5,
    b_lin_eq,
    xy5,
    coeff_eq5,
    2,
    10,
) == 0


# --------------------------------------------------
# Reified linear <= with negative coefficient
#
# x - y <= 1
# 4 - 2 <= 1
# -> false
# --------------------------------------------------

b_lin_le = lib.maxicp_boolvar(thread, s5)

coeff_le5 = (ctypes.c_int * 2)(1, -1)

assert lib.maxicp_is_linear_le(
    thread,
    s5,
    b_lin_le,
    xy5,
    coeff_le5,
    2,
    1,
) == 0


# --------------------------------------------------
# Solve
# --------------------------------------------------

r5 = lib.maxicp_solve(thread, s5)

print("solver 5 result:", r5)

assert r5 == 1


# --------------------------------------------------
# Read integer values
# --------------------------------------------------

vx5 = lib.maxicp_value(thread, s5, x5)
vy5 = lib.maxicp_value(thread, s5, y5)

print("solver 5 integers:", vx5, vy5)

assert vx5 == 4
assert vy5 == 2


# --------------------------------------------------
# Read Boolean values
# --------------------------------------------------

values = {
    "eq": lib.maxicp_value(thread, s5, b_eq),
    "le": lib.maxicp_value(thread, s5, b_le),
    "not": lib.maxicp_value(thread, s5, b_not),
    "and": lib.maxicp_value(thread, s5, b_and),
    "or": lib.maxicp_value(thread, s5, b_or),
    "linear_eq": lib.maxicp_value(thread, s5, b_lin_eq),
    "linear_le": lib.maxicp_value(thread, s5, b_lin_le),
}

print("solver 5 booleans:", values)

assert values == {
    "eq": 1,
    "le": 0,
    "not": 1,
    "and": 1,
    "or": 1,
    "linear_eq": 1,
    "linear_le": 0,
}

print("MaxiCP Boolean/reification regression validated")


# --------------------------------------------------
# Cleanup
# --------------------------------------------------

assert lib.maxicp_solver_destroy(thread, s1) == 0
assert lib.maxicp_solver_destroy(thread, s2) == 0
assert lib.maxicp_solver_destroy(thread, s3) == 0
assert lib.maxicp_solver_destroy(thread, s4) == 0
assert lib.maxicp_solver_destroy(thread, s5) == 0

rc = lib.graal_tear_down_isolate(thread)
assert rc == 0

print("Persistent MaxiCP registry validated")