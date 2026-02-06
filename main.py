import ctypes
import os
import math
import subprocess
import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import numpy as np

# --- 1. АВТОМАТИЧЕСКАЯ КОМПИЛЯЦИЯ (C + TinyExpr) ---
def compile_lib():
    c_source = "integral.c"
    te_source = "tinyexpr.c"
    dll_name = "integral.dll"
    
    # Компилируем, если DLL нет или исходники были изменены
    need_compile = False
    if not os.path.exists(dll_name):
        need_compile = True
    else:
        mtime_dll = os.path.getmtime(dll_name)
        if os.path.getmtime(c_source) > mtime_dll or os.path.getmtime(te_source) > mtime_dll:
            need_compile = True

    if need_compile:
        print("Компиляция библиотеки с tinyexpr...")
        try:
            # Компилируем сразу два .c файла в одну DLL
            subprocess.run(["gcc", "-shared", "-o", dll_name, c_source, te_source, "-lm"], check=True)
            print("Готово!")
        except Exception as e:
            print(f"Ошибка компиляции: {e}")
            # Не выходим сразу, вдруг DLL уже есть и она рабочая

compile_lib()

# --- 2. НАСТРОЙКА C-ИНТЕРФЕЙСА ---
class IntegralResult(ctypes.Structure):
    _fields_ = [
        ("sum", ctypes.c_double),
        ("weighted_error", ctypes.c_double),
        ("guaranteed_error", ctypes.c_double),
        ("steps", ctypes.c_int),
    ]

try:
    lib = ctypes.CDLL(os.path.abspath("integral.dll"))
    lib.adaptive_integral.argtypes = [
        ctypes.c_double, 
        ctypes.c_double, 
        ctypes.c_char_p, 
        ctypes.c_double
    ]
    lib.adaptive_integral.restype = IntegralResult
except Exception as e:
    print(f"Ошибка загрузки DLL: {e}")
    exit()

# --- 3. ГРАФИЧЕСКОЕ ПРИЛОЖЕНИЕ ---
ctk.set_appearance_mode("dark")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Интегральный калькулятор")
        self.geometry("1000x600")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Панель управления
        self.sidebar = ctk.CTkFrame(self, width=300)
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        ctk.CTkLabel(self.sidebar, text="Настройки", font=("Arial", 18, "bold")).pack(pady=20)

        self.entry_func = self.create_input("Функция f(x):", "x * sin(x)")
        self.entry_a = self.create_input("Предел a:", "0")
        self.entry_b = self.create_input("Предел b:", "pi")

        self.btn_calc = ctk.CTkButton(self.sidebar, text="Вычислить", command=self.calculate, fg_color="green")
        self.btn_calc.pack(pady=30)

        self.result_label = ctk.CTkLabel(self.sidebar, text="Результат: ---", font=("Consolas", 14), justify="left")
        self.result_label.pack(pady=10, padx=20)

        # График
        self.fig, self.ax = plt.subplots(figsize=(5, 4), dpi=100)
        self.fig.patch.set_facecolor('#2b2b2b')
        self.ax.set_facecolor('#ffffff')
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().grid(row=0, column=1, padx=10, pady=10, sticky="nsew")

    def create_input(self, label, default):
        ctk.CTkLabel(self.sidebar, text=label).pack(pady=(10,0))
        entry = ctk.CTkEntry(self.sidebar, width=200)
        entry.insert(0, default)
        entry.pack(pady=5)
        return entry

    def calculate(self):
        try:
            # Окружение для парсинга ГРАНИЦ (оставляем в Python для удобства)
            math_env = {"sin": math.sin, "cos": math.cos, "pi": math.pi, "e": math.e, "exp": math.exp, "sqrt": math.sqrt}
            
            def parse_val(t): 
                return float(eval(t.replace('^', '**'), {"__builtins__": None}, math_env))

            a = parse_val(self.entry_a.get())
            b = parse_val(self.entry_b.get())
            formula_str = self.entry_func.get()
            
            
            # Важно: переводим строку в байты (char* в C)
            formula_bytes = formula_str.encode('utf-8')

            # ВЫЗОВ C + TINYEXPR
            res = lib.adaptive_integral(a, b, formula_bytes, 1e-6)

            # Вывод
            self.result_label.configure(
                text=f"Результат: {res.sum:.8f}"
            )

            # Обновление графика (график по-прежнему строим через Python для простоты)
            self.update_plot(formula_str, a, b, math_env)

        except Exception as e:
            self.result_label.configure(text=f"Ошибка:\n{str(e)[:50]}")

    def update_plot(self, formula, a, b, env):
        self.ax.clear()
        try:
            x_min, x_max = min(a, b), max(a, b)
            x_vals = np.linspace(x_min, x_max, 400)
            
            # Для отрисовки используем eval Python, чтобы не мучить DLL лишний раз
            y_vals = []
            clean_f = formula.replace('^', '**')
            for val in x_vals:
                env["x"] = val
                y_vals.append(eval(clean_f, {"__builtins__": None}, env))
            
            self.ax.plot(x_vals, y_vals, color='#1f77b4', lw=2)
            self.ax.fill_between(x_vals, y_vals, alpha=0.3, color='#1f77b4')
            self.ax.axhline(0, color='black', linewidth=0.5)
            self.ax.grid(True, linestyle='--', alpha=0.3)
        except:
            pass
        self.canvas.draw()

if __name__ == "__main__":
    App().mainloop()