import customtkinter as ctk
import json
import os
from cryptography.fernet import Fernet
from tkinter import messagebox, filedialog
import pyperclip

# ===== НАСТРОЙКИ =====
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

DATA_FILE = "passwords.json"
KEY_FILE = "key.key"

# ===== ШИФРОВАНИЕ =====
def load_or_create_key():
    if os.path.exists(KEY_FILE):
        with open(KEY_FILE, "rb") as f:
            return f.read()
    else:
        key = Fernet.generate_key()
        with open(KEY_FILE, "wb") as f:
            f.write(key)
        return key

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"master": "", "email": "", "passwords": {}}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

cipher = Fernet(load_or_create_key())

# ===== ФУНКЦИИ БАЗЫ =====
def get_passwords():
    data = load_data()
    decrypted = {}
    for site, entry in data.get("passwords", {}).items():
        try:
            decrypted[site] = {
                "login": cipher.decrypt(entry["login"].encode()).decode(),
                "password": cipher.decrypt(entry["password"].encode()).decode(),
                "email": cipher.decrypt(entry["email"].encode()).decode() if entry.get("email") else ""
            }
        except:
            decrypted[site] = {"login": "ошибка", "password": "ошибка", "email": ""}
    return decrypted

def add_password(site, login, password, email=""):
    data = load_data()
    data["passwords"][site] = {
        "login": cipher.encrypt(login.encode()).decode(),
        "password": cipher.encrypt(password.encode()).decode(),
        "email": cipher.encrypt(email.encode()).decode() if email else ""
    }
    save_data(data)
    update_list()

def delete_password(site):
    data = load_data()
    if site in data["passwords"]:
        del data["passwords"][site]
        save_data(data)
        update_list()

def export_data():
    passwords = get_passwords()
    if not passwords:
        messagebox.showinfo("экспорт", "нет данных для экспорта")
        return
    
    data = load_data()
    email = data.get("email", "не указан")
    
    with open("passwords_export.txt", "w", encoding="utf-8") as f:
        f.write("===== экспорт паролей =====\n")
        f.write(f"email: {email}\n\n")
        for site, entry in passwords.items():
            f.write(f"сайт: {site}\n")
            f.write(f"логин: {entry['login']}\n")
            f.write(f"пароль: {entry['password']}\n")
            if entry.get("email"):
                f.write(f"email: {entry['email']}\n")
            f.write("-" * 30 + "\n")
    messagebox.showinfo("экспорт", "данные сохранены в passwords_export.txt")

def import_data():
    file_path = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
    if not file_path:
        return
    
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            imported = json.load(f)
        
        if "passwords" not in imported:
            messagebox.showerror("ошибка", "неверный формат файла")
            return
        
        data = load_data()
        for site, entry in imported["passwords"].items():
            if site not in data["passwords"]:
                data["passwords"][site] = entry
        save_data(data)
        update_list()
        messagebox.showinfo("импорт", f"импортировано {len(imported['passwords'])} записей")
    except Exception as e:
        messagebox.showerror("ошибка", str(e))

def copy_password(site):
    passwords = get_passwords()
    if site in passwords:
        pyperclip.copy(passwords[site]["password"])
        status_label.configure(text=f"✅ пароль для {site} скопирован", text_color="green")
        main.after(3000, lambda: status_label.configure(text="", text_color="white"))
    else:
        status_label.configure(text="❌ сайт не найден", text_color="red")

def copy_login(site):
    passwords = get_passwords()
    if site in passwords:
        pyperclip.copy(passwords[site]["login"])
        status_label.configure(text=f"✅ логин для {site} скопирован", text_color="green")
        main.after(3000, lambda: status_label.configure(text="", text_color="white"))
    else:
        status_label.configure(text="❌ сайт не найден", text_color="red")

def copy_email(site):
    passwords = get_passwords()
    if site in passwords and passwords[site].get("email"):
        pyperclip.copy(passwords[site]["email"])
        status_label.configure(text=f"✅ email для {site} скопирован", text_color="green")
        main.after(3000, lambda: status_label.configure(text="", text_color="white"))
    else:
        status_label.configure(text="❌ email не найден", text_color="red")

def update_list(filter_text=""):
    for widget in list_frame.winfo_children():
        widget.destroy()
    
    passwords = get_passwords()
    if not passwords:
        empty = ctk.CTkLabel(list_frame, text="нет сохранённых паролей", font=("Arial", 12), text_color="gray")
        empty.pack(pady=20)
        return
    
    for site, entry in passwords.items():
        if filter_text and filter_text.lower() not in site.lower():
            continue
        
        row = ctk.CTkFrame(list_frame, fg_color="transparent")
        row.pack(fill="x", pady=2)
        
        # сайт
        site_label = ctk.CTkLabel(row, text=site, font=("Arial", 12, "bold"), width=120, anchor="w")
        site_label.pack(side="left", padx=5)
        
        # логин
        login_label = ctk.CTkLabel(row, text=entry["login"], font=("Arial", 11), width=100, anchor="w")
        login_label.pack(side="left", padx=5)
        
        # email (если есть)
        email_text = entry.get("email", "")
        if email_text:
            email_label = ctk.CTkLabel(row, text=email_text, font=("Arial", 10), width=120, anchor="w", text_color="gray")
            email_label.pack(side="left", padx=5)
        
        # пароль (скрытый)
        pwd_label = ctk.CTkLabel(row, text="•" * min(len(entry["password"]), 10), font=("Arial", 11), width=60)
        pwd_label.pack(side="left", padx=5)
        
        # кнопки копирования
        copy_login_btn = ctk.CTkButton(row, text="логин", width=45, height=25, fg_color="#2a6b2a", hover_color="#1f4f1f",
                                      command=lambda s=site: copy_login(s))
        copy_login_btn.pack(side="left", padx=2)
        
        copy_pwd_btn = ctk.CTkButton(row, text="пароль", width=45, height=25, fg_color="#2a2a6b", hover_color="#1f1f4f",
                                     command=lambda s=site: copy_password(s))
        copy_pwd_btn.pack(side="left", padx=2)
        
        if email_text:
            copy_email_btn = ctk.CTkButton(row, text="email", width=45, height=25, fg_color="#6b4a2a", hover_color="#4f3a1f",
                                          command=lambda s=site: copy_email(s))
            copy_email_btn.pack(side="left", padx=2)
        
        # удаление
        del_btn = ctk.CTkButton(row, text="✕", width=30, height=25, fg_color="#6b2a2a", hover_color="#8b3a3a",
                                command=lambda s=site: delete_password(s))
        del_btn.pack(side="right", padx=5)

# ===== СМЕНА МАСТЕР-ПАРОЛЯ =====
def change_master_password():
    win = ctk.CTkToplevel(main)
    win.title("смена мастер-пароля")
    win.geometry("400x320")
    win.attributes("-topmost", True)
    
    ctk.CTkLabel(win, text="🔑 смена мастер-пароля", font=("Arial", 16, "bold")).pack(pady=10)
    
    old_entry = ctk.CTkEntry(win, placeholder_text="старый мастер-пароль", show="*", width=300)
    old_entry.pack(pady=5)
    
    new_entry = ctk.CTkEntry(win, placeholder_text="новый мастер-пароль", show="*", width=300)
    new_entry.pack(pady=5)
    
    confirm_entry = ctk.CTkEntry(win, placeholder_text="подтвердите новый пароль", show="*", width=300)
    confirm_entry.pack(pady=5)
    
    def save():
        old = old_entry.get().strip()
        new = new_entry.get().strip()
        confirm = confirm_entry.get().strip()
        
        if not old or not new or not confirm:
            messagebox.showwarning("внимание", "заполните все поля")
            return
        
        data = load_data()
        try:
            current = cipher.decrypt(data["master"].encode()).decode()
        except:
            messagebox.showerror("ошибка", "не удалось расшифровать мастер-пароль")
            return
        
        if current != old:
            messagebox.showerror("ошибка", "неверный старый пароль")
            return
        
        if new != confirm:
            messagebox.showerror("ошибка", "пароли не совпадают")
            return
        
        if len(new) < 4:
            messagebox.showerror("ошибка", "пароль должен быть минимум 4 символа")
            return
        
        data["master"] = cipher.encrypt(new.encode()).decode()
        save_data(data)
        messagebox.showinfo("готово", "мастер-пароль изменён")
        win.destroy()
    
    ctk.CTkButton(win, text="сменить пароль", command=save, width=150).pack(pady=20)

# ===== НАСТРОЙКА EMAIL =====
def open_settings_window():
    win = ctk.CTkToplevel(main)
    win.title("настройки")
    win.geometry("400x250")
    win.attributes("-topmost", True)
    
    ctk.CTkLabel(win, text="⚙️ настройки", font=("Arial", 16, "bold")).pack(pady=10)
    
    data = load_data()
    current_email = data.get("email", "")
    
    ctk.CTkLabel(win, text="email для восстановления:", font=("Arial", 12)).pack(anchor="w", padx=30, pady=(10,0))
    email_entry = ctk.CTkEntry(win, placeholder_text="введите email", width=300)
    email_entry.insert(0, current_email)
    email_entry.pack(pady=5)
    
    def save_email():
        email = email_entry.get().strip()
        data = load_data()
        data["email"] = email
        save_data(data)
        messagebox.showinfo("готово", f"email сохранён: {email if email else 'не указан'}")
        win.destroy()
    
    ctk.CTkButton(win, text="сохранить email", command=save_email, width=150).pack(pady=10)
    ctk.CTkButton(win, text="🔑 сменить мастер-пароль", command=change_master_password, width=200, fg_color="#6b4a2a").pack(pady=10)

# ===== ДОБАВЛЕНИЕ ПАРОЛЯ =====
def open_add_window():
    add_win = ctk.CTkToplevel(main)
    add_win.title("добавить пароль")
    add_win.geometry("400x350")
    add_win.attributes("-topmost", True)
    
    ctk.CTkLabel(add_win, text="➕ добавить пароль", font=("Arial", 16, "bold")).pack(pady=10)
    
    site_entry = ctk.CTkEntry(add_win, placeholder_text="сайт (например, google.com)", width=300)
    site_entry.pack(pady=5)
    
    login_entry = ctk.CTkEntry(add_win, placeholder_text="логин", width=300)
    login_entry.pack(pady=5)
    
    pwd_entry = ctk.CTkEntry(add_win, placeholder_text="пароль", show="*", width=300)
    pwd_entry.pack(pady=5)
    
    data = load_data()
    default_email = data.get("email", "")
    email_entry = ctk.CTkEntry(add_win, placeholder_text="email (необязательно)", width=300)
    if default_email:
        email_entry.insert(0, default_email)
    email_entry.pack(pady=5)
    
    def save():
        site = site_entry.get().strip()
        login = login_entry.get().strip()
        password = pwd_entry.get().strip()
        email = email_entry.get().strip()
        
        if not site or not login or not password:
            messagebox.showwarning("внимание", "заполните все поля")
            return
        
        passwords = get_passwords()
        if site in passwords:
            if not messagebox.askyesno("подтверждение", f"запись для {site} уже существует. перезаписать?"):
                return
        
        add_password(site, login, password, email)
        add_win.destroy()
        status_label.configure(text=f"✅ добавлено: {site}", text_color="green")
        main.after(3000, lambda: status_label.configure(text="", text_color="white"))
    
    ctk.CTkButton(add_win, text="сохранить", command=save, width=150).pack(pady=15)

# ===== ОКНО ВХОДА =====
def check_master():
    master = master_entry.get().strip()
    data = load_data()
    
    if not master:
        messagebox.showwarning("внимание", "введите мастер-пароль")
        return
    
    if "master" in data and data["master"]:
        try:
            decrypted = cipher.decrypt(data["master"].encode()).decode()
            if decrypted == master:
                open_main_window()
            else:
                messagebox.showerror("ошибка", "неверный мастер-пароль")
        except:
            messagebox.showerror("ошибка", "ошибка проверки пароля")
    else:
        email = ctk.CTkInputDialog(text="введите email для восстановления (необязательно):", title="email").get_input()
        
        encrypted = cipher.encrypt(master.encode()).decode()
        data["master"] = encrypted
        data["email"] = email if email else ""
        data["passwords"] = {}
        save_data(data)
        messagebox.showinfo("готово", "мастер-пароль создан!")
        open_main_window()

# ===== ГЛАВНОЕ ОКНО =====
def open_main_window():
    global main, list_frame, status_label
    login_window.destroy()
    
    main = ctk.CTk()
    main.title("🔐 менеджер паролей")
    main.geometry("900x550")
    main.minsize(700, 400)
    
    header = ctk.CTkFrame(main, fg_color="transparent")
    header.pack(fill="x", padx=20, pady=10)
    
    ctk.CTkLabel(header, text="🔐 менеджер паролей", font=("Arial", 20, "bold")).pack(side="left")
    
    btn_frame = ctk.CTkFrame(main, fg_color="transparent")
    btn_frame.pack(fill="x", padx=20, pady=5)
    
    ctk.CTkButton(btn_frame, text="➕ добавить", command=open_add_window, height=35, width=100).pack(side="left", padx=3)
    ctk.CTkButton(btn_frame, text="📤 экспорт", command=export_data, height=35, width=100, fg_color="#2a6b2a").pack(side="left", padx=3)
    ctk.CTkButton(btn_frame, text="📥 импорт", command=import_data, height=35, width=100, fg_color="#6b5a2a").pack(side="left", padx=3)
    ctk.CTkButton(btn_frame, text="⚙️ настройки", command=open_settings_window, height=35, width=100, fg_color="#2a4a6b").pack(side="left", padx=3)
    
    search_entry = ctk.CTkEntry(btn_frame, placeholder_text="🔍 поиск по сайту", width=200, height=35)
    search_entry.pack(side="right", padx=3)
    search_entry.bind("<KeyRelease>", lambda e: update_list(search_entry.get()))
    
    status_label = ctk.CTkLabel(main, text="", font=("Arial", 10))
    status_label.pack(anchor="w", padx=20)
    
    list_frame = ctk.CTkScrollableFrame(main, fg_color="transparent", height=350)
    list_frame.pack(fill="both", expand=True, padx=20, pady=10)
    update_list()
    
    main.mainloop()

# ===== ЗАПУСК =====
login_window = ctk.CTk()
login_window.title("менеджер паролей — вход")
login_window.geometry("400x250")
login_window.resizable(False, False)

ctk.CTkLabel(login_window, text="🔐 введите мастер-пароль", font=("Arial", 18, "bold")).pack(pady=20)

master_entry = ctk.CTkEntry(login_window, placeholder_text="мастер-пароль", show="*", width=250, height=40)
master_entry.pack(pady=10)
master_entry.bind("<Return>", lambda e: check_master())

ctk.CTkButton(login_window, text="войти", command=check_master, width=150, height=40).pack(pady=20)

ctk.CTkLabel(login_window, text="если запускаешь впервые — создаст новый мастер-пароль", font=("Arial", 10), text_color="gray").pack()

login_window.mainloop()
