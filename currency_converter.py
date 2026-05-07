import json
import os
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime
from urllib.request import urlopen
from urllib.error import URLError, HTTPError

# Путь к файлу истории
HISTORY_FILE = "history.json"


def load_history():
    """Загружает историю из history.json. Возвращает пустой список при ошибке."""
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Проверка структуры записи
            return [r for r in data if isinstance(r, dict) and 
                   "timestamp" in r and "amount" in r and "from" in r and "to" in r and "result" in r]
    except (json.JSONDecodeError, OSError):
        return []


def save_history(history):
    """Сохраняет историю в history.json."""
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)
        return True
    except OSError as e:
        messagebox.showerror("Ошибка сохранения", f"Не удалось сохранить историю: {e}")
        return False


def fetch_exchange_rates():
    """Получает актуальные курсы через API. Возвращает словарь {"EUR": 0.93, ...} или None при ошибке."""
    try:
        with urlopen("https://api.exchangerate-api.com/v4/latest/USD") as response:
            data = json.loads(response.read().decode("utf-8"))
            return data.get("rates", {})
    except (URLError, HTTPError, json.JSONDecodeError) as e:
        messagebox.showerror("Ошибка API", f"Не удалось получить курсы валют:\n{e}")
        return None


def convert(amount, from_currency, to_currency, rates):
    """Конвертирует сумму через USD как промежуточную валюту."""
    if from_currency == "USD":
        usd_amount = amount
    elif from_currency in rates:
        usd_amount = amount / rates[from_currency]
    else:
        return None

    if to_currency == "USD":
        return usd_amount
    elif to_currency in rates:
        return usd_amount * rates[to_currency]
    else:
        return None


class CurrencyConverterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Currency Converter")
        self.root.geometry("850x600")

        # Загрузка истории
        self.history = load_history()

        # Получение курсов
        self.rates = fetch_exchange_rates()
        if self.rates is None:
            self.rates = {}
            messagebox.showwarning("Внимание", "Курсы валют недоступны. Работа в автономном режиме (только история).")

        # Список валют (подмножество для удобства)
        self.currencies = sorted([
            "USD", "EUR", "GBP", "JPY", "CAD", "AUD", "CHF", "CNY", "INR", "BRL", "RUB", "KRW", "MXN", "SGD", "NZD"
        ])

        # --- Фрейм ввода ---
        input_frame = ttk.LabelFrame(root, text="Конвертировать", padding=10)
        input_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(input_frame, text="Сумма:", width=12).grid(row=0, column=0, sticky="w")
        self.amount_entry = ttk.Entry(input_frame, width=15)
        self.amount_entry.grid(row=0, column=1, padx=5, pady=2)

        ttk.Label(input_frame, text="Из:", width=12).grid(row=1, column=0, sticky="w")
        self.from_var = tk.StringVar(value="USD")
        self.from_combo = ttk.Combobox(input_frame, textvariable=self.from_var, values=self.currencies, state="readonly", width=13)
        self.from_combo.grid(row=1, column=1, padx=5, pady=2)

        ttk.Label(input_frame, text="В:", width=12).grid(row=2, column=0, sticky="w")
        self.to_var = tk.StringVar(value="EUR")
        self.to_combo = ttk.Combobox(input_frame, textvariable=self.to_var, values=self.currencies, state="readonly", width=13)
        self.to_combo.grid(row=2, column=1, padx=5, pady=2)

        ttk.Button(input_frame, text="Конвертировать", command=self.convert_currency).grid(
            row=3, column=0, columnspan=2, pady=10
        )

        # --- Таблица истории ---
        columns = ("timestamp", "amount", "from", "to", "result")
        self.tree = ttk.Treeview(root, columns=columns, show="headings", height=15)
        self.tree.heading("timestamp", text="Дата и время")
        self.tree.heading("amount", text="Сумма")
        self.tree.heading("from", text="Из")
        self.tree.heading("to", text="В")
        self.tree.heading("result", text="Результат")
        self.tree.column("timestamp", width=150)
        self.tree.column("amount", width=100)
        self.tree.column("from", width=80)
        self.tree.column("to", width=80)
        self.tree.column("result", width=120)
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)

        # --- Кнопки управления ---
        btn_frame = ttk.Frame(root)
        btn_frame.pack(pady=5)

        ttk.Button(btn_frame, text="Очистить историю", command=self.clear_history).pack(side="left", padx=5)

        # Заполнить таблицу
        self.refresh_history()

    def validate_input(self):
        """Проверяет корректность ввода и возвращает (is_valid, error_msg)."""
        amount_str = self.amount_entry.get().strip()
        from_curr = self.from_var.get().strip()
        to_curr = self.to_var.get().strip()

        if not amount_str:
            return False, "Сумма обязательна."
        if not from_curr or not to_curr:
            return False, "Выберите обе валюты."
        if from_curr == to_curr:
            return False, "Валюты должны отличаться."

        try:
            amount = float(amount_str)
            if amount <= 0:
                return False, "Сумма должна быть положительным числом."
        except ValueError:
            return False, "Сумма должна быть числом."

        return True, ""

    def convert_currency(self):
        is_valid, msg = self.validate_input()
        if not is_valid:
            messagebox.showerror("Ошибка ввода", msg)
            return

        amount = float(self.amount_entry.get().strip())
        from_curr = self.from_var.get()
        to_curr = self.to_var.get()

        if not self.rates:
            messagebox.showerror("Ошибка", "Курсы валют недоступны. Проверьте интернет-соединение.")
            return

        result = convert(amount, from_curr, to_curr, self.rates)
        if result is None:
            messagebox.showerror("Ошибка", f"Конвертация {from_curr} → {to_curr} невозможна.")
            return

        # Добавление в историю
        record = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "amount": amount,
            "from": from_curr,
            "to": to_curr,
            "result": round(result, 6),
            "rate": round(result / amount, 6) if amount != 0 else 0
        }
        self.history.append(record)
        if save_history(self.history):
            self.refresh_history()
            messagebox.showinfo("Успех", f"{amount} {from_curr} = {result:.6f} {to_curr}")
        else:
            messagebox.showerror("Ошибка", "Не удалось сохранить историю.")

    def refresh_history(self):
        # Очистка таблицы
        for item in self.tree.get_children():
            self.tree.delete(item)
        # Заполнение
        for record in self.history:
            self.tree.insert("", tk.END, values=(
                record["timestamp"],
                record["amount"],
                record["from"],
                record["to"],
                record["result"]
            ))

    def clear_history(self):
        if not self.history:
            messagebox.showinfo("Информация", "История уже пуста.")
            return
        if messagebox.askyesno("Подтверждение", "Очистить всю историю? Это нельзя отменить."):
            self.history = []
            save_history(self.history)
            self.refresh_history()
            messagebox.showinfo("Успех", "История очищена.")


if __name__ == "__main__":
    root = tk.Tk()
    app = CurrencyConverterApp(root)
    root.mainloop()
