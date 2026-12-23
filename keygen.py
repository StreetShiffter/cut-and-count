import sys
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
from dotenv import load_dotenv
import os

# Загружаем .env из корня проекта
load_dotenv(Path(__file__).parent / ".env")

from core.license import generate_key, verify_key, get_hwid


class KeyGenApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        self.title("🔑 KeyGen — Cut & Count")
        self.geometry("520x580")  # Увеличил высоту под новое поле
        self.resizable(False, False)

        # Проверка соли при старте
        self.secret = os.getenv("SECRET_SALT")
        if not self.secret:
            messagebox.showerror("Ошибка", "SECRET_SALT не найден в .env файле!")
            self.destroy()
            return

        # === ЗАГОЛОВОК ===
        ctk.CTkLabel(self, text="🔑 Генератор ключей",
                     font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(20, 5))

        ctk.CTkLabel(self, text=f"Соль: {self.secret[:8]}... (загружена)",
                     text_color="gray", font=ctk.CTkFont(size=11)).pack(pady=(0, 15))

        # === БЛОК ГЕНЕРАЦИИ ===
        gen_frame = ctk.CTkFrame(self, fg_color="transparent")
        gen_frame.pack(fill="x", padx=30, pady=10)

        ctk.CTkLabel(gen_frame, text="Срок действия (дней):",
                     font=ctk.CTkFont(size=14)).pack(anchor="w", pady=(0, 5))

        self.days_entry = ctk.CTkEntry(gen_frame, placeholder_text="30",
                                       font=ctk.CTkFont(size=16), height=40)
        self.days_entry.pack(fill="x", pady=(0, 10))
        self.days_entry.insert(0, "30")

        # Быстрые кнопки
        quick_frame = ctk.CTkFrame(gen_frame, fg_color="transparent")
        quick_frame.pack(fill="x", pady=(0, 10))

        for days in [7, 30, 90, 365]:
            btn = ctk.CTkButton(quick_frame, text=f"{days}д", width=60,
                                command=lambda d=days: self.days_entry.delete(0, tk.END) or self.days_entry.insert(0, str(d)))
            btn.pack(side="left", padx=5)

        # === НОВОЕ ПОЛЕ: HWID КЛИЕНТА ===
        ctk.CTkLabel(gen_frame, text="ID компьютера клиента (опционально):",
                     font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(15, 5))

        self.hwid_entry = ctk.CTkEntry(gen_frame,
                                       placeholder_text="Вставьте HWID от клиента",
                                       font=ctk.CTkFont(size=12, family="Consolas"),
                                       height=35)
        self.hwid_entry.pack(fill="x", pady=(0, 5))

        ctk.CTkLabel(gen_frame,
                     text="Если оставить пустым — ключ будет универсальным",
                     text_color="gray", font=ctk.CTkFont(size=10)).pack(anchor="w", pady=(0, 10))
        # === КОНЕЦ НОВОГО ПОЛЯ ===

        # Кнопка "Скопировать мой HWID" (для тестирования)
        btn_my_hwid = ctk.CTkButton(gen_frame, text="📋 Скопировать мой HWID",
                                    command=self.copy_my_hwid, height=30,
                                    fg_color="transparent", border_width=1,
                                    font=ctk.CTkFont(size=11))
        btn_my_hwid.pack(fill="x", pady=(0, 10))

        self.btn_generate = ctk.CTkButton(gen_frame, text="⚡ Сгенерировать ключ",
                                          command=self.generate, height=45,
                                          font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_generate.pack(fill="x", pady=(10, 0))

        # === РЕЗУЛЬТАТ ===
        result_frame = ctk.CTkFrame(self, fg_color="transparent")
        result_frame.pack(fill="x", padx=30, pady=(20, 10))

        ctk.CTkLabel(result_frame, text="Сгенерированный ключ:",
                     font=ctk.CTkFont(size=14)).pack(anchor="w", pady=(0, 5))

        self.key_entry = ctk.CTkEntry(result_frame, font=ctk.CTkFont(size=16, family="Consolas"),
                                      height=45, state="readonly")
        self.key_entry.pack(fill="x", pady=(0, 10))

        # Кнопки действий
        action_frame = ctk.CTkFrame(result_frame, fg_color="transparent")
        action_frame.pack(fill="x")

        self.btn_copy = ctk.CTkButton(action_frame, text="📋 Копировать",
                                      command=self.copy_key, state="disabled", width=150)
        self.btn_copy.pack(side="left", padx=(0, 10))

        self.btn_verify = ctk.CTkButton(action_frame, text="✅ Проверить",
                                        command=self.verify_key, state="disabled", width=150)
        self.btn_verify.pack(side="left")

        # === БЛОК ПРОВЕРКИ КЛЮЧА ===
        check_frame = ctk.CTkFrame(self, fg_color="transparent")
        check_frame.pack(fill="x", padx=30, pady=(20, 10))

        ctk.CTkLabel(check_frame, text="Проверить существующий ключ:",
                     font=ctk.CTkFont(size=14)).pack(anchor="w", pady=(0, 5))

        self.check_entry = ctk.CTkEntry(check_frame, placeholder_text="CUT-YYYYMMDD-XXXXXXXX",
                                        font=ctk.CTkFont(size=14, family="Consolas"), height=40)
        self.check_entry.pack(fill="x", pady=(0, 10))

        self.btn_check = ctk.CTkButton(check_frame, text="🔍 Проверить ключ",
                                       command=self.check_external_key, height=40)
        self.btn_check.pack(fill="x")

        # === СТАТУС ===
        self.status_label = ctk.CTkLabel(self, text="", text_color="gray",
                                         font=ctk.CTkFont(size=12))
        self.status_label.pack(pady=(15, 20))

    def copy_my_hwid(self):
        """Копирует HWID твоего компьютера в буфер обмена."""
        hwid = get_hwid()
        self.clipboard_clear()
        self.clipboard_append(hwid)
        self.status_label.configure(text=f"📋 HWID скопирован: {hwid[:20]}...",
                                    text_color="#60a5fa")

    def generate(self):
        """Генерирует ключ."""
        try:
            days = int(self.days_entry.get())
            if days <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Ошибка", "Введите положительное число дней!")
            return

        # Получаем HWID из поля (если заполнено)
        hwid = self.hwid_entry.get().strip() if self.hwid_entry.get().strip() else None

        # Генерируем ключ
        if hwid:
            key = generate_key(days, hwid)
        else:
            key = generate_key(days)

        # Показываем ключ
        self.key_entry.configure(state="normal")
        self.key_entry.delete(0, tk.END)
        self.key_entry.insert(0, key)
        self.key_entry.configure(state="readonly")

        # Активируем кнопки
        self.btn_copy.configure(state="normal")
        self.btn_verify.configure(state="normal")

        # Парсим дату для статуса
        date_part = key.split('-')[1]
        expiry = f"{date_part[6:]}.{date_part[4:6]}.{date_part[:4]}"

        if hwid:
            self.status_label.configure(
                text=f"✅ Ключ привязан к ПК. Действует до {expiry}",
                text_color="#4ade80"
            )
        else:
            self.status_label.configure(
                text=f"✅ Ключ универсальный. Действует до {expiry}",
                text_color="#4ade80"
            )

    def copy_key(self):
        """Копирует ключ в буфер обмена."""
        key = self.key_entry.get()
        if key:
            self.clipboard_clear()
            self.clipboard_append(key)
            self.status_label.configure(text="📋 Ключ скопирован в буфер обмена!",
                                        text_color="#60a5fa")

    def verify_key(self):
        """Проверяет только что сгенерированный ключ."""
        key = self.key_entry.get()
        if not key:
            return

        # Для проверки берём HWID из поля (если есть) или текущий ПК
        hwid = self.hwid_entry.get().strip() or get_hwid()
        end_date = verify_key(key, hwid)
        if end_date:
            self.status_label.configure(
                text=f"✅ Ключ валиден. Действует до {end_date.strftime('%d.%m.%Y')}",
                text_color="#4ade80"
            )
        else:
            self.status_label.configure(text="❌ Ключ недействителен!",
                                        text_color="#ef4444")

    def check_external_key(self):
        """Проверяет ключ, введённый вручную."""
        key = self.check_entry.get().strip()
        if not key:
            messagebox.showwarning("Ошибка", "Введите ключ для проверки!")
            return

        # Проверяем с HWID текущего ПК
        current_hwid = get_hwid()
        end_date = verify_key(key, current_hwid)
        if end_date:
            days_left = (end_date - datetime.now()).days
            messagebox.showinfo("Результат",
                                f"✅ Ключ действителен!\n\n"
                                f"Действует до: {end_date.strftime('%d.%m.%Y')}\n"
                                f"Осталось дней: {days_left}")
        else:
            messagebox.showerror("Результат", "❌ Ключ недействителен или истёк!")


if __name__ == "__main__":
    app = KeyGenApp()
    app.mainloop()