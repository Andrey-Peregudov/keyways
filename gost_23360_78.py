import json
import os
import tkinter as tk
from tkinter import ttk, messagebox


class KeywayApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Шпоночные пазы — ГОСТ 23360—78")
        self.root.geometry("580x560")
        self.root.resizable(False, False)

        self.db_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gost_23360_78.json")
        self.data = self.load_database()

        self.setup_styles()
        self.create_widgets()

    def load_database(self):
        try:
            with open(self.db_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            messagebox.showerror("Ошибка", f"Файл базы данных не найден:\n{self.db_file}")
            self.root.destroy()
            return []
        except json.JSONDecodeError:
            messagebox.showerror("Ошибка", "Ошибка чтения JSON-файла базы данных.")
            self.root.destroy()
            return []

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TLabel", font=("Segoe UI", 10))
        style.configure("Header.TLabel", font=("Segoe UI", 12, "bold"))
        style.configure("SubHeader.TLabel", font=("Segoe UI", 10, "bold"))
        style.configure("TButton", font=("Segoe UI", 10, "bold"))

    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding=15)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Заголовок
        ttk.Label(main_frame, text="Подбор размеров шпоночного паза (ГОСТ 23360—78)", style="Header.TLabel").pack(anchor=tk.W, pady=(0, 10))

        # Блок ввода
        input_frame = ttk.LabelFrame(main_frame, text=" Исходные данные ", padding=10)
        input_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(input_frame, text="Диаметр вала d (от 6 до 500 мм):").grid(row=0, column=0, padx=(0, 10), sticky=tk.W)

        self.diam_var = tk.StringVar()
        self.entry_diam = ttk.Entry(input_frame, textvariable=self.diam_var, width=15, font=("Segoe UI", 11))
        self.entry_diam.grid(row=0, column=1, padx=(0, 10))
        self.entry_diam.bind("<Return>", lambda event: self.calculate())
        self.entry_diam.focus()

        btn_calc = ttk.Button(input_frame, text="Рассчитать", command=self.calculate)
        btn_calc.grid(row=0, column=2)

        # Блок вывода результатов
        self.result_frame = ttk.LabelFrame(main_frame, text=" Параметры шпоночного соединения ", padding=10)
        self.result_frame.pack(fill=tk.BOTH, expand=True)

        self.result_text = tk.Text(
            self.result_frame,
            font=("Consolas", 10),
            wrap=tk.WORD,
            bg="#F8F9FA",
            relief=tk.FLAT,
            padx=10,
            pady=10,
            state=tk.DISABLED
        )
        self.result_text.pack(fill=tk.BOTH, expand=True)

        # Нижняя панель
        bottom_frame = ttk.Frame(main_frame)
        bottom_frame.pack(fill=tk.X, pady=(10, 0))

        self.btn_copy = ttk.Button(bottom_frame, text="Копировать результат", command=self.copy_to_clipboard, state=tk.DISABLED)
        self.btn_copy.pack(side=tk.RIGHT)

        self.show_placeholder()

    def show_placeholder(self):
        self.set_text("Введите диаметр вала в миллиметрах (например, 25 или 42.5) и нажмите «Рассчитать».")

    def set_text(self, content):
        self.result_text.config(state=tk.NORMAL)
        self.result_text.delete("1.0", tk.END)
        self.result_text.insert(tk.END, content)
        self.result_text.config(state=tk.DISABLED)

    def find_record(self, d):
        for row in self.data:
            if row.get("inclusive_min", False):
                if row["d_min"] <= d <= row["d_max"]:
                    return row
            else:
                if row["d_min"] < d <= row["d_max"]:
                    return row
        return None

    def calculate(self):
        raw_val = self.diam_var.get().strip().replace(",", ".")
        if not raw_val:
            messagebox.showwarning("Внимание", "Введите значение диаметра вала.")
            return

        try:
            d = float(raw_val)
        except ValueError:
            messagebox.showerror("Ошибка ввода", "Диаметр должен быть числом (например: 32 или 45.5).")
            return

        if d < 6 or d > 500:
            messagebox.showwarning("Вне диапазона", "ГОСТ 23360—78 (табл. 2) охватывает диаметры валов от 6 до 500 мм.")
            return

        rec = self.find_record(d)
        if not rec:
            messagebox.showerror("Ошибка", "Подходящий диапазон не найден в базе данных.")
            return

        prefix = "От" if rec.get("inclusive_min") else "Св."
        tol = rec["tol_b"]

        output = (
            f"Диапазон диаметров вала d:   {prefix} {rec['d_min']} до {rec['d_max']} мм\n"
            f"Сечение шпонки (b × h):      {rec['key_section']} мм\n"
            f"{'─' * 52}\n"
            f"1. ШИРИНА ПАЗА b = {rec['b']} мм (предельные отклонения, мм):\n"
            f"   • Свободное соединение:\n"
            f"       Вал (H9):             {tol['free']['shaft']}\n"
            f"       Втулка (D10):         {tol['free']['hub']}\n"
            f"   • Нормальное соединение:\n"
            f"       Вал (N9):             {tol['normal']['shaft']}\n"
            f"       Втулка (Js9):         {tol['normal']['hub']}\n"
            f"   • Плотное соединение:\n"
            f"       Вал и втулка (P9):    {tol['tight']['shaft_and_hub']}\n"
            f"{'─' * 52}\n"
            f"2. ГЛУБИНА ПАЗА (мм):\n"
            f"   • На валу t₁:             {rec['t1']} ({rec['t1_tol']})\n"
            f"   • Во втулке t₂:           {rec['t2']} ({rec['t2_tol']})\n"
            f"{'─' * 52}\n"
            f"3. РАДИУС ЗАКРУГЛЕНИЯ r ИЛИ ФАСКА s₁ × 45° (мм):\n"
            f"   • Не менее:               {rec['r_min']}\n"
            f"   • Не более:               {rec['r_max']}\n"
        )

        self.set_text(output)
        self.btn_copy.config(state=tk.NORMAL)

    def copy_to_clipboard(self):
        text = self.result_text.get("1.0", tk.END).strip()
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        messagebox.showinfo("Скопировано", "Данные скопированы в буфер обмена.")


if __name__ == "__main__":
    root = tk.Tk()
    app = KeywayApp(root)
    root.mainloop()