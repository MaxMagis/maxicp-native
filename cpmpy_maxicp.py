"""External CPMpy adapter for the MaxiCP XCSP3 native bridge."""
import math
from itertools import product
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

import cpmpy as cp
from cpmpy.solvers.solver_interface import SolverInterface, SolverStatus, ExitStatus
from cpmpy.transformations.get_variables import get_variables
from cpmpy.expressions.variables import _BoolVarImpl, _IntVarImpl, NegBoolView
from cpmpy.expressions.utils import is_true_cst, is_false_cst, is_int
from cpmpy.tools.xcsp3.exporter import write_xcsp3, _identifier_map, _flatten_constraints
from maxicp_xcsp3 import MaxiCPXCSP3

DEFAULT_DLL = Path(__file__).resolve().parent / 'native_xcsp3_final' / 'maxicp_xcsp3.dll'


# Bound the Cartesian product, not just the number of satisfying tuples.
MAX_TABLE_ASSIGNMENTS = 10_000


def _arithmetic_table(c):
    """Compile simple arithmetic equalities into bounded positive tables.

    Division/modulo support signed dividends and strictly positive divisors.
    Empty relations return False; oversized products are unchanged.
    """
    if getattr(c, 'name', None) != '==' or len(c.args) != 2:
        return None
    for expr, rhs in (c.args, c.args[::-1]):
        op = getattr(expr, 'name', None)
        if op not in ('mul', 'div', 'mod', 'abs'):
            continue
        args = list(expr.args)
        if len(args) != (1 if op == 'abs' else 2):
            continue
        def atom(a):
            return is_int(a) or (isinstance(a, _IntVarImpl) and
                                 not isinstance(a, (_BoolVarImpl, NegBoolView)))
        if not all(atom(a) for a in args + [rhs]):
            continue
        def lower(a):
            return int(a) if is_int(a) else int(a.lb)
        if op in ('div', 'mod') and lower(args[1]) <= 0:
            continue
        variables = list(get_variables(c))
        if not variables:
            continue
        size = math.prod(int(v.ub) - int(v.lb) + 1 for v in variables)
        if size > MAX_TABLE_ASSIGNMENTS:
            continue
        rows = []
        for row in product(*(range(int(v.lb), int(v.ub)+1) for v in variables)):
            assignment = {id(v): val for v, val in zip(variables, row)}
            def value(a):
                return int(a) if is_int(a) else assignment[id(a)]
            vals = [value(a) for a in args]
            if op == 'mul':
                result = vals[0] * vals[1]
            elif op == 'div':
                result = (abs(vals[0]) // vals[1]) * (-1 if vals[0] < 0 else 1)
            elif op == 'mod':
                result = vals[0] - vals[1] * ((abs(vals[0]) // vals[1]) * (-1 if vals[0] < 0 else 1))
            else:
                result = abs(vals[0])
            if result == value(rhs):
                rows.append(row)
        if rows:
            return cp.Table(variables, rows)
        return False
    return None


# Separate limits for the scheduling decomposition, whose scopes may be larger.
MAX_SCHEDULING_ASSIGNMENTS = 100_000
MAX_SCHEDULING_TOTAL_ASSIGNMENTS = 500_000


def _scheduling_tables(constraint):
    """Use CPMpy's decomposition and compile each resulting relation separately.

    Both defining and constraining relations must be preserved. Never treat an
    undefined evaluation as false, and restore all temporary variable values.
    """
    decomposed, defining = constraint.decompose()
    parts = list(_flatten_constraints(defining)) + list(_flatten_constraints(decomposed))
    output = []
    total = 0
    for part in parts:
        if is_true_cst(part):
            continue
        if is_false_cst(part):
            raise NotImplementedError('Constant false scheduling decomposition')
        variables = list(get_variables(part))
        if not variables:
            raise NotImplementedError('Variable-free scheduling relation')
        size = math.prod(int(v.ub) - int(v.lb) + 1 for v in variables)
        total += size
        if size > MAX_SCHEDULING_ASSIGNMENTS or total > MAX_SCHEDULING_TOTAL_ASSIGNMENTS:
            raise NotImplementedError('Scheduling decomposition exceeds table enumeration budget')
        old = [v._value for v in variables]
        rows = []
        try:
            for row in product(*(range(int(v.lb), int(v.ub)+1) for v in variables)):
                for v, val in zip(variables, row):
                    v._value = bool(val) if v.is_bool() else val
                value = part.value()
                if value is None:
                    raise NotImplementedError('Undefined scheduling relation evaluation')
                if bool(value):
                    rows.append(row)
        finally:
            for v, val in zip(variables, old):
                v._value = val
        if not rows:
            # A contradiction over an existing variable, without an empty table
            # or a constant-false XCSP3 callback.
            v = variables[0]
            output.extend([v == int(v.lb), v != int(v.lb)])
        else:
            output.append(cp.Table(variables, rows))
    return output


def _rewrite_constraint(c):
    """Conservative top-level rewrites; leave other expression shapes intact."""
    name = getattr(c, 'name', None)
    args = getattr(c, 'args', ())
    # Bounded truth tables also cover projected enumeration blocking clauses.
    if name in ('or', 'xor') or (name == '==' and any(
            getattr(a, 'name', None) in ('or', 'xor') for a in args)):
        variables = list(get_variables(c))
        size = math.prod(int(v.ub)-int(v.lb)+1 for v in variables)
        if variables and size <= MAX_TABLE_ASSIGNMENTS:
            old = [v._value for v in variables]
            rows = []
            try:
                for row in product(*(range(int(v.lb), int(v.ub)+1) for v in variables)):
                    for v, val in zip(variables, row):
                        v._value = bool(val) if v.is_bool() else val
                    val = c.value()
                    if val is None:
                        raise NotImplementedError('Undefined logical relation')
                    if bool(val):
                        rows.append(row)
            finally:
                for v, val in zip(variables, old):
                    v._value = val
            return [cp.Table(variables, rows)] if rows else [False]
    if name in ('cumulative', 'no_overlap'):
        return _scheduling_tables(c)
    if name == 'allequal' and len(args) >= 2:
        return [args[0] == other for other in args[1:]]
    if name in ('or', 'xor', '->') and len(args) == 2:
        if all(isinstance(a, _BoolVarImpl) and not isinstance(a, NegBoolView)
               for a in args):
            a, b = args
            if name == 'or':
                return [cp.sum([a, b]) >= 1]
            if name == 'xor':
                return [a != b]
            return [a <= b]
    if name == '==' and len(args) == 2:
        for a, b in (args, args[::-1]):
            if not isinstance(a, _IntVarImpl):
                continue
            terms = getattr(b, 'args', ())
            if (getattr(b, 'name', None) == '-' and len(terms) == 1
                    and isinstance(terms[0], _IntVarImpl)):
                return [cp.sum([a, terms[0]]) == 0]
            # Some CPMpy versions represent unary minus as a weighted sum.
            if getattr(b, 'name', None) == 'wsum' and len(terms) == 2:
                weights, variables = terms
                if (len(weights) == len(variables) == 1 and weights[0] == -1
                        and isinstance(variables[0], _IntVarImpl)):
                    return [cp.sum([a, variables[0]]) == 0]
    table = _arithmetic_table(c)
    if table is not None:
        return [table]
    return [c]


class CPM_maxicp(SolverInterface):
    @staticmethod
    def supported():
        try:
            MaxiCPXCSP3(DEFAULT_DLL)
            return True
        except (OSError, AttributeError):
            return False

    def __init__(self, cpm_model=None, subsolver=None, dll_path=None):
        if subsolver is not None:
            raise ValueError('MaxiCP has no subsolver')
        self._model = cp.Model()
        self._backend = MaxiCPXCSP3(Path(dll_path or DEFAULT_DLL).resolve())
        self.last_result = None
        super().__init__(name='maxicp', cpm_model=cpm_model)

    def transform(self, cpm_expr):
        # Normalize additions; retain original constraints for solution validation.
        from cpmpy.transformations.normalize import toplevel_list
        return toplevel_list(cpm_expr)

    def add(self, cpm_expr):
        constraints = self.transform(cpm_expr)
        get_variables(constraints, collect=self.user_vars)
        self._model += constraints
        return self

    __add__ = add

    def objective(self, expr, minimize):
        get_variables(expr, collect=self.user_vars)
        (self._model.minimize if minimize else self._model.maximize)(expr)

    def has_objective(self):
        return self._model.has_objective()

    @property
    def native_model(self):
        raise NotImplementedError('The native model exists only during an XCSP3 solve')

    def solver_var(self, cpm_var):
        raise NotImplementedError('XCSP3 identifiers are allocated at export time')

    def solveAll(self, *args, **kwargs):
        raise NotImplementedError('Solution enumeration is not implemented yet')

    def solve(self, time_limit=None, **kwargs):
        if kwargs:
            raise NotImplementedError(f'Unsupported solve options: {list(kwargs)}')
        if time_limit is None:
            seconds = 0  # native API interprets zero as unlimited
        else:
            if not math.isfinite(time_limit) or time_limit <= 0 or time_limit > 2147483647:
                raise ValueError('Invalid time limit')
            seconds = math.ceil(time_limit)
        start = time.perf_counter()
        self.cpm_status = SolverStatus(self.name)
        self.objective_value_ = None
        self.last_result = None
        for var in self.user_vars:
            var._value = None
        try:
            constraints = list(_flatten_constraints(self._model.constraints))
            objective = self._model.objective_ if self.has_objective() else None
            variables = list(get_variables(constraints + ([objective] if objective is not None else [])))
            # Resolve only explicit top-level constants, never unknown expressions.
            if any(is_false_cst(c) for c in constraints):
                self.cpm_status.exitstatus = ExitStatus.UNSATISFIABLE
                self.cpm_status.solve_time = 0.0
                self.last_result = dict(status='UNSAT', raw_status='TRIVIAL',
                                        solution=None, objective=None)
                return False
            if not variables and all(is_true_cst(c) for c in constraints):
                if objective is None or is_int(objective):
                    optimal = objective is not None
                    self.objective_value_ = int(objective) if optimal else None
                    self.cpm_status.exitstatus = (ExitStatus.OPTIMAL if optimal
                                                  else ExitStatus.FEASIBLE)
                    self.cpm_status.solve_time = 0.0
                    self.last_result = dict(status='OPTIMAL' if optimal else 'SAT',
                                            raw_status='TRIVIAL', solution={},
                                            objective=self.objective_value_)
                    return True
            rewritten = [r for c in constraints for r in _rewrite_constraint(c)]
            if any(is_false_cst(c) for c in rewritten):
                self.cpm_status.exitstatus = ExitStatus.UNSATISFIABLE
                self.cpm_status.solve_time = 0.0
                self.last_result = dict(status='UNSAT', raw_status='TRANSFORMATION',
                                        solution=None, objective=None)
                return False
            export_model = cp.Model(rewritten)
            if objective is not None:
                (export_model.minimize if self._model.objective_is_min else
                 export_model.maximize)(objective)
            export_variables = list(get_variables(list(export_model.constraints) +
                                    ([objective] if objective is not None else [])))
            # Do not silently drop original variables through simplification.
            if not {id(v) for v in variables}.issubset({id(v) for v in export_variables}):
                export_model = self._model
                export_variables = variables
            names = _identifier_map(export_variables)
            with TemporaryDirectory(prefix='maxicp_') as directory:
                xml = Path(directory) / 'model.xml'
                write_xcsp3(export_model, xml)
                declared = [v.get('id') for v in ET.parse(xml).findall('./variables/var')]
                expected = [names[id(v)] for v in export_variables]
                if declared[:len(expected)] != expected or len(set(declared)) != len(declared):
                    raise RuntimeError('XCSP3 identifier mapping mismatch')
                native_start = time.perf_counter()
                try:
                    result = self._backend.solve(xml, time_limit=seconds)
                finally:
                    self.cpm_status.solve_time = time.perf_counter() - native_start
            self.last_result = result
            status = result['status']
            statuses = {'SAT': ExitStatus.FEASIBLE, 'OPTIMAL': ExitStatus.OPTIMAL,
                        'UNSAT': ExitStatus.UNSATISFIABLE, 'UNKNOWN': ExitStatus.UNKNOWN}
            if status not in statuses:
                raise RuntimeError(f'Unexpected native status: {status}')
            if status in ('SAT', 'OPTIMAL'):
                solution = result['solution']
                if not isinstance(solution, dict):
                    raise RuntimeError('Missing native assignment')
                for var in variables:
                    val = solution[names[id(var)]]
                    if type(val) is not int or not var.lb <= val <= var.ub:
                        raise RuntimeError(f'Invalid assignment for {var.name}: {val}')
                    var._value = bool(val) if var.is_bool() else val
                for constraint in constraints:
                    val = constraint.value() if hasattr(constraint, 'value') else constraint
                    if val is None or not bool(val):
                        raise RuntimeError(f'Invalid solution: {constraint}')
                if objective is not None:
                    val = objective.value() if hasattr(objective, 'value') else objective
                    if val is None or val != result['objective']:
                        raise RuntimeError('Native objective mismatch')
                    self.objective_value_ = int(val)
                elif result['objective'] is not None:
                    raise RuntimeError('Unexpected native objective')
            elif result['solution'] is not None:
                raise RuntimeError('Unexpected native assignment')
            self.cpm_status.exitstatus = statuses[status]
            return self._solve_return(self.cpm_status)
        except Exception:
            self.cpm_status.exitstatus = ExitStatus.ERROR
            self.objective_value_ = None
            for var in self.user_vars:
                var._value = None
            raise
        finally:
            self.cpm_status.runtime = time.perf_counter() - start
