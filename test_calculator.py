import unittest

from main import evaluate_expression, format_result


class EvaluateExpressionTests(unittest.TestCase):
    def test_basic_operations(self):
        self.assertEqual(evaluate_expression("2 + 3 * 4"), 14)
        self.assertEqual(evaluate_expression("(2 + 3) * 4"), 20)
        self.assertEqual(evaluate_expression("9 / 3"), 3)

    def test_negative_and_decimal_values(self):
        self.assertEqual(evaluate_expression("-5 + 2"), -3)
        self.assertAlmostEqual(evaluate_expression("0.1 + 0.2"), 0.3)

    def test_modulo_and_power(self):
        self.assertEqual(evaluate_expression("10 % 3"), 1)
        self.assertEqual(evaluate_expression("2 ** 3"), 8)

    def test_non_real_power_is_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_expression("(-1) ** 0.5")

    def test_division_by_zero_is_reported(self):
        with self.assertRaises(ValueError):
            evaluate_expression("5 / 0")

    def test_rejects_code_and_unsupported_syntax(self):
        examples = [
            "__import__('os').system('echo unsafe')",
            "open('file')",
            "[1, 2, 3]",
            "2 // 1",
        ]
        for expression in examples:
            with self.subTest(expression=expression):
                with self.assertRaises(ValueError):
                    evaluate_expression(expression)

    def test_rejects_empty_and_long_input(self):
        with self.assertRaises(ValueError):
            evaluate_expression("")
        with self.assertRaises(ValueError):
            evaluate_expression("1" * 161)

    def test_result_formatting(self):
        self.assertEqual(format_result(12.0), "12")
        self.assertEqual(format_result(0.0), "0")
        self.assertEqual(format_result(1.25), "1.25")


if __name__ == "__main__":
    unittest.main()
