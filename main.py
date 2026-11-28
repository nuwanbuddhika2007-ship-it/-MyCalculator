
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.core.window import Window
from kivy.utils import get_color_from_hex


class CalculatorApp(App):

    def build(self):

        self.expression = ""

        Window.clearcolor = get_color_from_hex("#202124")

        main = BoxLayout(
            orientation="vertical",
            padding=10,
            spacing=10
        )

        # Display
        self.display = TextInput(
            text="0",
            font_size=40,
            readonly=True,
            halign="right",
            multiline=False,
            background_color=get_color_from_hex("#303134"),
            foreground_color=(1, 1, 1, 1),
            size_hint=(1, 0.22)
        )

        main.add_widget(self.display)

        # Buttons
        buttons = [
            ["C", "⌫", "%", "/"],
            ["7", "8", "9", "*"],
            ["4", "5", "6", "-"],
            ["1", "2", "3", "+"],
            ["00", "0", ".", "="]
        ]

        grid = GridLayout(
            cols=4,
            spacing=8
        )

        for row in buttons:

            for value in row:

                btn = Button(
                    text=value,
                    font_size=28,
                    bold=True,
                    background_normal="",
                    background_color=self.get_button_color(value),
                    color=(1, 1, 1, 1)
                )

                btn.bind(
                    on_press=lambda instance, v=value:
                    self.button_click(v)
                )

                grid.add_widget(btn)

        main.add_widget(grid)

        return main

    def get_button_color(self, value):

        if value == "=":
            return get_color_from_hex("#34A853")

        elif value in ["C", "⌫", "%", "/", "*", "-", "+"]:
            return get_color_from_hex("#5F6368")

        else:
            return get_color_from_hex("#3C4043")

    def button_click(self, value):

        if value == "C":

            self.expression = ""

        elif value == "⌫":

            self.expression = self.expression[:-1]

        elif value == "=":

            self.calculate()
            return

        elif value == "%":

            try:
                if not self.expression:
                    return

                result = eval(
                    self.expression,
                    {"__builtins__": {}},
                    {}
                )

                self.expression = str(result / 100)

            except Exception:
                self.expression = ""

                self.display.text = "Error"
                return

        else:

            self.expression += value

        self.display.text = self.expression or "0"

    def calculate(self):

        try:

            allowed = "0123456789+-*/.() "

            if not self.expression or any(
                c not in allowed for c in self.expression
            ):
                raise ValueError

            result = eval(
                self.expression,
                {"__builtins__": {}},
                {}
            )

            self.expression = str(result)
            self.display.text = self.expression

        except ZeroDivisionError:

            self.expression = ""
            self.display.text = "Cannot divide by zero"

        except Exception:

            self.expression = ""
            self.display.text = "Error"


if __name__ == "__main__":
    CalculatorApp().run()
