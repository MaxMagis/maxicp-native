from maxicp_native import MaxiCP


def sat_test():
    with MaxiCP() as cp:
        x = cp.int_var(1, 3)
        y = cp.int_var(1, 3)

        cp.table(
            [x, y],
            [
                [1, 2],
                [2, 3],
            ],
        )

        assert cp.solve()

        result = (x.value(), y.value())

        print("SAT table:", result)

        assert result in {
            (1, 2),
            (2, 3),
        }


def restricted_test():
    with MaxiCP() as cp:
        x = cp.int_var(1, 3)
        y = cp.int_var(1, 3)

        cp.table(
            [x, y],
            [
                [1, 2],
                [2, 3],
            ],
        )

        cp.eq(x, 2)

        assert cp.solve()

        result = (x.value(), y.value())

        print("restricted table:", result)

        assert result == (2, 3)


def unsat_test():
    with MaxiCP() as cp:
        x = cp.int_var(1, 3)
        y = cp.int_var(1, 3)

        cp.table(
            [x, y],
            [
                [1, 2],
                [2, 3],
            ],
        )

        cp.eq(x, 3)

        assert not cp.solve()

        print("UNSAT table: OK")


sat_test()
restricted_test()
unsat_test()

print("MaxiCP native Table regression validated")