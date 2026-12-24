import sys
from pathlib import Path
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from core.license import generate_key, verify_key, get_hwid, SECRET_SALT


class KeyGenApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        self.title("🔑 KeyGen — Cut & Count (Pro)")
        self.geometry("550x650")
        self.resizable(False, False)

        if not SECRET_SALT:
            messagebox.showerror("Ошибка", "Соль не инициализирована в core/license.py!")
            self.destroy()
            return

        # === ЗАГОЛОВОК ===
        ctk.CTkLabel(self, text="🔑 Генератор ключей",
                     font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(20, 5))

        ctk.CTkLabel(self, text=f"Соль: {SECRET_SALT[:8]}... (загружена из кода)",
                     text_color="gray", font=ctk.CTkFont(size=11)).pack(pady=(0, 15))

        # === БЛОК ПАРАМЕТРОВ ===
        gen_frame = ctk.CTkFrame(self, fg_color="transparent")
        gen_frame.pack(fill="x", padx=30, pady=10)

        ctk.CTkLabel(gen_frame, text="Дата активации (ДД.ММ.ГГГГ):",
                     font=ctk.CTkFont(size=14)).pack(anchor="w", pady=(0, 5))

        self.date_entry = ctk.CTkEntry(gen_frame, placeholder_text="24.12.2026",
                                       font=ctk.CTkFont(size=16), height=40)
        self.date_entry.pack(fill="x", pady=(0, 10))
        self.date_entry.insert(0, datetime.now().strftime("%d.%m.%Y"))

        ctk.CTkLabel(gen_frame, text="Срок действия (дней):",
                     font=ctk.CTkFont(size=14)).pack(anchor="w", pady=(0, 5))

        self.days_entry = ctk.CTkEntry(gen_frame, placeholder_text="30",
                                       font=ctk.CTkFont(size=16), height=40)
        self.days_entry.pack(fill="x", pady=(0, 10))
        self.days_entry.insert(0, "30")

        quick_frame = ctk.CTkFrame(gen_frame, fg_color="transparent")
        quick_frame.pack(fill="x", pady=(0, 10))

        for days in [7, 14, 30, 90, 365]:
            btn = ctk.CTkButton(quick_frame, text=f"{days}д", width=60,
                                command=lambda d=days: self.days_entry.delete(0, tk.END) or self.days_entry.insert(0, str(d)))
            btn.pack(side="left", padx=5)

        ctk.CTkLabel(gen_frame, text="ID компьютера клиента (ОБЯЗАТЕЛЬНО):",
                     font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", pady=(15, 5))

        self.hwid_entry = ctk.CTkEntry(gen_frame,
                                       placeholder_text="Вставьте HWID от клиента",
                                       font=ctk.CTkFont(size=12, family="Consolas"),
                                       height=35)
        self.hwid_entry.pack(fill="x", pady=(0, 5))

        btn_my_hwid = ctk.CTkButton(gen_frame, text="📋 Скопировать МОЙ HWID (для теста)",
                                    command=self.copy_my_hwid, height=30,
                                    fg_color="transparent", border_width=1,
                                    font=ctk.CTkFont(size=11))
        btn_my_hwid.pack(fill="x", pady=(0, 10))

        self.is_extension_var = tk.BooleanVar(value=False)
        chk_ext = ctk.CTkCheckBox(gen_frame, text="🚑 Ключ продления (Force Majeure) — прибавляет дни",
                                  variable=self.is_extension_var,
                                  font=ctk.CTkFont(size=13))
        chk_ext.pack(anchor="w", pady=(10, 0))

        self.btn_generate = ctk.CTkButton(gen_frame, text="⚡ Сгенерировать ключ",
                                          command=self.generate, height=45,
                                          font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_generate.pack(fill="x", pady=(20, 0))

        # === РЕЗУЛЬТАТ ===
        result_frame = ctk.CTkFrame(self, fg_color="transparent")
        result_frame.pack(fill="x", padx=30, pady=(20, 10))

        ctk.CTkLabel(result_frame, text="Готовый ключ:",
                     font=ctk.CTkFont(size=14)).pack(anchor="w", pady=(0, 5))

        # ВАЖНО: state="disabled" вместо "readonly" — позволяет копировать через Ctrl+C
        self.key_entry = ctk.CTkEntry(result_frame, font=ctk.CTkFont(size=14, family="Consolas"),
                                      height=45, state="disabled")
        self.key_entry.pack(fill="x", pady=(0, 10))

        # Биндинг Ctrl+C на поле ключа
        self.key_entry.bind("<Control-c>", lambda e: self.copy_key())

        self.btn_copy = ctk.CTkButton(result_frame, text="📋 Копировать ключ",
                                      command=self.copy_key, state="disabled")
        self.btn_copy.pack(fill="x")

        # Биндинг Ctrl+C на всё окно (на случай если фокус не на поле)
        self.bind("<Control-c>", lambda e: self.copy_key())

        # === СТАТУС ===
        self.status_label = ctk.CTkLabel(self, text="", text_color="gray",
                                         font=ctk.CTkFont(size=12))
        self.status_label.pack(pady=(15, 20))

    def copy_my_hwid(self):
        hwid = get_hwid()
        self.clipboard_clear()
        self.clipboard_append(hwid)
        self.hwid_entry.delete(0, tk.END)
        self.hwid_entry.insert(0, hwid)
        self.status_label.configure(text=f"📋 Твой HWID скопирован и вставлен в поле",
                                    text_color="#60a5fa")

    def generate(self):
        try:
            days = int(self.days_entry.get())
            if days <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Ошибка", "Введите положительное число дней!")
            return

        hwid = self.hwid_entry.get().strip()
        if not hwid:
            messagebox.showerror("Ошибка", "HWID клиента обязателен для жёсткой привязки!")
            return

        is_ext = self.is_extension_var.get()

        if is_ext:
            start_date = datetime.now()
        else:
            date_str = self.date_entry.get().strip()
            try:
                start_date = datetime.strptime(date_str, "%d.%m.%Y")
            except ValueError:
                messagebox.showerror("Ошибка", "Неверный формат даты! Нужно ДД.ММ.ГГГГ")
                return

        key = generate_key(days, start_date, hwid, is_ext)

        # ВАЖНО: переключить в normal → вставить → переключить обратно в disabled
        self.key_entry.configure(state="normal")
        self.key_entry.delete(0, tk.END)
        self.key_entry.insert(0, key)
        self.key_entry.configure(state="disabled")

        self.btn_copy.configure(state="normal")

        if is_ext:
            self.status_label.configure(
                text=f"🚑 EXT-ключ на {days} дн. (Действует 5 минут с момента создания!)",
                text_color="#fbbf24"
            )
        else:
            end_date = start_date + timedelta(days=days)
            self.status_label.configure(
                text=f"✅ Стандартный ключ. До: {end_date.strftime('%d.%m.%Y')} ({days} дн.)",
                text_color="#4ade80"
            )

    def copy_key(self):
        key = self.key_entry.get()
        if key:
            self.clipboard_clear()
            self.clipboard_append(key)
            self.status_label.configure(text="📋 Ключ скопирован в буфер обмена!",
                                        text_color="#60a5fa")


if __name__ == "__main__":
    app = KeyGenApp()
    app.mainloop()