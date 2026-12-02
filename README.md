# Lumen Calculator

A clean, dark-themed desktop calculator built with Python and Tkinter. It uses only the Python standard library—no pip installs required.

## Features

- Modern dark interface with clear visual grouping and hover states
- Live expression preview and readable result formatting
- Addition, subtraction, multiplication, division, modulo, powers, parentheses, and percentages
- Sign toggle, clear, and backspace controls
- Keyboard support: **Enter** calculates, **Backspace** deletes, and **Esc** clears
- Recent calculation history, with the ability to reuse a result
- Safe arithmetic evaluation using Python's AST (no arbitrary code execution)

## Run

Python 3.10+ is recommended.

    python main.py

Tkinter is included with most standard Python installations. On some Linux distributions it may need to be installed separately (for example, the python3-tk package).

## Run tests

    python -m unittest -v

## Project structure

- main.py — Tkinter calculator application
- test_calculator.py — Arithmetic engine tests
- README.md
- .gitignore

The app is designed for desktop environments with Tk support. It does not require network access or external services.
