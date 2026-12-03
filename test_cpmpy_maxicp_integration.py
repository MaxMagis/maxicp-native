"""Differential CPMpy -> XCSP3 -> native MaxiCP integration tests.
Run from maxicp-native. No upstream source modifications required.
"""
import argparse
import csv
import json
import os
import subprocess
import time
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

import cpmpy as cp
from cpmpy.transformations.get_variables import get_variables
from cpmpy.tools.xcsp3.exporter import write_xcsp3, _identifier_map
from maxicp_xcsp3 import MaxiCPXCSP3

ROOT = Path(__file__).resolve().parent


def cases():
    # Factories isolate construction errors and keep models independent.
    def pair(fn, lo=0, hi=5):
        def build():
            x, y = cp.intvar(lo, hi, shape=2, name='v')
            return cp.Model(fn(x, y))
        return build

    def boolean(fn):
        def build():
            a, b = cp.boolvar(shape=2, name='b')
            return cp.Model(fn(a, b))
        return build

    def vector(fn, n=3, lo=0, hi=4):
        def build():
            return cp.Model(fn(cp.intvar(lo, hi, shape=n, name='a')))
        return build

    def opt(maximize=False, weighted=False):
        x, y = cp.intvar(-3, 5, shape=2, name='v')
        m = cp.Model(x+y >= 2, x+y <= 6, x < y)
        obj = 2*x-y if weighted else x+y
        (m.maximize if maximize else m.minimize)(obj)
        return m

    def element():
        i = cp.intvar(0, 2, name='i')
        return cp.Model(cp.Element([3, 5, 7], i) == 5)

    def schedule(cumulative):
        s = cp.intvar(0, 4, shape=3, name='s')
        e = cp.intvar(0, 6, shape=3, name='e')
        g = cp.Cumulative(s, [2]*3, e, [1]*3, 1) if cumulative else cp.NoOverlap(s, [2]*3, e)
        return cp.Model(g, e == s+2)

    def matrix():
        a = cp.intvar(0, 3, shape=(2, 2), name='matrix')
        return cp.Model(cp.AllDifferent(a.flatten()), a[0,0] == 1)

    def named(name):
        return lambda: cp.Model(cp.intvar(0, 3, name=name) == 2)

    return {
        'addition': pair(lambda x,y: [x+y==7,x<y]),
        'subtraction': pair(lambda x,y: x-y==2),
        'negative_domain': pair(lambda x,y: x+y==-3,-5,2),
        'multiplication': pair(lambda x,y: [x*y==6,x==2]),
        'division': pair(lambda x,y: [x//y==2,x==4],1,5),
        'modulo': pair(lambda x,y: [x%3==y,x==4]),
        'absolute': pair(lambda x,y: [abs(x)==y,x==-2],-3,3),
        'negation': pair(lambda x,y: [x==-y,x==2],-3,3),
        'equal': pair(lambda x,y: [x==y,x==2]),
        'not_equal': pair(lambda x,y: x!=y),
        'less_equal': pair(lambda x,y: [x<=y,x==3]),
        'greater_equal': pair(lambda x,y: [x>=y,y==3]),
        'greater': pair(lambda x,y: x>y),
        'unsat': pair(lambda x,y: [x==y,x!=y]),
        'bool_and': boolean(lambda a,b: a & b),
        'bool_or': boolean(lambda a,b: [a|b,~a]),
        'bool_not': boolean(lambda a,b: [~a,b]),
        'bool_xor': boolean(lambda a,b: [a^b,a]),
        'bool_implication': boolean(lambda a,b: [a.implies(b),a]),
        'bool_equivalence': boolean(lambda a,b: [a==b,a]),
        'bool_unsat': boolean(lambda a,b: [a,~a,b]),
        'all_different': vector(lambda a: cp.AllDifferent(a)),
        'all_different_unsat': vector(lambda a: cp.AllDifferent(a),3,0,1),
        'all_equal': vector(lambda a: [cp.AllEqual(a),a[0]==2]),
        'table': vector(lambda a: cp.Table(a, [[0,1,2],[2,1,0]])),
        'element': element,
        'circuit': vector(lambda a: cp.Circuit(a),4,0,3),
        'minimum': vector(lambda a: cp.min(a)==2),
        'maximum': vector(lambda a: cp.max(a)==2),
        'weighted_sum': vector(lambda a: 2*a[0]-a[1]+3*a[2]==5),
        'cumulative': lambda: schedule(True),
        'no_overlap': lambda: schedule(False),
        'minimize': opt,
        'maximize': lambda: opt(True),
        'weighted_minimize': lambda: opt(False,True),
        'weighted_maximize': lambda: opt(True,True),
        'optimization_unsat': lambda: cp.Model(False, minimize=cp.intvar(0,3,name='x')),
        'matrix': matrix,
        'special_name_space': named('with space'),
        'special_name_unicode': named('café'),
        'fixed_domain': lambda: cp.Model(cp.intvar(4,4,name='x')==4),
        'constant_true': lambda: cp.Model(True),
        'constant_false': lambda: cp.Model(False),
        'empty': lambda: cp.Model(),
    }


def reference(model, timeout):
    model.solve(solver='ortools', time_limit=timeout)
    status = model.status().exitstatus.name
    return {'status': status, 'objective': model.objective_value() if model.objective_ is not None and status in ('FEASIBLE','OPTIMAL') else None}


def validate(model, result, xml):
    status = result.get('status')
    if status not in ('SAT','OPTIMAL','UNSAT','UNKNOWN'):
        return 'INVALID_RESULT', repr(status)
    sol = result.get('solution')
    if status in ('UNSAT','UNKNOWN'):
        return (None, '') if sol is None else ('INVALID_RESULT','Unexpected assignment')
    if not isinstance(sol, dict):
        return 'INVALID_RESULT','Missing assignment'
    # Match the exporter's exact traversal and identity-based naming.
    expressions = list(model.constraints)
    if model.has_objective() and model.objective_ is not None:
        expressions.append(model.objective_)
    variables = list(get_variables(expressions))
    names = _identifier_map(variables)
    declared = [v.get('id') for v in ET.parse(xml).findall('./variables/var')]
    expected = [names[id(v)] for v in variables]
    # Original variables precede any decomposition auxiliaries.
    if declared[:len(expected)] != expected or len(set(declared)) != len(declared):
        return 'VARIABLE_MAPPING_ERROR', f'Exporter mapping mismatch: expected {expected!r}, declared {declared!r}'
    for v in variables:
        identifier = names[id(v)]
        if identifier not in sol:
            return 'VARIABLE_MAPPING_ERROR', f'Missing {identifier!r} for {v.name!r}'
        val = sol[identifier]
        if type(val) is not int or not v.lb <= val <= v.ub:
            return 'INVALID_SOLUTION',f'Invalid domain value {v.name}={val!r}'
        v._value = bool(val) if v.is_bool() else val
    for c in model.constraints:
        value = c.value() if hasattr(c,'value') else c
        if value is None or not bool(value):
            return 'INVALID_SOLUTION',f'Constraint not satisfied: {c} (value={value})'
    if model.objective_ is not None:
        obj = model.objective_.value() if hasattr(model.objective_,'value') else model.objective_
        if obj is None or obj != result.get('objective'):
            return 'OBJECTIVE_MISMATCH',f'Assignment objective {obj}, native {result.get("objective")}'
    elif result.get('objective') is not None:
        return 'INVALID_RESULT','Unexpected objective'
    return None,''


def jvm(xml, timeout):
    cpfile = ROOT/'target/classpath.txt'
    if not cpfile.exists() or not (ROOT/'target/classes/thesis/nativeapi/CompareJVM.class').exists():
        return 'NOT_RUN','JVM runner or classpath missing'
    try:
        p = subprocess.run(['java','-cp',str(ROOT/'target/classes')+os.pathsep+cpfile.read_text(encoding='utf-8').strip(),'thesis.nativeapi.CompareJVM',str(xml.resolve())],cwd=ROOT,capture_output=True,text=True,errors='replace',timeout=timeout+20)
        out = p.stdout+'\n'+p.stderr
        status = 'ERROR' if p.returncode else 'VALID' if 'solution validated by XCSP3 checker' in out else 'UNSAT' if 'blackbox status: UNSAT' in out else 'UNKNOWN'
        return status,out[-6000:]
    except subprocess.TimeoutExpired:
        return 'TIMEOUT','JVM subprocess timed out'
    except OSError as e:
        return 'NOT_RUN',str(e)


def run_case(name, factory, solver, args, xml):
    row = dict(name=name, classification='', reference_status='', reference_objective=None, native_status='', native_objective=None, solution=None, jvm_status='NOT_RUN', jvm_details='', details='', reference_seconds=None, export_seconds=None, native_seconds=None)
    def finish(label, detail=''):
        row.update(classification=label,details=detail)
        return row
    try:
        model = factory()
        refmodel = factory()
    except Exception as e:
        return finish('MODEL_ERROR',repr(e))
    try:
        start=time.perf_counter(); ref=reference(refmodel,args.timeout); row['reference_seconds']=time.perf_counter()-start
        row.update(reference_status=ref['status'],reference_objective=ref['objective'])
    except Exception as e:
        return finish('REFERENCE_ERROR',repr(e))
    try:
        start=time.perf_counter(); write_xcsp3(model,str(xml)); row['export_seconds']=time.perf_counter()-start
    except Exception as e:
        return finish('EXPORTER_ERROR',repr(e))
    try:
        start=time.perf_counter(); result=solver.solve(xml,time_limit=args.timeout); row['native_seconds']=time.perf_counter()-start
        row.update(native_status=result.get('status'),native_objective=result.get('objective'),solution=result.get('solution'))
    except Exception as e:
        row['native_status']='ERROR'
        finish('NATIVE_ERROR',repr(e))
    else:
        try:
            error,detail=validate(model,result,xml)
        except Exception as e:
            error,detail='VALIDATION_ERROR',repr(e)
        s,r=result.get('status'),ref['status']
        if error: finish(error,detail)
        elif s=='UNKNOWN' or r not in ('FEASIBLE','OPTIMAL','UNSATISFIABLE'): finish('INCONCLUSIVE','Unknown or unproven reference result')
        elif (s=='UNSAT') != (r=='UNSATISFIABLE'): finish('STATUS_MISMATCH','Solvers disagree on satisfiability')
        elif s=='UNSAT': finish('PASS')
        elif model.objective_ is not None:
            if s!='OPTIMAL' or r!='OPTIMAL': finish('INCONCLUSIVE','Both solvers must prove optimality')
            elif result['objective']!=ref['objective']: finish('OBJECTIVE_MISMATCH','Proven objectives differ')
            else: finish('PASS')
        else: finish('PASS')
    if args.jvm=='all' or (args.jvm=='failures' and row['classification']!='PASS'):
        js,jd=jvm(xml,args.timeout); row.update(jvm_status=js,jvm_details=jd)
        if row['classification']=='NATIVE_ERROR':
            expected='UNSAT' if ref['status']=='UNSATISFIABLE' else 'VALID' if ref['status'] in ('FEASIBLE','OPTIMAL') else None
            if js==expected: row['classification']='NATIVE_REGRESSION_CANDIDATE'
            elif js=='ERROR': row['classification']='JVM_AND_NATIVE_ERROR_REVIEW'
    return row


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dll',type=Path,default=ROOT/'native_xcsp3_final/maxicp_xcsp3.dll')
    p.add_argument('--timeout',type=int,default=10)
    p.add_argument('--jvm',choices=['none','failures','all'],default='failures')
    p.add_argument('--filter',default='')
    p.add_argument('--out',type=Path,default=ROOT/'cpmpy_maxicp_integration_results')
    args=p.parse_args()
    if args.timeout<=0: p.error('--timeout must be positive')
    selected={n:f for n,f in cases().items() if args.filter.lower() in n.lower()}
    if not selected: p.error('No matching cases')
    out=args.out.resolve(); instances=out/'instances'; instances.mkdir(parents=True,exist_ok=True)
    solver=MaxiCPXCSP3(dll_path=args.dll.resolve())
    rows=[]
    for i,(name,factory) in enumerate(selected.items(),1):
        row=run_case(name,factory,solver,args,instances/(name+'.xml')); rows.append(row)
        print(f'[{i:02}/{len(selected)}] {name:28} {row["classification"]} {row["details"][:180]}',flush=True)
        # Save after each case so completed results survive interruption.
        (out/'results.json').write_text(json.dumps(rows,indent=2,default=str),encoding='utf-8')
        with (out/'results.csv').open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print('\nRESULT:',dict(Counter(r['classification'] for r in rows)))
    print('Reports:',out)
    return 0 if all(r['classification']=='PASS' for r in rows) else 1


if __name__=='__main__':
    raise SystemExit(main())
