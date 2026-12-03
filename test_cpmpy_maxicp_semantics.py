"""Independent semantic campaign. Run beside cpmpy_maxicp.py on Windows."""
import argparse
import csv
import json
import random
from collections import Counter
from cpmpy.solvers.utils import SolverLookup
from pathlib import Path
import cpmpy as cp
from cpmpy_maxicp import CPM_maxicp
from cpmpy.solvers.solver_interface import ExitStatus


def cases(seed, random_count):
    def pair(fn, lo=-2, hi=2):
        def build():
            v = list(cp.intvar(lo, hi, shape=2, name='x'))
            return cp.Model(fn(*v)), v
        return build
    def boolean(fn, n=2):
        def build():
            v = list(cp.boolvar(shape=n, name='b'))
            return cp.Model(fn(*v)), v
        return build
    def schedule(cumulative, duration, capacity):
        def build():
            s = cp.intvar(0, 2, shape=2, name='s')
            e = cp.intvar(0, 4, shape=2, name='e')
            g = cp.Cumulative(s, duration, e, [1,1], capacity) if cumulative else cp.NoOverlap(s, duration, e)
            return cp.Model(g, e == s + duration), list(s)+list(e)
        return build
    yield 'mul_signed', pair(lambda x,y: x*y == -2)
    yield 'mul_empty_relation', pair(lambda x,y: x*y == 9)
    yield 'mul_repeated', pair(lambda x,y: [x*x == y])
    yield 'div_positive', pair(lambda x,y: x//y == 1, 1, 3)
    yield 'div_negative', pair(lambda x,y: x//2 == y)
    yield 'mod_positive', pair(lambda x,y: x%2 == y, 0, 3)
    yield 'mod_negative', pair(lambda x,y: x%2 == y)
    yield 'abs_signed', pair(lambda x,y: abs(x)==y)
    yield 'abs_nested', pair(lambda x,y: abs(x+1)==y)
    yield 'negation', pair(lambda x,y: x==-y)
    yield 'all_equal', pair(lambda x,y: cp.AllEqual([x,y]))
    yield 'or_binary', boolean(lambda a,b: a|b)
    yield 'xor_binary', boolean(lambda a,b: a^b)
    yield 'implication', boolean(lambda a,b: a.implies(b))
    yield 'or_negated', boolean(lambda a,b: ~a|b)
    yield 'or_nary', boolean(lambda a,b,c: cp.any([a,b,c]),3)
    yield 'xor_nary', boolean(lambda a,b,c: cp.Xor([a,b,c]),3)
    yield 'reified_or', boolean(lambda a,b,c: (a|b)==c,3)
    yield 'no_overlap', schedule(False,[1,2],1)
    yield 'no_overlap_zero', schedule(False,[0,2],1)
    yield 'cumulative_capacity_one', schedule(True,[1,2],1)
    yield 'cumulative_capacity_two', schedule(True,[1,2],2)
    rng = random.Random(seed)
    for i in range(random_count):
        a,b,k = rng.randint(-3,3),rng.randint(-3,3),rng.randint(-4,4)
        yield f'random_linear_{i:03d}', pair(lambda x,y,a=a,b=b,k=k: [a*x+b*y<=k,x+y>=-2])


def solutions(factory, native, timeout, dll):
    model, variables = factory()
    found = set()
    # Blocking clauses enumerate projected solutions, not auxiliary assignments.
    limit = 1
    for v in variables:
        limit *= int(v.ub)-int(v.lb)+1
    solver = CPM_maxicp(model,dll_path=dll) if native else SolverLookup.get('ortools',model)
    for _ in range(limit+1):
        ok = solver.solve(time_limit=timeout)
        status = solver.status().exitstatus
        if status == ExitStatus.UNSATISFIABLE and not ok:
            return found
        if status == ExitStatus.UNKNOWN:
            raise TimeoutError('Enumeration incomplete')
        if not ok or status not in (ExitStatus.FEASIBLE,ExitStatus.OPTIMAL):
            raise RuntimeError(f'Unexpected status {status}')
        row = tuple(v.value() for v in variables)
        if any(x is None for x in row):
            raise RuntimeError('Missing projected value')
        row = tuple(map(int,row))
        if row in found:
            raise RuntimeError(f'Duplicate solution {row}')
        found.add(row)
        solver += cp.any([v != x for v,x in zip(variables,row)])
    raise RuntimeError('Enumeration exceeded domain cardinality')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--filter',default='')
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--random',type=int,default=20)
    p.add_argument('--timeout',type=int,default=10)
    p.add_argument('--dll',default=None)
    p.add_argument('--out',default='cpmpy_maxicp_semantics_results')
    args=p.parse_args()
    out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
    records=[]
    for name,factory in cases(args.seed,args.random):
        if args.filter.lower() not in name.lower(): continue
        r=dict(name=name,seed=args.seed,status='',reference_count=None,native_count=None,missing=[],extra=[],error='')
        try:
            ref=solutions(factory,False,args.timeout,args.dll)
            r['reference_count']=len(ref)
        except Exception as e:
            r.update(status='REFERENCE_ERROR',error=repr(e))
        else:
            try:
                actual=solutions(factory,True,args.timeout,args.dll)
                r.update(native_count=len(actual),missing=sorted(ref-actual),extra=sorted(actual-ref),status='PASS' if ref==actual else 'SOLUTION_SET_MISMATCH')
            except TimeoutError as e:
                r.update(status='INCONCLUSIVE',error=repr(e))
            except Exception as e:
                r.update(status='NATIVE_ERROR',error=repr(e))
        records.append(r)
        print(name,r['status'],r['reference_count'],r['native_count'],r['error'],flush=True)
        (out/'results.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
    if records:
        with (out/'results.csv').open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=list(records[0])); w.writeheader(); w.writerows(records)
    counts=Counter(r['status'] for r in records)
    print('RESULT:',dict(counts))
    return 0 if counts and set(counts)=={'PASS'} else 1

if __name__=='__main__':
    raise SystemExit(main())
