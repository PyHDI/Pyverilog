from __future__ import absolute_import
from __future__ import print_function
import os

import pytest

from pyverilog.dataflow.dataflow import DFEvalValue, DFTerminal, DFIntConst
import pyverilog.controlflow.splitter as splitter
from pyverilog.controlflow.active_range import VerilogActiveAnalyzer


def test_active_constant_default_threshold():
    termname = ('TOP', 'cnt')
    assert splitter.active_constant(termname, DFEvalValue(1, 8)) is True
    assert splitter.active_constant(termname, DFEvalValue(255, 8)) is True
    assert splitter.active_constant(termname, DFEvalValue(0, 8)) is False
    assert splitter.active_constant(termname, DFEvalValue(-1, 8)) is False


@pytest.mark.parametrize('op,value,threshold,expected', [
    ('>', 5, 0, True),
    ('>', 0, 0, False),
    ('>', -1, 0, False),
    ('>', 0.5, 0, True),
    ('>=', 5, 5, True),
    ('>=', 4, 5, False),
    ('<', -1, 0, True),
    ('<', 0, 0, False),
    ('<=', 5, 5, True),
    ('<=', 6, 5, False),
    ('==', 3, 3, True),
    ('==', 3, 4, False),
    ('!=', 3, 4, True),
    ('!=', 3, 3, False),
    ('>', 1.5, 2.0, False),
    ('<=', 1.5, 1.5, True),
])
def test_active_constant_compares_numeric_constants(op, value, threshold, expected):
    node = DFEvalValue(value, 32, isfloat=isinstance(value, float))
    assert splitter.active_constant(('TOP', 'cnt'), node, op=op, value=threshold) is expected


def test_active_constant_ignores_non_constant_nodes():
    termname = ('TOP', 'cnt')
    assert splitter.active_constant(termname, DFTerminal(termname)) is False
    assert splitter.active_constant(termname, DFIntConst("8'd1")) is False
    assert splitter.active_constant(termname, None) is False


def test_active_constant_rejects_string_constants(tmp_path):
    marker = str(tmp_path / 'pyverilog_cwe95_marker').replace('\\', '/')
    payload = "(open('%s', 'w').write('executed') or 1)" % marker
    termname = ('TOP', 'cnt')

    # VerilogOptimizer turns DFStringConst into DFEvalValue(..., isstring=True)
    assert splitter.active_constant(termname, DFEvalValue(payload, None, isstring=True)) is False
    assert not os.path.exists(marker)

    # The flag is not always set: VerilogOptimizer.optimizeConstant() drops
    # isstring when it substitutes a constant for a terminal, so the raw
    # value type has to be checked as well.
    assert splitter.active_constant(termname, DFEvalValue(payload, 32)) is False
    assert not os.path.exists(marker)


@pytest.mark.parametrize('text', ['1', '0', "8'd1", '1 > 0', ' 1 '])
def test_active_constant_rejects_numeric_looking_strings(text):
    node = DFEvalValue(text, None, isstring=True)
    assert splitter.active_constant(('TOP', 'cnt'), node) is False
    assert splitter.active_constant(('TOP', 'cnt'), DFEvalValue(text, 32)) is False


@pytest.mark.parametrize('op', ['in', 'is', '+', '**', '//', 'or', '&', '> 0 or True', '; import os'])
def test_active_constant_rejects_unsupported_operators(op):
    node = DFEvalValue(1, 32)
    with pytest.raises(ValueError):
        splitter.active_constant(('TOP', 'cnt'), node, op=op, value=0)


def test_active_range_getActiveFuncdictKeys_uses_operator_comparison():
    # getActiveFuncdictKeys() only uses splitter helpers; call it without
    # building a full analyzer instance.
    analyzer = VerilogActiveAnalyzer.__new__(VerilogActiveAnalyzer)
    funcdict = {(): DFEvalValue(5, 32)}

    assert analyzer.getActiveFuncdictKeys(funcdict) == [()]
    assert analyzer.getActiveFuncdictKeys(funcdict, op='<', conditionvalue=0) == []
    assert analyzer.getActiveFuncdictKeys(funcdict, op='==', conditionvalue=5) == [()]

    with pytest.raises(ValueError):
        analyzer.getActiveFuncdictKeys(funcdict, op='**', conditionvalue=0)


def test_active_range_getActiveFuncdictKeys_rejects_strings(tmp_path):
    marker = str(tmp_path / 'pyverilog_cwe95_marker').replace('\\', '/')
    payload = "(open('%s', 'w').write('executed') or 1)" % marker
    analyzer = VerilogActiveAnalyzer.__new__(VerilogActiveAnalyzer)

    funcdict = {(): DFEvalValue(payload, None, isstring=True)}
    assert analyzer.getActiveFuncdictKeys(funcdict) == []
    assert not os.path.exists(marker)

    funcdict = {(): DFEvalValue(payload, 32)}
    assert analyzer.getActiveFuncdictKeys(funcdict) == []
    assert not os.path.exists(marker)
