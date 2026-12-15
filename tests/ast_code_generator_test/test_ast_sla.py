from tempfile import TemporaryDirectory

from pyverilog.ast_code_generator.codegen import ASTCodeGenerator
from pyverilog.vparser.ast import Sla
from pyverilog.vparser.parser import VerilogParser


def test_arithmetic_left_shift_round_trip():
    source = """module top(input wire signed [7:0] value,
                           output wire signed [7:0] result);
    assign result = (value + 8'sd1) <<< 2;
endmodule"""
    with TemporaryDirectory() as tmp:
        parser = VerilogParser(outputdir=tmp, debug=False)
        tree = parser.parse(source)
        generated = ASTCodeGenerator().visit(tree)
        assert "<<<" in generated
        result = parser.parse(generated)
        expr = result.description.definitions[0].items[0].right.var
        assert isinstance(expr, Sla)
        assert expr.left.__class__.__name__ == "Plus"
        assert expr.right.value == "2"


if __name__ == "__main__":
    test_arithmetic_left_shift_round_trip()
