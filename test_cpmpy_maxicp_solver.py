"""Baseline adapter differential tests; known backend errors are not hidden."""
import argparse
from collections import Counter
import cpmpy as cp
from cpmpy.transformations.get_variables import get_variables
from cpmpy_maxicp import CPM_maxicp
from test_cpmpy_maxicp_integration import cases, reference


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--filter', default='')
    p.add_argument('--timeout', type=int, default=10)
    p.add_argument('--dll', default=None)
    args = p.parse_args()
    counts = Counter()
    for name, factory in cases().items():
        if args.filter.lower() not in name.lower():
            continue
        try:
            model = factory()
            ref = reference(factory(), args.timeout)
            solver = CPM_maxicp(model, dll_path=args.dll)
            solved = solver.solve(time_limit=args.timeout)
            status = solver.status().exitstatus.name
            if status == 'UNKNOWN' or ref['status'] not in ('OPTIMAL','FEASIBLE','UNSATISFIABLE'):
                label = 'INCONCLUSIVE'
            elif solved != (ref['status'] != 'UNSATISFIABLE'):
                label = 'STATUS_MISMATCH'
            elif not solved:
                label = 'PASS' if status == 'UNSATISFIABLE' else 'STATUS_MISMATCH'
            elif model.has_objective():
                label = ('INCONCLUSIVE' if status != 'OPTIMAL' or ref['status'] != 'OPTIMAL' else
                         'PASS' if solver.objective_value() == ref['objective'] else 'OBJECTIVE_MISMATCH')
            else:
                label = 'PASS' if status in ('FEASIBLE','OPTIMAL') else 'STATUS_MISMATCH'
            print(name, label, status, flush=True)
        except Exception as exc:
            label = 'ERROR'
            print(name, label, repr(exc), flush=True)
        counts[label] += 1
    print('RESULT:', dict(counts))
    return 0 if counts and set(counts) == {'PASS'} else 1


if __name__ == '__main__':
    raise SystemExit(main())
