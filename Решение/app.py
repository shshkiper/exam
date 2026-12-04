
import os
import tkinter as tk
from tkinter import messagebox, ttk

from PIL import Image, ImageTk

import database

# вход с пазлом, окно пользователя и админка
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
CORRECT_ORDER = [1, 2, 3, 4]  # 1 - слева вверху, 2 - справа вверху, 3 - слева внизу, 4 - справа внизу


# Окно авторизации логин, пароль и капча-пазл из 4 фрагментов
class LoginWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Авторизация")
        self.resizable(False, False)
        self.current_order = [3, 1, 4, 2]
        self.selected_cell = None
        self.images = {}
        self.cell_buttons = []
        self.build()

    def build(self):
        frame = tk.Frame(self, padx=15, pady=15)
        frame.pack()

        tk.Label(frame, text="Логин:").grid(row=0, column=0, sticky="e", pady=3)
        self.login_entry = tk.Entry(frame, width=30)
        self.login_entry.grid(row=0, column=1, pady=3)

        tk.Label(frame, text="Пароль:").grid(row=1, column=0, sticky="e", pady=3)
        self.password_entry = tk.Entry(frame, width=30, show="*")
        self.password_entry.grid(row=1, column=1, pady=3)

        tk.Label(frame, text="Соберите картинку: щёлкните по двум фрагментам, чтобы поменять их местами.").grid(row=2, column=0, columnspan=2, pady=(10, 5))

        puzzle_frame = tk.Frame(frame)
        puzzle_frame.grid(row=3, column=0, columnspan=2)
        for index in range(4):
            button = tk.Button(puzzle_frame, command=lambda i=index: self.swap_fragment(i))
            button.grid(row=index // 2, column=index % 2, padx=2, pady=2)
            self.cell_buttons.append(button)
        self.draw_puzzle()

        tk.Button(frame, text="Проверить пазл", width=25, command=self.check_puzzle).grid(row=4, column=0, columnspan=2, pady=(8, 3))
        tk.Button(frame, text="Войти", width=25, command=self.login).grid(row=5, column=0, columnspan=2, pady=3)

    def load_image(self, number):
        if number not in self.images:
            image = Image.open(os.path.join(ASSETS_DIR, str(number) + ".png")).resize((150, 150))
            self.images[number] = ImageTk.PhotoImage(image)
        return self.images[number]

    def draw_puzzle(self):
        for index, number in enumerate(self.current_order):
            self.cell_buttons[index].config(image=self.load_image(number), text="")

    # Клик по двум фрагментам меняет их местами, первый клик только выделяет ячейку
    def swap_fragment(self, index):
        if self.selected_cell is None:
            self.selected_cell = index
            self.cell_buttons[index].config(relief="sunken")
            return
        first = self.selected_cell
        self.cell_buttons[first].config(relief="raised")
        self.selected_cell = None
        self.current_order[first], self.current_order[index] = self.current_order[index], self.current_order[first]
        self.draw_puzzle()

    def check_puzzle(self):
        if self.current_order == CORRECT_ORDER:
            messagebox.showinfo("Информация", "Пазл собран верно")
        else:
            messagebox.showwarning("Предупреждение", "Пазл собран неверно. Поменяйте фрагменты местами и попробуйте ещё раз")

    # Проверка входа: пустые поля, блокировка, пазл и пароль
    # Неудачная попытка считается, после 3 подряд аккаунт блокируется 
    def login(self):
        login = self.login_entry.get().strip()
        password = self.password_entry.get().strip()
        if not login or not password:
            messagebox.showerror("Ошибка", "Поля «Логин» и «Пароль» должны быть обязательными для заполнения")
            return
        try:
            user = database.get_user_by_login(login)
            if user is not None and user["is_blocked"]:
                messagebox.showerror("Ошибка", "Вы заблокированы. Обратитесь к администратору")
                return
            puzzle_ok = self.current_order == CORRECT_ORDER
            password_ok = user is not None and user["password_hash"] == database.hash_password(password)
            if not puzzle_ok or not password_ok:
                if user is not None:
                    blocked = database.register_failed_attempt(user["id"])
                    if blocked:
                        messagebox.showerror("Ошибка", "Вы заблокированы. Обратитесь к администратору")
                        return
                if not puzzle_ok:
                    messagebox.showerror("Ошибка", "Пазл собран неверно. Пожалуйста проверьте ещё раз расположение фрагментов")
                else:
                    messagebox.showerror("Ошибка", "Вы ввели неверный логин или пароль. Пожалуйста проверьте ещё раз введенные данные")
                return
            database.reset_failed_attempts(user["id"])
            messagebox.showinfo("Информация", "Вы успешно авторизовались")
            self.destroy()
            if user["role"] == "Администратор":
                AdminWindow(user).mainloop()
            else:
                UserWindow(user).mainloop()
        except Exception as error:
            messagebox.showerror("Ошибка", "Ошибка работы с базой данных: " + str(error))


# Простое окно обычного пользователя: кто вошёл и кнопка выхода
class UserWindow(tk.Tk):
    def __init__(self, user):
        super().__init__()
        self.title("Рабочий стол пользователя")
        self.geometry("450x250")
        tk.Label(self, text="Вы вошли как " + user["login"], font=("Arial", 12)).pack(pady=15)
        tk.Button(self, text="Выйти", width=25, command=self.logout).pack(pady=10)

    def logout(self):
        self.destroy()
        LoginWindow().mainloop()


# таблица всех пользователей и форма для добавления/правки
class AdminWindow(tk.Tk):
    def __init__(self, user):
        super().__init__()
        self.title("Рабочий стол администратора")
        self.geometry("650x430")
        self.selected_id = None

        self.tree = ttk.Treeview(self, columns=("id", "login", "role", "blocked"), show="headings", height=10)
        for column, title in (("id", "Код"), ("login", "Логин"), ("role", "Роль"), ("blocked", "Заблокирован")):
            self.tree.heading(column, text=title)
            self.tree.column(column, width=130)
        self.tree.pack(fill="x", padx=10, pady=10)
        self.tree.bind("<<TreeviewSelect>>", self.select_user)

        form = tk.Frame(self)
        form.pack(padx=10, anchor="w")
        tk.Label(form, text="Логин:").grid(row=0, column=0, sticky="e", pady=3)
        self.login_entry = tk.Entry(form, width=30)
        self.login_entry.grid(row=0, column=1, pady=3)
        tk.Label(form, text="Пароль:").grid(row=1, column=0, sticky="e", pady=3)
        self.password_entry = tk.Entry(form, width=30, show="*")
        self.password_entry.grid(row=1, column=1, pady=3)
        tk.Label(form, text="Роль:").grid(row=2, column=0, sticky="e", pady=3)
        self.role_box = ttk.Combobox(form, values=("Администратор", "Пользователь"), state="readonly", width=27)
        self.role_box.grid(row=2, column=1, pady=3)
        self.role_box.set("Пользователь")
        self.blocked_var = tk.IntVar()
        tk.Checkbutton(form, text="Заблокирован", variable=self.blocked_var).grid(row=3, column=1, sticky="w", pady=3)

        buttons = tk.Frame(self)
        buttons.pack(pady=10)
        tk.Button(buttons, text="Добавить пользователя", width=24, command=self.add_user).pack(side="left", padx=5)
        tk.Button(buttons, text="Сохранить изменения", width=24, command=self.save_user).pack(side="left", padx=5)
        tk.Button(buttons, text="Выйти", width=24, command=self.logout).pack(side="left", padx=5)
        self.refresh()

    # список пользователей из базы и повторное заполнение таблицы
    def refresh(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        try:
            for user in database.list_users():
                self.tree.insert("", "end", values=(user["id"], user["login"], user["role"], "Да" if user["is_blocked"] else "Нет"))
        except Exception as error:
            messagebox.showerror("Ошибка", "Не удалось загрузить пользователей: " + str(error))

    def logout(self):
        self.destroy()
        LoginWindow().mainloop()

    def select_user(self, event=None):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        self.selected_id = int(values[0])
        self.login_entry.delete(0, "end")
        self.login_entry.insert(0, values[1])
        self.password_entry.delete(0, "end")
        self.role_box.set(values[2])
        self.blocked_var.set(1 if values[3] == "Да" else 0)

    def read_form(self):
        login = self.login_entry.get().strip()
        password = self.password_entry.get().strip()
        if not login:
            messagebox.showerror("Ошибка", "Поле «Логин» должно быть обязательным для заполнения")
            return None
        return login, password, self.role_box.get(), bool(self.blocked_var.get())

    # проверяю обязательные поля и что логин ещё не занят
    def add_user(self):
        data = self.read_form()
        if data is None:
            return
        login, password, role, blocked = data
        if not password:
            messagebox.showerror("Ошибка", "Поле «Пароль» должно быть обязательным для заполнения")
            return
        try:
            user_id = database.create_user(login, password, role)
            if user_id is None:
                messagebox.showerror("Ошибка", "Пользователь с указанным логином уже существует")
                return
            if blocked:
                database.update_user(user_id, login, "", role, True)
            messagebox.showinfo("Информация", "Пользователь добавлен")
            self.refresh()
        except Exception as error:
            messagebox.showerror("Ошибка", "Не удалось добавить пользователя: " + str(error))

    # Сохранение правок выбранного пользователя; пустой пароль значит не менять
    def save_user(self):
        if self.selected_id is None:
            messagebox.showwarning("Предупреждение", "Сначала выберите пользователя в списке")
            return
        data = self.read_form()
        if data is None:
            return
        login, password, role, blocked = data
        try:
            if not database.update_user(self.selected_id, login, password, role, blocked):
                messagebox.showerror("Ошибка", "Пользователь с указанным логином уже существует")
                return
            messagebox.showinfo("Информация", "Данные пользователя изменены")
            self.refresh()
        except Exception as error:
            messagebox.showerror("Ошибка", "Не удалось изменить пользователя: " + str(error))


# Точка входа приложения - окно авторизации
if __name__ == "__main__":
    try:
        LoginWindow().mainloop()
    except Exception as error:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Ошибка", "Не удалось запустить приложение: " + str(error))
