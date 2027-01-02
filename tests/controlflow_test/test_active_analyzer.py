from __future__ import absolute_import
from __future__ import print_function
import os

import pyverilog.utils.util as util
from pyverilog.dataflow.dataflow_analyzer import VerilogDataflowAnalyzer
from pyverilog.dataflow.optimizer import VerilogDataflowOptimizer
from pyverilog.controlflow.active_analyzer import VerilogActiveConditionAnalyzer

codedir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/verilogcode/'


def run_active_condition_analyzer(filelist, topmodule, targets):
    analyzer = VerilogDataflowAnalyzer(filelist, topmodule)
    analyzer.generate()
    terms = analyzer.getTerms()
    binddict = analyzer.getBinddict()

    optimizer = VerilogDataflowOptimizer(terms, binddict)
    optimizer.resolveConstant()

    canalyzer = VerilogActiveConditionAnalyzer(topmodule, terms, binddict,
                                               optimizer.getResolvedTerms(),
                                               optimizer.getResolvedBinddict(),
                                               optimizer.getConstlist())
    return dict((target, canalyzer.getActiveConditions(util.toTermname(target))) for target in targets)


def test_active_condition_analyzer_does_not_execute_string_literal(tmp_path):
    marker = str(tmp_path / 'pyverilog_cwe95_marker').replace('\\', '/')
    payload = "(open('%s', 'w').write('executed') or 1)" % marker
    design = """module TOP(CLK, RST, LED);
  input CLK;
  input RST;
  output [7:0] LED;
  reg [7:0] cnt;
  always @(posedge CLK) begin
    if (RST) cnt <= 0;
    else cnt <= "%s";
  end
  assign LED = cnt;
endmodule
""" % payload

    designfile = str(tmp_path / 'design.v')
    with open(designfile, 'w') as f:
        f.write(design)

    results = run_active_condition_analyzer([designfile], 'TOP', ['TOP.cnt'])
    assert results['TOP.cnt'] == {}
    assert not os.path.exists(marker)


def test_active_condition_analyzer_numeric_constants():
    results = run_active_condition_analyzer([codedir + 'statemachine.v'], 'TOP', ['TOP.state'])

    normalized = dict(
        (str(name), [(state, cond.tocode() if cond is not None else None) for state, cond in conds])
        for name, conds in results['TOP.state'].items()
    )
    assert normalized == {
        'TOP.state': [(0, "(TOP_cnt=='d8)")],
        'TOP.cnt': [(8, "(TOP_state=='d0)")],
    }
