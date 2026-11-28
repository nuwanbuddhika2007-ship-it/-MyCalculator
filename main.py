import ast
import math
import operator
import os
import re

from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.storage.jsonstore import JsonStore
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.utils import get_color_from_hex


# A small, safe expression evaluator. It does not use Python eval().
_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def safe_calculate(expression, degrees=True):
    """Evaluate only calculator operations and explicitly approved functions."""
    functions = {
        "sqrt": math.sqrt,
        "abs": abs,
        "log": math.log10,
        "ln": math.log,
        "floor": math.floor,
        "ceil": math.ceil,
    }

    def trig(function):
        if degrees:
            return lambda x: function(math.radians(x))
        return function

    functions.update({
        "sin": trig(math.sin),
        "cos": trig(math.cos),
        "tan": trig(math.tan),
    })

    def inverse_trig(function):
        result = function
        if degrees:
            return lambda x: math.degrees(result(x))
        return result

    functions.update({
        "asin": inverse_trig(math.asin),
        "acos": inverse_trig(math.acos),
        "atan": inverse_trig(math.atan),
    })

    constants = {"pi": math.pi, "e": math.e}

    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)

        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value

        if isinstance(node, ast.Name) and node.id in constants:
            return constants[node.id]

        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            left = visit(node.left)
            right = visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("Exponent is too large")
            return _BIN_OPS[type(node.op)](left, right)

        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            return _UNARY_OPS[type(node.op)](visit(node.operand))

        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise ValueError("Unsupported function")
            name = node.func.id
            if name not in functions or node.keywords or len(node.args) != 1:
                raise ValueError("Unsupported function")
            return functions[name](visit(node.args[0]))

        raise ValueError("Invalid expression")

    tree = ast.parse(expression, mode="eval")
    result = visit(tree)
    if isinstance(result, complex) or not math.isfinite(float(result)):
        raise ValueError("Result is not a real finite number")
    return result


def format_result(value):
    if isinstance(value, int):
        return str(value)
    if float(value).is_integer() and abs(float(value)) < 1e15:
        return str(int(value))
    return f"{value:.12g}"


class CalculatorApp(App):
    title = "My Calculator"

    def build(self):
        self.expression = ""
        self.result_text = "0"
        self.dark_theme = True
        self.scientific_open = False
        self.degrees = True
        self.just_calculated = False
        self.history = []

        self.store = JsonStore(os.path.join(self.user_data_dir, "history.json"))
        if self.store.exists("calculations"):
            try:
                self.history = self.store.get("calculations").get("items", [])[:50]
            except Exception:
                self.history = []

        self.root_layout = BoxLayout(orientation="vertical")
        self.refresh_ui()
        return self.root_layout

    def palette(self):
        if self.dark_theme:
            return {
                "background": get_color_from_hex("#000000"),
                "display": get_color_from_hex("#101114"),
                "number": get_color_from_hex("#24262B"),
                "operator": get_color_from_hex("#30343D"),
                "accent": get_color_from_hex("#4775F5"),
                "text": (1, 1, 1, 1),
                "muted": get_color_from_hex("#AEB4C0"),
            }
        return {
            "background": get_color_from_hex("#F1F3F4"),
            "display": get_color_from_hex("#FFFFFF"),
            "number": get_color_from_hex("#FFFFFF"),
            "operator": get_color_from_hex("#DDE2EA"),
            "accent": get_color_from_hex("#315FEA"),
            "text": get_color_from_hex("#17191D"),
            "muted": get_color_from_hex("#626A78"),
        }

    def refresh_ui(self):
        p = self.palette()
        Window.clearcolor = p["background"]
        self.root_layout.clear_widgets()
        self.root_layout.padding = dp(12)
        self.root_layout.spacing = dp(9)

        header = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        header.add_widget(self.make_button(
            "History", p["operator"], p["text"], self.show_history, font=sp(14)
        ))
        header.add_widget(self.make_button(
            "Scientific" if not self.scientific_open else "Basic",
            p["operator"], p["text"], self.toggle_scientific, font=sp(14)
        ))
        header.add_widget(self.make_button(
            "°" if self.degrees else "RAD",
            p["operator"], p["text"], self.toggle_angle_mode, font=sp(14)
        ))
        header.add_widget(self.make_button(
            "☼" if self.dark_theme else "☾",
            p["operator"], p["text"], self.toggle_theme, font=sp(18)
        ))
        self.root_layout.add_widget(header)

        display_box = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(132),
            padding=(dp(12), dp(8)),
            spacing=dp(4),
        )
        display_box.canvas.before.clear()
        self.display_expression = Label(
            text=self.expression or "0",
            color=p["muted"],
            font_size=sp(23),
            halign="right",
            valign="middle",
            shorten=True,
            shorten_from="left",
        )
        self.display_expression.bind(
            size=lambda instance, size: setattr(instance, "text_size", size)
        )
        self.display_result = Label(
            text=self.result_text,
            color=p["text"],
            font_size=sp(39),
            halign="right",
            valign="middle",
            shorten=True,
            shorten_from="left",
        )
        self.display_result.bind(
            size=lambda instance, size: setattr(instance, "text_size", size)
        )
        display_box.add_widget(self.display_expression)
        display_box.add_widget(self.display_result)
        self.root_layout.add_widget(display_box)

        if self.scientific_open:
            sci = GridLayout(cols=4, spacing=dp(7), size_hint_y=None, height=dp(112))
            sci_buttons = [
                "sin", "cos", "tan", "√",
                "asin", "acos", "atan", "ln",
                "log", "π", "e", "^",
            ]
            for value in sci_buttons:
                sci.add_widget(self.make_button(
                    value, p["operator"], p["text"],
                    lambda v=value: self.button_click(v), font=sp(17)
                ))
            self.root_layout.add_widget(sci)

        keys = [
            ["AC", "⌫", "%", "÷"],
            ["7", "8", "9", "×"],
            ["4", "5", "6", "−"],
            ["1", "2", "3", "+"],
            ["±", "0", ".", "="],
        ]
        keypad = GridLayout(cols=4, spacing=dp(8))
        for row in keys:
            for value in row:
                if value == "=":
                    color = p["accent"]
                elif value in ("AC", "⌫", "%", "÷", "×", "−", "+", "±"):
                    color = p["operator"]
                else:
                    color = p["number"]
                keypad.add_widget(self.make_button(
                    value, color, p["text"],
                    lambda v=value: self.button_click(v),
                    font=sp(27 if len(value) <= 2 else 21)
                ))
        self.root_layout.add_widget(keypad)

    def make_button(self, text, background, foreground, callback, font=sp(24)):
        button = Button(
            text=text,
            font_size=font,
            bold=False,
            color=foreground,
            background_normal="",
            background_down="",
            background_color=background,
            border=(0, 0, 0, 0),
        )
        button.bind(on_release=lambda _instance: callback())
        return button

    def update_display(self):
        self.display_expression.text = self.expression or "0"
        self.display_result.text = self.result_text

    def toggle_theme(self):
        self.dark_theme = not self.dark_theme
        self.refresh_ui()

    def toggle_scientific(self):
        self.scientific_open = not self.scientific_open
        self.refresh_ui()

    def toggle_angle_mode(self):
        self.degrees = not self.degrees
        self.refresh_ui()

    def button_click(self, value):
        if value == "AC":
            self.expression = ""
            self.result_text = "0"
            self.just_calculated = False

        elif value == "⌫":
            self.expression = self.expression[:-1]
            self.just_calculated = False
            self.result_text = "0"

        elif value == "=":
            self.calculate()
            return

        elif value == "%":
            match = re.search(r"(\d+(?:\.\d*)?|\.\d+)$", self.expression)
            if match:
                number = match.group(1)
                self.expression = (
                    self.expression[:match.start()] + f"({number}/100)"
                )
            elif self.expression:
                self.expression += "/100"
            self.just_calculated = False
            self.result_text = "0"

        elif value == "±":
            match = re.search(r"(\d+(?:\.\d*)?|\.\d+)$", self.expression)
            if match:
                number = match.group(1)
                self.expression = (
                    self.expression[:match.start()] + f"(-{number})"
                )
            elif not self.expression:
                self.expression = "-"
            self.just_calculated = False
            self.result_text = "0"

        else:
            insertions = {
                "÷": "/", "×": "*", "−": "-", "^": "**",
                "√": "sqrt(", "π": "pi",
                "sin": "sin(", "cos": "cos(", "tan": "tan(",
                "asin": "asin(", "acos": "acos(", "atan": "atan(",
                "ln": "ln(", "log": "log(",
            }
            insertion = insertions.get(value, value)

            if self.just_calculated:
                if value in ("+", "−", "×", "÷", "^"):
                    pass
                else:
                    self.expression = ""
                self.just_calculated = False

            self.expression += insertion
            self.result_text = "0"

        self.update_display()

    def calculate(self):
        if not self.expression.strip():
            return
        try:
            result = safe_calculate(self.expression, self.degrees)
            formatted = format_result(result)
            record = {"expression": self.expression, "result": formatted}
            self.history.insert(0, record)
            self.history = self.history[:50]
            self.store.put("calculations", items=self.history)
            self.expression = formatted
            self.result_text = formatted
            self.just_calculated = True
        except ZeroDivisionError:
            self.result_text = "Cannot divide by zero"
            self.just_calculated = False
        except (ValueError, SyntaxError, OverflowError):
            self.result_text = "Error"
            self.just_calculated = False
        except Exception:
            self.result_text = "Error"
            self.just_calculated = False
        self.update_display()

    def show_history(self):
        p = self.palette()
        content = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10))
        scroll = ScrollView()
        entries = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
        entries.bind(minimum_height=entries.setter("height"))

        if not self.history:
            entries.add_widget(Label(
                text="No calculations yet",
                color=p["text"],
                size_hint_y=None,
                height=dp(48),
            ))
        else:
            for item in self.history:
                label = f'{item.get("expression", "")}  =  {item.get("result", "")}'
                btn = Button(
                    text=label,
                    size_hint_y=None,
                    height=dp(48),
                    font_size=sp(15),
                    color=p["text"],
                    background_normal="",
                    background_color=p["operator"],
                )
                btn.bind(on_release=lambda _btn, rec=item: self.load_history(rec, popup))
                entries.add_widget(btn)

        scroll.add_widget(entries)
        content.add_widget(scroll)

        footer = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        clear_btn = Button(text="Clear history")
        close_btn = Button(text="Close")
        footer.add_widget(clear_btn)
        footer.add_widget(close_btn)
        content.add_widget(footer)

        popup = Popup(
            title="Calculation History",
            content=content,
            size_hint=(0.92, 0.78),
            auto_dismiss=True,
        )
        clear_btn.bind(on_release=lambda *_: self.clear_history(entries, p))
        close_btn.bind(on_release=popup.dismiss)
        popup.open()

    def load_history(self, record, popup):
        self.expression = record.get("expression", "")
        self.result_text = record.get("result", "0")
        self.just_calculated = False
        self.update_display()
        popup.dismiss()

    def clear_history(self, entries, palette):
        self.history = []
        self.store.put("calculations", items=[])
        entries.clear_widgets()
        entries.add_widget(Label(
            text="No calculations yet",
            color=palette["text"],
            size_hint_y=None,
            height=dp(48),
        ))


if __name__ == "__main__":
    CalculatorApp().run()
