from maxicp_native import MaxiCP


with MaxiCP() as cp:

    x = cp.intvar(0, 10)
    y = cp.intvar(0, 10)
    z = cp.intvar(0, 10)

    cp.sum_eq([x, y, z], 10)

    cp.linear_eq(
        [x, y],
        [2, -1],
        1,
    )

    cp.all_different(
        [x, y, z]
    )

    b1 = cp.boolvar()
    b2 = cp.boolvar()
    b3 = cp.boolvar()
    b4 = cp.boolvar()

    # b1 <=> x == 2
    cp.is_eq_const(
        b1,
        x,
        2,
    )

    # b2 <=> y <= 3
    cp.is_le_const(
        b2,
        y,
        3,
    )

    # b3 <=> b1 AND b2
    cp.and_(
        b3,
        [b1, b2],
    )

    # b4 <=> NOT b3
    cp.not_(
        b4,
        b3,
    )

    # Require b3 = true.
    cp.eq(b3, 1)

    assert cp.solve()

    print(
        "x,y,z =",
        x.value,
        y.value,
        z.value,
    )

    print(
        "b1,b2,b3,b4 =",
        b1.value,
        b2.value,
        b3.value,
        b4.value,
    )

    assert x.value + y.value + z.value == 10
    assert 2 * x.value - y.value == 1

    assert len({
        x.value,
        y.value,
        z.value,
    }) == 3

    assert b1.value == 1
    assert b2.value == 1
    assert b3.value == 1
    assert b4.value == 0


print("MaxiCP Python wrapper validated")