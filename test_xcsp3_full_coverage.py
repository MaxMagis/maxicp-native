"""XCSP3 feature-matrix test runner for the MaxiCP Python/native bridge.

Requires maxicp_xcsp3.py and the native DLL. Previous basic and extended
regression cases are embedded; no other test scripts are needed.

This is a broad, finite functional test matrix, NOT exhaustive XCSP3 coverage.
It never modifies upstream MaxiCP.
"""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from dataclasses import dataclass
from xml.etree import ElementTree as ET

from maxicp_xcsp3 import MaxiCPXCSP3


# Embedded historical regression cases: this file is self-contained apart from
# the MaxiCPXCSP3 Python wrapper and the compiled DLL.
def load_basic_cases():
    @dataclass(frozen=True)
    class Case:
        name: str
        variables: str
        constraints: str
        objectives: str = ""
        expected_status: str = "SAT"
        expected_objective: int | None = None
        check: object = None


    def v(*names, domain="0..10"):
        return "\n".join(f'<var id="{n}">{domain}</var>' for n in names)


    def check_values(**expected):
        return lambda sol: all(sol.get(k) == val for k, val in expected.items())


    def check_all_different(sol):
        return len({sol["x"], sol["y"], sol["z"]}) == 3


    def check_sum(sol):
        return sol["x"] + sol["y"] == 7


    def check_max(sol):
        return sol["x"] + sol["y"] == 12 and sol["x"] < sol["y"]


    def check_order(sol):
        return sol["x"] < sol["y"] < sol["z"]


    def check_table(sol):
        return (sol["x"], sol["y"]) in {(1, 2), (2, 3)}


    def check_element(sol):
        return [3, 5, 7][sol["i"]] == 5


    def check_circuit(sol):
        a = [sol[f"x{i}"] for i in range(3)]
        return sorted(a) == [0, 1, 2] and all(a[i] != i for i in range(3))


    CASES = [
        Case("intension_arithmetic", v("x", "y"),
             '<intension>eq(add(x,y),7)</intension>', check=check_sum),
        Case("intension_boolean", v("x", "y"),
             '<intension>and(lt(x,y),ge(y,3))</intension>',
             check=lambda s: s["x"] < s["y"] and s["y"] >= 3),
        Case("intension_unsat", v("x", domain="0..1"),
             '<intension>eq(x,2)</intension>', expected_status="UNSAT"),
        Case("explicit_domain", '<var id="x">1 3 5</var>',
             '<intension>eq(x,3)</intension>', check=check_values(x=3)),
        Case("all_different", v("x", "y", "z", domain="1..3"),
             '<allDifferent><list>x y z</list></allDifferent>', check=check_all_different),
        Case("sum", v("x", "y"),
             '<sum><list>x y</list><condition>(eq,7)</condition></sum>', check=check_sum),
        Case("sum_coefficients", v("x", "y"),
             '<sum><list>x y</list><coeffs>2 3</coeffs><condition>(eq,7)</condition></sum>',
             check=lambda s: 2*s["x"] + 3*s["y"] == 7),
        Case("extension_support", v("x", "y", domain="1..3"),
             '<extension><list>x y</list><supports>(1,2)(2,3)</supports></extension>', check=check_table),
        Case("extension_conflict", v("x", "y", domain="1..2"),
             '<extension><list>x y</list><conflicts>(1,1)(2,2)</conflicts></extension>',
             check=lambda s: s["x"] != s["y"]),
        Case("minimum", v("x", "y"),
             '<minimum><list>x y</list><condition>(eq,2)</condition></minimum>',
             check=lambda s: min(s["x"], s["y"]) == 2),
        Case("maximum", v("x", "y"),
             '<maximum><list>x y</list><condition>(eq,8)</condition></maximum>',
             check=lambda s: max(s["x"], s["y"]) == 8),
        Case("ordered", v("x", "y", "z"),
             '<ordered><list>x y z</list><operator>lt</operator></ordered>', check=check_order),
        Case("element", '<var id="i">0..2</var>',
             '<element><list>3 5 7</list><index>i</index><value>5</value></element>',
             check=check_element),
        Case("cumulative", '<var id="s0">0..3</var>\n<var id="s1">0..3</var>',
             '<cumulative><origins>s0 s1</origins><lengths>2 2</lengths>'
             '<heights>1 1</heights><condition>(le,1)</condition></cumulative>',
             check=lambda s: abs(s["s0"]-s["s1"]) >= 2),
        Case("no_overlap", '<var id="s0">0..3</var>\n<var id="s1">0..3</var>',
             '<noOverlap><origins>s0 s1</origins><lengths>2 2</lengths></noOverlap>',
             check=lambda s: abs(s["s0"]-s["s1"]) >= 2),
        Case("circuit", v("x0", "x1", "x2", domain="0..2"),
             '<circuit><list>x0 x1 x2</list></circuit>', check=check_circuit),
        Case("minimize_expression", v("x", "y"),
             '<intension>ge(add(x,y),7)</intension>\n<intension>lt(x,y)</intension>',
             '<minimize>add(x,y)</minimize>', "OPTIMAL", 7,
             lambda s: s["x"] + s["y"] == 7 and s["x"] < s["y"]),
        Case("maximize_expression", v("x", "y"),
             '<intension>le(add(x,y),12)</intension>\n<intension>lt(x,y)</intension>',
             '<maximize>add(x,y)</maximize>', "OPTIMAL", 12, check_max),
        Case("minimize_variable", v("x"), "", '<minimize>x</minimize>', "OPTIMAL", 0,
             check_values(x=0)),
        Case("maximize_variable", v("x"), "", '<maximize>x</maximize>', "OPTIMAL", 10,
             check_values(x=10)),
        Case("objective_sum", v("x", "y"),
             '<intension>ge(add(x,y),7)</intension>',
             '<minimize type="sum"><list>x y</list></minimize>', "OPTIMAL", 7, check_sum),
    ]


    return CASES


def load_extended_cases():
    @dataclass(frozen=True)
    class Case:
        name: str
        variables: dict
        constraints: str
        expected: dict
        objective: str = ""
        optimum: int | None = None


    def var_xml(variables):
        return "\n".join(f'<var id="{name}">{domain}</var>' for name, domain in variables.items())


    def fixed(**values):
        return "\n".join(f"<intension>eq({name},{value})</intension>" for name, value in values.items())


    def case(name, variables, constraints, expected, objective="", optimum=None):
        return Case(name, variables, constraints, expected, objective, optimum)


    CASES = [
        case("boolean_and", {"x":"0..2", "y":"0..3"},
             "<intension>and(eq(x,1),eq(y,2))</intension>", {"x":1,"y":2}),
        case("boolean_or", {"x":"0..2", "y":"0..2"},
             "<intension>or(eq(x,1),eq(y,2))</intension>" + fixed(x=0), {"x":0,"y":2}),
        case("boolean_not", {"x":"0..1"},
             "<intension>not(eq(x,0))</intension>", {"x":1}),
        case("boolean_imp", {"x":"0..1", "y":"0..1"},
             "<intension>imp(eq(x,1),eq(y,1))</intension>" + fixed(x=1), {"x":1,"y":1}),
        case("boolean_iff", {"x":"0..1", "y":"0..1"},
             "<intension>iff(eq(x,1),eq(y,1))</intension>" + fixed(x=1), {"x":1,"y":1}),
        case("arithmetic_mul", {"x":"0..4", "y":"0..4"},
             "<intension>eq(mul(x,y),6)</intension>" + fixed(x=2), {"x":2,"y":3}),
        case("arithmetic_div", {"x":"0..6", "y":"1..3"},
             "<intension>eq(div(x,y),3)</intension>" + fixed(x=6), {"x":6,"y":2}),
        case("arithmetic_dist", {"x":"0..5", "y":"0..5"},
             "<intension>eq(dist(x,y),3)</intension>" + fixed(x=1), {"x":1,"y":4}),
        case("arithmetic_neg", {"x":"-3..3", "y":"-3..3"},
             "<intension>eq(neg(x),y)</intension>" + fixed(x=2), {"x":2,"y":-2}),
        case("extension_starred", {"x":"0..2", "y":"0..2"},
             "<extension><list>x y</list><supports>(1,*)(2,0)</supports></extension>" + fixed(x=1,y=2), {"x":1,"y":2}),
        case("instantiation", {"x":"0..3", "y":"0..3"},
             "<instantiation><list>x y</list><values>2 3</values></instantiation>", {"x":2,"y":3}),
        case("ordered_strict", {"x":"0..3", "y":"0..3", "z":"0..3"},
             "<ordered><list>x y z</list><operator>lt</operator></ordered>" + fixed(x=0,z=2), {"x":0,"y":1,"z":2}),
        case("sum_condition_var", {"x":"0..3", "y":"0..3", "z":"0..6"},
             "<sum><list>x y</list><condition>(eq,z)</condition></sum>" + fixed(x=1,y=2), {"x":1,"y":2,"z":3}),
        case("objective_weighted_sum", {"x":"0..3", "y":"0..3"},
             "<intension>ge(add(x,y),3)</intension>", {"x":3,"y":0},
             '<minimize type="sum"><list>x y</list><coeffs>1 2</coeffs></minimize>', 3),
        case("objective_maximum", {"x":"0..3", "y":"0..3"},
             "<intension>eq(add(x,y),3)</intension>", {},
             '<minimize type="maximum"><list>x y</list></minimize>', 2),
        case("objective_minimum", {"x":"0..3", "y":"0..3"},
             "<intension>eq(add(x,y),3)</intension>", {},
             '<maximize type="minimum"><list>x y</list></maximize>', 1),
    ]


    return CASES


@dataclass(frozen=True)
class Test:
    name: str
    feature: str
    variables: str
    constraints: str
    objectives: str = ""
    expected_status: str = "SAT"
    objective: int | None = None
    check: object = None
    known_limitation: bool = False
    note: str = ""


def v(**domains):
    return "\n".join(f'<var id="{key}">{value}</var>' for key, value in domains.items())


def fx(**values):
    return "".join(f'<intension>eq({k},{val})</intension>' for k, val in values.items())


def add(name, feature, domains, constraints, *, expected=None, objectives="", optimum=None,
        status=None, known=False, note="", check=None):
    if check is None and expected is not None:
        check = lambda s, expected=expected: all(int(s.get(k, 10**20)) == val for k, val in expected.items())
    return Test(name, feature, v(**domains), constraints, objectives,
                status or ("OPTIMAL" if objectives else "SAT"), optimum, check, known, note)


def from_basic(c):
    return Test("base__" + c.name, c.name.split("_")[0], c.variables,
                c.constraints, c.objectives, c.expected_status, c.expected_objective,
                c.check, c.name in {"cumulative", "no_overlap"},
                "Known ConcreteCPModel limitation" if c.name in {"cumulative", "no_overlap"} else "")


def from_extended(c):
    return Test("extended__" + c.name, c.name.split("_")[0],
                v(**c.variables), c.constraints, c.objective,
                "OPTIMAL" if c.objective else "SAT", c.optimum,
                lambda s, expected=c.expected: all(int(s.get(k, 10**20)) == val for k, val in expected.items()),
                c.name in {"arithmetic_mul", "arithmetic_div", "arithmetic_neg"},
                "Known parser primitive callback limitation" if c.name in {"arithmetic_mul", "arithmetic_div", "arithmetic_neg"} else "")


CASES = [from_basic(c) for c in load_basic_cases()] + [from_extended(c) for c in load_extended_cases()]

# Each SAT test checks a property or a forced solution; each UNSAT test checks status.
CASES += [
    add("domain_negative", "domains", {"x":"-5..-1"}, fx(x=-3), expected={"x":-3}),
    add("domain_singleton", "domains", {"x":"4..4"}, "", expected={"x":4}),
    add("domain_sparse", "domains", {"x":"-3 0 7"}, fx(x=7), expected={"x":7}),
    add("domain_unsat", "domains", {"x":"1..2"}, fx(x=3), status="UNSAT"),
    add("domain_two_variables_unsat", "domains", {"x":"0..1", "y":"0..1"}, fx(x=0,y=0)+"<intension>ne(x,y)</intension>", status="UNSAT"),
    add("intension_ne", "intension", {"x":"0..2","y":"0..2"}, fx(x=1)+"<intension>ne(x,y)</intension>", check=lambda s:s["x"]==1 and s["y"]!=1),
    add("intension_lt", "intension", {"x":"0..3","y":"0..3"}, fx(x=1)+"<intension>lt(x,y)</intension>", check=lambda s:s["x"]==1 and s["y"]>1),
    add("intension_le", "intension", {"x":"0..3","y":"0..3"}, fx(x=2)+"<intension>le(x,y)</intension>", check=lambda s:s["x"]==2 and s["y"]>=2),
    add("intension_gt", "intension", {"x":"0..3","y":"0..3"}, fx(x=2)+"<intension>gt(x,y)</intension>", check=lambda s:s["x"]==2 and s["y"]<2),
    add("intension_ge", "intension", {"x":"0..3","y":"0..3"}, fx(x=2)+"<intension>ge(x,y)</intension>", check=lambda s:s["x"]==2 and s["y"]<=2),
    add("intension_sub", "intension", {"x":"0..5","y":"0..5"}, fx(x=5)+"<intension>eq(sub(x,y),2)</intension>", expected={"x":5,"y":3}),
    add("intension_nested_add", "intension", {"x":"0..5","y":"0..5","z":"0..5"}, fx(x=1,y=2)+"<intension>eq(add(add(x,y),z),5)</intension>", expected={"x":1,"y":2,"z":2}),
    add("intension_or_false_branch", "intension", {"x":"0..2","y":"0..2"}, fx(x=0)+"<intension>or(eq(x,1),eq(y,2))</intension>", expected={"x":0,"y":2}),
    add("intension_imp_false_antecedent", "intension", {"x":"0..1","y":"0..1"}, fx(x=0,y=0)+"<intension>imp(eq(x,1),eq(y,1))</intension>", expected={"x":0,"y":0}),
    add("intension_iff_false", "intension", {"x":"0..1","y":"0..1"}, fx(x=0)+"<intension>iff(eq(x,1),eq(y,1))</intension>", expected={"x":0,"y":0}),
    add("intension_not_unsat", "intension", {"x":"0..1"}, fx(x=1)+"<intension>not(eq(x,1))</intension>", status="UNSAT"),
    add("intension_mod", "intension", {"x":"0..8","y":"0..3"}, fx(x=7)+"<intension>eq(mod(x,3),y)</intension>", expected={"x":7,"y":1}, known=True, note="MOD explicitly unimplemented in intension builder"),
    add("intension_mul_nested", "intension", {"x":"0..4","y":"0..4"}, fx(x=2)+"<intension>eq(add(mul(x,y),1),7)</intension>", expected={"x":2,"y":3}),
    add("intension_div_nested", "intension", {"x":"0..6","y":"1..3"}, fx(x=6)+"<intension>eq(add(div(x,y),1),4)</intension>", expected={"x":6,"y":2}),
    add("intension_neg_nested", "intension", {"x":"-3..3","y":"-3..3"}, fx(x=2)+"<intension>eq(add(neg(x),1),add(y,1))</intension>", expected={"x":2,"y":-2}),
    add("allDifferent_unsat", "allDifferent", {"x":"1..2","y":"1..2","z":"1..2"}, "<allDifferent><list>x y z</list></allDifferent>", status="UNSAT"),
    add("allDifferent_sparse", "allDifferent", {"x":"1 3 5","y":"1 3 5","z":"1 3 5"}, "<allDifferent><list>x y z</list></allDifferent>", check=lambda s:len({s['x'],s['y'],s['z']})==3),
    add("allDifferent_fixed_unsat", "allDifferent", {"x":"0..2","y":"0..2"}, fx(x=1,y=1)+"<allDifferent><list>x y</list></allDifferent>", status="UNSAT"),
    add("extension_unary_support", "extension", {"x":"0..4"}, "<extension><list>x</list><supports>1 3</supports></extension>", check=lambda s:s['x'] in (1,3)),
    add("extension_unary_conflict", "extension", {"x":"0..3"}, fx(x=2)+"<extension><list>x</list><conflicts>0 1 3</conflicts></extension>", expected={"x":2}),
    add("extension_support_unsat", "extension", {"x":"0..2","y":"0..2"}, fx(x=0,y=0)+"<extension><list>x y</list><supports>(1,1)(2,2)</supports></extension>", status="UNSAT"),
    add("extension_conflict_unsat", "extension", {"x":"0..2","y":"0..2"}, fx(x=1,y=1)+"<extension><list>x y</list><conflicts>(1,1)</conflicts></extension>", status="UNSAT"),
    add("extension_starred_negative", "extension", {"x":"0..2","y":"0..2"}, fx(x=1,y=2)+"<extension><list>x y</list><conflicts>(1,*)</conflicts></extension>", status="UNSAT"),
    add("sum_ge", "sum", {"x":"0..5","y":"0..5"}, fx(x=2)+"<sum><list>x y</list><condition>(ge,6)</condition></sum>", check=lambda s:s['x']==2 and s['x']+s['y']>=6),
    add("sum_le", "sum", {"x":"0..5","y":"0..5"}, fx(x=2)+"<sum><list>x y</list><condition>(le,3)</condition></sum>", check=lambda s:s['x']==2 and s['x']+s['y']<=3),
    add("sum_ne", "sum", {"x":"0..5","y":"0..5"}, fx(x=2)+"<sum><list>x y</list><condition>(ne,4)</condition></sum>", check=lambda s:s['x']==2 and s['x']+s['y']!=4),
    add("sum_negative_coefficients", "sum", {"x":"0..5","y":"0..5"}, fx(x=3)+"<sum><list>x y</list><coeffs>2 -1</coeffs><condition>(eq,4)</condition></sum>", expected={"x":3,"y":2}),
    add("sum_unsat", "sum", {"x":"0..1","y":"0..1"}, "<sum><list>x y</list><condition>(ge,3)</condition></sum>", status="UNSAT"),
    add("minimum_ge", "minimum", {"x":"0..5","y":"0..5"}, fx(x=2)+"<minimum><list>x y</list><condition>(ge,2)</condition></minimum>", check=lambda s:s['x']==2 and min(s['x'],s['y'])>=2),
    add("maximum_le", "maximum", {"x":"0..5","y":"0..5"}, fx(x=2)+"<maximum><list>x y</list><condition>(le,3)</condition></maximum>", check=lambda s:s['x']==2 and max(s['x'],s['y'])<=3),
    add("ordered_le", "ordered", {"x":"0..3","y":"0..3","z":"0..3"}, fx(x=2,z=2)+"<ordered><list>x y z</list><operator>le</operator></ordered>", expected={"x":2,"y":2,"z":2}),
    add("ordered_ge", "ordered", {"x":"0..3","y":"0..3","z":"0..3"}, fx(x=2,z=0)+"<ordered><list>x y z</list><operator>ge</operator></ordered>", check=lambda s:s['x']==2 and s['z']==0 and s['x']>=s['y']>=s['z']),
    add("ordered_gt", "ordered", {"x":"0..3","y":"0..3","z":"0..3"}, fx(x=3,z=1)+"<ordered><list>x y z</list><operator>gt</operator></ordered>", expected={"x":3,"y":2,"z":1}),
    add("ordered_lt_unsat", "ordered", {"x":"0..1","y":"0..1","z":"0..1"}, "<ordered><list>x y z</list><operator>lt</operator></ordered>", status="UNSAT"),
    add("element_var_list", "element", {"i":"0..2","a":"3..3","b":"5..5","c":"7..7","z":"5..5"}, "<element><list>a b c</list><index>i</index><value>z</value></element>", expected={"i":1,"z":5}),
    add("element_int_list", "element", {"i":"0..2","z":"5..5"}, "<element><list>3 5 7</list><index>i</index><value>z</value></element>", expected={"i":1,"z":5}),
    add("element_no_index", "element", {"a":"1..1","b":"2..2","c":"3..3"}, "<element><list>a b c</list><value>2</value></element>", expected={"a":1,"b":2,"c":3}),
    add("element_unsat", "element", {"i":"0..2"}, "<element><list>3 5 7</list><index>i</index><value>4</value></element>", status="UNSAT"),
    add("circuit_unsat", "circuit", {"x0":"0..0","x1":"1..1","x2":"2..2"}, "<circuit><list>x0 x1 x2</list></circuit>", status="UNSAT"),
    add("instantiation_unsat", "instantiation", {"x":"0..1","y":"0..1"}, "<instantiation><list>x y</list><values>1 1</values></instantiation><intension>ne(x,y)</intension>", status="UNSAT"),
    add("objective_minimize_negative", "objective", {"x":"-4..3"}, "", objectives="<minimize>x</minimize>", optimum=-4, expected={"x":-4}),
    add("objective_maximize_negative", "objective", {"x":"-4..3"}, "", objectives="<maximize>x</maximize>", optimum=3, expected={"x":3}),
    add("objective_weighted_negative", "objective", {"x":"0..3","y":"0..3"}, "<intension>eq(add(x,y),3)</intension>", objectives='<minimize type="sum"><list>x y</list><coeffs>-1 2</coeffs></minimize>', optimum=-3, expected={"x":3,"y":0}),
    add("objective_maximize_sum", "objective", {"x":"0..3","y":"0..3"}, "<intension>le(add(x,y),4)</intension>", objectives='<maximize type="sum"><list>x y</list></maximize>', optimum=4, check=lambda s:s['x']+s['y']==4),
    add("objective_unsat", "objective", {"x":"0..1"}, "<intension>eq(x,2)</intension>", objectives="<minimize>x</minimize>", status="UNSAT"),
    # Explicitly unimplemented XCSP3 callbacks in the inspected MaxiCP version.
    add("unsupported_allEqual", "allEqual", {"x":"0..2","y":"0..2"}, "<allEqual><list>x y</list></allEqual>", known=True),
    add("unsupported_notAllEqual", "notAllEqual", {"x":"0..2","y":"0..2"}, "<notAllEqual><list>x y</list></notAllEqual>", known=True),
    add("unsupported_count", "count", {"x":"0..2","y":"0..2"}, "<count><list>x y</list><values>1</values><condition>(eq,1)</condition></count>", known=True),
    add("unsupported_atLeast", "atLeast", {"x":"0..2","y":"0..2"}, "<atLeast><list>x y</list><value>1</value><k>1</k></atLeast>", known=True),
    add("unsupported_atMost", "atMost", {"x":"0..2","y":"0..2"}, "<atMost><list>x y</list><value>1</value><k>1</k></atMost>", known=True),
    add("unsupported_exactly", "exactly", {"x":"0..2","y":"0..2"}, "<exactly><list>x y</list><value>1</value><k>1</k></exactly>", known=True),
    add("unsupported_nValues", "nValues", {"x":"0..2","y":"0..2"}, "<nValues><list>x y</list><condition>(eq,2)</condition></nValues>", known=True),
    add("unsupported_cardinality", "cardinality", {"x":"0..2","y":"0..2"}, "<cardinality><list>x y</list><values>0 1</values><occurs>1 1</occurs></cardinality>", known=True),
    add("unsupported_lex", "lex", {"x":"0..2","y":"0..2","z":"0..2","w":"0..2"}, "<lex><list>x y</list><list>z w</list><operator>le</operator></lex>", known=True),
    add("unsupported_channel", "channel", {"x":"0..1","y":"0..1"}, "<channel><list>x y</list></channel>", known=True),
    add("unsupported_regular", "regular", {"x":"0..1","y":"0..1"}, "<regular><list>x y</list><transitions>(q0,0,q0)(q0,1,q0)</transitions><start>q0</start><final>q0</final></regular>", known=True),
    add("unsupported_noOverlap_variable_lengths", "noOverlap", {"s0":"0..3","s1":"0..3","l0":"1..2","l1":"1..2"}, "<noOverlap><origins>s0 s1</origins><lengths>l0 l1</lengths></noOverlap>", known=True),
    add("unsupported_cumulative_variable_lengths", "cumulative", {"s0":"0..3","s1":"0..3","l0":"1..2","l1":"1..2"}, "<cumulative><origins>s0 s1</origins><lengths>l0 l1</lengths><heights>1 1</heights><condition>(le,1)</condition></cumulative>", known=True),
]


def make_xml(c):
    root = ET.Element('instance', {'format':'XCSP3', 'type':'COP' if c.objectives else 'CSP'})
    vs = ET.SubElement(root, 'variables')
    for node in ET.fromstring('<root>' + c.variables + '</root>'):
        vs.append(node)
    ctr = ET.SubElement(root, 'constraints')
    for node in ET.fromstring('<root>' + c.constraints + '</root>'):
        ctr.append(node)
    if c.objectives:
        obj = ET.SubElement(root, 'objectives')
        for node in ET.fromstring('<root>' + c.objectives + '</root>'):
            obj.append(node)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='unicode', xml_declaration=True)


def validate(c, result):
    if not isinstance(result, dict):
        return f'non-dict result: {result!r}'
    status = result.get('status')
    if status != c.expected_status:
        return f'status expected {c.expected_status}, got {status!r}'
    sol = result.get('solution')
    if status == 'UNSAT':
        return None if sol is None else f'UNSAT has solution {sol!r}'
    if not isinstance(sol, dict):
        return f'missing solution: {sol!r}'
    if c.objective is not None and result.get('objective') != c.objective:
        return f'objective expected {c.objective}, got {result.get("objective")!r}'
    if c.check is not None:
        try:
            if not c.check(sol):
                return f'invalid solution: {sol!r}'
        except Exception as exc:
            return f'validation error {type(exc).__name__}: {exc}; solution={sol!r}'
    return None


def jvm_run(path, timeout):
    cp_file = Path('target/classpath.txt')
    if not cp_file.exists():
        return 'NOT_RUN', 'target/classpath.txt missing'
    cp = 'target/classes' + os.pathsep + cp_file.read_text(encoding='utf-8').strip()
    cmd = ['java', '-cp', cp, 'thesis.nativeapi.CompareJVM', str(path)]
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, errors='replace', timeout=timeout+20)
        out = p.stdout
        if p.returncode != 0:
            return 'ERROR', out[-3000:]
        if 'solution validated by XCSP3 checker' in out:
            return 'VALID', out[-3000:]
        if 'blackbox status: UNSAT' in out:
            return 'UNSAT', out[-3000:]
        return 'UNKNOWN', out[-3000:]
    except subprocess.TimeoutExpired:
        return 'TIMEOUT', f'JVM exceeded {timeout+20}s'
    except Exception as exc:
        return 'NOT_RUN', str(exc)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dll', default='native_xcsp3_final/maxicp_xcsp3.dll')
    p.add_argument('--timeout', type=int, default=10)
    p.add_argument('--filter', default='', help='substring in case name or feature')
    p.add_argument('--jvm', choices=['none','failures','all'], default='failures',
                   help='compare with CompareJVM for failures or all cases')
    p.add_argument('--out', default='xcsp3_full_coverage_results')
    args = p.parse_args()
    selected = [c for c in CASES if args.filter.lower() in (c.name+' '+c.feature).lower()]
    if not selected:
        p.error('No cases match filter')
    out = Path(args.out)
    xml_dir = out/'instances'
    xml_dir.mkdir(parents=True, exist_ok=True)
    solver = MaxiCPXCSP3(dll_path=args.dll)
    rows = []
    for i, c in enumerate(selected, 1):
        path = xml_dir / (c.name + '.xml')
        try:
            path.write_text(make_xml(c), encoding='utf-8')
        except Exception as exc:
            print(f'INVALID_XML {c.name}: {exc}', flush=True)
            rows.append(dict(name=c.name, feature=c.feature, native='INVALID_XML', jvm='NOT_RUN',
                             classification='TEST_ERROR', details=str(exc), expected=c.expected_status,
                             known_limitation=c.known_limitation, seconds=0))
            continue
        start = time.perf_counter()
        native_status = 'PASS'
        detail = ''
        try:
            result = solver.solve(path, time_limit=args.timeout)
            detail = validate(c, result) or ''
            if detail:
                native_status = 'FAIL'
        except Exception as exc:
            native_status = 'ERROR'
            detail = f'{type(exc).__name__}: {exc}'
        elapsed = round(time.perf_counter()-start, 3)
        jvm_status = 'NOT_RUN'
        jvm_detail = ''
        if args.jvm == 'all' or (args.jvm == 'failures' and native_status != 'PASS'):
            jvm_status, jvm_detail = jvm_run(path, args.timeout)
        if native_status == 'PASS':
            classification = 'PASS'
        elif jvm_status in ('VALID', 'UNSAT'):
            # JVM checker validates SAT solutions, but a JVM UNSAT result must match expectation.
            jvm_expected = 'VALID' if c.expected_status != 'UNSAT' else 'UNSAT'
            classification = 'NATIVE_REGRESSION' if jvm_status == jvm_expected else 'TEST_OR_JVM_MISMATCH'
        elif jvm_status == 'ERROR':
            classification = 'MAXICP_JVM_LIMITATION' if c.known_limitation else 'JVM_AND_NATIVE_ERROR_REVIEW'
        elif jvm_status == 'TIMEOUT':
            classification = 'INCONCLUSIVE_TIMEOUT'
        else:
            classification = 'UNCONFIRMED_FAILURE'
        rows.append(dict(name=c.name, feature=c.feature, native=native_status, jvm=jvm_status,
                         classification=classification, details=detail, jvm_details=jvm_detail,
                         expected=c.expected_status, known_limitation=c.known_limitation,
                         note=c.note, seconds=elapsed))
        print(f'[{i:03d}/{len(selected):03d}] {native_status:<5} {c.name:<43} '
              f'JVM={jvm_status:<8} {classification} {detail[:140]}', flush=True)
    csv_path = out/'results.csv'
    with csv_path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=['name','feature','native','jvm','classification',
                                               'expected','known_limitation','note','seconds','details','jvm_details'])
        writer.writeheader()
        writer.writerows(rows)
    (out/'results.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    from collections import Counter
    counts = Counter(row['classification'] for row in rows)
    print('\nRESULT:', sum(r['native']=='PASS' for r in rows), '/', len(rows), 'native tests passed')
    for key, value in sorted(counts.items()):
        print(f'  {key}: {value}')
    print('CSV:', csv_path)
    print('JSON:', out/'results.json')
    print('XML:', xml_dir)
    print('NOTE: passing tests do not imply exhaustive coverage; review any JVM/native mismatches.')
    return 0 if all(r['native']=='PASS' or r['classification']=='MAXICP_JVM_LIMITATION' for r in rows) else 1


if __name__ == '__main__':
    sys.exit(main())
