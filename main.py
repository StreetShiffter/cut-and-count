import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from tkinterdnd2 import TkinterDnD, DND_FILES
from core.license import check_license, activate_key

try:
    from core.excel_reader import read_excel
    from core.parser import calculate
    from core.models import normalize_size
except ImportError as e:
    print(f"❌ Ошибка импорта core-модулей: {e}")
    sys.exit(1)


class SheetCalculatorApp(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        self.title("Cut & Count v1.0")
        self.geometry("400x780")
        self.resizable(False, False)
        self.configure(bg="#1a1a1a")

        self.current_report = None
        self.last_input_path = None
        self.merge_similar = tk.BooleanVar(value=False)

        # === ГЛАВНЫЙ ФРЕЙМ ===
        main_frame = ctk.CTkFrame(self, fg_color="#1a1a1a")
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # --- ЗАГОЛОВОК ---
        ctk.CTkLabel(main_frame, text="✂️ Cut & Count",
                     font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(20, 5))

        ctk.CTkLabel(main_frame, text="⬇ Перетащите Excel-файл в окно",
                     text_color="gray", font=ctk.CTkFont(size=12)).pack(pady=(0, 10))

        # === СЧЁТЧИК ЛИЦЕНЗИИ ===
        self.license_label = ctk.CTkLabel(main_frame, text="",
                                          text_color="#4ade80",
                                          font=ctk.CTkFont(size=11))
        self.license_label.pack(pady=(0, 5))
        self._update_license_label()

        # === КНОПКА ПРОДЛИТЬ ЛИЦЕНЗИЮ ===
        self.btn_extend_license = ctk.CTkButton(main_frame, text="🔑 Продлить лицензию",
                                                command=self.show_extend_window,
                                                height=30, width=200,
                                                fg_color="transparent",
                                                border_width=1,
                                                border_color="#4ade80",
                                                font=ctk.CTkFont(size=11))
        self.btn_extend_license.pack(pady=(0, 10))

        # === КНОПКА ЗАГРУЗКИ ===
        load_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        load_frame.pack(fill="x", padx=20, pady=5)

        self.btn_excel = ctk.CTkButton(load_frame, text="📂 Загрузить документ",
                                       command=self.load_excel, height=45)
        self.btn_excel.pack(fill="x", pady=2)

        # === ГАЛОЧКА "СОЕДИНИТЬ ПОХОЖИЕ" ===
        merge_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        merge_frame.pack(fill="x", padx=20, pady=(10, 5))

        self.chk_merge = ctk.CTkCheckBox(
            merge_frame,
            text="Соединить похожие",
            variable=self.merge_similar,
            command=self._on_merge_toggle,
            font=ctk.CTkFont(size=13)
        )
        self.chk_merge.pack(anchor="w")

        ctk.CTkLabel(
            merge_frame,
            text="Например: 100×200 и 200×100",
            text_color="gray",
            font=ctk.CTkFont(size=11)
        ).pack(anchor="w", padx=28)

        # === РАЗДЕЛИТЕЛЬ ===
        ctk.CTkLabel(main_frame, text="─ РЕЗУЛЬТАТ ─", text_color="gray").pack(pady=(10, 5))

        # === РЕЗУЛЬТАТЫ ===
        self.result_scroll = ctk.CTkScrollableFrame(main_frame, fg_color="transparent", height=280)
        self.result_scroll.pack(fill="both", expand=True, padx=20, pady=5)

        self.placeholder_lbl = ctk.CTkLabel(self.result_scroll,
                                           text="Загрузите Excel-файл\nдля расчёта",
                                           text_color="gray")
        self.placeholder_lbl.pack(pady=60)

        # === ЭКСПОРТ ===
        export_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        export_frame.pack(fill="x", padx=20, pady=(0, 20))
        export_frame.grid_columnconfigure((0, 1), weight=1)

        self.btn_save_img = ctk.CTkButton(export_frame, text="💾 Картинка",
                                          state="disabled", command=self.save_as_image)
        self.btn_save_img.grid(row=0, column=0, padx=(0, 5), sticky="ew")

        self.btn_save_xls = ctk.CTkButton(export_frame, text="📊 Excel",
                                          state="disabled", command=self.save_as_excel)
        self.btn_save_xls.grid(row=0, column=1, padx=(5, 0), sticky="ew")

        # === DRAG-AND-DROP ===
        self.drop_target_register(DND_FILES)
        self.dnd_bind('<<Drop>>', self._on_drop)

        # === ПРОВЕРКА ЛИЦЕНЗИИ ===
        self.after(300, self.check_license_on_start)

    # ================= ЛИЦЕНЗИЯ =================

    def _update_license_label(self):
        """Обновляет счётчик дней лицензии в шапке."""
        info = check_license()
        status = info["status"]
        days = info["days_left"]

        if status == "trial":
            color = "#ef4444" if days <= 2 else "#fbbf24"
            self.license_label.configure(
                text=f"🎁 Пробный период: {days} дн. осталось",
                text_color=color
            )
        elif status == "active":
            color = "#ef4444" if days <= 3 else "#4ade80"
            self.license_label.configure(
                text=f"🔒 Лицензия активна: {days} дн. осталось",
                text_color=color
            )
        else:
            self.license_label.configure(
                text="❌ Лицензия истекла — введите ключ",
                text_color="#ef4444"
            )

    def check_license_on_start(self):
        """Проверяет лицензию при запуске."""
        license_info = check_license()
        if license_info["status"] == "expired":
            self.show_activation_window()

    def show_activation_window(self):
        """Окно ввода ключа активации (при истёкшей лицензии)."""
        from tkinter import Toplevel, Entry, Button, Label
        from core.license import get_user_hwid

        win = Toplevel(self)
        win.title("Активация Cut & Count")
        win.geometry("450x320")
        win.resizable(False, False)
        win.transient(self)
        win.grab_set()

        Label(win, text="Программа заблокирована",
              font=("Arial", 14, "bold")).pack(pady=(20, 5))

        Label(win, text="Введите ключ активации:",
              font=("Arial", 12)).pack(pady=(0, 10))

        key_entry = Entry(win, width=45, font=("Consolas", 13), justify="center")
        key_entry.pack(pady=5)
        key_entry.focus()

        Label(win, text="─" * 40, font=("Arial", 8)).pack(pady=10)

        Label(win, text="ID вашего компьютера:",
              font=("Arial", 10)).pack()

        hwid = get_user_hwid()
        hwid_label = Label(win, text=hwid, font=("Consolas", 9),
                           fg="gray", wraplength=400)
        hwid_label.pack(pady=5)

        Label(win, text="Отправьте этот ID разработчику\nдля получения ключа",
              font=("Arial", 9), fg="gray").pack()

        def on_activate():
            key = key_entry.get().strip()
            result = activate_key(key)

            if result["success"]:
                messagebox.showinfo("Успех", "Программа активирована!")
                self._update_license_label()
                win.destroy()
            elif result["reason"] == "used":
                messagebox.showerror("Ошибка", "Этот ключ уже был использован ранее!")
            else:
                messagebox.showerror("Ошибка",
                                     "Неверный ключ или ключ не для этого ПК.\n"
                                     "Проверьте ID компьютера.")

        Button(win, text="Активировать", command=on_activate,
               font=("Arial", 12, "bold"), bg="#4CAF50", fg="white",
               padx=20, pady=8).pack(pady=15)

        Button(win, text="Выйти", command=self.destroy,
               font=("Arial", 10), bg="#666", fg="white",
               padx=20, pady=5).pack(pady=(0, 10))

    def show_extend_window(self):
        """Окно продления лицензии."""
        from tkinter import Toplevel, Entry, Button, Label
        from core.license import get_user_hwid

        win = Toplevel(self)
        win.title("Продление лицензии")
        win.geometry("450x300")
        win.resizable(False, False)
        win.transient(self)
        win.grab_set()

        Label(win, text="Продление лицензии",
              font=("Arial", 14, "bold")).pack(pady=(20, 5))

        Label(win, text="Введите ключ продления:",
              font=("Arial", 12)).pack(pady=(0, 10))

        key_entry = Entry(win, width=45, font=("Consolas", 13), justify="center")
        key_entry.pack(pady=5)
        key_entry.focus()

        Label(win, text="─" * 40, font=("Arial", 8)).pack(pady=10)

        Label(win, text="ID вашего компьютера:",
              font=("Arial", 10)).pack()

        hwid = get_user_hwid()
        hwid_label = Label(win, text=hwid, font=("Consolas", 9),
                           fg="gray", wraplength=400)
        hwid_label.pack(pady=5)

        Label(win, text="Отправьте этот ID разработчику\nдля получения ключа",
              font=("Arial", 9), fg="gray").pack()

        def on_extend():
            key = key_entry.get().strip()
            result = activate_key(key)

            if result["success"]:
                messagebox.showinfo("Успех", "Лицензия продлена!")
                self._update_license_label()
                win.destroy()
            elif result["reason"] == "used":
                messagebox.showerror("Ошибка", "Этот ключ уже был использован ранее!")
            else:
                messagebox.showerror("Ошибка",
                                     "Неверный ключ или ключ не для этого ПК.\n"
                                     "Проверьте ID компьютера.")

        Button(win, text="Продлить", command=on_extend,
               font=("Arial", 12, "bold"), bg="#4CAF50", fg="white",
               padx=20, pady=8).pack(pady=15)

        Button(win, text="Отмена", command=win.destroy,
               font=("Arial", 10), bg="#666", fg="white",
               padx=20, pady=5).pack(pady=(0, 10))

    # ================= DRAG-AND-DROP =================

    def _on_drop(self, event):
        path = event.data.strip()
        if path.startswith('{') and path.endswith('}'):
            path = path[1:-1]
        if not Path(path).exists():
            return
        if path.lower().endswith(('.xlsx', '.xls')):
            self._process_excel_path(path)
        else:
            messagebox.showwarning("Не тот формат", "Перетащите файл .xlsx или .xls")

    # ================= ЗАГРУЗКА EXCEL =================

    def load_excel(self):
        path = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx *.xls")])
        if path:
            self._process_excel_path(path)

    def _process_excel_path(self, path):
        try:
            rows = read_excel(path)
            self.current_report = calculate(rows)
            self.last_input_path = path
            self._redraw_results()
            self._toggle_export_buttons(True)
        except Exception as e:
            messagebox.showerror("Ошибка чтения Excel", str(e))

    # ================= ПЕРЕКЛЮЧЕНИЕ ГАЛОЧКИ =================

    def _on_merge_toggle(self):
        if self.current_report:
            self._redraw_results()

    # ================= ОТРИСОВКА РЕЗУЛЬТАТОВ =================

    def _redraw_results(self):
        for widget in self.result_scroll.winfo_children():
            widget.destroy()

        if not self.current_report or not self.current_report.pieces:
            ctk.CTkLabel(self.result_scroll, text="⚠️ Маркеры не найдены",
                         text_color="orange").pack(pady=40)
            self._toggle_export_buttons(False)
            return

        merge = self.merge_similar.get()

        grouped = {}
        for p in self.current_report.pieces:
            profile = p.profile
            size = normalize_size(p.size) if merge else p.size
            grouped.setdefault(profile, {})
            grouped[profile][size] = grouped[profile].get(size, 0) + p.quantity

        for profile, sizes in sorted(grouped.items()):
            header = ctk.CTkLabel(self.result_scroll,
                                  text=f"🔹 Профиль {profile.upper()}:",
                                  font=ctk.CTkFont(size=16, weight="bold"), anchor="w")
            header.pack(fill="x", pady=(10, 2))

            total = 0
            for size, qty in sorted(sizes.items()):
                ctk.CTkLabel(self.result_scroll, text=f"{size} — {qty} шт",
                             anchor="w").pack(fill="x", padx=10)
                total += qty

            ctk.CTkLabel(self.result_scroll, text=f"Итого: {total} шт",
                         font=ctk.CTkFont(size=13, slant="italic"),
                         text_color="gray", anchor="w").pack(fill="x", padx=10, pady=(0, 10))

        total_all = sum(sum(sizes.values()) for sizes in grouped.values())
        ctk.CTkLabel(self.result_scroll,
                     text=f"═══════════════════\nВСЕГО ЗАГОТОВОК: {total_all} шт",
                     font=ctk.CTkFont(size=15, weight="bold"),
                     text_color="#4ade80", anchor="w").pack(fill="x", padx=10, pady=(15, 10))

    def _toggle_export_buttons(self, state):
        new_state = "normal" if state else "disabled"
        self.btn_save_img.configure(state=new_state)
        self.btn_save_xls.configure(state=new_state)

    # ================= ЭКСПОРТ =================

    def save_as_image(self):
        if not self.current_report:
            return
        save_path = filedialog.asksaveasfilename(
            defaultextension=".png", filetypes=[("PNG Image", "*.png")],
            initialfile="result.png")
        if not save_path:
            return

        width, height = 400, 600
        img = Image.new('RGB', (width, height), color=(30, 30, 30))
        draw = ImageDraw.Draw(img)
        y = 30
        draw.text((20, y), "CUT & COUNT RESULT", fill=(255, 255, 255))
        y += 40

        try:
            font_title = ImageFont.truetype("arial.ttf", 18)
            font_body = ImageFont.truetype("arial.ttf", 14)
        except IOError:
            font_title = ImageFont.load_default()
            font_body = ImageFont.load_default()

        merge = self.merge_similar.get()
        grouped = {}
        for p in self.current_report.pieces:
            size = normalize_size(p.size) if merge else p.size
            grouped.setdefault(p.profile, {})
            grouped[p.profile][size] = grouped[p.profile].get(size, 0) + p.quantity

        for profile, sizes in sorted(grouped.items()):
            draw.text((20, y), f"Профиль: {profile.upper()}",
                      fill=(100, 200, 255), font=font_title)
            y += 25
            for size, qty in sorted(sizes.items()):
                draw.text((30, y), f"  {size} × {qty} шт",
                          fill=(200, 200, 200), font=font_body)
                y += 20
            y += 15

        total = sum(sum(s.values()) for s in grouped.values())
        draw.text((20, y), f"ВСЕГО: {total} шт",
                  fill=(74, 222, 128), font=font_title)

        img.save(save_path)
        messagebox.showinfo("Успех", f"Сохранено:\n{save_path}")

    def save_as_excel(self):
        if not self.current_report:
            return
        save_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx", filetypes=[("Excel Workbook", "*.xlsx")],
            initialfile="cut_count_result.xlsx")
        if not save_path:
            return

        try:
            import pandas as pd
            merge = self.merge_similar.get()
            data = []
            grouped = {}
            for p in self.current_report.pieces:
                size = normalize_size(p.size) if merge else p.size
                grouped.setdefault(p.profile, {})
                grouped[p.profile][size] = grouped[p.profile].get(size, 0) + p.quantity

            for profile, sizes in sorted(grouped.items()):
                for size, qty in sorted(sizes.items()):
                    data.append({"Профиль": profile.upper(), "Размер": size, "Количество": qty})
            df = pd.DataFrame(data)
            df.to_excel(save_path, index=False)
            messagebox.showinfo("Успех", f"Excel сохранён:\n{save_path}")
        except Exception as e:
            messagebox.showerror("Ошибка сохранения", str(e))


if __name__ == "__main__":
    app = SheetCalculatorApp()
    app.mainloop()