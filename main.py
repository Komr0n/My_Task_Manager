# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
import json
import os
import threading
import time
from typing import List, Dict
import winsound
import sys
import pystray
from PIL import Image, ImageDraw

class TaskReminderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Task Reminder - Напоминатель Задач")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        self.root.minsize(900, 700)
        try:
            self.root.state("zoomed")
        except tk.TclError:
            pass
        self.font_family = "Bahnschrift"

        # Путь к файлу данных
        self.data_file = "tasks_data.json"
        self.tasks: List[Dict] = []
        self.load_tasks()

        # Флаг для отслеживания потока напоминаний
        self.reminder_thread = None
        self.running = True

        # Иконка в трее
        self.tray_icon = None
        self.tray_thread = None

        # Создание интерфейса
        self.create_ui()

        # Запуск потока проверки напоминаний
        self.start_reminder_checker()

        # Создание иконки в трее
        self.create_tray_icon()

        # Обработка закрытия окна - сворачивать в трей
        self.root.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

    def create_ui(self):
        # Theme and palette
        style = ttk.Style()
        style.theme_use('clam')

        self.colors = {
            "bg": "#F4F1EC",
            "surface": "#FFFFFF",
            "surface_alt": "#F7F4EF",
            "accent": "#0F766E",
            "accent_dark": "#115E59",
            "accent_soft": "#E6F4F1",
            "text": "#1F2937",
            "muted": "#6B7280",
            "border": "#E7E2DA"
        }
        colors = self.colors

        self.root.configure(bg=colors["bg"])
        self.root.option_add("*Font", (self.font_family, 10))

        style.configure("App.TFrame", background=colors["bg"])
        style.configure("Card.TFrame", background=colors["surface"])
        style.configure("Header.TFrame", background=colors["accent"])
        style.configure("Header.TLabel", font=(self.font_family, 22, "bold"),
                        foreground="white", background=colors["accent"])
        style.configure("HeaderSub.TLabel", font=(self.font_family, 10),
                        foreground=colors["accent_soft"], background=colors["accent"])
        style.configure("HeaderStat.TLabel", font=(self.font_family, 9),
                        foreground=colors["accent_soft"], background=colors["accent"])
        style.configure("Field.TLabel", font=(self.font_family, 10),
                        foreground=colors["text"], background=colors["surface"])
        style.configure("Accent.TButton", font=(self.font_family, 10, "bold"),
                        padding=(14, 8), background=colors["accent"], foreground="white")
        style.map("Accent.TButton",
                  background=[("active", colors["accent_dark"]), ("pressed", colors["accent_dark"])],
                  foreground=[("disabled", colors["muted"])])
        style.configure("Ghost.TButton", font=(self.font_family, 9),
                        padding=(10, 6), background=colors["surface"],
                        foreground=colors["accent_dark"])
        style.map("Ghost.TButton", background=[("active", colors["surface_alt"])])
        style.configure("Card.TLabelframe", background=colors["surface"],
                        bordercolor=colors["border"], relief="solid")
        style.configure("Card.TLabelframe.Label", background=colors["surface"],
                        foreground=colors["muted"], font=(self.font_family, 10, "bold"))
        style.configure("Modern.TEntry", fieldbackground=colors["surface"],
                        background=colors["surface"], foreground=colors["text"])
        style.map("Modern.TEntry",
                  fieldbackground=[("focus", colors["surface"])],
                  bordercolor=[("focus", colors["accent"])])
        style.configure("Modern.TRadiobutton", background=colors["surface"],
                        foreground=colors["text"])
        style.configure("Modern.Treeview", font=(self.font_family, 9),
                        rowheight=28, background=colors["surface"],
                        fieldbackground=colors["surface"], foreground=colors["text"])
        style.configure("Modern.Treeview.Heading", font=(self.font_family, 9, "bold"),
                        background=colors["surface_alt"], foreground=colors["muted"])
        style.map("Modern.Treeview",
                  background=[("selected", colors["accent_soft"])],
                  foreground=[("selected", colors["text"])])

        # Main container
        main_frame = ttk.Frame(self.root, padding="18", style="App.TFrame")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        # Header
        header = ttk.Frame(main_frame, style="Header.TFrame", padding="16 14")
        header.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 18))
        header.columnconfigure(0, weight=1)
        header.columnconfigure(1, weight=0)
        ttk.Label(header, text="Task Reminder", style="Header.TLabel").grid(
            row=0, column=0, sticky=tk.W)
        self.stats_label = ttk.Label(header, text="", style="HeaderStat.TLabel", justify=tk.RIGHT)
        self.stats_label.grid(row=0, column=1, rowspan=2, sticky=tk.E)
        ttk.Label(header, text="Напоминатель задач и привычек", style="HeaderSub.TLabel").grid(
            row=1, column=0, sticky=tk.W, pady=(2, 0))

        # === Add task ===
        add_frame = ttk.LabelFrame(main_frame, text="Добавить задачу",
                                   padding="16 14", style="Card.TLabelframe")
        add_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        add_frame.columnconfigure(1, weight=1)

        # Task name
        ttk.Label(add_frame, text="Название:", style="Field.TLabel").grid(
            row=0, column=0, sticky=tk.W, pady=8, padx=(0, 10))
        self.task_name_entry = ttk.Entry(add_frame, width=40, style="Modern.TEntry")
        self.task_name_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=8, padx=5)

        # Description
        ttk.Label(add_frame, text="Описание:", style="Field.TLabel").grid(
            row=1, column=0, sticky=tk.W, pady=8, padx=(0, 10))
        self.task_desc_entry = ttk.Entry(add_frame, width=40, style="Modern.TEntry")
        self.task_desc_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=8, padx=5)

        # Date and time
        ttk.Label(add_frame, text="Дата:", style="Field.TLabel").grid(
            row=2, column=0, sticky=tk.W, pady=8, padx=(0, 10))
        time_frame = ttk.Frame(add_frame, style="Card.TFrame")
        time_frame.grid(row=2, column=1, sticky=tk.W, pady=8, padx=5)

        self.date_entry = ttk.Entry(time_frame, width=12, style="Modern.TEntry")
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.date_entry.grid(row=0, column=0, padx=3)
        ttk.Label(time_frame, text="и", style="Field.TLabel").grid(row=0, column=1, padx=8)
        self.time_entry = ttk.Entry(time_frame, width=10, style="Modern.TEntry")
        self.time_entry.insert(0, (datetime.now() + timedelta(hours=1)).strftime("%H:%M"))
        self.time_entry.grid(row=0, column=2, padx=3)

        # Repeat
        ttk.Label(add_frame, text="Повторение:", style="Field.TLabel").grid(
            row=3, column=0, sticky=tk.W, pady=8, padx=(0, 10))
        self.repeat_var = tk.StringVar(value="once")
        repeat_frame = ttk.Frame(add_frame, style="Card.TFrame")
        repeat_frame.grid(row=3, column=1, sticky=tk.W, pady=8, padx=5)
        ttk.Radiobutton(repeat_frame, text="Один раз", variable=self.repeat_var,
                        value="once", style="Modern.TRadiobutton").grid(row=0, column=0, padx=8)
        ttk.Radiobutton(repeat_frame, text="Ежедневно", variable=self.repeat_var,
                        value="daily", style="Modern.TRadiobutton").grid(row=0, column=1, padx=8)
        ttk.Radiobutton(repeat_frame, text="Еженедельно", variable=self.repeat_var,
                        value="weekly", style="Modern.TRadiobutton").grid(row=0, column=2, padx=8)

        # Add button
        add_btn = ttk.Button(add_frame, text="Добавить задачу",
                             command=self.add_task, style="Accent.TButton")
        add_btn.grid(row=4, column=0, columnspan=2, pady=(15, 5))

        # === Task list ===
        list_frame = ttk.LabelFrame(main_frame, text="Список задач",
                                    padding="12", style="Card.TLabelframe")
        list_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 15))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)

        # Treeview for tasks
        columns = ("name", "description", "time", "status", "repeat")
        self.tasks_tree = ttk.Treeview(list_frame, columns=columns, show="headings",
                                       height=10, style="Modern.Treeview")

        self.tasks_tree.heading("name", text="Название")
        self.tasks_tree.heading("description", text="Описание")
        self.tasks_tree.heading("time", text="Дата")
        self.tasks_tree.heading("status", text="Статус")
        self.tasks_tree.heading("repeat", text="Повторение")

        self.tasks_tree.column("name", width=220, anchor=tk.W)
        self.tasks_tree.column("description", width=280, anchor=tk.W)
        self.tasks_tree.column("time", width=140, anchor=tk.CENTER)
        self.tasks_tree.column("status", width=120, anchor=tk.CENTER)
        self.tasks_tree.column("repeat", width=110, anchor=tk.CENTER)

        # Alternating row colors
        self.tasks_tree.tag_configure("even", background=colors["surface"])
        self.tasks_tree.tag_configure("odd", background=colors["surface_alt"])

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tasks_tree.yview)
        self.tasks_tree.configure(yscrollcommand=scrollbar.set)

        self.tasks_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

        # Action buttons
        btn_frame = ttk.Frame(list_frame, style="Card.TFrame")
        btn_frame.grid(row=1, column=0, columnspan=2, pady=(12, 0))

        ttk.Button(btn_frame, text="Завершить",
                   command=self.mark_completed, style="Ghost.TButton").pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="Изменить",
                   command=self.edit_task, style="Ghost.TButton").pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="Скопировать",
                   command=self.copy_task, style="Ghost.TButton").pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="Удалить",
                   command=self.delete_task, style="Ghost.TButton").pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="Обновить",
                   command=self.refresh_tasks, style="Ghost.TButton").pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="История",
                   command=self.open_history_modal, style="Ghost.TButton").pack(side=tk.LEFT, padx=4)

        self.update_statistics()
        self.history_tree = None
        self.history_window = None

        # Initial refresh
        self.refresh_tasks()

    def load_tasks(self):
        """Загрузка задач из файла"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.tasks = data.get('tasks', [])
                    for task in self.tasks:
                        task.setdefault('history', [])
                        task.setdefault('notification_shown', False)
                        task.setdefault('missed_marked', False)
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось загрузить данные: {e}")
                self.tasks = []
        else:
            self.tasks = []

    def save_tasks(self):
        """Сохранение задач в файл"""
        try:
            data = {
                'tasks': self.tasks,
                'last_updated': datetime.now().isoformat()
            }
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить данные: {e}")

    def add_task(self):
        """Добавление новой задачи"""
        name = self.task_name_entry.get().strip()
        description = self.task_desc_entry.get().strip()
        date_str = self.date_entry.get().strip()
        time_str = self.time_entry.get().strip()
        repeat = self.repeat_var.get()

        if not name:
            messagebox.showwarning("Предупреждение", "Введите название задачи!")
            return

        try:
            # Парсинг даты и времени
            datetime_str = f"{date_str} {time_str}"
            task_time = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M")

            # Проверка, что время в будущем
            if task_time <= datetime.now() and repeat == "once":
                messagebox.showwarning("Предупреждение", "Время должно быть в будущем!")
                return

            task = {
                'id': max([t['id'] for t in self.tasks], default=0) + 1,
                'name': name,
                'description': description,
                'scheduled_time': task_time.isoformat(),
                'repeat': repeat,
                'completed': False,
                'completed_time': completed_str if completed_str else 'Не выполнено',
                'created_at': datetime.now().isoformat(),
                'history': [],
                'notification_shown': False,
                'missed_marked': False
            }

            self.tasks.append(task)
            self.save_tasks()
            self.refresh_tasks()

            # Очистка полей
            self.task_name_entry.delete(0, tk.END)
            self.task_desc_entry.delete(0, tk.END)
            self.date_entry.delete(0, tk.END)
            self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
            self.time_entry.delete(0, tk.END)
            self.time_entry.insert(0, (datetime.now() + timedelta(hours=1)).strftime("%H:%M"))

            messagebox.showinfo("Успех", "Задача добавлена!")

        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат даты или времени!\nИспользуйте: ГГГГ-ММ-ДД ЧЧ:ММ")

    def refresh_tasks(self):
        """Обновление списка задач"""
        # Очистка дерева
        for item in self.tasks_tree.get_children():
            self.tasks_tree.delete(item)

        # Добавление задач с чередованием цветов
        for idx, task in enumerate(self.tasks):
            scheduled_time = datetime.fromisoformat(task['scheduled_time'])
            status = "Выполнено" if task['completed'] else "Ожидает"
            repeat_text = {
                'once': 'Один раз',
                'daily': 'Ежедневно',
                'weekly': 'Еженедельно'
            }.get(task['repeat'], 'Один раз')

            # Чередование цветов строк
            tag = 'even' if idx % 2 == 0 else 'odd'

            self.tasks_tree.insert("", tk.END, values=(
                task['name'],
                task['description'],
                scheduled_time.strftime("%Y-%m-%d %H:%M"),
                status,
                repeat_text
            ), tags=(task['id'], tag))

        # Обновление истории
        self.refresh_history()
        self.update_statistics()

    def get_history_items(self):
        """Collect history entries for display."""
        history_items = []
        for task in self.tasks:
            if task.get('history'):
                for hist_item in task['history']:
                    scheduled_str = hist_item.get('scheduled_time', '')
                    completed_str = hist_item.get('completed_time', '')

                    try:
                        if scheduled_str:
                            scheduled_dt = datetime.fromisoformat(scheduled_str)
                            scheduled_str = scheduled_dt.strftime("%Y-%m-%d %H:%M")
                    except:
                        pass

                    try:
                        if completed_str:
                            completed_dt = datetime.fromisoformat(completed_str)
                            completed_str = completed_dt.strftime("%Y-%m-%d %H:%M")
                    except:
                        pass

                    history_items.append({
                        'task': task['name'],
                        'scheduled_time': scheduled_str,
                        'completed_time': completed_str if completed_str else 'Не выполнено',
                        'status': 'Выполнено' if hist_item.get('completed') else 'Пропущено'
                    })

        history_items.sort(key=lambda x: x.get('scheduled_time', ''), reverse=True)
        return history_items

    def refresh_history(self):
        """Refresh history tree if the modal is open."""
        if not self.history_tree:
            return

        for item in self.history_tree.get_children():
            self.history_tree.delete(item)

        for idx, item in enumerate(self.get_history_items()[:50]):
            tag = 'even' if idx % 2 == 0 else 'odd'
            self.history_tree.insert("", tk.END, values=(
                item['task'],
                item['scheduled_time'],
                item['completed_time'],
                item['status']
            ), tags=(tag,))

    def open_history_modal(self):
        """Open the history modal window."""
        if self.history_window and self.history_window.winfo_exists():
            self.history_window.lift()
            self.history_window.focus_force()
            return

        history_window = tk.Toplevel(self.root)
        history_window.title("История выполнения")
        history_window.geometry("760x420")
        history_window.resizable(True, True)
        history_window.transient(self.root)
        history_window.grab_set()
        history_window.configure(bg=self.colors.get("bg", "#F4F1EC"))

        history_window.update_idletasks()
        x = (history_window.winfo_screenwidth() // 2) - (history_window.winfo_width() // 2)
        y = (history_window.winfo_screenheight() // 2) - (history_window.winfo_height() // 2)
        history_window.geometry(f"+{x}+{y}")

        container = ttk.Frame(history_window, padding="12", style="Card.TFrame")
        container.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        history_window.columnconfigure(0, weight=1)
        history_window.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(0, weight=1)

        history_columns = ("task", "scheduled_time", "completed_time", "status")
        self.history_tree = ttk.Treeview(container, columns=history_columns,
                                         show="headings", height=10, style="Modern.Treeview")

        self.history_tree.heading("task", text="Задача")
        self.history_tree.heading("scheduled_time", text="Запланировано")
        self.history_tree.heading("completed_time", text="Выполнено")
        self.history_tree.heading("status", text="Статус")

        self.history_tree.column("task", width=220, anchor=tk.W)
        self.history_tree.column("scheduled_time", width=160, anchor=tk.CENTER)
        self.history_tree.column("completed_time", width=160, anchor=tk.CENTER)
        self.history_tree.column("status", width=140, anchor=tk.CENTER)

        self.history_tree.tag_configure("even", background=self.colors["surface"])
        self.history_tree.tag_configure("odd", background=self.colors["surface_alt"])

        history_scrollbar = ttk.Scrollbar(container, orient=tk.VERTICAL,
                                          command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=history_scrollbar.set)

        self.history_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        history_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

        btn_frame = ttk.Frame(container, style="Card.TFrame")
        btn_frame.grid(row=1, column=0, columnspan=2, pady=(10, 0))
        ttk.Button(btn_frame, text="Закрыть",
                   command=on_close, style="Ghost.TButton").pack()

        def on_close():
            self.history_tree = None
            self.history_window = None
            history_window.destroy()

        history_window.protocol("WM_DELETE_WINDOW", on_close)
        self.history_window = history_window
        self.refresh_history()

    def mark_completed(self):
        """Отметка задачи как выполненной"""
        task = self.get_selected_task()
        if not task:
            return

        if task['completed']:
            messagebox.showinfo("Информация", "Задача уже выполнена!")
            return

        # Отметка как выполненной
        task['completed'] = True
        task['completed_time'] = datetime.now().isoformat()

        # Добавление в историю
        if 'history' not in task:
            task['history'] = []

        task['history'].append({
            'scheduled_time': task['scheduled_time'],
            'completed_time': completed_str if completed_str else 'Не выполнено',
            'completed': True
        })

        # Если задача повторяющаяся, создаем новую
        if task['repeat'] != 'once':
            self.schedule_next_repeat(task)
        else:
            # Для одноразовых задач просто сохраняем
            self.save_tasks()

        self.refresh_tasks()
        messagebox.showinfo("Успех", f"Задача '{task['name']}' отмечена как выполненная!")

    def schedule_next_repeat(self, task):
        """Планирование следующего повторения задачи"""
        scheduled_time = datetime.fromisoformat(task['scheduled_time'])
        now = datetime.now()

        if task['repeat'] == 'daily':
            next_time = scheduled_time + timedelta(days=1)
            # Если время уже прошло сегодня, планируем на завтра
            if scheduled_time.time() < now.time():
                next_time = now.replace(hour=scheduled_time.hour,
                                       minute=scheduled_time.minute,
                                       second=0, microsecond=0) + timedelta(days=1)
        elif task['repeat'] == 'weekly':
            next_time = scheduled_time + timedelta(weeks=1)
        else:
            return

        # Сброс статуса для следующего повторения
        task['completed'] = False
        task['completed_time'] = None
        task['scheduled_time'] = next_time.isoformat()
        task['notification_shown'] = False
        task['missed_marked'] = False

        self.save_tasks()

    def get_selected_task(self):
        """Получить выбранную задачу"""
        selection = self.tasks_tree.selection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите задачу!")
            return None

        item = self.tasks_tree.item(selection[0])
        task_id = int(item['tags'][0])
        task = next((t for t in self.tasks if t['id'] == task_id), None)
        return task

    def copy_task(self):
        """Копирование задачи"""
        task = self.get_selected_task()
        if not task:
            return

        # Создание копии задачи
        new_task = task.copy()
        new_task['id'] = max([t['id'] for t in self.tasks], default=0) + 1
        new_task['completed'] = False
        new_task['completed_time'] = None
        new_task['created_at'] = datetime.now().isoformat()
        new_task['history'] = []
        new_task['notification_shown'] = False
        new_task['missed_marked'] = False

        # Смещение времени на 1 час вперед
        scheduled_time = datetime.fromisoformat(new_task['scheduled_time'])
        new_task['scheduled_time'] = (scheduled_time + timedelta(hours=1)).isoformat()

        self.tasks.append(new_task)
        self.save_tasks()
        self.refresh_tasks()
        messagebox.showinfo("Успех", f"Задача '{task['name']}' скопирована!")

    def edit_task(self):
        """Редактирование задачи"""
        task = self.get_selected_task()
        if not task:
            return

        # Edit window
        edit_window = tk.Toplevel(self.root)
        edit_window.title("Редактировать задачу")
        edit_window.geometry("520x360")
        edit_window.resizable(False, False)
        edit_window.transient(self.root)
        edit_window.grab_set()
        edit_window.configure(bg=self.colors.get("bg", "#F4F1EC"))

        # Center window
        edit_window.update_idletasks()
        x = (edit_window.winfo_screenwidth() // 2) - (edit_window.winfo_width() // 2)
        y = (edit_window.winfo_screenheight() // 2) - (edit_window.winfo_height() // 2)
        edit_window.geometry(f"+{x}+{y}")

        container = ttk.Frame(edit_window, padding="16 14", style="Card.TFrame")
        container.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        edit_window.columnconfigure(0, weight=1)
        edit_window.rowconfigure(0, weight=1)

        # Fields
        ttk.Label(container, text="Название задачи:", style="Field.TLabel").grid(
            row=0, column=0, sticky=tk.W, padx=10, pady=10)
        name_entry = ttk.Entry(container, width=40, style="Modern.TEntry")
        name_entry.insert(0, task['name'])
        name_entry.grid(row=0, column=1, padx=10, pady=10, sticky=(tk.W, tk.E))

        ttk.Label(container, text="Описание:", style="Field.TLabel").grid(
            row=1, column=0, sticky=tk.W, padx=10, pady=10)
        desc_entry = ttk.Entry(container, width=40, style="Modern.TEntry")
        desc_entry.insert(0, task['description'])
        desc_entry.grid(row=1, column=1, padx=10, pady=10, sticky=(tk.W, tk.E))

        ttk.Label(container, text="Время напоминания:", style="Field.TLabel").grid(
            row=2, column=0, sticky=tk.W, padx=10, pady=10)

        time_frame = ttk.Frame(container, style="Card.TFrame")
        time_frame.grid(row=2, column=1, padx=10, pady=10, sticky=tk.W)

        scheduled_time = datetime.fromisoformat(task['scheduled_time'])
        date_entry = ttk.Entry(time_frame, width=12, style="Modern.TEntry")
        date_entry.insert(0, scheduled_time.strftime("%Y-%m-%d"))
        date_entry.grid(row=0, column=0, padx=2)

        ttk.Label(time_frame, text="в", style="Field.TLabel").grid(row=0, column=1, padx=5)

        time_entry = ttk.Entry(time_frame, width=10, style="Modern.TEntry")
        time_entry.insert(0, scheduled_time.strftime("%H:%M"))
        time_entry.grid(row=0, column=2, padx=2)

        ttk.Label(container, text="Повторение:", style="Field.TLabel").grid(
            row=3, column=0, sticky=tk.W, padx=10, pady=10)

        repeat_var = tk.StringVar(value=task['repeat'])
        repeat_frame = ttk.Frame(container, style="Card.TFrame")
        repeat_frame.grid(row=3, column=1, padx=10, pady=10, sticky=tk.W)

        ttk.Radiobutton(repeat_frame, text="Один раз", variable=repeat_var,
                        value="once", style="Modern.TRadiobutton").grid(row=0, column=0, padx=5)
        ttk.Radiobutton(repeat_frame, text="Ежедневно", variable=repeat_var,
                        value="daily", style="Modern.TRadiobutton").grid(row=0, column=1, padx=5)
        ttk.Radiobutton(repeat_frame, text="Еженедельно", variable=repeat_var,
                        value="weekly", style="Modern.TRadiobutton").grid(row=0, column=2, padx=5)

        def save_changes():
            name = name_entry.get().strip()
            description = desc_entry.get().strip()
            date_str = date_entry.get().strip()
            time_str = time_entry.get().strip()
            repeat = repeat_var.get()

            if not name:
                messagebox.showwarning("Предупреждение", "Введите название задачи!")
                return

            try:
                datetime_str = f"{date_str} {time_str}"
                task_time = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M")

                # Update task
                task['name'] = name
                task['description'] = description
                task['scheduled_time'] = task_time.isoformat()
                task['repeat'] = repeat
                task['notification_shown'] = False
                task['missed_marked'] = False

                self.save_tasks()
                self.refresh_tasks()
                edit_window.destroy()
                messagebox.showinfo("Успех", "Задача обновлена!")

            except ValueError:
                messagebox.showerror("Ошибка", "Неверный формат даты или времени!\nИспользуйте: ГГГГ-ММ-ДД ЧЧ:ММ")

        # Buttons
        btn_frame = ttk.Frame(container, style="Card.TFrame")
        btn_frame.grid(row=4, column=0, columnspan=2, pady=20)

        ttk.Button(btn_frame, text="Сохранить", command=save_changes,
                   style="Accent.TButton").pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="Отмена", command=edit_window.destroy,
                   style="Ghost.TButton").pack(side=tk.LEFT, padx=10)

        container.columnconfigure(1, weight=1)

    def delete_task(self):
        """Удаление задачи"""
        task = self.get_selected_task()
        if not task:
            return

        if not messagebox.askyesno("Подтверждение", f"Удалить задачу '{task['name']}'?"):
            return

        self.tasks = [t for t in self.tasks if t['id'] != task['id']]
        self.save_tasks()
        self.refresh_tasks()
        messagebox.showinfo("Успех", "Задача удалена!")

    def update_statistics(self):
        """Обновление статистики"""
        total = len(self.tasks)
        completed = sum(1 for t in self.tasks if t['completed'])
        pending = total - completed

        # Подсчет выполненных из истории
        history_completed = 0
        history_missed = 0
        for task in self.tasks:
            if task.get('history'):
                for hist in task['history']:
                    if hist.get('completed'):
                        history_completed += 1
                    else:
                        history_missed += 1

        stats_text = f"Всего задач: {total} | Выполнено: {completed} | Ожидает: {pending}"
        if history_completed + history_missed > 0:
            completion_rate = (history_completed / (history_completed + history_missed)) * 100
            stats_text += f"\nИстория: Выполнено {history_completed} | Пропущено {history_missed} | Успешность: {completion_rate:.1f}%"

        self.stats_label.config(text=stats_text)

    def start_reminder_checker(self):
        """Запуск потока проверки напоминаний"""
        def check_reminders():
            while self.running:
                try:
                    now = datetime.now()
                    for task in self.tasks:
                        if task['completed']:
                            continue

                        scheduled_time = datetime.fromisoformat(task['scheduled_time'])
                        # Проверка, наступило ли время (с точностью до минуты)
                        time_diff = (scheduled_time - now).total_seconds()

                        # Если задача просрочена более чем на 5 минут, отмечаем как пропущенную
                        if time_diff < -300:
                            self.mark_missed(task)
                            continue

                        # Если время наступило (в пределах 1 минуты) и задача еще не была показана
                        if 0 <= time_diff <= 60 and not task.get('notification_shown', False):
                            self.show_notification(task)
                            task['notification_shown'] = True

                    time.sleep(10)  # Проверка каждые 10 секунд
                except Exception as e:
                    print(f"Ошибка в потоке напоминаний: {e}")
                    time.sleep(10)

        self.reminder_thread = threading.Thread(target=check_reminders, daemon=True)
        self.reminder_thread.start()

    def show_notification(self, task):
        """Показ уведомления о задаче"""
        def show():
            # Звуковой сигнал
            try:
                winsound.Beep(1000, 500)  # Частота 1000 Гц, длительность 500 мс
            except:
                pass

            # Всплывающее окно
            message = f"⏰ Время выполнить задачу!\n\n"
            message += f"Задача: {task['name']}\n"
            if task['description']:
                message += f"Описание: {task['description']}\n"
            message += f"\nВремя: {datetime.fromisoformat(task['scheduled_time']).strftime('%Y-%m-%d %H:%M')}"

            result = messagebox.askyesno("Напоминание", message + "\n\nВыполнили задачу?")

            if result:
                # Пользователь подтвердил выполнение
                task['completed'] = True
                task['completed_time'] = datetime.now().isoformat()

                if 'history' not in task:
                    task['history'] = []

                task['history'].append({
                    'scheduled_time': task['scheduled_time'],
                    'completed_time': completed_str if completed_str else 'Не выполнено',
                    'completed': True
                })

                if task['repeat'] != 'once':
                    self.schedule_next_repeat(task)
                else:
                    self.save_tasks()

                self.refresh_tasks()
            else:
                # Задача не выполнена, но уведомление показано
                task['notification_shown'] = True
                self.save_tasks()

        # Вызов в главном потоке
        self.root.after(0, show)

    def mark_missed(self, task):
        """Отметка задачи как пропущенной"""
        if task.get('missed_marked', False):
            return

        task['missed_marked'] = True

        if 'history' not in task:
            task['history'] = []

        task['history'].append({
            'scheduled_time': task['scheduled_time'],
            'completed_time': completed_str if completed_str else 'Не выполнено',
            'completed': False
        })

        # Для повторяющихся задач планируем следующее
        if task['repeat'] != 'once':
            self.schedule_next_repeat(task)

        self.save_tasks()
        self.root.after(0, self.refresh_tasks)

    def create_tray_icon(self):
        """Создание иконки в системном трее"""
        # Создание иконки с изображением часов/напоминания
        image = Image.new('RGB', (64, 64), color=(70, 130, 180))
        draw = ImageDraw.Draw(image)

        # Рисуем круг (часы)
        draw.ellipse([8, 8, 56, 56], fill=(255, 255, 255), outline=(0, 0, 0), width=3)
        # Рисуем стрелки часов
        draw.line([32, 32, 32, 20], fill=(0, 0, 0), width=3)  # Часовая стрелка
        draw.line([32, 32, 42, 32], fill=(0, 0, 0), width=2)  # Минутная стрелка
        # Центр часов
        draw.ellipse([30, 30, 34, 34], fill=(0, 0, 0))

        # Создание меню
        menu = pystray.Menu(
            pystray.MenuItem("Показать окно", self.show_window, default=True),
            pystray.MenuItem("Скрыть окно", self.hide_to_tray),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Выход", self.quit_application)
        )

        # Создание иконки (default=True в меню обрабатывает двойной клик)
        self.tray_icon = pystray.Icon(
            "TaskReminder",
            image,
            "Task Reminder - Напоминатель Задач",
            menu
        )

        # Запуск иконки в отдельном потоке
        def run_tray():
            self.tray_icon.run()

        self.tray_thread = threading.Thread(target=run_tray, daemon=True)
        self.tray_thread.start()

    def show_window(self, icon=None, item=None):
        """Показать главное окно"""
        self.root.after(0, self._show_window)

    def _show_window(self):
        """Внутренний метод для показа окна (вызывается из главного потока)"""
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        # Восстановление окна если оно было свернуто
        try:
            self.root.state('normal')
        except:
            pass

    def hide_to_tray(self):
        """Скрыть окно в трей"""
        self.root.withdraw()
        # Сохранение данных при скрытии
        self.save_tasks()

    def quit_application(self, icon=None, item=None):
        """Полный выход из приложения"""
        def _quit():
            self.running = False
            self.save_tasks()
            if self.tray_icon:
                self.tray_icon.stop()
            self.root.quit()
            self.root.destroy()

        # Вызываем из главного потока
        self.root.after(0, _quit)

def main():
    root = tk.Tk()
    app = TaskReminderApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
