package thesis.nativeapi;

import org.maxicp.cp.CPFactory;
import org.maxicp.cp.engine.core.CPBoolVar;
import org.maxicp.cp.engine.core.CPConstraint;
import org.maxicp.cp.engine.core.CPIntVar;
import org.maxicp.cp.engine.core.CPSolver;
import org.maxicp.search.DFSearch;
import org.maxicp.search.SearchStatistics;
import org.maxicp.util.exception.InconsistencyException;

import java.util.ArrayList;
import java.util.List;

final class NativeMaxiCPSolver {

    // --------------------------------------------------
    // Result codes (must match the Python / C ABI)
    // --------------------------------------------------

    static final int RESULT_UNSAT = 0;
    static final int RESULT_COMPLETE = 1;
    static final int RESULT_TIMEOUT_WITH_SOLUTION = 2;
    static final int RESULT_TIMEOUT_NO_SOLUTION = 3;

    private final CPSolver cp;
    private final List<CPIntVar> variables;

    private int[] solutionValues;
    private boolean hasSolution;
    private boolean inconsistent;

    NativeMaxiCPSolver() {
        cp = CPFactory.makeSolver();
        variables = new ArrayList<>();

        solutionValues = null;
        hasSolution = false;
        inconsistent = false;
    }

    // --------------------------------------------------
    // Variable creation
    // --------------------------------------------------

    int createIntVar(int lb, int ub) {
        CPIntVar var = CPFactory.makeIntVar(cp, lb, ub);

        variables.add(var);
        invalidateSolution();

        return variables.size() - 1;
    }

    int createBoolVar() {
        CPBoolVar var = CPFactory.makeBoolVar(cp);

        variables.add(var);
        invalidateSolution();

        return variables.size() - 1;
    }

    // --------------------------------------------------
    // Primitive constraints
    // --------------------------------------------------

    void equal(int varId, int value) {
        post(CPFactory.eq(getVar(varId), value));
    }

    void notEqual(int varId, int value) {
        post(CPFactory.neq(getVar(varId), value));
    }

    void lessOrEqual(int varId, int value) {
        post(CPFactory.le(getVar(varId), value));
    }

    void greaterOrEqual(int varId, int value) {
        post(CPFactory.ge(getVar(varId), value));
    }

    void equalVar(int xId, int yId) {
        post(CPFactory.eq(
                getVar(xId),
                getVar(yId)
        ));
    }

    void notEqualVar(int xId, int yId) {
        post(CPFactory.neq(
                getVar(xId),
                getVar(yId)
        ));
    }

    void lessOrEqualVar(int xId, int yId) {
        post(CPFactory.le(
                getVar(xId),
                getVar(yId)
        ));
    }

    void greaterOrEqualVar(int xId, int yId) {
        post(CPFactory.ge(
                getVar(xId),
                getVar(yId)
        ));
    }

    // --------------------------------------------------
    // Array / linear constraints
    // --------------------------------------------------

    void sumEqual(int[] varIds, int rhs) {
        CPIntVar[] vars = getVars(varIds);

        post(
                CPFactory.sum(vars, rhs)
        );
    }

    void linearEqual(
            int[] varIds,
            int[] coefficients,
            int rhs
    ) {
        CPIntVar expression =
                makeLinearExpression(varIds, coefficients);

        post(
                CPFactory.eq(expression, rhs)
        );
    }

    void linearLessOrEqual(
            int[] varIds,
            int[] coefficients,
            int rhs
    ) {
        CPIntVar expression =
                makeLinearExpression(varIds, coefficients);

        post(
                CPFactory.le(expression, rhs)
        );
    }

    void linearGreaterOrEqual(
            int[] varIds,
            int[] coefficients,
            int rhs
    ) {
        CPIntVar expression =
                makeLinearExpression(varIds, coefficients);

        post(
                CPFactory.ge(expression, rhs)
        );
    }

    void allDifferent(int[] varIds) {
        post(
                CPFactory.allDifferent(
                        getVars(varIds)
                )
        );
    }

    void table(int[] varIds, int[][] tuples) {

        if (varIds.length == 0) {
            throw new IllegalArgumentException(
                    "table requires at least one variable"
            );
        }

        if (tuples.length == 0) {
            throw new IllegalArgumentException(
                    "table requires at least one tuple"
            );
        }

        CPIntVar[] vars =
                new CPIntVar[varIds.length];

        for (int i = 0; i < varIds.length; i++) {
            vars[i] = getVar(varIds[i]);
        }

        for (int[] tuple : tuples) {
            if (tuple.length != varIds.length) {
                throw new IllegalArgumentException(
                        "table tuple width does not match variable count"
                );
            }
        }

        post(
                CPFactory.table(vars, tuples)
        );
    }

    // --------------------------------------------------
    // Boolean / reification layer
    // --------------------------------------------------

    void isEqualConst(
            int boolId,
            int varId,
            int value
    ) {
        CPBoolVar b = getBoolVar(boolId);
        CPBoolVar condition =
                CPFactory.isEq(getVar(varId), value);

        post(
                CPFactory.eq(b, condition)
        );
    }

    void isLessOrEqualConst(
            int boolId,
            int varId,
            int value
    ) {
        CPBoolVar b = getBoolVar(boolId);
        CPBoolVar condition =
                CPFactory.isLe(getVar(varId), value);

        post(
                CPFactory.eq(b, condition)
        );
    }

    void booleanNot(
            int resultId,
            int inputId
    ) {
        CPBoolVar result = getBoolVar(resultId);
        CPBoolVar input = getBoolVar(inputId);

        post(
                CPFactory.eq(
                        result,
                        CPFactory.not(input)
                )
        );
    }

    void booleanAnd(
            int resultId,
            int[] inputIds
    ) {
        CPBoolVar result = getBoolVar(resultId);

        CPBoolVar[] inputs =
                getBoolVars(inputIds);

        for (CPBoolVar input : inputs) {
            post(
                    CPFactory.implies(result, input)
            );
        }

        CPBoolVar[] clause =
                new CPBoolVar[inputs.length + 1];

        for (int i = 0; i < inputs.length; i++) {
            clause[i] = CPFactory.not(inputs[i]);
        }

        clause[inputs.length] = result;

        post(
                CPFactory.or(clause)
        );
    }

    void booleanOr(
            int resultId,
            int[] inputIds
    ) {
        CPBoolVar result = getBoolVar(resultId);

        CPBoolVar[] inputs =
                getBoolVars(inputIds);

        CPBoolVar condition =
                CPFactory.isOr(inputs);

        post(
                CPFactory.eq(result, condition)
        );
    }

    void isLinearEqual(
            int boolId,
            int[] varIds,
            int[] coefficients,
            int rhs
    ) {
        CPBoolVar result = getBoolVar(boolId);

        CPIntVar expression =
                makeLinearExpression(
                        varIds,
                        coefficients
                );

        CPBoolVar condition =
                CPFactory.isEq(expression, rhs);

        post(
                CPFactory.eq(result, condition)
        );
    }

    void isLinearLessOrEqual(
            int boolId,
            int[] varIds,
            int[] coefficients,
            int rhs
    ) {
        CPBoolVar result = getBoolVar(boolId);

        CPIntVar expression =
                makeLinearExpression(
                        varIds,
                        coefficients
                );

        CPBoolVar condition =
                CPFactory.isLe(expression, rhs);

        post(
                CPFactory.eq(result, condition)
        );
    }

    // --------------------------------------------------
    // Search
    // --------------------------------------------------

    boolean solve() {
        if (inconsistent) {
            invalidateSolution();
            return false;
        }

        invalidateSolution();

        DFSearch dfs = makeSearch();

        dfs.onSolution(statistics -> {
            snapshotSolution();
        });

        dfs.solve(statistics -> hasSolution);

        return hasSolution;
    }

    int solveLimit(long timeLimitMillis) {
        if (inconsistent) {
            invalidateSolution();
            return RESULT_UNSAT;
        }

        invalidateSolution();

        if (timeLimitMillis <= 0) {
            return RESULT_TIMEOUT_NO_SOLUTION;
        }

        final long deadline =
                System.nanoTime()
                        + timeLimitMillis * 1_000_000L;

        DFSearch dfs = makeSearch();

        dfs.onSolution(statistics -> {
            snapshotSolution();
        });

        SearchStatistics statistics =
                dfs.solve(stats ->
                        hasSolution
                                || System.nanoTime() >= deadline
                );

        if (hasSolution) {
            return RESULT_COMPLETE;
        }

        if (System.nanoTime() >= deadline) {
            return RESULT_TIMEOUT_NO_SOLUTION;
        }

        return statistics.isCompleted()
                ? RESULT_UNSAT
                : RESULT_TIMEOUT_NO_SOLUTION;
    }

    int optimize(
            int objectiveVarId,
            boolean minimize
    ) {
        if (inconsistent) {
            invalidateSolution();
            return RESULT_UNSAT;
        }

        CPIntVar objective =
                getVar(objectiveVarId);

        invalidateSolution();

        boolean foundAny = false;
        int best = 0;

        while (true) {

            final boolean hadIncumbent = foundAny;
            final int incumbent = best;

            DFSearch dfs = makeSearch();

            final int[] candidateObjective = new int[1];
            final boolean[] foundThisIteration = new boolean[1];

            dfs.onSolution(statistics -> {
                snapshotSolution();

                candidateObjective[0] =
                        objective.min();

                foundThisIteration[0] = true;
            });

            SearchStatistics statistics;

            if (!hadIncumbent) {

                statistics =
                        dfs.solve(stats ->
                                foundThisIteration[0]
                        );

            } else {

                statistics =
                        dfs.solveSubjectTo(
                                stats ->
                                        foundThisIteration[0],
                                () -> {
                                    if (minimize) {
                                        objective.removeAbove(
                                                incumbent - 1
                                        );
                                    } else {
                                        objective.removeBelow(
                                                incumbent + 1
                                        );
                                    }
                                }
                        );
            }

            if (foundThisIteration[0]) {

                foundAny = true;
                best = candidateObjective[0];

                continue;
            }

            if (!foundAny) {
                invalidateSolution();
                return RESULT_UNSAT;
            }

            return RESULT_COMPLETE;
        }
    }

    int optimizeLimit(
            int objectiveVarId,
            boolean minimize,
            long timeLimitMillis
    ) {
        if (inconsistent) {
            invalidateSolution();
            return RESULT_UNSAT;
        }

        invalidateSolution();

        if (timeLimitMillis <= 0) {
            return RESULT_TIMEOUT_NO_SOLUTION;
        }

        CPIntVar objective =
                getVar(objectiveVarId);

        final long deadline =
                System.nanoTime()
                        + timeLimitMillis * 1_000_000L;

        boolean foundAny = false;
        int best = 0;

        while (true) {

            if (System.nanoTime() >= deadline) {
                return foundAny
                        ? RESULT_TIMEOUT_WITH_SOLUTION
                        : RESULT_TIMEOUT_NO_SOLUTION;
            }

            final boolean hadIncumbent = foundAny;
            final int incumbent = best;

            DFSearch dfs = makeSearch();

            final int[] candidateObjective = new int[1];
            final boolean[] foundThisIteration = new boolean[1];

            dfs.onSolution(statistics -> {
                snapshotSolution();

                candidateObjective[0] =
                        objective.min();

                foundThisIteration[0] = true;
            });

            SearchStatistics statistics;

            if (!hadIncumbent) {

                statistics =
                        dfs.solve(stats ->
                                foundThisIteration[0]
                                        || System.nanoTime() >= deadline
                        );

            } else {

                statistics =
                        dfs.solveSubjectTo(
                                stats ->
                                        foundThisIteration[0]
                                                || System.nanoTime() >= deadline,
                                () -> {
                                    if (minimize) {
                                        objective.removeAbove(
                                                incumbent - 1
                                        );
                                    } else {
                                        objective.removeBelow(
                                                incumbent + 1
                                        );
                                    }
                                }
                        );
            }

            if (foundThisIteration[0]) {

                foundAny = true;
                best = candidateObjective[0];

                continue;
            }

            /*
             * Important:
             *
             * As we discovered with MiniCP, isCompleted()==false
             * does not necessarily mean timeout. A temporary
             * objective bound may fail immediately before DFS
             * actually starts.
             *
             * The real deadline is therefore authoritative.
             */
            if (System.nanoTime() >= deadline) {
                return foundAny
                        ? RESULT_TIMEOUT_WITH_SOLUTION
                        : RESULT_TIMEOUT_NO_SOLUTION;
            }

            if (!foundAny) {
                invalidateSolution();
                return RESULT_UNSAT;
            }

            return RESULT_COMPLETE;
        }
    }

    // --------------------------------------------------
    // Readback
    // --------------------------------------------------

    int value(int varId) {
        if (!hasSolution || solutionValues == null) {
            throw new IllegalStateException(
                    "No solution available"
            );
        }

        if (varId < 0 || varId >= solutionValues.length) {
            throw new IllegalArgumentException(
                    "Invalid variable ID: " + varId
            );
        }

        return solutionValues[varId];
    }

    // --------------------------------------------------
    // Internal helpers
    // --------------------------------------------------

    private DFSearch makeSearch() {
        return CPFactory.makeDfs(
                cp,
                () -> {
                    for (CPIntVar var : variables) {

                        if (!var.isFixed()) {

                            int value = var.min();

                            return new Runnable[]{
                                    () -> cp.post(
                                            CPFactory.eq(
                                                    var,
                                                    value
                                            )
                                    ),

                                    () -> cp.post(
                                            CPFactory.neq(
                                                    var,
                                                    value
                                            )
                                    )
                            };
                        }
                    }

                    return new Runnable[0];
                }
        );
    }

    private void snapshotSolution() {
        solutionValues =
                new int[variables.size()];

        for (int i = 0; i < variables.size(); i++) {
            solutionValues[i] =
                    variables.get(i).min();
        }

        hasSolution = true;
    }

    private CPIntVar getVar(int varId) {
        if (varId < 0 || varId >= variables.size()) {
            throw new IllegalArgumentException(
                    "Invalid variable ID: " + varId
            );
        }

        return variables.get(varId);
    }

    private CPIntVar[] getVars(int[] varIds) {
        CPIntVar[] vars = new CPIntVar[varIds.length];

        for (int i = 0; i < varIds.length; i++) {
            vars[i] = getVar(varIds[i]);
        }

        return vars;
    }

    private CPBoolVar getBoolVar(int varId) {
        CPIntVar var = getVar(varId);

        if (!(var instanceof CPBoolVar)) {
            throw new IllegalArgumentException(
                    "Variable is not Boolean: " + varId
            );
        }

        return (CPBoolVar) var;
    }

    private CPBoolVar[] getBoolVars(int[] varIds) {
        CPBoolVar[] vars =
                new CPBoolVar[varIds.length];

        for (int i = 0; i < varIds.length; i++) {
            vars[i] = getBoolVar(varIds[i]);
        }

        return vars;
    }

    private CPIntVar makeLinearExpression(
            int[] varIds,
            int[] coefficients
    ) {
        if (varIds.length != coefficients.length) {
            throw new IllegalArgumentException(
                    "Variable and coefficient counts differ"
            );
        }

        if (varIds.length == 0) {
            throw new IllegalArgumentException(
                    "Empty linear expression"
            );
        }

        CPIntVar[] terms = new CPIntVar[varIds.length];

        for (int i = 0; i < varIds.length; i++) {
            CPIntVar var = getVar(varIds[i]);

            terms[i] = CPFactory.mul(
                    var,
                    coefficients[i]
            );
        }

        return CPFactory.sum(terms);
    }

    private void post(CPConstraint constraint) {
        if (inconsistent) {
            return;
        }

        try {
            cp.post(constraint);
            invalidateSolution();

        } catch (InconsistencyException e) {
            inconsistent = true;
            invalidateSolution();
        }
    }

    private void invalidateSolution() {
        solutionValues = null;
        hasSolution = false;
    }
}