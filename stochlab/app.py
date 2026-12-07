"""Окно приложения и обработчики кнопок.

Этот файл связывает интерфейс с моделью. Оформление вынесено в appearance.py,
надписи — в texts.py, рисунки — в plotting.py. Численный метод здесь не описан.
"""
from collections import deque
import math
import time
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from . import appearance as visual
from .model import Model, Parameters, PARAMETER_LIMITS
from .plotting import ViewLimits, potential_scene, trajectory_scene
from .presentation import AcademicHeader, AuthorCard, load_emblems
from .presets import DEMONSTRATION_SPEED, RESONANCE_PARAMETERS
from .texts import EN, RU
from .theory import TheoryText


# Описание полей: имя в модели, ключ перевода, шаг ползунка.
PARAMETER_FIELDS = [
    ("T", "temperature", 0.01), ("a", "a", 0.01), ("b", "b", 0.01),
    ("f", "f", 0.01), ("omega", "omega", 0.005), ("gamma", "gamma", 0.01),
]
FRAME_MILLISECONDS = 50
SAMPLES_EVERY_STEPS = 5


class ScrollablePanel(ttk.Frame):
    """Прокрутка меняет только содержимое панели, не положение графиков."""

    def __init__(self, parent):
        super().__init__(parent, style="Panel.TFrame")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        # Управление расчётом остаётся сверху при любой прокрутке параметров.
        self.toolbar = ttk.Frame(self, padding=(visual.PANEL_PADDING, 12, visual.PANEL_PADDING, 0),
                                 style="Panel.TFrame")
        self.toolbar.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.canvas = tk.Canvas(self, width=visual.SIDEBAR_WIDTH, highlightthickness=0,
                                background=visual.UI_COLORS["panel"])
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.grid(row=1, column=0, sticky="nsew")
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.content = ttk.Frame(self.canvas, padding=visual.PANEL_PADDING, style="Panel.TFrame")
        self.window = self.canvas.create_window(0, 0, window=self.content, anchor="nw")
        self.content.bind("<Configure>", self._update_region)
        self.canvas.bind("<Configure>", self._update_width)

    def _update_region(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _update_width(self, event):
        self.canvas.itemconfigure(self.window, width=event.width)

    def contains(self, widget, parent=None):
        parent = self if parent is None else parent
        while widget is not None:
            if widget is parent:
                return True
            widget = getattr(widget, "master", None)
        return False

    def reveal_focus(self, event):
        """При переходе Tab выбранное поле остаётся видимым в панели."""
        widget = event.widget
        if not self.contains(widget, self.content):
            return
        self.update_idletasks()
        top = self.canvas.canvasy(0)
        y = widget.winfo_rooty() - self.content.winfo_rooty()
        bottom = y + widget.winfo_height()
        height = self.canvas.winfo_height()
        total = max(1, self.content.winfo_height())
        if y < top:
            self.canvas.yview_moveto(max(0, y - 8) / total)
        elif bottom > top + height:
            self.canvas.yview_moveto((bottom - height + 8) / total)

    def scroll_mouse(self, event):
        # У Tkinter событие колёсика зависит от ОС. Проверяем положение курсора:
        # над графиками или другими страницами боковая панель не прокручивается.
        target = getattr(event, "widget", None)
        if target is not None and self.contains(target):
            under_pointer = target
        else:
            try:
                under_pointer = self.winfo_containing(event.x_root, event.y_root)
            except KeyError:
                # Внутренний список раскрытого ttk.Combobox создан самим Tcl.
                # У него нет Python-виджета; его прокруткой занимается Tk.
                return None
        if not self.contains(under_pointer):
            return None
        if getattr(event, "num", None) in (4, 5):
            units = -3 if event.num == 4 else 3
        else:
            delta = getattr(event, "delta", 0)
            units = -max(1, abs(int(delta / 120))) * (1 if delta > 0 else -1)
        self.canvas.yview_scroll(units, "units")
        return "break"


class Application(tk.Tk):
    def __init__(self, logo_path=None):
        super().__init__()
        self.geometry("1240x880")
        self.minsize(900, 650)
        self.configure(background=visual.UI_COLORS["background"])
        self.language = "ru"
        self.scheme = "quantities"
        self.vertical = True
        self.history_periods = visual.DEFAULT_HISTORY_PERIODS
        self.running = False
        self.current_page = "home"
        self.parameters = RESONANCE_PARAMETERS
        self.model = Model(self.parameters)
        self.view_limits = ViewLimits()
        self.history = deque([self.model.sample()])
        self.speed = DEMONSTRATION_SPEED
        self._last_clock = time.monotonic()
        self._fractional_steps = 0.0
        self._pending_apply = None
        self._updating_controls = False
        self._render_pending = False
        self._text_bindings = []
        self._scenes = []
        self._configure_styles()
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self._build_header()
        self.container = ttk.Frame(self, padding=(20, 12, 20, 16))
        self.container.grid(row=2, column=0, sticky="nsew")
        self.container.rowconfigure(0, weight=1)
        self.container.columnconfigure(0, weight=1)
        self.pages = {}
        self.emblems = load_emblems(self, logo_path)
        self._build_home()
        self._build_lab()
        self._build_theory()
        self._build_authors()
        self.bind_all("<MouseWheel>", self.sidebar.scroll_mouse)
        self.bind_all("<Button-4>", self.sidebar.scroll_mouse)
        self.bind_all("<Button-5>", self.sidebar.scroll_mouse)
        self.bind_all("<FocusIn>", self.sidebar.reveal_focus)
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self._translate()
        self.show_page("home")
        self.after(FRAME_MILLISECONDS, self._tick)

    def tr(self, key):
        return (RU if self.language == "ru" else EN)[key]

    def _configure_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        colors = visual.UI_COLORS
        body_font = (visual.FONT_FAMILY, visual.BODY_FONT_SIZE)
        control_font = (visual.FONT_FAMILY, visual.CONTROL_FONT_SIZE)
        self.option_add("*TCombobox*Listbox.font", control_font)
        style.configure(".", font=body_font, background=colors["background"], foreground=colors["text"])
        style.configure("TFrame", background=colors["background"])
        style.configure("TLabel", background=colors["background"])
        style.configure("Panel.TFrame", background=colors["panel"])
        style.configure("Panel.TLabel", background=colors["panel"])
        style.configure("Parameter.TLabel", background=colors["panel"],
                        font=(visual.FONT_FAMILY, visual.PARAMETER_FONT_SIZE))
        section_font = (visual.FONT_FAMILY, visual.BODY_FONT_SIZE + 2, "bold")
        style.configure("Section.TLabel", font=section_font)
        style.configure("PanelHeading.TLabel", background=colors["panel"], font=section_font)
        style.configure("Hint.TLabel", background=colors["panel"], foreground=colors["muted"],
                        font=(visual.FONT_FAMILY, visual.SMALL_FONT_SIZE))
        style.configure("Title.TLabel", font=(visual.FONT_FAMILY, visual.TITLE_FONT_SIZE, "bold"))
        style.configure("Heading.TLabel", font=(visual.FONT_FAMILY, visual.HEADING_FONT_SIZE, "bold"))
        style.configure("Readout.TLabel", font=control_font)
        style.configure("University.TLabel", font=(visual.FONT_FAMILY, 16, "bold"))
        style.configure("Faculty.TLabel", font=(visual.FONT_FAMILY, 14, "bold"))
        style.configure("AuthorName.TLabel", font=(visual.FONT_FAMILY, 18, "bold"))
        style.configure("AuthorCard.TFrame", background=colors["background"], bordercolor=colors["border"])
        button_font = (visual.FONT_FAMILY, visual.BUTTON_FONT_SIZE)
        style.configure("TButton", padding=(9, 7), background=colors["button"], font=button_font)
        style.configure("Compact.TButton", padding=(4, 7),
                        font=button_font)
        style.configure("Panel.TCheckbutton", background=colors["panel"],
                        font=(visual.FONT_FAMILY, visual.PARAMETER_FONT_SIZE))
        style.map("TButton", background=[("active", "#e6edf4")])
        style.configure("TEntry", fieldbackground="white")
        style.configure("TCombobox", fieldbackground="white")
        style.map("TCombobox", fieldbackground=[("readonly", "white")])

    def _bind_text(self, widget, key):
        self._text_bindings.append((widget, key))
        return widget

    def _label(self, parent, key, **options):
        return self._bind_text(ttk.Label(parent, **options), key)

    def _button(self, parent, key, command, **options):
        return self._bind_text(ttk.Button(parent, command=command, **options), key)

    def _new_page(self, name):
        page = ttk.Frame(self.container)
        page.grid(row=0, column=0, sticky="nsew")
        self.pages[name] = page
        return page

    def _build_header(self):
        self.header = ttk.Frame(self, padding=(20, 8))
        self.header.grid(row=0, column=0, sticky="ew")
        self.header.columnconfigure(0, weight=1)
        self.brand = self._label(self.header, "title", style="Section.TLabel")
        self.brand.grid(row=0, column=0, sticky="w")
        self.language_button = ttk.Button(self.header, width=5, command=self.toggle_language)
        self.language_button.grid(row=0, column=1, sticky="e")
        self.navigation = ttk.Frame(self, padding=(20, 4))
        self.navigation.grid(row=1, column=0, sticky="ew")
        button_font = tkfont.Font(family=visual.FONT_FAMILY, size=visual.BUTTON_FONT_SIZE)
        for index, name in enumerate(("home", "lab", "theory", "authors")):
            # Ширина учитывает оба перевода: крупный текст помещается без скачка RU/EN.
            text_width = max(button_font.measure(RU[name]), button_font.measure(EN[name]))
            width = math.ceil(text_width/button_font.measure("0")) + 1
            self._button(self.navigation, name, lambda page=name: self.show_page(page), width=width).grid(row=0, column=index, padx=(0, 8))
        self.navigation.columnconfigure(4, weight=1)
        exit_width = math.ceil(max(button_font.measure(RU["exit"]), button_font.measure(EN["exit"]))/button_font.measure("0"))+1
        self._button(self.navigation, "exit", self.destroy, width=exit_width).grid(row=0, column=5, sticky="e")

    def _build_home(self):
        page = self._new_page("home")
        page.columnconfigure(0, weight=1)
        page.rowconfigure(1, weight=1)
        self.home_header = AcademicHeader(page, self.emblems, self._label)
        self.home_header.grid(row=0, column=0, sticky="ew")
        self.home_main = ttk.Frame(page)
        self.home_main.grid(row=1, column=0, sticky="nsew")
        self.home_main.columnconfigure(0, weight=1)
        self.home_main.rowconfigure(0, weight=1)
        self.home_main.rowconfigure(4, weight=2)
        self._label(self.home_main, "course", anchor="center", justify="center").grid(row=1, column=0, sticky="ew", pady=(8, 0))
        self.home_title = self._label(self.home_main, "title", style="Title.TLabel", anchor="center", justify="center")
        self.home_title.grid(row=2, column=0, sticky="ew", padx=20, pady=(14, 18))
        self.home_main.bind("<Configure>", lambda event: self.home_title.configure(wraplength=max(300, event.width-40)))
        menu = ttk.Frame(self.home_main)
        menu.grid(row=3, column=0)
        for name in ("lab", "theory", "authors", "exit"):
            command = self.destroy if name == "exit" else lambda target=name: self.show_page(target)
            self._button(menu, name, command, width=24).pack(fill="x", pady=3)
        self.home_language_button = ttk.Button(menu, command=self.toggle_language)
        self.home_language_button.pack(fill="x", pady=(9, 3))

    def _build_lab(self):
        page = self._new_page("lab")
        page.columnconfigure(1, weight=1)
        page.rowconfigure(0, weight=1)
        self.sidebar = ScrollablePanel(page)
        self.sidebar.grid(row=0, column=0, sticky="ns", padx=(0, 18))
        toolbar = self.sidebar.toolbar
        self._label(toolbar, "parameters", style="PanelHeading.TLabel").pack(anchor="w", pady=(0, 10))
        self.start_button = self._button(toolbar, "start", self.start)
        self.start_button.pack(fill="x", pady=(0, 6))
        transport = ttk.Frame(toolbar, style="Panel.TFrame")
        transport.pack(fill="x", pady=(0, 6))
        self.pause_button = self._button(transport, "pause", self.pause, width=1)
        self.pause_button.pack(side="left", expand=True, fill="x", padx=(0, 3))
        self._button(transport, "stop", self.stop, width=1).pack(side="left", expand=True, fill="x", padx=(3, 0))
        self.resonance_button = self._button(toolbar, "resonance", self.set_resonance)
        self.resonance_button.pack(fill="x", pady=(0, 4))
        self._label(toolbar, "trajectory", style="PanelHeading.TLabel",
                    wraplength=visual.SIDEBAR_WIDTH-2*visual.PANEL_PADDING).pack(anchor="w", pady=(10, 6))
        self._button(toolbar, "rotate", self.rotate).pack(fill="x", pady=(0, 6))
        controls = self.sidebar.content
        control_font = (visual.FONT_FAMILY, visual.CONTROL_FONT_SIZE)
        controls.columnconfigure(0, weight=1)
        self.parameter_vars = {}
        self.parameter_entries = {}
        self.parameter_scales = {}
        for name, key, resolution in PARAMETER_FIELDS:
            group = ttk.Frame(controls, style="Panel.TFrame")
            group.pack(fill="x", pady=(0, 10))
            self._label(group, key, style="Parameter.TLabel").pack(anchor="w")
            variable = tk.StringVar(value=str(getattr(self.parameters, name)))
            entry = ttk.Entry(group, textvariable=variable, width=12, font=control_font)
            entry.pack(fill="x", pady=4)
            entry.bind("<Return>", self.apply_parameters)
            entry.bind("<FocusOut>", self.apply_parameters)
            minimum, maximum = PARAMETER_LIMITS[name]
            scale = tk.Scale(group, from_=minimum, to=maximum, resolution=resolution,
                             orient="horizontal", showvalue=False, highlightthickness=0,
                             background=visual.UI_COLORS["panel"],
                             command=lambda value, field=name: self._slider_changed(field, value))
            scale.pack(fill="x")
            self.parameter_vars[name] = variable
            self.parameter_entries[name] = entry
            self.parameter_scales[name] = scale
        self.drive_var = tk.BooleanVar(value=self.parameters.drive_enabled)
        self.drive_button = self._bind_text(ttk.Checkbutton(controls, variable=self.drive_var,
                                        command=self.apply_parameters, style="Panel.TCheckbutton"), "drive")
        self.drive_button.pack(anchor="w", pady=(6, 12))
        presets = ttk.Frame(controls, style="Panel.TFrame")
        presets.pack(fill="x", pady=(0, 14))
        for key, value in (("low", .025), ("medium", RESONANCE_PARAMETERS.T), ("high", 1.1)):
            self._button(presets, key, lambda temperature=value: self.set_temperature(temperature),
                         width=1, style="Compact.TButton").pack(fill="x", pady=2)
        self._label(controls, "history_window", style="Parameter.TLabel").pack(anchor="w")
        self.history_box = ttk.Combobox(controls, state="readonly", font=control_font)
        self.history_box.pack(fill="x", pady=(4, 14))
        self.history_box.bind("<<ComboboxSelected>>", self._history_selected)
        self._label(controls, "appearance", style="Parameter.TLabel").pack(anchor="w")
        self.scheme_box = ttk.Combobox(controls, state="readonly", font=control_font)
        self.scheme_box.pack(fill="x", pady=(4, 14))
        self.scheme_box.bind("<<ComboboxSelected>>", self._scheme_selected)
        self._label(controls, "speed", style="Parameter.TLabel").pack(anchor="w")
        self.speed_box = ttk.Combobox(controls, state="readonly", font=control_font)
        self.speed_box.pack(fill="x", pady=(4, 12))
        self.speed_box.bind("<<ComboboxSelected>>", self._speed_selected)
        # Перехватываем колёсико до стандартного обработчика Combobox:
        # прокрутка панели не должна незаметно менять цвет или скорость.
        for box in (self.scheme_box, self.speed_box, self.history_box):
            for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                box.bind(sequence, self.sidebar.scroll_mouse)
        self.notice_label = ttk.Label(controls, style="Hint.TLabel", wraplength=260)
        self.notice_label.pack(fill="x")
        # Эта колонка не входит в прокручиваемую область.
        field = ttk.Frame(page)
        field.grid(row=0, column=1, sticky="nsew")
        field.columnconfigure(0, weight=1)
        field.rowconfigure(2, weight=1)
        field.rowconfigure(3, weight=3)
        heading = ttk.Frame(field)
        heading.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        heading.columnconfigure(0, weight=1)
        self._label(heading, "potential", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        self.status_label = ttk.Label(heading)
        self.status_label.grid(row=0, column=1, sticky="e")
        self.statistics_label = ttk.Label(field, style="Readout.TLabel")
        self.statistics_label.grid(row=1, column=0, sticky="w")
        self.potential_canvas = tk.Canvas(field, background="white", highlightthickness=0, height=180)
        self.potential_canvas.grid(row=2, column=0, sticky="nsew")
        self.trajectory_canvas = tk.Canvas(field, background="white", highlightthickness=0, height=300)
        self.trajectory_canvas.grid(row=3, column=0, sticky="nsew")
        for canvas in (self.potential_canvas, self.trajectory_canvas):
            canvas.bind("<Configure>", self.request_draw)
        self._sync_parameter_widgets()

    def _build_theory(self):
        page = self._new_page("theory")
        page.rowconfigure(0, weight=1)
        page.columnconfigure(0, weight=1)
        self.theory_text = TheoryText(page)
        scrollbar = ttk.Scrollbar(page, orient="vertical", command=self.theory_text.yview)
        self.theory_text.configure(yscrollcommand=scrollbar.set)
        self.theory_text.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

    def _build_authors(self):
        page = self._new_page("authors")
        page.columnconfigure(0, weight=1)
        page.rowconfigure(2, weight=1)
        self.authors_header = AcademicHeader(page, self.emblems, self._label)
        self.authors_header.grid(row=0, column=0, sticky="ew")
        staff = ttk.Frame(page)
        staff.grid(row=1, column=0, sticky="ew", pady=(8, 16))
        self._label(staff, "lecturer", font=(visual.FONT_FAMILY, 14), anchor="center").pack(fill="x", pady=3)
        self._label(staff, "supervisor", font=(visual.FONT_FAMILY, 14), anchor="center").pack(fill="x", pady=3)
        cards = ttk.Frame(page)
        cards.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 12))
        cards.rowconfigure(0, weight=1)
        self.author_cards = []
        for column, (key, filename) in enumerate((("author_stanislav", "photo_stas.jpg"),
                                                ("author_evgeniya", "photo_eva.jpg"))):
            cards.columnconfigure(column, weight=1, uniform="authors")
            card = AuthorCard(cards, key, filename, self._label)
            card.grid(row=0, column=column, sticky="nsew", padx=(0, 12) if column == 0 else (12, 0))
            self.author_cards.append(card)

    def _translate(self):
        scroll_position = self.sidebar.canvas.yview()[0]
        self.title(self.tr("title"))
        self.language_button.configure(text="EN" if self.language == "ru" else "RU")
        self.home_language_button.configure(text=self.language_button.cget("text"))
        for widget, key in self._text_bindings:
            widget.configure(text=self.tr(key))
        self.scheme_box.configure(values=[visual.SCHEME_LABELS[key][self.language] for key in visual.SCHEMES])
        self.scheme_box.current(list(visual.SCHEMES).index(self.scheme))
        self.speed_box.configure(values=[self.tr("slow"), self.tr("fast")])
        self.speed_box.current(0 if self.speed == "slow" else 1)
        self.history_box.configure(values=[self.tr(f"history_{count}") for count in visual.HISTORY_PERIOD_OPTIONS])
        self.history_box.current(visual.HISTORY_PERIOD_OPTIONS.index(self.history_periods))
        if self.current_page == "theory":
            self.theory_text.show_language(self.language)
        self._update_labels()
        self.sidebar.canvas.yview_moveto(scroll_position)
        self.request_draw()

    def toggle_language(self):
        self.language = "en" if self.language == "ru" else "ru"
        self._translate()

    def show_page(self, name):
        entering_lab = name == "lab" and self.current_page != "lab"
        if name != "lab":
            self.running = False
        self.current_page = name
        if name == "theory":
            self.theory_text.show_language(self.language)
        for page_name, page in self.pages.items():
            if page_name == name:
                page.grid()
            else:
                page.grid_remove()
        if name == "home":
            self.header.grid_remove()
            self.navigation.grid_remove()
        else:
            self.header.grid()
            self.brand.grid()
            self.navigation.grid()
        self._update_labels()
        if entering_lab:
            self.start()
        self.request_draw()

    def _sync_parameter_widgets(self):
        self._updating_controls = True
        try:
            for name, variable in self.parameter_vars.items():
                value = getattr(self.parameters, name)
                variable.set(f"{value:g}")
                self.parameter_scales[name].set(value)
            if hasattr(self, "drive_var"):
                self.drive_var.set(self.parameters.drive_enabled)
        finally:
            self._updating_controls = False

    def _slider_changed(self, name, value):
        if self._updating_controls:
            return
        self.parameter_vars[name].set(value)
        if self._pending_apply is not None:
            self.after_cancel(self._pending_apply)
        # Один сброс после короткой паузы, а не сотни сбросов при движении мыши.
        self._pending_apply = self.after(150, self.apply_parameters)

    def apply_parameters(self, _event=None):
        if self._pending_apply is not None:
            self.after_cancel(self._pending_apply)
            self._pending_apply = None
        try:
            values = {name: float(variable.get().replace(",", "."))
                      for name, variable in self.parameter_vars.items()}
            candidate = Parameters(**values, seed=self.parameters.seed, dt=self.parameters.dt,
                                   drive_enabled=self.drive_var.get())
        except (ValueError, OverflowError):
            self.notice_label.configure(text=self.tr("invalid"))
            self._sync_parameter_widgets()
            return False
        if candidate != self.parameters:
            self.parameters = candidate
            self.reset_model()
        self._sync_parameter_widgets()
        self._update_labels()
        return True

    def set_temperature(self, value):
        self.parameter_vars["T"].set(str(value))
        self.apply_parameters()

    def set_resonance(self):
        """Восстановить весь показательный режим даже после неверного ввода."""
        if self._pending_apply is not None:
            self.after_cancel(self._pending_apply)
            self._pending_apply = None
        self.running = False
        self.parameters = RESONANCE_PARAMETERS
        self.speed = DEMONSTRATION_SPEED
        self.speed_box.current(1 if self.speed == "fast" else 0)
        self._sync_parameter_widgets()
        self.reset_model()
        self.start()

    def set_scheme(self, key):
        if key not in visual.SCHEMES:
            raise ValueError(key)
        self.scheme = key
        self.scheme_box.current(list(visual.SCHEMES).index(key))
        self.request_draw()

    def _scheme_selected(self, _event=None):
        self.set_scheme(list(visual.SCHEMES)[self.scheme_box.current()])

    def _speed_selected(self, _event=None):
        self.speed = "slow" if self.speed_box.current() == 0 else "fast"

    def set_history_periods(self, periods):
        """Меняет только окно рисунка: расчёт, пауза и история сохраняются."""
        if periods not in visual.HISTORY_PERIOD_OPTIONS:
            raise ValueError(periods)
        self.history_periods = periods
        self.history_box.current(visual.HISTORY_PERIOD_OPTIONS.index(periods))
        self.request_draw()

    def _history_selected(self, _event=None):
        self.set_history_periods(visual.HISTORY_PERIOD_OPTIONS[self.history_box.current()])

    def start(self):
        if self.apply_parameters():
            self.running = True
            self._last_clock = time.monotonic()
            self._update_labels()

    def pause(self):
        self.running = False
        self._update_labels()

    def stop(self):
        self.running = False
        self.reset_model()

    def reset_model(self):
        self.model = Model(self.parameters)
        self.view_limits = ViewLimits()
        self.history = deque([self.model.sample()])
        self._fractional_steps = 0.0
        self.notice_label.configure(text="")
        self._update_labels()
        self.request_draw()

    def rotate(self):
        self.vertical = not self.vertical
        self._update_labels()
        self.request_draw()

    def advance_steps(self, count):
        """Отдельный метод нужен для проверки интерфейса без ожидания таймера."""
        for _ in range(count):
            self.model.step()
            if self.model.steps % SAMPLES_EVERY_STEPS == 0:
                self.history.append(self.model.sample())
        # Храним максимальное окно: расширить график можно сразу, даже на паузе.
        cutoff = self.model.t - max(visual.HISTORY_PERIOD_OPTIONS)*2*math.pi/self.parameters.omega
        while len(self.history) > 1 and self.history[0].t < cutoff:
            self.history.popleft()

    def _tick(self):
        now = time.monotonic()
        elapsed = min(now - self._last_clock, 0.15)
        self._last_clock = now
        if self.running and self.current_page == "lab":
            steps_per_second = 100 if self.speed == "slow" else 1500
            self._fractional_steps += elapsed * steps_per_second
            steps = int(self._fractional_steps)
            self._fractional_steps -= steps
            try:
                self.advance_steps(steps)
            except (ArithmeticError, ValueError):
                self.running = False
                self.notice_label.configure(text=self.tr("error"))
            self._update_labels()
            self.request_draw()
        self.after(FRAME_MILLISECONDS, self._tick)

    def _update_labels(self):
        if not hasattr(self, "status_label"):
            return
        status = "running" if self.running else "paused" if self.model.t else "ready"
        self.status_label.configure(text=self.tr(status))
        self.pause_button.configure(state="normal" if self.running else "disabled")
        enabled = "normal" if self.parameters.drive_enabled else "disabled"
        for name in ("f", "omega"):
            self.parameter_entries[name].configure(state=enabled)
            self.parameter_scales[name].configure(state=enabled)
        transitions = str(self.model.transitions) if self.parameters.a else "—"
        self.statistics_label.configure(text=f"t = {self.model.t:.1f}     x = {self.model.x:.2f}     {self.tr('transitions')}: {transitions}")

    def request_draw(self, _event=None):
        if not self._render_pending:
            self._render_pending = True
            self.after_idle(self._draw)

    def _draw(self):
        self._render_pending = False
        if self.current_page == "lab":
            # Добавляем текущую точку только в рисунок; история модели не меняется.
            cutoff = self.model.t - self.history_periods*2*math.pi/self.parameters.omega
            visible = [sample for sample in self.history if sample.t >= cutoff]
            if not visible or visible[-1].t != self.model.t:
                visible.append(self.model.sample())
            self.view_limits.update(self.parameters, visible, self.model.x)
            self._scenes = [
                potential_scene(self.parameters, self.model.t, self.model.x, visible,
                                max(300, self.potential_canvas.winfo_width()),
                                max(160, self.potential_canvas.winfo_height()), self.scheme, self.language, self.view_limits,
                                connect_trajectory=self.vertical),
                trajectory_scene(self.parameters, self.model.t, visible,
                                 max(300, self.trajectory_canvas.winfo_width()),
                                 max(180, self.trajectory_canvas.winfo_height()), self.scheme,
                                 self.vertical, self.language, self.view_limits, periods=self.history_periods),
            ]
            for scene, canvas in zip(self._scenes, (self.potential_canvas, self.trajectory_canvas)):
                scene.draw(canvas)
