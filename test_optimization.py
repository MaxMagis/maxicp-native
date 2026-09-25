from maxicp_native import MaxiCP


# ============================================================
# 1. MINIMIZATION
# ============================================================

with MaxiCP() as cp:

    x = cp.int_var(0, 100)
    y = cp.int_var(0, 100)

    cp.sum_eq([x, y], 100)
    cp.ge(x, 30)

    r = cp.minimize(x)

    print("MINIMIZE")
    print("  result =", r)
    print("  x,y    =", x.value(), y.value())

    assert r == cp.RESULT_COMPLETE
    assert x.value() == 30
    assert y.value() == 70


# ============================================================
# 2. MAXIMIZATION
# ============================================================

with MaxiCP() as cp:

    x = cp.int_var(0, 100)
    y = cp.int_var(0, 100)

    cp.sum_eq([x, y], 100)
    cp.le(x, 80)

    r = cp.maximize(x)

    print("MAXIMIZE")
    print("  result =", r)
    print("  x,y    =", x.value(), y.value())

    assert r == cp.RESULT_COMPLETE
    assert x.value() == 80
    assert y.value() == 20


# ============================================================
# 3. REPEATED OPTIMIZATION
#
# This is the important MiniCP regression.
# ============================================================

with MaxiCP() as cp:

    x = cp.int_var(0, 100)
    y = cp.int_var(0, 100)

    cp.sum_eq([x, y], 100)

    r1 = cp.minimize(x)
    v1 = x.value()

    r2 = cp.minimize(x)
    v2 = x.value()

    print("REPEATED")
    print("  first  =", r1, v1)
    print("  second =", r2, v2)

    assert r1 == cp.RESULT_COMPLETE
    assert r2 == cp.RESULT_COMPLETE

    assert v1 == 0
    assert v2 == 0


# ============================================================
# 4. INCREMENTAL OPTIMIZATION
# ============================================================

with MaxiCP() as cp:

    x = cp.int_var(0, 100)
    y = cp.int_var(0, 100)

    cp.sum_eq([x, y], 100)

    r1 = cp.minimize(x)

    assert r1 == cp.RESULT_COMPLETE
    assert x.value() == 0

    # Change the persistent model.
    cp.ge(x, 40)

    r2 = cp.minimize(x)

    print("INCREMENTAL")
    print("  result =", r2)
    print("  x,y    =", x.value(), y.value())

    assert r2 == cp.RESULT_COMPLETE
    assert x.value() == 40
    assert y.value() == 60


# ============================================================
# 5. IMMEDIATE TIMEOUT
# ============================================================

with MaxiCP() as cp:

    x = cp.int_var(0, 100)

    r = cp.minimize(
        x,
        time_limit=0,
    )

    print("IMMEDIATE TIMEOUT")
    print("  result =", r)

    assert r == cp.RESULT_TIMEOUT_NO_SOLUTION


# ============================================================
# 6. LIMITED OPTIMIZATION
# ============================================================

with MaxiCP() as cp:

    x = cp.int_var(0, 100)
    y = cp.int_var(0, 100)

    cp.sum_eq([x, y], 100)
    cp.ge(x, 30)

    r = cp.minimize(
        x,
        time_limit=1.0,
    )

    print("LIMITED OPTIMIZATION")
    print("  result =", r)

    assert r in (
        cp.RESULT_COMPLETE,
        cp.RESULT_TIMEOUT_WITH_SOLUTION,
    )

    print(
        "  objective =",
        x.value(),
    )

    if r == cp.RESULT_COMPLETE:
        assert x.value() == 30


# ============================================================
# 7. REPEATED LIMITED OPTIMIZATION
# ============================================================

with MaxiCP() as cp:

    x = cp.int_var(0, 100)
    y = cp.int_var(0, 100)

    cp.sum_eq([x, y], 100)

    r1 = cp.minimize(
        x,
        time_limit=1.0,
    )

    v1 = x.value()

    r2 = cp.minimize(
        x,
        time_limit=1.0,
    )

    v2 = x.value()

    print("REPEATED LIMITED")
    print("  first  =", r1, v1)
    print("  second =", r2, v2)

    assert r1 in (
        cp.RESULT_COMPLETE,
        cp.RESULT_TIMEOUT_WITH_SOLUTION,
    )

    assert r2 in (
        cp.RESULT_COMPLETE,
        cp.RESULT_TIMEOUT_WITH_SOLUTION,
    )

    if r1 == cp.RESULT_COMPLETE:
        assert v1 == 0

    if r2 == cp.RESULT_COMPLETE:
        assert v2 == 0


print(
    "Native MaxiCP optimization/time-limit regression validated"
)
