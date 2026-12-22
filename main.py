import tkinter as tk
from tkinter import ttk, messagebox
import psutil
import time
import json
from pathlib import Path
from collections import deque
from datetime import datetime


# ==================================================
# CONFIGURATION
# ==================================================

CONFIG_DIR = Path.home() / ".netscope"
CONFIG_FILE = CONFIG_DIR / "settings.json"

DEFAULTS = {
    "interval": 1000,
    "unit": "KB/s",
    "theme": "Dark",
    "interface": "All interfaces",
    "history": 60,
    "auto_start": True
}

THEMES = {
    "Dark": {
        "bg": "#0B1018",
        "sidebar": "#101722",
        "card": "#151F2C",
        "card2": "#1C2939",
        "border": "#29384B",
        "white": "#EDF3FC",
        "muted": "#8292A7",
        "blue": "#579DFF",
        "green": "#42D6A0",
        "red": "#FF647C",
        "input": "#1C2939"
    },
    "Light": {
        "bg": "#F1F4F9",
        "sidebar": "#FFFFFF",
        "card": "#FFFFFF",
        "card2": "#E8EEF7",
        "border": "#DCE3ED",
        "white": "#17243A",
        "muted": "#77869A",
        "blue": "#347DE0",
        "green": "#159B70",
        "red": "#D94D68",
        "input": "#F0F3F8"
    }
}


def load_settings():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        settings = DEFAULTS.copy()
        settings.update(data)

        if settings["theme"] not in THEMES:
            settings["theme"] = "Dark"

        return settings

    except (OSError, ValueError, TypeError):
        return DEFAULTS.copy()


# ==================================================
# MAIN APPLICATION
# ==================================================

class NetScope:

    def __init__(self, root):

        self.root = root
        self.settings = load_settings()

        self.root.title("NETSCOPE")
        self.root.geometry("1160x760")
        self.root.minsize(900, 620)

        self.colors = THEMES[self.settings["theme"]]
        self.configure_ttk_theme()

        self.page = "Overview"
        self.monitoring = self.settings["auto_start"]

        self.previous = psutil.net_io_counters(pernic=True)
        self.previous_time = time.monotonic()

        self.session_down = 0
        self.session_up = 0
        self.peak_down = 0
        self.peak_up = 0

        self.down_speed = 0
        self.up_speed = 0

        self.started_at = time.monotonic()

        capacity = self.history_capacity()
        self.history_down = deque([0] * capacity, maxlen=capacity)
        self.history_up = deque([0] * capacity, maxlen=capacity)

        self.create_shell()
        self.show_page("Overview")
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.update_data()

    # ==================================================
    # HELPERS
    # ==================================================

    def c(self, name):
        return self.colors[name]

    def configure_ttk_theme(self):
        """Apply the selected palette to ttk widgets as well as classic Tk widgets."""
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        c = self.colors
        style.configure(
            "TCombobox",
            fieldbackground=c["input"],
            background=c["card2"],
            foreground=c["white"],
            arrowcolor=c["blue"],
            bordercolor=c["border"],
            lightcolor=c["border"],
            darkcolor=c["border"],
            padding=(10, 7),
            relief="flat"
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", c["input"]), ("disabled", c["card"])],
            foreground=[("readonly", c["white"]), ("disabled", c["muted"])],
            selectbackground=[("readonly", c["input"])],
            selectforeground=[("readonly", c["white"])],
            background=[("active", c["card2"])]
        )
        style.configure(
            "Vertical.TScrollbar",
            background=c["card2"],
            troughcolor=c["bg"],
            bordercolor=c["bg"],
            arrowcolor=c["muted"]
        )

    def history_capacity(self):
        interval = max(100, int(self.settings.get("interval", 1000)))
        seconds = max(2, int(self.settings.get("history", 60)))
        return max(2, round(seconds * 1000 / interval))

    def save_settings(self):

        try:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)

            with open(CONFIG_FILE, "w", encoding="utf-8") as file:
                json.dump(
                    self.settings,
                    file,
                    indent=4,
                    ensure_ascii=False
                )
            return True

        except OSError as error:
            messagebox.showerror("NETSCOPE", str(error))
            return False

    @staticmethod
    def format_bytes(value):

        units = ["B", "KB", "MB", "GB", "TB"]

        for unit in units:
            if value < 1024:
                return f"{value:.2f} {unit}"
            value /= 1024

        return f"{value:.2f} PB"

    def format_speed(self, value):

        if self.settings["unit"] == "Mbps":
            return f"{value * 8 / 1_000_000:.2f} Mbps"

        if value >= 1024 ** 2:
            return f"{value / 1024**2:.2f} MB/s"

        return f"{value / 1024:.2f} KB/s"

    def make_button(self, parent, text, command, primary=False):

        normal_bg = self.c("blue") if primary else self.c("card2")
        normal_fg = "#FFFFFF" if primary else self.c("white")
        button = tk.Button(
            parent,
            text=text,
            command=command,
            bg=normal_bg,
            fg=normal_fg,
            activebackground=self.c("blue"),
            activeforeground="#FFFFFF",
            font=("Arial", 9, "bold"),
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=17,
            pady=10,
            highlightthickness=1,
            highlightbackground=self.c("border"),
            highlightcolor=self.c("blue")
        )
        hover_bg = self.c("blue") if primary else self.c("border")
        button.bind("<Enter>", lambda _event: button.configure(bg=hover_bg))
        button.bind("<Leave>", lambda _event: button.configure(bg=normal_bg))
        return button

    def make_card(self, parent, title, initial, color):

        frame = tk.Frame(
            parent,
            bg=self.c("card"),
            highlightbackground=self.c("border"),
            highlightthickness=1
        )

        tk.Label(
            frame,
            text=title,
            bg=self.c("card"),
            fg=self.c("muted"),
            font=("Arial", 8, "bold")
        ).pack(anchor="w", padx=18, pady=(17, 7))

        value = tk.Label(
            frame,
            text=initial,
            bg=self.c("card"),
            fg=color,
            font=("Arial", 20, "bold")
        )

        value.pack(anchor="w", padx=18, pady=(0, 17))

        return frame, value

    def make_section(self, parent, title, description=None):

        tk.Label(
            parent,
            text=title,
            bg=self.c("bg"),
            fg=self.c("white"),
            font=("Arial", 12, "bold")
        ).pack(anchor="w", pady=(5, 5))

        if description:
            tk.Label(
                parent,
                text=description,
                bg=self.c("bg"),
                fg=self.c("muted"),
                font=("Arial", 9)
            ).pack(anchor="w", pady=(0, 12))

    # ==================================================
    # SHELL
    # ==================================================

    def create_shell(self):

        self.root.configure(bg=self.c("bg"))
        self.root.option_add("*TCombobox*Listbox.background", self.c("input"))
        self.root.option_add("*TCombobox*Listbox.foreground", self.c("white"))
        self.root.option_add("*TCombobox*Listbox.selectBackground", self.c("blue"))
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#FFFFFF")

        self.sidebar = tk.Frame(
            self.root,
            bg=self.c("sidebar"),
            width=220
        )

        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self.main = tk.Frame(
            self.root,
            bg=self.c("bg")
        )

        self.main.pack(side="left", fill="both", expand=True)

        self.create_sidebar()
        self.create_header()

        self.page_container = tk.Frame(
            self.main,
            bg=self.c("bg")
        )

        self.page_container.pack(
            fill="both",
            expand=True,
            padx=32,
            pady=(0, 25)
        )

    def create_sidebar(self):

        brand = tk.Frame(
            self.sidebar,
            bg=self.c("sidebar")
        )

        brand.pack(fill="x", padx=23, pady=(30, 45))

        tk.Label(
            brand,
            text="N",
            bg=self.c("blue"),
            fg="#FFFFFF",
            font=("Arial", 18, "bold"),
            width=2,
            height=1
        ).pack(side="left")

        tk.Label(
            brand,
            text=" NETSCOPE",
            bg=self.c("sidebar"),
            fg=self.c("white"),
            font=("Arial", 15, "bold")
        ).pack(side="left")

        tk.Label(
            self.sidebar,
            text="WORKSPACE",
            bg=self.c("sidebar"),
            fg=self.c("muted"),
            font=("Arial", 8, "bold")
        ).pack(anchor="w", padx=25, pady=(0, 13))

        self.nav_buttons = {}

        for name, icon in [
            ("Overview", "◈"),
            ("Network", "⌁"),
            ("Statistics", "▤")
        ]:
            self.add_nav(name, icon)

        tk.Frame(
            self.sidebar,
            bg=self.c("border"),
            height=1
        ).pack(fill="x", padx=20, pady=23)

        tk.Label(
            self.sidebar,
            text="PREFERENCES",
            bg=self.c("sidebar"),
            fg=self.c("muted"),
            font=("Arial", 8, "bold")
        ).pack(anchor="w", padx=25, pady=(0, 13))

        self.add_nav("Settings", "⚙")

        bottom = tk.Frame(
            self.sidebar,
            bg=self.c("sidebar")
        )

        bottom.pack(side="bottom", fill="x", padx=22, pady=25)

        tk.Label(
            bottom,
            text="NETSCOPE DESKTOP",
            bg=self.c("sidebar"),
            fg=self.c("white"),
            font=("Arial", 9, "bold")
        ).pack(anchor="w")

        tk.Label(
            bottom,
            text="Version 2.0.0",
            bg=self.c("sidebar"),
            fg=self.c("muted"),
            font=("Arial", 8)
        ).pack(anchor="w", pady=5)

    def add_nav(self, name, icon):

        button = tk.Button(
            self.sidebar,
            text=f"   {icon}     {name}",
            bg=self.c("sidebar"),
            fg=self.c("muted"),
            activebackground=self.c("card2"),
            activeforeground=self.c("white"),
            font=("Arial", 10),
            anchor="w",
            bd=0,
            relief="flat",
            cursor="hand2",
            padx=12,
            pady=13,
            command=lambda: self.show_page(name)
        )

        button.pack(fill="x", padx=13, pady=3)
        self.nav_buttons[name] = button

    def create_header(self):

        header = tk.Frame(
            self.main,
            bg=self.c("bg")
        )

        header.pack(fill="x", padx=32, pady=(27, 24))

        left = tk.Frame(header, bg=self.c("bg"))
        left.pack(side="left")

        self.page_title = tk.Label(
            left,
            text="Overview",
            bg=self.c("bg"),
            fg=self.c("white"),
            font=("Arial", 23, "bold")
        )

        self.page_title.pack(anchor="w")

        self.page_subtitle = tk.Label(
            left,
            text="Real-time network monitoring",
            bg=self.c("bg"),
            fg=self.c("muted"),
            font=("Arial", 9)
        )

        self.page_subtitle.pack(anchor="w", pady=(5, 0))

        right = tk.Frame(header, bg=self.c("bg"))
        right.pack(side="right")

        self.clock = tk.Label(
            right,
            text="",
            bg=self.c("bg"),
            fg=self.c("white"),
            font=("Arial", 11, "bold")
        )

        self.clock.pack(anchor="e")

        self.status = tk.Label(
            right,
            text="● INITIALIZING",
            bg=self.c("bg"),
            fg=self.c("green"),
            font=("Arial", 9, "bold")
        )

        self.status.pack(anchor="e", pady=(7, 0))

    # ==================================================
    # NAVIGATION
    # ==================================================

    def show_page(self, name):

        self.page = name

        for page, button in self.nav_buttons.items():

            if page == name:
                button.config(
                    bg=self.c("card2"),
                    fg=self.c("blue"),
                    font=("Arial", 10, "bold")
                )
            else:
                button.config(
                    bg=self.c("sidebar"),
                    fg=self.c("muted"),
                    font=("Arial", 10)
                )

        subtitles = {
            "Overview": "Your network at a glance.",
            "Network": "Network interfaces and connection details.",
            "Statistics": "Session traffic and performance analytics.",
            "Settings": "Personalize your NETSCOPE experience."
        }

        self.page_title.config(text=name)
        self.page_subtitle.config(text=subtitles[name])

        for widget in self.page_container.winfo_children():
            widget.destroy()

        if name == "Overview":
            self.build_overview()

        elif name == "Network":
            self.build_network()

        elif name == "Statistics":
            self.build_statistics()

        elif name == "Settings":
            self.build_settings()

    # ==================================================
    # OVERVIEW
    # ==================================================

    def build_overview(self):

        content = self.page_container

        top = tk.Frame(content, bg=self.c("bg"))
        top.pack(fill="x")

        self.down_label = self.speed_card(
            top, "DOWNLOAD SPEED", "↓", self.c("blue")
        )

        self.up_label = self.speed_card(
            top, "UPLOAD SPEED", "↑", self.c("green")
        )

        traffic = tk.Frame(content, bg=self.c("bg"))
        traffic.pack(fill="x", pady=17)

        self.total_down = self.small_card(
            traffic, "TOTAL DOWNLOADED", self.c("blue")
        )

        self.total_up = self.small_card(
            traffic, "TOTAL UPLOADED", self.c("green")
        )

        chart = tk.Frame(
            content,
            bg=self.c("card"),
            highlightbackground=self.c("border"),
            highlightthickness=1
        )

        chart.pack(fill="both", expand=True)

        chart_header = tk.Frame(chart, bg=self.c("card"))
        chart_header.pack(fill="x", padx=20, pady=17)

        tk.Label(
            chart_header,
            text="Network Activity",
            bg=self.c("card"),
            fg=self.c("white"),
            font=("Arial", 12, "bold")
        ).pack(side="left")

        self.live_label = tk.Label(
            chart_header,
            text="● LIVE",
            bg=self.c("card"),
            fg=self.c("green"),
            font=("Arial", 8, "bold")
        )

        self.live_label.pack(side="right")

        legend = tk.Frame(chart, bg=self.c("card"))
        legend.pack(anchor="w", padx=20, pady=(0, 7))

        self.add_legend(legend, self.c("blue"), "Download")
        self.add_legend(legend, self.c("green"), "Upload")

        self.canvas = tk.Canvas(
            chart,
            bg=self.c("card"),
            highlightthickness=0
        )

        self.canvas.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=(0, 15)
        )
        self.canvas.bind("<Configure>", lambda _event: self.draw_chart())

        self.update_overview()

    def speed_card(self, parent, title, symbol, color):

        frame = tk.Frame(
            parent,
            bg=self.c("card"),
            highlightbackground=self.c("border"),
            highlightthickness=1
        )

        frame.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 8) if title == "DOWNLOAD SPEED" else (8, 0)
        )

        tk.Label(
            frame,
            text=f"{symbol}   {title}",
            bg=self.c("card"),
            fg=self.c("muted"),
            font=("Arial", 9, "bold")
        ).pack(anchor="w", padx=20, pady=(18, 8))

        label = tk.Label(
            frame,
            text=self.format_speed(0),
            bg=self.c("card"),
            fg=color,
            font=("Arial", 24, "bold")
        )

        label.pack(anchor="w", padx=20, pady=(0, 20))

        return label

    def small_card(self, parent, title, color):

        frame = tk.Frame(
            parent,
            bg=self.c("card"),
            highlightbackground=self.c("border"),
            highlightthickness=1
        )

        frame.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 8) if title == "TOTAL DOWNLOADED" else (8, 0)
        )

        tk.Label(
            frame,
            text=title,
            bg=self.c("card"),
            fg=self.c("muted"),
            font=("Arial", 8, "bold")
        ).pack(anchor="w", padx=17, pady=(13, 5))

        label = tk.Label(
            frame,
            text="0 B",
            bg=self.c("card"),
            fg=color,
            font=("Arial", 15, "bold")
        )

        label.pack(anchor="w", padx=17, pady=(0, 13))

        return label

    def add_legend(self, parent, color, name):

        tk.Label(
            parent,
            text=f"●  {name}",
            bg=self.c("card"),
            fg=color,
            font=("Arial", 8)
        ).pack(side="left", padx=(0, 20))

    # ==================================================
    # NETWORK PAGE
    # ==================================================

    def build_network(self):

        top = tk.Frame(
            self.page_container,
            bg=self.c("bg")
        )

        top.pack(fill="x", pady=(0, 15))

        tk.Label(
            top,
            text="AVAILABLE INTERFACES",
            bg=self.c("bg"),
            fg=self.c("muted"),
            font=("Arial", 9, "bold")
        ).pack(side="left")

        self.make_button(
            top,
            "↻  Refresh",
            self.refresh_network,
            True
        ).pack(side="right")

        self.network_rows = tk.Frame(
            self.page_container,
            bg=self.c("bg")
        )

        self.network_rows.pack(fill="both", expand=True)

        self.refresh_network()

    def refresh_network(self):

        if not hasattr(self, "network_rows"):
            return

        for widget in self.network_rows.winfo_children():
            widget.destroy()

        stats = psutil.net_if_stats()
        counters = psutil.net_io_counters(pernic=True)

        for name, info in stats.items():

            counter = counters.get(name)

            if counter is None:
                continue

            frame = tk.Frame(
                self.network_rows,
                bg=self.c("card"),
                highlightbackground=self.c("border"),
                highlightthickness=1
            )

            frame.pack(fill="x", pady=5)

            left = tk.Frame(frame, bg=self.c("card"))
            left.pack(side="left", padx=18, pady=15)

            tk.Label(
                left,
                text=name,
                bg=self.c("card"),
                fg=self.c("white"),
                font=("Arial", 11, "bold")
            ).pack(anchor="w")

            tk.Label(
                left,
                text=f"MTU: {info.mtu}  •  Link: {info.speed} Mbps",
                bg=self.c("card"),
                fg=self.c("muted"),
                font=("Arial", 8)
            ).pack(anchor="w", pady=5)

            right = tk.Frame(frame, bg=self.c("card"))
            right.pack(side="right", padx=18)

            active = info.isup

            tk.Label(
                right,
                text="● UP" if active else "● DOWN",
                bg=self.c("card"),
                fg=self.c("green") if active else self.c("red"),
                font=("Arial", 9, "bold")
            ).pack(anchor="e")

            tk.Label(
                right,
                text=f"↓ {self.format_bytes(counter.bytes_recv)}",
                bg=self.c("card"),
                fg=self.c("blue"),
                font=("Arial", 9)
            ).pack(anchor="e", pady=3)

            tk.Label(
                right,
                text=f"↑ {self.format_bytes(counter.bytes_sent)}",
                bg=self.c("card"),
                fg=self.c("green"),
                font=("Arial", 9)
            ).pack(anchor="e")

    # ==================================================
    # STATISTICS PAGE
    # ==================================================

    def build_statistics(self):

        grid = tk.Frame(
            self.page_container,
            bg=self.c("bg")
        )

        grid.pack(fill="x")

        self.stat_cards = {}

        items = [
            ("Download", "0 B", self.c("blue")),
            ("Upload", "0 B", self.c("green")),
            ("Peak Download", "0 KB/s", self.c("blue")),
            ("Peak Upload", "0 KB/s", self.c("green"))
        ]

        for i, (name, value, color) in enumerate(items):

            frame, label = self.make_card(
                grid, name.upper(), value, color
            )

            frame.grid(
                row=i // 2,
                column=i % 2,
                sticky="nsew",
                padx=6,
                pady=6
            )

            self.stat_cards[name] = label

        grid.grid_columnconfigure(0, weight=1)
        grid.grid_columnconfigure(1, weight=1)

        info = tk.Frame(
            self.page_container,
            bg=self.c("card"),
            highlightbackground=self.c("border"),
            highlightthickness=1
        )

        info.pack(fill="x", pady=20)

        tk.Label(
            info,
            text="SESSION INFORMATION",
            bg=self.c("card"),
            fg=self.c("white"),
            font=("Arial", 11, "bold")
        ).pack(anchor="w", padx=20, pady=(18, 10))

        self.session_time = tk.Label(
            info,
            text="Running time: 00:00:00",
            bg=self.c("card"),
            fg=self.c("muted"),
            font=("Arial", 10)
        )

        self.session_time.pack(anchor="w", padx=20, pady=(0, 18))

        self.update_statistics()

    # ==================================================
    # SETTINGS PAGE
    # ==================================================

    def setting_row(self, parent, title, description):

        row = tk.Frame(parent, bg=self.c("card"))
        row.pack(fill="x", padx=20, pady=11)

        left = tk.Frame(row, bg=self.c("card"))
        left.pack(side="left", fill="x", expand=True)

        tk.Label(
            left,
            text=title,
            bg=self.c("card"),
            fg=self.c("white"),
            font=("Arial", 10, "bold")
        ).pack(anchor="w")

        tk.Label(
            left,
            text=description,
            bg=self.c("card"),
            fg=self.c("muted"),
            font=("Arial", 8)
        ).pack(anchor="w", pady=(4, 0))

        return row

    def build_settings(self):

        container = tk.Frame(self.page_container, bg=self.c("bg"))
        container.pack(fill="both", expand=True)

        # Keep the action buttons visible at the bottom of the window.
        footer = tk.Frame(container, bg=self.c("bg"))
        footer.pack(side="bottom", fill="x", pady=(8, 0))

        tk.Frame(footer, bg=self.c("border"), height=1).pack(fill="x", pady=(0, 10))

        actions = tk.Frame(footer, bg=self.c("bg"))
        actions.pack(fill="x")

        self.make_button(
            actions, "Apply changes", self.apply_settings, True
        ).pack(side="left")

        self.make_button(
            actions, "Restore defaults", self.restore_defaults
        ).pack(side="left", padx=10)

        self.make_button(
            actions, "Reset session", self.reset_statistics
        ).pack(side="right")

        tk.Label(
            footer,
            text=f"Settings file: {CONFIG_FILE}",
            bg=self.c("bg"),
            fg=self.c("muted"),
            font=("Arial", 8)
        ).pack(anchor="w", pady=(8, 0))

        # Settings content can scroll independently; the footer never disappears.
        body = tk.Frame(container, bg=self.c("bg"))
        body.pack(side="top", fill="both", expand=True)

        canvas = tk.Canvas(body, bg=self.c("bg"), highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=canvas.yview)
        content = tk.Frame(canvas, bg=self.c("bg"))

        content_window = canvas.create_window((0, 0), window=content, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        content.bind(
            "<Configure>",
            lambda _event: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(content_window, width=event.width)
        )

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def _scroll_settings(event):
            if event.delta:
                canvas.yview_scroll(int(-event.delta / 120), "units")
        canvas.bind("<Enter>", lambda _event: canvas.bind_all("<MouseWheel>", _scroll_settings))
        canvas.bind("<Leave>", lambda _event: canvas.unbind_all("<MouseWheel>"))

        self.make_section(
            content, "Appearance",
            "Customize the look and feel of your application."
        )

        appearance = tk.Frame(
            content, bg=self.c("card"),
            highlightbackground=self.c("border"), highlightthickness=1
        )
        appearance.pack(fill="x", pady=(0, 18))

        self.theme_var = tk.StringVar(value=self.settings["theme"])
        row = self.setting_row(
            appearance, "Application theme",
            "Choose your preferred color scheme."
        )
        self.create_combo(row, self.theme_var, ["Dark", "Light"])

        self.make_section(
            content, "Monitoring",
            "Configure network measurement and performance."
        )

        monitoring = tk.Frame(
            content, bg=self.c("card"),
            highlightbackground=self.c("border"), highlightthickness=1
        )
        monitoring.pack(fill="x", pady=(0, 18))

        self.interval_var = tk.StringVar(value=str(self.settings["interval"]))
        row = self.setting_row(
            monitoring, "Refresh interval",
            "How frequently network information is updated."
        )
        self.create_combo(row, self.interval_var, ["500", "1000", "2000", "5000"], suffix=" ms")

        self.unit_var = tk.StringVar(value=self.settings["unit"])
        row = self.setting_row(
            monitoring, "Speed measurement",
            "Choose how transfer speeds are displayed."
        )
        self.create_combo(row, self.unit_var, ["KB/s", "Mbps"])

        self.history_var = tk.StringVar(value=str(self.settings["history"]))
        row = self.setting_row(
            monitoring, "Chart history",
            "Number of seconds shown in the live graph."
        )
        self.create_combo(row, self.history_var, ["30", "60", "120", "300"], suffix=" seconds")

        interfaces = ["All interfaces"] + list(psutil.net_if_addrs().keys())
        self.interface_var = tk.StringVar(value=self.settings["interface"])
        if self.settings["interface"] not in interfaces:
            self.interface_var.set("All interfaces")

        row = self.setting_row(
            monitoring, "Network interface",
            "Select a specific adapter or monitor all adapters."
        )
        self.create_combo(row, self.interface_var, interfaces)

        self.make_section(
            content, "Startup",
            "Control how NETSCOPE behaves when launched."
        )

        startup = tk.Frame(
            content, bg=self.c("card"),
            highlightbackground=self.c("border"), highlightthickness=1
        )
        startup.pack(fill="x", pady=(0, 18))

        self.autostart_var = tk.BooleanVar(value=self.settings["auto_start"])
        row = self.setting_row(
            startup, "Start monitoring automatically",
            "Begin collecting network statistics when the app opens."
        )
        self.create_toggle(row, self.autostart_var)

        # Recalculate the scroll area after the widgets have been laid out.
        content.update_idletasks()
        canvas.configure(scrollregion=canvas.bbox("all"))

    def create_combo(self, parent, variable, values, suffix=""):

        menu = ttk.Combobox(
            parent,
            textvariable=variable,
            values=values,
            state="readonly",
            width=17,
            font=("Arial", 9)
        )

        menu.pack(side="right", padx=20, ipady=5)

        return menu

    def create_toggle(self, parent, variable):

        toggle = tk.Checkbutton(
            parent,
            variable=variable,
            text="Enabled",
            bg=self.c("card"),
            fg=self.c("blue"),
            activebackground=self.c("card"),
            activeforeground=self.c("white"),
            selectcolor=self.c("card2"),
            font=("Arial", 9, "bold"),
            cursor="hand2"
        )

        toggle.pack(side="right", padx=20)

    # ==================================================
    # SETTINGS ACTIONS
    # ==================================================

    def apply_settings(self):

        try:
            updated = {
                "theme": self.theme_var.get(),
                "interval": int(self.interval_var.get()),
                "unit": self.unit_var.get(),
                "history": int(self.history_var.get()),
                "interface": self.interface_var.get(),
                "auto_start": bool(self.autostart_var.get())
            }

            if updated["theme"] not in THEMES:
                raise ValueError("Invalid theme selected.")
            if updated["interval"] not in (500, 1000, 2000, 5000):
                raise ValueError("Invalid refresh interval.")
            if updated["unit"] not in ("KB/s", "Mbps"):
                raise ValueError("Invalid speed unit.")
            if updated["history"] not in (30, 60, 120, 300):
                raise ValueError("Invalid chart history.")

            previous_settings = self.settings
            self.settings = updated
            if not self.save_settings():
                self.settings = previous_settings
                return

            self.monitoring = updated["auto_start"]
            capacity = self.history_capacity()
            self.history_down = deque(list(self.history_down)[-capacity:], maxlen=capacity)
            self.history_up = deque(list(self.history_up)[-capacity:], maxlen=capacity)

            # Reset the sampling baseline so changing interfaces/settings cannot
            # create an artificial speed spike.
            self.previous = psutil.net_io_counters(pernic=True)
            self.previous_time = time.monotonic()

            messagebox.showinfo(
                "NETSCOPE",
                "Settings saved and applied successfully."
            )
            self.rebuild_interface()

        except (ValueError, KeyError) as error:
            messagebox.showerror("Settings Error", str(error))

    def restore_defaults(self):

        answer = messagebox.askyesno(
            "Restore Defaults",
            "Restore all settings to their default values?"
        )

        if not answer:
            return

        self.settings = DEFAULTS.copy()
        self.monitoring = self.settings["auto_start"]

        capacity = self.history_capacity()
        self.history_down = deque([0] * capacity, maxlen=capacity)
        self.history_up = deque([0] * capacity, maxlen=capacity)
        self.previous = psutil.net_io_counters(pernic=True)
        self.previous_time = time.monotonic()

        if self.save_settings():
            self.rebuild_interface()

    def reset_statistics(self):

        answer = messagebox.askyesno(
            "Reset Session",
            "Reset all current session statistics?"
        )

        if not answer:
            return

        self.session_down = 0
        self.session_up = 0
        self.peak_down = 0
        self.peak_up = 0

        self.started_at = time.monotonic()

        self.history_down = deque(
            [0] * self.settings["history"],
            maxlen=self.settings["history"]
        )

        self.history_up = deque(
            [0] * self.settings["history"],
            maxlen=self.settings["history"]
        )

        self.previous = psutil.net_io_counters(pernic=True)
        self.previous_time = time.monotonic()

        messagebox.showinfo(
            "NETSCOPE",
            "Session statistics reset successfully."
        )

        self.update_overview()
        self.update_statistics()

    def rebuild_interface(self):

        self.colors = THEMES[self.settings["theme"]]
        self.configure_ttk_theme()

        for widget in self.root.winfo_children():
            widget.destroy()

        self.create_shell()
        self.show_page(self.page)

    def close(self):
        self.monitoring = False
        self.root.destroy()

    # ==================================================
    # LIVE DATA
    # ==================================================

    def update_data(self):

        now = time.monotonic()
        current = psutil.net_io_counters(pernic=True)

        elapsed = now - self.previous_time

        received = 0
        sent = 0

        selected = self.settings["interface"]

        for name, counter in current.items():

            if selected != "All interfaces" and name != selected:
                continue

            old = self.previous.get(name)

            if old is not None:

                received += max(
                    0, counter.bytes_recv - old.bytes_recv
                )

                sent += max(
                    0, counter.bytes_sent - old.bytes_sent
                )

        if self.monitoring and elapsed > 0:

            self.down_speed = received / elapsed
            self.up_speed = sent / elapsed

            self.session_down += received
            self.session_up += sent

            self.peak_down = max(
                self.peak_down, self.down_speed
            )

            self.peak_up = max(
                self.peak_up, self.up_speed
            )

            self.history_down.append(self.down_speed)
            self.history_up.append(self.up_speed)

        else:

            self.down_speed = 0
            self.up_speed = 0

        self.previous = current
        self.previous_time = now

        if self.page == "Overview":
            self.update_overview()

        elif self.page == "Statistics":
            self.update_statistics()

        self.clock.config(
            text=datetime.now().strftime("%H:%M:%S")
        )

        if self.monitoring:
            self.status.config(
                text="● MONITORING ACTIVE",
                fg=self.c("green")
            )
        else:
            self.status.config(
                text="● MONITORING PAUSED",
                fg=self.c("red")
            )

        self.root.after(
            self.settings["interval"],
            self.update_data
        )

    # ==================================================
    # PAGE UPDATES
    # ==================================================

    def update_overview(self):

        if not hasattr(self, "down_label"):
            return

        self.down_label.config(
            text=self.format_speed(self.down_speed)
        )

        self.up_label.config(
            text=self.format_speed(self.up_speed)
        )

        self.total_down.config(
            text=self.format_bytes(self.session_down)
        )

        self.total_up.config(
            text=self.format_bytes(self.session_up)
        )

        self.draw_chart()

    def update_statistics(self):

        if not hasattr(self, "stat_cards"):
            return

        self.stat_cards["Download"].config(
            text=self.format_bytes(self.session_down)
        )

        self.stat_cards["Upload"].config(
            text=self.format_bytes(self.session_up)
        )

        self.stat_cards["Peak Download"].config(
            text=self.format_speed(self.peak_down)
        )

        self.stat_cards["Peak Upload"].config(
            text=self.format_speed(self.peak_up)
        )

        elapsed = int(time.monotonic() - self.started_at)

        h = elapsed // 3600
        m = (elapsed % 3600) // 60
        s = elapsed % 60

        self.session_time.config(
            text=f"Running time: {h:02}:{m:02}:{s:02}"
        )

    # ==================================================
    # CHART
    # ==================================================

    def draw_chart(self):

        if not hasattr(self, "canvas"):
            return

        canvas = self.canvas
        canvas.delete("all")

        width = canvas.winfo_width()
        height = canvas.winfo_height()

        if width < 100 or height < 80:
            return

        left = 75
        right = width - 15
        top = 15
        bottom = height - 20

        gw = right - left
        gh = bottom - top

        maximum = max(
            max(self.history_down, default=0),
            max(self.history_up, default=0),
            1024
        ) * 1.25

        for i in range(5):

            y = top + gh * i / 4

            canvas.create_line(
                left, y, right, y,
                fill=self.c("border"),
                dash=(2, 5)
            )

            value = maximum * (1 - i / 4)

            canvas.create_text(
                3, y,
                text=self.format_speed(value),
                fill=self.c("muted"),
                anchor="w",
                font=("Arial", 7)
            )

        def draw_line(values, color):

            if len(values) < 2:
                return

            points = []

            for i, value in enumerate(values):

                x = left + gw * i / (len(values) - 1)
                y = bottom - gh * value / maximum

                points.extend([x, y])

            canvas.create_line(
                *points,
                fill=color,
                width=2,
                smooth=True,
                splinesteps=20
            )

        draw_line(self.history_down, self.c("blue"))
        draw_line(self.history_up, self.c("green"))


# ==================================================
# START
# ==================================================

if __name__ == "__main__":

    root = tk.Tk()
    app = NetScope(root)
    root.mainloop()