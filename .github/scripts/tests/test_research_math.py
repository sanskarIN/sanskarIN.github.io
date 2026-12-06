import json
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from research_math import ROOT, compile_equations, generate, render_expression

def tok(value):
    return {"type": "identifier", "text": value}

class MathTests(unittest.TestCase):
    def test_generated_equations(self):
        self.assertEqual(generate(check=True), 4)
        data = json.loads((ROOT / "_data/research_equations.json").read_text())
        for equations in data.values():
            for equation in equations:
                self.assertEqual(ET.fromstring(equation["markup"]).tag, "math")

    def test_fraction_and_root(self):
        value = {"type": "frac", "children": [tok("a"), {"type": "sqrt", "children": [tok("b")]}]}
        self.assertEqual(render_expression(value), "<mfrac><mi>a</mi><msqrt><mi>b</mi></msqrt></mfrac>")

    def test_matrix_and_cases(self):
        self.assertIn("<mtable>", render_expression({"type": "matrix", "rows": [[tok("x"), tok("y")]]}))
        self.assertIn("<mo>{</mo>", render_expression({"type": "cases", "rows": [[tok("x"), tok("condition")]]}))

    def test_text_escaped(self):
        self.assertEqual(render_expression(tok("<script>")), "<mi>&lt;script&gt;</mi>")

    def test_raw_html_and_attributes_rejected(self):
        for value in ({"type": "script", "text": "x"}, {"type": "identifier", "text": "x", "onclick": "x"}):
            with self.assertRaises(ValueError):
                render_expression(value)

    def test_wrong_arity(self):
        with self.assertRaises(ValueError):
            render_expression({"type": "frac", "children": [tok("x")]})

    def test_ragged_matrix(self):
        with self.assertRaises(ValueError):
            render_expression({"type": "matrix", "rows": [[tok("x")], [tok("y"), tok("z")]]})

    def test_depth_bound(self):
        value = tok("x")
        for _ in range(25):
            value = {"type": "sqrt", "children": [value]}
        with self.assertRaises(ValueError):
            render_expression(value)

    def test_duplicate_ids(self):
        eq = {"id": "same", "label": "Example", "expression": tok("x")}
        with self.assertRaises(ValueError):
            compile_equations({"records": [{"id": "x", "visibility": "public", "equations": [eq, eq]}]})

if __name__ == "__main__":
    unittest.main()
