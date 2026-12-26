from __future__ import absolute_import
from __future__ import print_function

import pyverilog.vparser.ast as vast
from pyverilog.ast_code_generator.codegen import ASTCodeGenerator

expected = """\

module top
(
  input [3:0] sel,
  output reg y
);


  always @(*) begin
    casez(sel)
      4'b1???: y = 1'b1;
      default: y = 1'b0;
    endcase
  end


endmodule
"""

def test():
    width = vast.Width( vast.IntConst('3'), vast.IntConst('0') )
    sel = vast.Ioport( vast.Input('sel', width=width) )
    y = vast.Ioport( vast.Output('y'), vast.Reg('y') )
    ports = vast.Portlist( [sel, y] )

    case_hi = vast.Case(
        ( vast.IntConst("4'b1???"), ),
        vast.BlockingSubstitution(
            vast.Lvalue(vast.Identifier('y')),
            vast.Rvalue(vast.IntConst("1'b1"))))
    case_default = vast.Case(
        None,
        vast.BlockingSubstitution(
            vast.Lvalue(vast.Identifier('y')),
            vast.Rvalue(vast.IntConst("1'b0"))))
    casez = vast.CasezStatement(vast.Identifier('sel'), (case_hi, case_default))

    sens = vast.Sens(vast.Identifier('sel'), type='all')
    always = vast.Always( vast.SensList([sens]), vast.Block([casez]) )

    ast = vast.ModuleDef("top", vast.Paramlist([]), ports, [always])

    codegen = ASTCodeGenerator()
    rslt = codegen.visit(ast)
    print(rslt)

    assert(expected == rslt)

if __name__ == '__main__':
    test()
