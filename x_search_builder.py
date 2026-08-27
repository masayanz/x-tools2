import tkinter as tk
from tkinter import ttk, messagebox
from urllib.parse import quote
import webbrowser
import re
import json
import calendar

from pathlib import Path
from datetime import datetime


APP_TITLE = "X Search URL Builder"
X_SEARCH_BASE = "https://x.com/search"

BASE_DIR = Path(__file__).resolve().parent

SEARCH_HISTORY_FILE = BASE_DIR / "x_search_history.json"
INPUT_HISTORY_FILE = BASE_DIR / "x_input_history.json"

MAX_SEARCH_HISTORY = 500
MAX_INPUT_HISTORY = 100


# ==============================================================
# Calendar popup
# ==============================================================

class CalendarPopup(tk.Toplevel):
    def __init__(self, parent, initial_date, callback):
        super().__init__(parent)

        self.callback = callback

        self.title("日付を選択")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        try:
            parsed = parse_date(initial_date)
        except ValueError:
            parsed = datetime.now()

        if parsed:
            self.year = parsed.year
            self.month = parsed.month
        else:
            now = datetime.now()
            self.year = now.year
            self.month = now.month

        self._create_ui()

        self.update_idletasks()

        x = (
            parent.winfo_rootx()
            + parent.winfo_width() // 2
            - self.winfo_width() // 2
        )

        y = (
            parent.winfo_rooty()
            + parent.winfo_height() // 2
            - self.winfo_height() // 2
        )

        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")

    def _create_ui(self):
        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")

        ttk.Button(
            top,
            text="◀",
            width=4,
            command=self.prev_month
        ).pack(side="left")

        self.title_label = ttk.Label(
            top,
            anchor="center",
            font=("Yu Gothic UI", 11, "bold")
        )

        self.title_label.pack(
            side="left",
            fill="x",
            expand=True,
            padx=10
        )

        ttk.Button(
            top,
            text="▶",
            width=4,
            command=self.next_month
        ).pack(side="right")

        self.calendar_frame = ttk.Frame(
            self,
            padding=(8, 0, 8, 8)
        )

        self.calendar_frame.pack()

        bottom = ttk.Frame(
            self,
            padding=(8, 0, 8, 8)
        )

        bottom.pack(fill="x")

        ttk.Button(
            bottom,
            text="今日",
            command=self.select_today
        ).pack(side="left")

        ttk.Button(
            bottom,
            text="キャンセル",
            command=self.destroy
        ).pack(side="right")

        self.draw_calendar()

    def draw_calendar(self):
        for widget in self.calendar_frame.winfo_children():
            widget.destroy()

        self.title_label.config(
            text=f"{self.year}年 {self.month}月"
        )

        week_names = [
            "月", "火", "水", "木", "金", "土", "日"
        ]

        for col, name in enumerate(week_names):
            ttk.Label(
                self.calendar_frame,
                text=name,
                anchor="center",
                width=5
            ).grid(
                row=0,
                column=col,
                padx=1,
                pady=1
            )

        weeks = calendar.monthcalendar(
            self.year,
            self.month
        )

        for row_index, week in enumerate(weeks, start=1):
            for col_index, day in enumerate(week):

                if day == 0:
                    ttk.Label(
                        self.calendar_frame,
                        text="",
                        width=5
                    ).grid(
                        row=row_index,
                        column=col_index
                    )

                    continue

                ttk.Button(
                    self.calendar_frame,
                    text=str(day),
                    width=4,
                    command=lambda d=day: self.select_date(d)
                ).grid(
                    row=row_index,
                    column=col_index,
                    padx=1,
                    pady=1
                )

    def prev_month(self):
        self.month -= 1

        if self.month < 1:
            self.month = 12
            self.year -= 1

        self.draw_calendar()

    def next_month(self):
        self.month += 1

        if self.month > 12:
            self.month = 1
            self.year += 1

        self.draw_calendar()

    def select_date(self, day):
        value = (
            f"{self.year:04d}-"
            f"{self.month:02d}-"
            f"{day:02d}"
        )

        self.callback(value)
        self.destroy()

    def select_today(self):
        now = datetime.now()

        value = (
            f"{now.year:04d}-"
            f"{now.month:02d}-"
            f"{now.day:02d}"
        )

        self.callback(value)
        self.destroy()


# ==============================================================
# Date / time parser
# ==============================================================

def parse_date(value):
    """
    次のような入力を許可する。

    2026-08-27
    2026/08/27
    2026/8/27
    2026-8-27
    """

    value = value.strip()

    if not value:
        return None

    value = value.replace("/", "-")

    match = re.fullmatch(
        r"(\d{4})-(\d{1,2})-(\d{1,2})",
        value
    )

    if not match:
        raise ValueError(
            "日付は 2026/8/27 または "
            "2026-08-27 の形式で入力してください。"
        )

    year = int(match.group(1))
    month = int(match.group(2))
    day = int(match.group(3))

    try:
        return datetime(
            year,
            month,
            day
        )

    except ValueError:
        raise ValueError(
            f"存在しない日付です: {value}"
        )


def normalize_date(value):
    parsed = parse_date(value)

    if parsed is None:
        return ""

    return parsed.strftime("%Y-%m-%d")


def parse_time(value):
    """
    次のような形式を許可。

    10:05
    9:30
    09:30
    """

    value = value.strip()

    if not value:
        return None

    match = re.fullmatch(
        r"(\d{1,2}):(\d{1,2})",
        value
    )

    if not match:
        raise ValueError(
            "時刻は 10:05 の形式で入力してください。"
        )

    hour = int(match.group(1))
    minute = int(match.group(2))

    if not 0 <= hour <= 23:
        raise ValueError(
            "時は 0～23 の範囲で入力してください。"
        )

    if not 0 <= minute <= 59:
        raise ValueError(
            "分は 0～59 の範囲で入力してください。"
        )

    return hour, minute


def normalize_time(value):
    parsed = parse_time(value)

    if parsed is None:
        return ""

    hour, minute = parsed

    return f"{hour:02d}:{minute:02d}"


# ==============================================================
# Scrollable frame
# ==============================================================

class ScrollableFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)

        self.canvas = tk.Canvas(
            self,
            highlightthickness=0
        )

        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview
        )

        self.inner = ttk.Frame(self.canvas)

        self.inner.bind(
            "<Configure>",
            lambda event: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )

        self.window_id = self.canvas.create_window(
            (0, 0),
            window=self.inner,
            anchor="nw"
        )

        self.canvas.configure(
            yscrollcommand=self.scrollbar.set
        )

        self.canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.scrollbar.pack(
            side="right",
            fill="y"
        )

        self.canvas.bind(
            "<Configure>",
            self._resize_inner
        )

        self.canvas.bind_all(
            "<MouseWheel>",
            self._mousewheel
        )

    def _resize_inner(self, event):
        self.canvas.itemconfigure(
            self.window_id,
            width=event.width
        )

    def _mousewheel(self, event):
        self.canvas.yview_scroll(
            int(-event.delta / 120),
            "units"
        )


# ==============================================================
# Main application
# ==============================================================

class XSearchBuilder(tk.Tk):

    HISTORY_COMBO_FIELDS = {
        "from_user",
        "to_user",
        "mention_user",
        "exclude_from",
        "hashtags",
        "lang",
        "url",
        "source",
        "near"
    }

    def __init__(self):
        super().__init__()

        self.title(APP_TITLE)
        self.geometry("1120x920")
        self.minsize(900, 700)

        self.entries = {}
        self.vars = {}
        self.comboboxes = {}

        self.search_history = []
        self.input_history = {}

        self.query_var = tk.StringVar()
        self.url_var = tk.StringVar()

        self.load_input_history()
        self.load_search_history()

        self.create_style()
        self.create_ui()

        self.refresh_history_tree()

    # ==========================================================
    # Style
    # ==========================================================

    def create_style(self):
        style = ttk.Style(self)

        try:
            style.theme_use("vista")
        except tk.TclError:
            pass

        style.configure(
            "Title.TLabel",
            font=("Yu Gothic UI", 18, "bold")
        )

        style.configure(
            "Section.TLabelframe.Label",
            font=("Yu Gothic UI", 11, "bold")
        )

        style.configure(
            "Action.TButton",
            font=("Yu Gothic UI", 11, "bold"),
            padding=9
        )

    # ==========================================================
    # Main UI
    # ==========================================================

    def create_ui(self):
        header = ttk.Frame(
            self,
            padding=(15, 12)
        )

        header.pack(fill="x")

        ttk.Label(
            header,
            text="X 検索URL作成ツール",
            style="Title.TLabel"
        ).pack(anchor="w")

        ttk.Label(
            header,
            text=(
                "検索条件をGUIで指定し、"
                "ログイン済みブラウザ用のX検索URLを作成します。"
            )
        ).pack(anchor="w")

        self.notebook = ttk.Notebook(self)

        self.notebook.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=(0, 10)
        )

        search_tab = ttk.Frame(self.notebook)
        history_tab = ttk.Frame(self.notebook)

        self.notebook.add(
            search_tab,
            text="検索条件"
        )

        self.notebook.add(
            history_tab,
            text="検索履歴"
        )

        self.create_search_tab(search_tab)
        self.create_history_tab(history_tab)

    # ==========================================================
    # Search tab
    # ==========================================================

    def create_search_tab(self, parent):
        body = ScrollableFrame(parent)

        body.pack(
            fill="both",
            expand=True,
            padx=5,
            pady=5
        )

        container = body.inner

        self.create_words_section(container)
        self.create_account_section(container)
        self.create_date_section(container)
        self.create_engagement_section(container)
        self.create_media_section(container)
        self.create_other_section(container)
        self.create_raw_section(container)

        self.create_result_section(parent)

    # ==========================================================
    # Generic entry
    # ==========================================================

    def create_entry_row(
        self,
        parent,
        key,
        label,
        description="",
        use_history=False
    ):
        row = ttk.Frame(parent)

        row.pack(
            fill="x",
            padx=8,
            pady=4
        )

        label_frame = ttk.Frame(
            row,
            width=250
        )

        label_frame.pack(
            side="left",
            fill="y"
        )

        label_frame.pack_propagate(False)

        ttk.Label(
            label_frame,
            text=label
        ).pack(anchor="w")

        if description:
            ttk.Label(
                label_frame,
                text=description,
                foreground="#666666"
            ).pack(anchor="w")

        if use_history:

            values = self.input_history.get(
                key,
                []
            )

            widget = ttk.Combobox(
                row,
                values=values
            )

            self.comboboxes[key] = widget

            widget.bind(
                "<<ComboboxSelected>>",
                lambda event: self.update_preview()
            )

        else:
            widget = ttk.Entry(row)

        widget.pack(
            side="left",
            fill="x",
            expand=True
        )

        widget.bind(
            "<KeyRelease>",
            lambda event: self.update_preview()
        )

        self.entries[key] = widget

        return widget

    # ==========================================================
    # Words
    # ==========================================================

    def create_words_section(self, parent):
        frame = ttk.LabelFrame(
            parent,
            text="1. キーワード",
            style="Section.TLabelframe",
            padding=8
        )

        frame.pack(
            fill="x",
            pady=6
        )

        self.create_entry_row(
            frame,
            "all_words",
            "すべて含む",
            "例: AI Python"
        )

        self.create_entry_row(
            frame,
            "exact_phrase",
            "完全一致",
            "文章を完全一致検索"
        )

        self.create_entry_row(
            frame,
            "any_words",
            "いずれかを含む",
            "スペースまたはカンマ区切り"
        )

        self.create_entry_row(
            frame,
            "exclude_words",
            "除外ワード"
        )

        self.create_entry_row(
            frame,
            "hashtags",
            "ハッシュタグ",
            "過去入力から選択可能",
            use_history=True
        )

    # ==========================================================
    # Accounts
    # ==========================================================

    def create_account_section(self, parent):
        frame = ttk.LabelFrame(
            parent,
            text="2. アカウント",
            style="Section.TLabelframe",
            padding=8
        )

        frame.pack(
            fill="x",
            pady=6
        )

        self.create_entry_row(
            frame,
            "from_user",
            "投稿者",
            "from: / 過去入力から選択可能",
            use_history=True
        )

        self.create_entry_row(
            frame,
            "to_user",
            "宛先",
            "to: / 過去入力から選択可能",
            use_history=True
        )

        self.create_entry_row(
            frame,
            "mention_user",
            "メンション",
            "@アカウント",
            use_history=True
        )

        self.create_entry_row(
            frame,
            "exclude_from",
            "投稿者を除外",
            "-from:",
            use_history=True
        )

        self.create_entry_row(
            frame,
            "list_id",
            "リストID"
        )

    # ==========================================================
    # Date UI
    # ==========================================================

    def create_date_section(self, parent):
        frame = ttk.LabelFrame(
            parent,
            text="3. 日付・時刻",
            style="Section.TLabelframe",
            padding=8
        )

        frame.pack(
            fill="x",
            pady=6
        )

        self.create_date_row(
            frame,
            "since",
            "開始日",
            "2026/8/27 の直接入力も可能"
        )

        self.create_time_row(
            frame,
            "since_clock",
            "開始時刻",
            "10:05 の直接入力も可能"
        )

        self.create_date_row(
            frame,
            "until",
            "終了日",
            "2026/8/27 の直接入力も可能"
        )

        self.create_time_row(
            frame,
            "until_clock",
            "終了時刻",
            "10:05 の直接入力も可能"
        )

    def create_date_row(
        self,
        parent,
        key,
        label,
        description
    ):
        row = ttk.Frame(parent)

        row.pack(
            fill="x",
            padx=8,
            pady=4
        )

        left = ttk.Frame(
            row,
            width=250
        )

        left.pack(side="left")
        left.pack_propagate(False)

        ttk.Label(
            left,
            text=label
        ).pack(anchor="w")

        ttk.Label(
            left,
            text=description,
            foreground="#666666"
        ).pack(anchor="w")

        entry = ttk.Entry(row)

        entry.pack(
            side="left",
            fill="x",
            expand=True
        )

        self.entries[key] = entry

        entry.bind(
            "<KeyRelease>",
            lambda event: self.update_preview()
        )

        ttk.Button(
            row,
            text="📅 カレンダー",
            command=lambda: self.open_calendar(key)
        ).pack(
            side="left",
            padx=(6, 0)
        )

        ttk.Button(
            row,
            text="今日",
            command=lambda: self.set_today(key)
        ).pack(
            side="left",
            padx=(4, 0)
        )

    def create_time_row(
        self,
        parent,
        key,
        label,
        description
    ):
        row = ttk.Frame(parent)

        row.pack(
            fill="x",
            padx=8,
            pady=4
        )

        left = ttk.Frame(
            row,
            width=250
        )

        left.pack(side="left")
        left.pack_propagate(False)

        ttk.Label(
            left,
            text=label
        ).pack(anchor="w")

        ttk.Label(
            left,
            text=description,
            foreground="#666666"
        ).pack(anchor="w")

        entry = ttk.Entry(
            row,
            width=12
        )

        entry.pack(side="left")

        self.entries[key] = entry

        entry.bind(
            "<KeyRelease>",
            lambda event: self.update_preview()
        )

        ttk.Label(
            row,
            text="時"
        ).pack(
            side="left",
            padx=(10, 2)
        )

        hour = ttk.Spinbox(
            row,
            from_=0,
            to=23,
            width=4,
            format="%02.0f"
        )

        hour.set("00")

        hour.pack(side="left")

        ttk.Label(
            row,
            text="分"
        ).pack(
            side="left",
            padx=(8, 2)
        )

        minute = ttk.Spinbox(
            row,
            from_=0,
            to=59,
            width=4,
            format="%02.0f"
        )

        minute.set("00")

        minute.pack(side="left")

        ttk.Button(
            row,
            text="← 時刻をセット",
            command=lambda: self.set_time_from_picker(
                key,
                hour,
                minute
            )
        ).pack(
            side="left",
            padx=8
        )

        ttk.Button(
            row,
            text="現在時刻",
            command=lambda: self.set_current_time(key)
        ).pack(side="left")

    def open_calendar(self, key):
        value = self.entries[key].get()

        CalendarPopup(
            self,
            value,
            lambda selected: self.set_entry(
                key,
                selected
            )
        )

    def set_today(self, key):
        self.set_entry(
            key,
            datetime.now().strftime("%Y-%m-%d")
        )

    def set_current_time(self, key):
        self.set_entry(
            key,
            datetime.now().strftime("%H:%M")
        )

    def set_time_from_picker(
        self,
        key,
        hour_widget,
        minute_widget
    ):
        try:
            hour = int(hour_widget.get())
            minute = int(minute_widget.get())

            if not 0 <= hour <= 23:
                raise ValueError

            if not 0 <= minute <= 59:
                raise ValueError

        except ValueError:
            messagebox.showwarning(
                APP_TITLE,
                "正しい時刻を指定してください。"
            )

            return

        self.set_entry(
            key,
            f"{hour:02d}:{minute:02d}"
        )

    def set_entry(self, key, value):
        widget = self.entries[key]

        widget.delete(
            0,
            tk.END
        )

        widget.insert(
            0,
            value
        )

        self.update_preview()

    # ==========================================================
    # Engagement
    # ==========================================================

    def create_engagement_section(self, parent):
        frame = ttk.LabelFrame(
            parent,
            text="4. エンゲージメント",
            style="Section.TLabelframe",
            padding=8
        )

        frame.pack(
            fill="x",
            pady=6
        )

        self.create_entry_row(
            frame,
            "min_faves",
            "最低いいね数"
        )

        self.create_entry_row(
            frame,
            "min_retweets",
            "最低リポスト数"
        )

        self.create_entry_row(
            frame,
            "min_replies",
            "最低返信数"
        )

    # ==========================================================
    # Media
    # ==========================================================

    def create_media_section(self, parent):
        frame = ttk.LabelFrame(
            parent,
            text="5. 投稿タイプ・メディア",
            style="Section.TLabelframe",
            padding=8
        )

        frame.pack(
            fill="x",
            pady=6
        )

        items = [
            (
                "filter_media",
                "画像・動画などメディアあり"
            ),
            (
                "filter_images",
                "画像あり"
            ),
            (
                "filter_video",
                "動画あり"
            ),
            (
                "filter_native_video",
                "Xネイティブ動画"
            ),
            (
                "filter_links",
                "リンクあり"
            ),
            (
                "filter_replies",
                "返信のみ"
            ),
            (
                "exclude_replies",
                "返信を除外"
            ),
            (
                "filter_retweets",
                "リポストを含む"
            ),
            (
                "exclude_retweets",
                "リポストを除外"
            ),
            (
                "filter_verified",
                "認証済み"
            ),
            (
                "filter_follows",
                "フォロー中"
            ),
            (
                "filter_safe",
                "セーフ検索"
            )
        ]

        columns = ttk.Frame(frame)

        columns.pack(fill="x")

        left = ttk.Frame(columns)
        right = ttk.Frame(columns)

        left.pack(
            side="left",
            fill="x",
            expand=True
        )

        right.pack(
            side="left",
            fill="x",
            expand=True
        )

        for index, (key, text) in enumerate(items):

            target = (
                left
                if index < len(items) / 2
                else right
            )

            var = tk.BooleanVar(
                value=False
            )

            self.vars[key] = var

            ttk.Checkbutton(
                target,
                text=text,
                variable=var,
                command=self.update_preview
            ).pack(
                anchor="w",
                padx=8,
                pady=2
            )

    # ==========================================================
    # Other
    # ==========================================================

    def create_other_section(self, parent):
        frame = ttk.LabelFrame(
            parent,
            text="6. その他",
            style="Section.TLabelframe",
            padding=8
        )

        frame.pack(
            fill="x",
            pady=6
        )

        self.create_entry_row(
            frame,
            "lang",
            "言語",
            "ja / en など",
            use_history=True
        )

        self.create_entry_row(
            frame,
            "url",
            "URL / ドメイン",
            "github.com など",
            use_history=True
        )

        self.create_entry_row(
            frame,
            "source",
            "投稿クライアント",
            "過去入力から選択可能",
            use_history=True
        )

        self.create_entry_row(
            frame,
            "near",
            "場所",
            "Tokyo など",
            use_history=True
        )

        self.create_entry_row(
            frame,
            "within",
            "距離",
            "10km / 5mi"
        )

        self.create_entry_row(
            frame,
            "conversation_id",
            "会話ID"
        )

        self.create_entry_row(
            frame,
            "quoted_tweet_id",
            "引用元投稿ID"
        )

        row = ttk.Frame(frame)

        row.pack(
            fill="x",
            padx=8,
            pady=6
        )

        ttk.Label(
            row,
            text="検索結果",
            width=30
        ).pack(side="left")

        self.search_mode = ttk.Combobox(
            row,
            state="readonly",
            values=[
                "話題",
                "最新",
                "ユーザー",
                "画像",
                "動画"
            ],
            width=16
        )

        self.search_mode.set("最新")

        self.search_mode.pack(side="left")

        self.search_mode.bind(
            "<<ComboboxSelected>>",
            lambda event: self.update_preview()
        )

    # ==========================================================
    # Raw command
    # ==========================================================

    def create_raw_section(self, parent):
        frame = ttk.LabelFrame(
            parent,
            text="7. 任意の検索コマンド",
            style="Section.TLabelframe",
            padding=8
        )

        frame.pack(
            fill="x",
            pady=6
        )

        self.raw_text = tk.Text(
            frame,
            height=3
        )

        self.raw_text.pack(
            fill="x",
            padx=8,
            pady=6
        )

        self.raw_text.bind(
            "<KeyRelease>",
            lambda event: self.update_preview()
        )

    # ==========================================================
    # Result
    # ==========================================================

    def create_result_section(self, parent):
        frame = ttk.Frame(
            parent,
            padding=10
        )

        frame.pack(fill="x")

        ttk.Label(
            frame,
            text="検索コマンド"
        ).pack(anchor="w")

        ttk.Entry(
            frame,
            textvariable=self.query_var,
            state="readonly"
        ).pack(
            fill="x",
            pady=(2, 8)
        )

        ttk.Label(
            frame,
            text="検索URL"
        ).pack(anchor="w")

        ttk.Entry(
            frame,
            textvariable=self.url_var,
            state="readonly"
        ).pack(
            fill="x",
            pady=(2, 8)
        )

        buttons = ttk.Frame(frame)

        buttons.pack(fill="x")

        ttk.Button(
            buttons,
            text="URLを発行",
            style="Action.TButton",
            command=self.generate_url
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 4)
        )

        ttk.Button(
            buttons,
            text="発行して開く",
            style="Action.TButton",
            command=self.generate_and_open
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=4
        )

        ttk.Button(
            buttons,
            text="URLをコピー",
            command=self.copy_url
        ).pack(
            side="left",
            padx=4
        )

        ttk.Button(
            buttons,
            text="クリア",
            command=self.clear_form
        ).pack(
            side="left",
            padx=4
        )

    # ==========================================================
    # History tab
    # ==========================================================

    def create_history_tab(self, parent):
        frame = ttk.Frame(
            parent,
            padding=10
        )

        frame.pack(
            fill="both",
            expand=True
        )

        self.history_tree = ttk.Treeview(
            frame,
            columns=(
                "date",
                "query"
            ),
            show="headings"
        )

        self.history_tree.heading(
            "date",
            text="保存日時"
        )

        self.history_tree.heading(
            "query",
            text="検索コマンド"
        )

        self.history_tree.column(
            "date",
            width=160
        )

        self.history_tree.column(
            "query",
            width=750
        )

        self.history_tree.pack(
            fill="both",
            expand=True
        )

        self.history_tree.bind(
            "<Double-1>",
            lambda event: self.restore_selected_history()
        )

        buttons = ttk.Frame(frame)

        buttons.pack(
            fill="x",
            pady=(8, 0)
        )

        ttk.Button(
            buttons,
            text="検索条件を呼び出す",
            command=self.restore_selected_history
        ).pack(
            side="left",
            padx=3
        )

        ttk.Button(
            buttons,
            text="このURLを開く",
            command=self.open_selected_history
        ).pack(
            side="left",
            padx=3
        )

        ttk.Button(
            buttons,
            text="選択履歴を削除",
            command=self.delete_selected_history
        ).pack(
            side="right",
            padx=3
        )

    # ==========================================================
    # Query
    # ==========================================================

    def get_value(self, key):
        return self.entries[key].get().strip()

    @staticmethod
    def clean_username(value):
        return value.strip().lstrip("@")

    def build_query(self):
        parts = []

        value = self.get_value(
            "all_words"
        )

        if value:
            parts.append(value)

        value = self.get_value(
            "exact_phrase"
        )

        if value:
            parts.append(
                f'"{value.strip(chr(34))}"'
            )

        value = self.get_value(
            "any_words"
        )

        if value:
            words = [
                item
                for item in re.split(
                    r"[,\s]+",
                    value
                )
                if item
            ]

            if len(words) > 1:
                parts.append(
                    "("
                    + " OR ".join(words)
                    + ")"
                )

            elif words:
                parts.append(words[0])

        value = self.get_value(
            "exclude_words"
        )

        if value:
            for word in re.split(
                r"[,\s]+",
                value
            ):
                if word:
                    parts.append(
                        f"-{word}"
                    )

        value = self.get_value(
            "hashtags"
        )

        if value:
            for item in re.split(
                r"[,\s]+",
                value
            ):
                if item:
                    parts.append(
                        "#"
                        + item.lstrip("#")
                    )

        account_map = {
            "from_user":
                "from:",

            "to_user":
                "to:",

            "exclude_from":
                "-from:"
        }

        for key, prefix in account_map.items():

            value = self.clean_username(
                self.get_value(key)
            )

            if value:
                parts.append(
                    prefix + value
                )

        value = self.clean_username(
            self.get_value(
                "mention_user"
            )
        )

        if value:
            parts.append(
                "@" + value
            )

        list_id = self.get_value(
            "list_id"
        )

        if list_id:
            parts.append(
                f"list:{list_id}"
            )

        # ------------------------------------------------------
        # Date and time
        # ------------------------------------------------------

        since_date = normalize_date(
            self.get_value(
                "since"
            )
        )

        until_date = normalize_date(
            self.get_value(
                "until"
            )
        )

        since_clock = normalize_time(
            self.get_value(
                "since_clock"
            )
        )

        until_clock = normalize_time(
            self.get_value(
                "until_clock"
            )
        )

        if since_date and not since_clock:
            parts.append(
                f"since:{since_date}"
            )

        if until_date and not until_clock:
            parts.append(
                f"until:{until_date}"
            )

        # 時刻指定がある場合はUnix timestampへ変換
        # PCのローカルタイムゾーンを使用する。

        local_timezone = (
            datetime.now()
            .astimezone()
            .tzinfo
        )

        if since_clock:

            if not since_date:
                raise ValueError(
                    "開始時刻を指定する場合は"
                    "開始日も指定してください。"
                )

            date_obj = parse_date(
                since_date
            )

            hour, minute = parse_time(
                since_clock
            )

            dt = datetime(
                date_obj.year,
                date_obj.month,
                date_obj.day,
                hour,
                minute,
                tzinfo=local_timezone
            )

            parts.append(
                f"since_time:{int(dt.timestamp())}"
            )

        if until_clock:

            if not until_date:
                raise ValueError(
                    "終了時刻を指定する場合は"
                    "終了日も指定してください。"
                )

            date_obj = parse_date(
                until_date
            )

            hour, minute = parse_time(
                until_clock
            )

            dt = datetime(
                date_obj.year,
                date_obj.month,
                date_obj.day,
                hour,
                minute,
                tzinfo=local_timezone
            )

            parts.append(
                f"until_time:{int(dt.timestamp())}"
            )

        engagement_map = {
            "min_faves":
                "min_faves",

            "min_retweets":
                "min_retweets",

            "min_replies":
                "min_replies"
        }

        for key, operator in engagement_map.items():

            value = self.get_value(key)

            if value:

                if not value.isdigit():
                    raise ValueError(
                        f"{operator} は整数で入力してください。"
                    )

                parts.append(
                    f"{operator}:{value}"
                )

        filter_map = {
            "filter_media":
                "filter:media",

            "filter_images":
                "filter:images",

            "filter_video":
                "filter:video",

            "filter_native_video":
                "filter:native_video",

            "filter_links":
                "filter:links",

            "filter_replies":
                "filter:replies",

            "exclude_replies":
                "-filter:replies",

            "filter_retweets":
                "filter:retweets",

            "exclude_retweets":
                "-filter:retweets",

            "filter_verified":
                "filter:verified",

            "filter_follows":
                "filter:follows",

            "filter_safe":
                "filter:safe"
        }

        for key, operator in filter_map.items():

            if self.vars[key].get():
                parts.append(operator)

        simple_map = {
            "lang":
                "lang",

            "url":
                "url",

            "within":
                "within",

            "conversation_id":
                "conversation_id",

            "quoted_tweet_id":
                "quoted_tweet_id"
        }

        for key, operator in simple_map.items():

            value = self.get_value(key)

            if value:
                parts.append(
                    f"{operator}:{value}"
                )

        source = self.get_value(
            "source"
        )

        if source:

            if " " in source:
                parts.append(
                    f'source:"{source}"'
                )

            else:
                parts.append(
                    f"source:{source}"
                )

        near = self.get_value(
            "near"
        )

        if near:

            if " " in near:
                parts.append(
                    f'near:"{near}"'
                )

            else:
                parts.append(
                    f"near:{near}"
                )

        raw = self.raw_text.get(
            "1.0",
            "end"
        ).strip()

        if raw:
            parts.append(raw)

        return " ".join(parts)

    # ==========================================================
    # URL
    # ==========================================================

    def build_url(self):
        query = self.build_query()

        if not query:
            raise ValueError(
                "検索条件を入力してください。"
            )

        url = (
            f"{X_SEARCH_BASE}"
            f"?q={quote(query, safe='')}"
            f"&src=typed_query"
        )

        mode_map = {
            "話題": "",
            "最新": "live",
            "ユーザー": "user",
            "画像": "image",
            "動画": "video"
        }

        mode = mode_map.get(
            self.search_mode.get(),
            ""
        )

        if mode:
            url += (
                f"&f={mode}"
            )

        return query, url

    # ==========================================================
    # Preview
    # ==========================================================

    def update_preview(self):
        try:
            query, url = self.build_url()

            self.query_var.set(query)
            self.url_var.set(url)

        except ValueError:
            pass

    # ==========================================================
    # Input histories
    # ==========================================================

    def load_input_history(self):
        if not INPUT_HISTORY_FILE.exists():
            self.input_history = {}
            return

        try:
            with INPUT_HISTORY_FILE.open(
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            if isinstance(data, dict):
                self.input_history = data
            else:
                self.input_history = {}

        except Exception:
            self.input_history = {}

    def save_input_history(self):
        with INPUT_HISTORY_FILE.open(
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                self.input_history,
                file,
                ensure_ascii=False,
                indent=2
            )

    def remember_input_values(self):
        changed = False

        for key in self.HISTORY_COMBO_FIELDS:

            if key not in self.entries:
                continue

            value = self.get_value(key)

            if not value:
                continue

            values = self.input_history.get(
                key,
                []
            )

            # 重複削除
            values = [
                old
                for old in values
                if old != value
            ]

            # 最新を先頭へ
            values.insert(
                0,
                value
            )

            values = values[
                :MAX_INPUT_HISTORY
            ]

            self.input_history[key] = values

            changed = True

        if changed:

            self.save_input_history()

            for key, combo in self.comboboxes.items():

                combo["values"] = (
                    self.input_history.get(
                        key,
                        []
                    )
                )

    # ==========================================================
    # Search history
    # ==========================================================

    def load_search_history(self):
        if not SEARCH_HISTORY_FILE.exists():
            self.search_history = []
            return

        try:
            with SEARCH_HISTORY_FILE.open(
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            self.search_history = (
                data
                if isinstance(data, list)
                else []
            )

        except Exception:
            self.search_history = []

    def save_search_history(self):
        with SEARCH_HISTORY_FILE.open(
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                self.search_history,
                file,
                ensure_ascii=False,
                indent=2
            )

    def get_current_state(self):
        return {
            "entries": {
                key: widget.get()
                for key, widget
                in self.entries.items()
            },

            "checkboxes": {
                key: value.get()
                for key, value
                in self.vars.items()
            },

            "raw":
                self.raw_text.get(
                    "1.0",
                    "end"
                ).strip(),

            "search_mode":
                self.search_mode.get()
        }

    def add_search_history(
        self,
        query,
        url
    ):
        state = self.get_current_state()

        self.search_history = [
            record
            for record in self.search_history
            if record.get("query") != query
        ]

        self.search_history.insert(
            0,
            {
                "created":
                    datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),

                "query":
                    query,

                "url":
                    url,

                "state":
                    state
            }
        )

        self.search_history = (
            self.search_history[
                :MAX_SEARCH_HISTORY
            ]
        )

        self.save_search_history()
        self.refresh_history_tree()

    def refresh_history_tree(self):
        if not hasattr(
            self,
            "history_tree"
        ):
            return

        for item in (
            self.history_tree
            .get_children()
        ):
            self.history_tree.delete(
                item
            )

        for index, record in enumerate(
            self.search_history
        ):

            self.history_tree.insert(
                "",
                "end",
                iid=str(index),
                values=(
                    record.get(
                        "created",
                        ""
                    ),

                    record.get(
                        "query",
                        ""
                    )
                )
            )

    def selected_history(self):
        selection = (
            self.history_tree
            .selection()
        )

        if not selection:

            messagebox.showwarning(
                APP_TITLE,
                "履歴を選択してください。"
            )

            return None

        index = int(
            selection[0]
        )

        return (
            index,
            self.search_history[index]
        )

    def restore_selected_history(self):
        result = self.selected_history()

        if not result:
            return

        _, record = result

        state = record.get(
            "state",
            {}
        )

        self.clear_form()

        for key, value in state.get(
            "entries",
            {}
        ).items():

            if key not in self.entries:
                continue

            self.entries[key].insert(
                0,
                value
            )

        for key, value in state.get(
            "checkboxes",
            {}
        ).items():

            if key in self.vars:
                self.vars[key].set(
                    bool(value)
                )

        self.raw_text.insert(
            "1.0",
            state.get(
                "raw",
                ""
            )
        )

        self.search_mode.set(
            state.get(
                "search_mode",
                "最新"
            )
        )

        self.update_preview()

        self.notebook.select(0)

    def open_selected_history(self):
        result = self.selected_history()

        if not result:
            return

        _, record = result

        url = record.get(
            "url"
        )

        if url:
            webbrowser.open_new_tab(
                url
            )

    def delete_selected_history(self):
        result = self.selected_history()

        if not result:
            return

        index, _ = result

        if not messagebox.askyesno(
            APP_TITLE,
            "選択した履歴を削除しますか？"
        ):
            return

        del self.search_history[index]

        self.save_search_history()
        self.refresh_history_tree()

    # ==========================================================
    # Commands
    # ==========================================================

    def generate_url(self):
        try:
            query, url = self.build_url()

        except ValueError as error:

            messagebox.showwarning(
                APP_TITLE,
                str(error)
            )

            return

        self.query_var.set(query)
        self.url_var.set(url)

        self.remember_input_values()

        self.add_search_history(
            query,
            url
        )

        self.clipboard_clear()
        self.clipboard_append(url)

        messagebox.showinfo(
            APP_TITLE,
            "URLを発行しました。\n"
            "クリップボードにもコピーしました。"
        )

    def generate_and_open(self):
        try:
            query, url = self.build_url()

        except ValueError as error:

            messagebox.showwarning(
                APP_TITLE,
                str(error)
            )

            return

        self.query_var.set(query)
        self.url_var.set(url)

        self.remember_input_values()

        self.add_search_history(
            query,
            url
        )

        self.clipboard_clear()
        self.clipboard_append(url)

        webbrowser.open_new_tab(
            url
        )

    def copy_url(self):
        url = self.url_var.get()

        if not url:

            try:
                _, url = self.build_url()

            except ValueError as error:

                messagebox.showwarning(
                    APP_TITLE,
                    str(error)
                )

                return

        self.clipboard_clear()
        self.clipboard_append(url)

    def clear_form(self):
        for widget in self.entries.values():

            widget.delete(
                0,
                tk.END
            )

        for var in self.vars.values():
            var.set(False)

        self.raw_text.delete(
            "1.0",
            tk.END
        )

        self.search_mode.set(
            "最新"
        )

        self.query_var.set("")
        self.url_var.set("")


# ==============================================================
# Start
# ==============================================================

def main():
    app = XSearchBuilder()
    app.mainloop()


if __name__ == "__main__":
    main()