import pytest

from pyverilog.vparser.ast import Input, Inout, Output, Reg, Tri, Wire
from pyverilog.vparser.parser import VerilogParser


@pytest.fixture(scope="module")
def parser(tmp_path_factory):
    return VerilogParser(outputdir=str(tmp_path_factory.mktemp("parser")), debug=False)


def parse_ports(parser, declarations):
    parser.lexer.reset_lineno()
    source = parser.parse("module m(%s); endmodule" % declarations)
    return source.description.definitions[0].portlist.ports


def test_grouped_output_wire_after_input(parser):
    ports = parse_ports(parser, "input clk, output wire [7:0] a, b, c, input d, e")
    assert [port.first.name for port in ports] == ["clk", "a", "b", "c", "d", "e"]
    for port in ports[1:4]:
        assert isinstance(port.first, Output)
        assert isinstance(port.second, Wire)
        assert port.first.width.msb.value == "7"
        assert port.first.width.lsb.value == "0"
    assert isinstance(ports[-1].first, Input)
    assert ports[-1].first.width is None
    assert ports[-1].second is None


@pytest.mark.parametrize("declaration, direction, kind", [
    ("input", Input, None),
    ("input wire", Input, Wire),
    ("output", Output, None),
    ("output wire", Output, Wire),
    ("output reg", Output, Reg),
    ("inout", Inout, None),
    ("inout wire", Inout, Wire),
    ("inout tri", Inout, Tri),
])
def test_grouped_signed_ports(parser, declaration, direction, kind):
    a, b = parse_ports(parser, declaration + " signed [15:0] a,\n b")
    assert isinstance(b.first, direction)
    if kind is None:
        assert b.second is None
    else:
        assert isinstance(b.second, kind)
    assert b.lineno == 2
    for node in b.children():
        assert node.name == "b"
        assert node.lineno == 2
        assert node.signed
        assert node.width.msb.value == "15"
        assert node.width.lsb.value == "0"
    assert a.first.name == "a"


def test_unpacked_dimensions_belong_to_each_name(parser):
    a, b = parse_ports(parser, "input wire [7:0] a [0:3], b")
    assert a.first.dimensions is not None
    assert b.first.dimensions is None
    assert b.second.dimensions is None
    assert b.first.width.msb.value == "7"
