package thesis.nativeapi;

import org.graalvm.nativeimage.IsolateThread;
import org.graalvm.nativeimage.c.function.CEntryPoint;
import org.graalvm.nativeimage.c.type.CIntPointer;

import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicLong;

public final class NativeAPI {

    private static final ConcurrentHashMap<Long, NativeMaxiCPSolver> SOLVERS =
            new ConcurrentHashMap<>();

    private static final AtomicLong NEXT_SOLVER_ID =
            new AtomicLong(1);

    private NativeAPI() {
    }

    private static NativeMaxiCPSolver getSolver(long solverId) {
        NativeMaxiCPSolver solver = SOLVERS.get(solverId);

        if (solver == null) {
            throw new IllegalArgumentException(
                    "Invalid solver ID: " + solverId
            );
        }

        return solver;
    }

    private static int[] readIntArray(
            CIntPointer pointer,
            int count
    ) {
        if (count < 0) {
            throw new IllegalArgumentException(
                    "Negative array length"
            );
        }

        int[] result = new int[count];

        for (int i = 0; i < count; i++) {
            result[i] = pointer.read(i);
        }

        return result;
    }

    // --------------------------------------------------
    // Solver lifecycle
    // --------------------------------------------------

    @CEntryPoint(name = "maxicp_solver_create")
    public static long solverCreate(IsolateThread thread) {
        try {
            long id = NEXT_SOLVER_ID.getAndIncrement();

            SOLVERS.put(
                    id,
                    new NativeMaxiCPSolver()
            );

            return id;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_solver_destroy")
    public static int solverDestroy(
            IsolateThread thread,
            long solverId
    ) {
        try {
            NativeMaxiCPSolver removed =
                    SOLVERS.remove(solverId);

            return removed != null ? 0 : -1;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    // --------------------------------------------------
    // Variable creation
    // --------------------------------------------------

    @CEntryPoint(name = "maxicp_intvar")
    public static int intVar(
            IsolateThread thread,
            long solverId,
            int lb,
            int ub
    ) {
        try {
            return getSolver(solverId)
                    .createIntVar(lb, ub);

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_boolvar")
    public static int boolVar(
            IsolateThread thread,
            long solverId
    ) {
        try {
            return getSolver(solverId)
                    .createBoolVar();

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    // --------------------------------------------------
    // Search variables
    // --------------------------------------------------

    @CEntryPoint(name = "maxicp_add_search_var")
    public static int addSearchVariable(
            IsolateThread thread,
            long solverId,
            int varId) {

        try {
            getSolver(solverId).addSearchVariable(varId);
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    // --------------------------------------------------
    // Constant constraints
    // --------------------------------------------------

    @CEntryPoint(name = "maxicp_eq_const")
    public static int eqConst(
            IsolateThread thread,
            long solverId,
            int varId,
            int value
    ) {
        try {
            getSolver(solverId).equal(varId, value);
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_ne_const")
    public static int neConst(
            IsolateThread thread,
            long solverId,
            int varId,
            int value
    ) {
        try {
            getSolver(solverId).notEqual(varId, value);
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_le_const")
    public static int leConst(
            IsolateThread thread,
            long solverId,
            int varId,
            int value
    ) {
        try {
            getSolver(solverId).lessOrEqual(varId, value);
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_ge_const")
    public static int geConst(
            IsolateThread thread,
            long solverId,
            int varId,
            int value
    ) {
        try {
            getSolver(solverId).greaterOrEqual(varId, value);
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    // --------------------------------------------------
    // Variable-vs-variable constraints
    // --------------------------------------------------

    @CEntryPoint(name = "maxicp_eq_var")
    public static int eqVar(
            IsolateThread thread,
            long solverId,
            int xId,
            int yId
    ) {
        try {
            getSolver(solverId).equalVar(xId, yId);
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_ne_var")
    public static int neVar(
            IsolateThread thread,
            long solverId,
            int xId,
            int yId
    ) {
        try {
            getSolver(solverId).notEqualVar(xId, yId);
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_le_var")
    public static int leVar(
            IsolateThread thread,
            long solverId,
            int xId,
            int yId
    ) {
        try {
            getSolver(solverId).lessOrEqualVar(xId, yId);
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_ge_var")
    public static int geVar(
            IsolateThread thread,
            long solverId,
            int xId,
            int yId
    ) {
        try {
            getSolver(solverId).greaterOrEqualVar(xId, yId);
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    // --------------------------------------------------
    // Array / linear constraints
    // --------------------------------------------------

    @CEntryPoint(name = "maxicp_sum_eq")
    public static int sumEq(
            IsolateThread thread,
            long solverId,
            CIntPointer varIds,
            int count,
            int rhs
    ) {
        try {
            getSolver(solverId).sumEqual(
                    readIntArray(varIds, count),
                    rhs
            );
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_linear_eq")
    public static int linearEq(
            IsolateThread thread,
            long solverId,
            CIntPointer varIds,
            CIntPointer coefficients,
            int count,
            int rhs
    ) {
        try {
            getSolver(solverId).linearEqual(
                    readIntArray(varIds, count),
                    readIntArray(coefficients, count),
                    rhs
            );
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_linear_le")
    public static int linearLe(
            IsolateThread thread,
            long solverId,
            CIntPointer varIds,
            CIntPointer coefficients,
            int count,
            int rhs
    ) {
        try {
            getSolver(solverId).linearLessOrEqual(
                    readIntArray(varIds, count),
                    readIntArray(coefficients, count),
                    rhs
            );
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_linear_ge")
    public static int linearGe(
            IsolateThread thread,
            long solverId,
            CIntPointer varIds,
            CIntPointer coefficients,
            int count,
            int rhs
    ) {
        try {
            getSolver(solverId).linearGreaterOrEqual(
                    readIntArray(varIds, count),
                    readIntArray(coefficients, count),
                    rhs
            );
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_all_different")
    public static int allDifferent(
            IsolateThread thread,
            long solverId,
            CIntPointer varIds,
            int count
    ) {
        try {
            getSolver(solverId).allDifferent(
                    readIntArray(varIds, count)
            );
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    // -----------------------------------------------------
    // Table
    // -----------------------------------------------------

    @CEntryPoint(name = "maxicp_table")
    public static int table(
            IsolateThread thread,
            long solverId,
            CIntPointer varIds,
            int varCount,
            CIntPointer flatTuples,
            int tupleCount) {

        try {
            if (varCount <= 0 || tupleCount <= 0) {
                return -1;
            }

            int[] ids = new int[varCount];

            for (int i = 0; i < varCount; i++) {
                ids[i] = varIds.read(i);
            }

            int[][] tuples =
                    new int[tupleCount][varCount];

            for (int row = 0; row < tupleCount; row++) {
                for (int col = 0; col < varCount; col++) {
                    tuples[row][col] =
                            flatTuples.read(
                                    row * varCount + col
                            );
                }
            }

            getSolver(solverId)
                    .table(ids, tuples);

            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    // --------------------------------------------------
    // Boolean / reification layer
    // --------------------------------------------------

    @CEntryPoint(name = "maxicp_is_eq_const")
    public static int isEqConst(
            IsolateThread thread,
            long solverId,
            int boolId,
            int varId,
            int value
    ) {
        try {
            getSolver(solverId)
                    .isEqualConst(
                            boolId,
                            varId,
                            value
                    );
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_is_le_const")
    public static int isLeConst(
            IsolateThread thread,
            long solverId,
            int boolId,
            int varId,
            int value
    ) {
        try {
            getSolver(solverId)
                    .isLessOrEqualConst(
                            boolId,
                            varId,
                            value
                    );
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_not")
    public static int not(
            IsolateThread thread,
            long solverId,
            int resultId,
            int inputId
    ) {
        try {
            getSolver(solverId)
                    .booleanNot(
                            resultId,
                            inputId
                    );
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_and")
    public static int and(
            IsolateThread thread,
            long solverId,
            int resultId,
            CIntPointer inputIds,
            int count
    ) {
        try {
            getSolver(solverId)
                    .booleanAnd(
                            resultId,
                            readIntArray(inputIds, count)
                    );
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_or")
    public static int or(
            IsolateThread thread,
            long solverId,
            int resultId,
            CIntPointer inputIds,
            int count
    ) {
        try {
            getSolver(solverId)
                    .booleanOr(
                            resultId,
                            readIntArray(inputIds, count)
                    );
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_is_linear_eq")
    public static int isLinearEq(
            IsolateThread thread,
            long solverId,
            int boolId,
            CIntPointer varIds,
            CIntPointer coefficients,
            int count,
            int rhs
    ) {
        try {
            getSolver(solverId)
                    .isLinearEqual(
                            boolId,
                            readIntArray(varIds, count),
                            readIntArray(coefficients, count),
                            rhs
                    );
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_is_linear_le")
    public static int isLinearLe(
            IsolateThread thread,
            long solverId,
            int boolId,
            CIntPointer varIds,
            CIntPointer coefficients,
            int count,
            int rhs
    ) {
        try {
            getSolver(solverId)
                    .isLinearLessOrEqual(
                            boolId,
                            readIntArray(varIds, count),
                            readIntArray(coefficients, count),
                            rhs
                    );
            return 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    // --------------------------------------------------
    // Solve and read back
    // --------------------------------------------------

    @CEntryPoint(name = "maxicp_solve")
    public static int solve(
            IsolateThread thread,
            long solverId
    ) {
        try {
            return getSolver(solverId).solve()
                    ? 1
                    : 0;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_solve_limit")
    public static int solveLimit(
            IsolateThread thread,
            long solverId,
            long timeLimitMillis
    ) {
        try {
            return getSolver(solverId)
                    .solveLimit(timeLimitMillis);

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_optimize")
    public static int optimize(
            IsolateThread thread,
            long solverId,
            int objectiveVarId,
            int minimize
    ) {
        try {
            return getSolver(solverId)
                    .optimize(
                            objectiveVarId,
                            minimize != 0
                    );

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_optimize_limit")
    public static int optimizeLimit(
            IsolateThread thread,
            long solverId,
            int objectiveVarId,
            int minimize,
            long timeLimitMillis
    ) {
        try {
            return getSolver(solverId)
                    .optimizeLimit(
                            objectiveVarId,
                            minimize != 0,
                            timeLimitMillis
                    );

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_value")
    public static int value(
            IsolateThread thread,
            long solverId,
            int varId
    ) {
        try {
            return getSolver(solverId)
                    .value(varId);

        } catch (Throwable t) {
            t.printStackTrace();
            return Integer.MIN_VALUE;
        }
    }
}