"""A polished, keyboard-friendly desktop calculator built with Tkinter."""

from __future__ import annotations

import ast
import math
import operator
import re
import tkinter as tk
from tkinter import messagebox


BG = "#0B1020"
PANEL = "#141C2F"
DISPLAY = "#10182A"
TEXT = "#F4F7FF"
MUTED = "#8793AA"
NUMBER = "#202B43"
NUMBER_HOVER = "#2B3956"
ACTION = "#26344D"
ACTION_HOVER = "#344663"
OPERATOR = "#263B5A"
OPERATOR_HOVER = "#355477"
ACCENT = "#6C8CFF"
ACCENT_HOVER = "#86A0FF"
DANGER = "#A83E56"
DANGER_HOVER = "#C34D67"


_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def evaluate_expression(expression: str) -> float:
    """Evaluate arithmetic only; never execute arbitrary Python code."""
    expression = expression.replace("×", "*").replace("÷", "/").strip()
    if not expression or len(expression) > 160:
        raise ValueError("Enter a shorter, valid expression.")

    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError("That expression is incomplete.") from exc

    def visit(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return visit(node.body)

        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            value = float(node.value)
            if not math.isfinite(value):
                raise ValueError("Number is outside the supported range.")
            return value

        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
            left = visit(node.left)
            right = visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise ValueError("The exponent is too large.")
            result = _BINARY_OPERATORS[type(node.op)](left, right)
            if not math.isfinite(result):
                raise ValueError("Result is outside the supported range.")
            return result

        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
            return _UNARY_OPERATORS[type(node.op)](visit(node.operand))

        raise ValueError("Only basic arithmetic is supported.")

    try:
        return visit(tree)
    except (ZeroDivisionError, OverflowError) as exc:
        raise ValueError("Cannot divide by zero or calculate that value.") from exc


def format_result(value: float) -> str:
    """Format results without unnecessary trailing zeroes."""
    if value == 0:
        return "0"
    if value.is_integer() and abs(value) < 1e15:
        return str(int(value))
    return format(value, ".12g")


class CalculatorApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Lumen • Calculator")
        self.root.configure(bg=BG)
        self.root.geometry("420x690")
        self.root.minsize(350, 590)
        self.root.option_add("*Font", ("Segoe UI", 11))

        self.expression = ""
        self.just_evaluated = False
        self.history: list[tuple[str, str]] = []
        self.history_window: tk.Toplevel | None = None
        self.history_list: tk.Listbox | None = None

        self.caption_var = tk.StringVar(value="READY WHEN YOU ARE")
        self.display_var = tk.StringVar(value="0")
        self._build_interface()
        self.root.bind_all("<Key>", self._on_keypress)
        self.root.bind("<Configure>", self._on_resize)

    def _build_interface(self) -> None:
        outer = tk.Frame(self.root, bg=BG, padx=22, pady=20)
        outer.pack(fill="both", expand=True)

        header = tk.Frame(outer, bg=BG)
        header.pack(fill="x", pady=(0, 18))

        title_area = tk.Frame(header, bg=BG)
        title_area.pack(side="left")
        tk.Label(
            title_area, text="LUMEN", bg=BG, fg=TEXT,
            font=("Segoe UI", 17, "bold")
        ).pack(anchor="w")
        tk.Label(
            title_area, text="SMART CALCULATOR", bg=BG, fg=MUTED,
            font=("Segoe UI", 8, "bold")
        ).pack(anchor="w", pady=(1, 0))

        history_button = tk.Button(
            header, text="◷  HISTORY", command=self.open_history,
            bg=PANEL, fg="#C7D2EA", activebackground=ACTION_HOVER,
            activeforeground=TEXT, relief="flat", bd=0, padx=13, pady=9,
            cursor="hand2", font=("Segoe UI", 9, "bold")
        )
        history_button.pack(side="right", anchor="center")
        self._add_hover(history_button, PANEL, ACTION_HOVER)

        display_card = tk.Frame(
            outer, bg=DISPLAY, highlightthickness=1,
            highlightbackground="#202D47"
        )
        display_card.pack(fill="x", pady=(0, 18), ipady=18)

        self.caption_label = tk.Label(
            display_card, textvariable=self.caption_var, anchor="e",
            bg=DISPLAY, fg=MUTED, font=("Segoe UI", 10),
            padx=18, pady=6
        )
        self.caption_label.pack(fill="x")

        self.display_label = tk.Label(
            display_card, textvariable=self.display_var, anchor="e",
            bg=DISPLAY, fg=TEXT, font=("Segoe UI", 34, "bold"),
            padx=18, pady=10
        )
        self.display_label.pack(fill="x")

        tk.Label(
            outer, text="QUICK INPUT", bg=BG, fg=MUTED,
            font=("Segoe UI", 8, "bold")
        ).pack(anchor="w", pady=(0, 9))

        pad = tk.Frame(outer, bg=BG)
        pad.pack(fill="both", expand=True)

        for column in range(4):
            pad.columnconfigure(column, weight=1, uniform="calculator")
        for row in range(6):
            pad.rowconfigure(row, weight=1, uniform="calculator")

        buttons = [
            [("AC", "clear"), ("( )", "paren"), ("%", "action"), ("÷", "operator")],
            [("7", "number"), ("8", "number"), ("9", "number"), ("×", "operator")],
            [("4", "number"), ("5", "number"), ("6", "number"), ("−", "operator")],
            [("1", "number"), ("2", "number"), ("3", "number"), ("+", "operator")],
            [("±", "action"), ("0", "number"), (".", "number"), ("⌫", "action")],
        ]

        for row_index, row in enumerate(buttons):
            for col_index, (label, kind) in enumerate(row):
                button = self._make_button(pad, label, kind)
                button.grid(
                    row=row_index, column=col_index, sticky="nsew",
                    padx=4, pady=4, ipady=9
                )

        history_hint = tk.Label(
            pad, text="⌨  Keyboard supported", bg=BG, fg=MUTED,
            font=("Segoe UI", 9)
        )
        history_hint.grid(row=5, column=0, columnspan=2, sticky="w", padx=7)

        equals = self._make_button(pad, "=", "equals")
        equals.grid(
            row=5, column=2, columnspan=2, sticky="nsew",
            padx=4, pady=4, ipady=9
        )

        footer = tk.Frame(outer, bg=BG)
        footer.pack(fill="x", pady=(12, 0))
        tk.Label(
            footer, text="BUILT FOR CLARITY", bg=BG, fg="#56647D",
            font=("Segoe UI", 8, "bold")
        ).pack(side="left")
        tk.Label(
            footer, text="ESC  CLEAR   •   ENTER  CALCULATE",
            bg=BG, fg="#56647D", font=("Segoe UI", 8)
        ).pack(side="right")

    def _make_button(self, parent: tk.Widget, label: str, kind: str) -> tk.Button:
        palettes = {
            "number": (NUMBER, NUMBER_HOVER, TEXT),
            "action": (ACTION, ACTION_HOVER, "#D5DFF2"),
            "clear": (DANGER, DANGER_HOVER, "#FFFFFF"),
            "operator": (OPERATOR, OPERATOR_HOVER, "#AFC7FF"),
            "equals": (ACCENT, ACCENT_HOVER, "#FFFFFF"),
        }
        base, hover, foreground = palettes[kind]
        button = tk.Button(
            parent, text=label, command=lambda value=label: self._on_button(value),
            bg=base, fg=foreground, activebackground=hover,
            activeforeground="#FFFFFF", relief="flat", bd=0,
            cursor="hand2", font=("Segoe UI", 16, "bold"),
            highlightthickness=0, takefocus=True
        )
        self._add_hover(button, base, hover)
        return button

    @staticmethod
    def _add_hover(button: tk.Button, base: str, hover: str) -> None:
        button.bind("<Enter>", lambda _event: button.configure(bg=hover))
        button.bind("<Leave>", lambda _event: button.configure(bg=base))

    def _on_button(self, label: str) -> None:
        if label == "AC":
            self.clear()
        elif label == "=":
            self.calculate()
        elif label == "⌫":
            self.backspace()
        elif label == "( )":
            self.toggle_parenthesis()
        elif label == "%":
            self.apply_percent()
        elif label == "±":
            self.toggle_sign()
        else:
            self.append(label)

    def append(self, value: str) -> None:
        operators = ("+", "−", "×", "÷", "^")
        if self.just_evaluated:
            if value not in operators:
                self.expression = ""
            self.just_evaluated = False

        value = {"−": "-", "×": "*", "÷": "/", "^": "**"}.get(value, value)

        if value in ("+", "-", "*", "/", "**"):
            if not self.expression:
                if value == "-":
                    self.expression = "-"
            elif self.expression[-1] in "+-*/":
                if value == "-" and self.expression[-1] != "-":
                    self.expression += value
                elif value == "**" and self.expression[-1] == "*":
                    self.expression += "*"
                else:
                    self.expression = self.expression.rstrip("+-*/") + value
            else:
                self.expression += value
        elif value == ".":
            current = re.search(r"(?:\d*\.\d*|\d+)$", self.expression)
            if current and "." in current.group(0):
                return
            if not self.expression or self.expression[-1] in "+-*/(":
                self.expression += "0."
            else:
                self.expression += "."
        else:
            self.expression += value

        self._refresh()

    def toggle_parenthesis(self) -> None:
        if self.just_evaluated:
            self.expression = ""
            self.just_evaluated = False
        opens = self.expression.count("(")
        closes = self.expression.count(")")
        if not self.expression or self.expression[-1] in "+-*/(":
            self.expression += "("
        elif opens > closes:
            self.expression += ")"
        else:
            self.expression += "("
        self._refresh()

    def apply_percent(self) -> None:
        if self.just_evaluated:
            self.just_evaluated = False
        match = re.search(r"(\d+(?:\.\d*)?|\.\d+)$", self.expression)
        if match:
            number = match.group(0)
            self.expression = (
                self.expression[:match.start()] + f"({number}/100)"
            )
        elif self.expression.endswith(")"):
            self.expression = f"({self.expression})/100"
        self._refresh()

    def toggle_sign(self) -> None:
        if self.just_evaluated:
            self.just_evaluated = False
        if not self.expression:
            self.expression = "-"
        elif self.expression[-1] in "+-*/(":
            self.expression += "-"
        else:
            self.expression += "*(-1)"
        self._refresh()

    def backspace(self) -> None:
        if self.just_evaluated:
            self.expression = ""
            self.just_evaluated = False
        elif self.expression:
            self.expression = self.expression[:-1]
        self._refresh()

    def clear(self) -> None:
        self.expression = ""
        self.just_evaluated = False
        self.caption_var.set("READY WHEN YOU ARE")
        self.display_var.set("0")

    def calculate(self) -> None:
        if not self.expression:
            return
        original = self.expression
        try:
            result = format_result(evaluate_expression(original))
        except (ValueError, TypeError) as exc:
            self.caption_var.set("CHECK YOUR EXPRESSION")
            self.display_var.set("Error")
            self.root.bell()
            return

        self.history.insert(0, (original, result))
        self.history = self.history[:30]
        self.expression = result
        self.just_evaluated = True
        self.caption_var.set(f"{original}  =")
        self.display_var.set(result)
        self._refresh_history_list()

    def _refresh(self) -> None:
        self.caption_var.set(self.expression or "READY WHEN YOU ARE")
        if not self.expression:
            self.display_var.set("0")
            return
        try:
            preview = format_result(evaluate_expression(self.expression))
            self.display_var.set(preview)
        except (ValueError, TypeError):
            self.display_var.set(self.expression[-18:])

    def _refresh_history_list(self) -> None:
        if self.history_list is None or not self.history_list.winfo_exists():
            return
        self.history_list.delete(0, "end")
        for expression, result in self.history:
            self.history_list.insert("end", f"{expression}   =   {result}")

    def open_history(self) -> None:
        if self.history_window is not None and self.history_window.winfo_exists():
            self.history_window.lift()
            return

        window = tk.Toplevel(self.root)
        self.history_window = window
        window.title("Calculation history")
        window.configure(bg=BG)
        window.geometry("380x430")
        window.transient(self.root)

        tk.Label(
            window, text="YOUR HISTORY", bg=BG, fg=TEXT,
            font=("Segoe UI", 14, "bold")
        ).pack(anchor="w", padx=18, pady=(18, 3))
        tk.Label(
            window, text="Recent calculations appear here.",
            bg=BG, fg=MUTED, font=("Segoe UI", 9)
        ).pack(anchor="w", padx=18, pady=(0, 12))

        list_frame = tk.Frame(window, bg=PANEL)
        list_frame.pack(fill="both", expand=True, padx=18, pady=(0, 12))
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")
        self.history_list = tk.Listbox(
            list_frame, bg=PANEL, fg=TEXT, selectbackground=OPERATOR,
            selectforeground=TEXT, relief="flat", bd=0,
            font=("Consolas", 10), activestyle="none",
            yscrollcommand=scrollbar.set, highlightthickness=0
        )
        self.history_list.pack(side="left", fill="both", expand=True, padx=8, pady=8)
        scrollbar.configure(command=self.history_list.yview)
        self.history_list.bind("<Double-Button-1>", lambda _event: self.use_history())
        self._refresh_history_list()

        controls = tk.Frame(window, bg=BG)
        controls.pack(fill="x", padx=18, pady=(0, 18))
        tk.Button(
            controls, text="USE SELECTED", command=self.use_history,
            bg=ACCENT, fg="white", activebackground=ACCENT_HOVER,
            relief="flat", bd=0, padx=12, pady=9, cursor="hand2"
        ).pack(side="left")
        tk.Button(
            controls, text="CLEAR HISTORY", command=self.clear_history,
            bg=ACTION, fg="#D5DFF2", activebackground=ACTION_HOVER,
            relief="flat", bd=0, padx=12, pady=9, cursor="hand2"
        ).pack(side="right")
        window.protocol("WM_DELETE_WINDOW", self._close_history)

    def _close_history(self) -> None:
        if self.history_window is not None:
            self.history_window.destroy()
        self.history_window = None
        self.history_list = None

    def use_history(self) -> None:
        if self.history_list is None:
            return
        selection = self.history_list.curselection()
        if not selection:
            return
        _original, result = self.history[selection[0]]
        self.expression = result
        self.just_evaluated = False
        self._refresh()
        self.root.focus_set()

    def clear_history(self) -> None:
        self.history.clear()
        self._refresh_history_list()

    def _on_keypress(self, event: tk.Event) -> str | None:
        key = event.keysym
        if key in ("Return", "KP_Enter", "equal"):
            self.calculate()
            return "break"
        if key in ("Escape", "Delete"):
            self.clear()
            return "break"
        if key == "BackSpace":
            self.backspace()
            return "break"
        if event.char in "0123456789.+-*/()%":
            self._on_button(event.char)
            return "break"
        if event.char in ("x", "X"):
            self.append("×")
            return "break"
        return None

    def _on_resize(self, event: tk.Event) -> None:
        if event.widget is not self.root:
            return
        size = 30 if event.width < 390 else 34
        if hasattr(self, "display_label"):
            self.display_label.configure(font=("Segoe UI", size, "bold"))


def main() -> None:
    root = tk.Tk()
    CalculatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
