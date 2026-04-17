from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .core import (
    DISPLAY_TO_EVENT,
    EVENT_ASSIST,
    EVENT_GOAL,
    EVENT_LABELS,
    EVENT_RED,
    EVENT_YELLOW,
    TEAM_A,
    TEAM_B,
    SeasonManager,
)


class SoccerStatsApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("南京大学足球比赛统计系统")
        self.geometry("1280x820")
        self.minsize(1080, 720)

        self.manager = SeasonManager()
        self.current_file: Path | None = None
        self.status_var = tk.StringVar(value="请先导入或添加球员名单。")
        self.new_player_team_var = tk.StringVar(value=TEAM_A)
        self.new_player_name_var = tk.StringVar()
        self.new_player_number_var = tk.StringVar()
        self.match_name_var = tk.StringVar()
        self.match_date_var = tk.StringVar()
        self.match_note_var = tk.StringVar()
        self.event_type_var = tk.StringVar(value=EVENT_LABELS[EVENT_GOAL])
        self.event_player_var = tk.StringVar()
        self.event_minute_var = tk.StringVar()
        self.event_note_var = tk.StringVar()
        self.player_option_map: dict[str, str] = {}
        self.summary_vars = {
            TEAM_A: tk.StringVar(value=f"{TEAM_A}：0 人"),
            TEAM_B: tk.StringVar(value=f"{TEAM_B}：0 人"),
        }
        self.team_total_vars = {
            TEAM_A: tk.StringVar(value=""),
            TEAM_B: tk.StringVar(value=""),
        }

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.create_menu()
        self.create_layout()
        self.load_initial_data()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def create_menu(self) -> None:
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=False)
        file_menu.add_command(label="新建赛季", command=self.new_season)
        file_menu.add_command(label="导入名单", command=self.import_roster)
        file_menu.add_separator()
        file_menu.add_command(label="打开赛季数据", command=self.open_season)
        file_menu.add_command(label="保存赛季数据", command=self.save_season)
        file_menu.add_command(label="另存为", command=self.save_season_as)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.on_close)
        menubar.add_cascade(label="文件", menu=file_menu)

        tools_menu = tk.Menu(menubar, tearoff=False)
        tools_menu.add_command(label="导出榜单 CSV", command=self.export_stats_csv)
        tools_menu.add_command(label="打开自动保存目录", command=self.show_storage_path)
        menubar.add_cascade(label="工具", menu=tools_menu)

        self.config(menu=menubar)

    def create_layout(self) -> None:
        root = ttk.Frame(self, padding=12)
        root.grid(sticky="nsew")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        notebook = ttk.Notebook(root)
        notebook.grid(row=0, column=0, sticky="nsew")

        roster_tab = ttk.Frame(notebook, padding=12)
        matches_tab = ttk.Frame(notebook, padding=12)
        stats_tab = ttk.Frame(notebook, padding=12)
        help_tab = ttk.Frame(notebook, padding=12)
        notebook.add(roster_tab, text="球员名单")
        notebook.add(matches_tab, text="比赛记录")
        notebook.add(stats_tab, text="数据榜单")
        notebook.add(help_tab, text="导入说明")

        self.create_roster_tab(roster_tab)
        self.create_matches_tab(matches_tab)
        self.create_stats_tab(stats_tab)
        self.create_help_tab(help_tab)

        status = ttk.Label(root, textvariable=self.status_var, anchor="w")
        status.grid(row=1, column=0, sticky="ew", pady=(8, 0))

    def create_roster_tab(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.columnconfigure(1, weight=1)
        parent.rowconfigure(2, weight=1)

        toolbar = ttk.Frame(parent)
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        ttk.Button(toolbar, text="导入名单", command=self.import_roster).pack(side="left")
        ttk.Button(toolbar, text="新建比赛", command=self.create_match).pack(side="left", padx=(8, 0))
        ttk.Button(toolbar, text="保存赛季", command=self.save_season).pack(side="left", padx=(8, 0))

        add_player_frame = ttk.LabelFrame(parent, text="单独添加球员", padding=8)
        add_player_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        for index in range(7):
            add_player_frame.columnconfigure(index, weight=1 if index in (1, 3, 5) else 0)

        ttk.Label(add_player_frame, text="队伍").grid(row=0, column=0, sticky="w")
        ttk.Combobox(
            add_player_frame,
            textvariable=self.new_player_team_var,
            state="readonly",
            values=(TEAM_A, TEAM_B),
            width=8,
        ).grid(row=0, column=1, sticky="ew", padx=(6, 14))
        ttk.Label(add_player_frame, text="姓名").grid(row=0, column=2, sticky="w")
        ttk.Entry(add_player_frame, textvariable=self.new_player_name_var).grid(row=0, column=3, sticky="ew", padx=(6, 14))
        ttk.Label(add_player_frame, text="号码").grid(row=0, column=4, sticky="w")
        ttk.Entry(add_player_frame, textvariable=self.new_player_number_var).grid(row=0, column=5, sticky="ew", padx=(6, 14))
        ttk.Button(add_player_frame, text="添加球员", command=self.add_player).grid(row=0, column=6, sticky="e")

        self.roster_trees: dict[str, ttk.Treeview] = {}
        for column_index, team in enumerate((TEAM_A, TEAM_B)):
            frame = ttk.LabelFrame(parent, text=team, padding=8)
            frame.grid(row=2, column=column_index, sticky="nsew", padx=(0, 6) if column_index == 0 else (6, 0))
            frame.columnconfigure(0, weight=1)
            frame.rowconfigure(1, weight=1)

            ttk.Label(frame, textvariable=self.summary_vars[team]).grid(row=0, column=0, sticky="w", pady=(0, 6))
            tree = ttk.Treeview(frame, columns=("number", "name"), show="headings", height=18)
            tree.heading("number", text="号码")
            tree.heading("name", text="姓名")
            tree.column("number", width=70, anchor="center")
            tree.column("name", width=160, anchor="center")
            tree.grid(row=1, column=0, sticky="nsew")

            scrollbar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
            scrollbar.grid(row=1, column=1, sticky="ns")
            tree.configure(yscrollcommand=scrollbar.set)
            self.roster_trees[team] = tree

    def create_matches_tab(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(1, weight=1)
        parent.rowconfigure(0, weight=1)

        left = ttk.Frame(parent)
        left.grid(row=0, column=0, sticky="nsw", padx=(0, 10))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(1, weight=1)

        ttk.Label(left, text="比赛列表").grid(row=0, column=0, sticky="w", pady=(0, 6))
        self.matches_tree = ttk.Treeview(left, columns=("name", "date", "score"), show="headings", height=18)
        self.matches_tree.heading("name", text="比赛")
        self.matches_tree.heading("date", text="日期")
        self.matches_tree.heading("score", text="比分")
        self.matches_tree.column("name", width=120, anchor="center")
        self.matches_tree.column("date", width=110, anchor="center")
        self.matches_tree.column("score", width=110, anchor="center")
        self.matches_tree.grid(row=1, column=0, sticky="nsew")
        self.matches_tree.bind("<<TreeviewSelect>>", self.on_match_selected)

        match_scrollbar = ttk.Scrollbar(left, orient="vertical", command=self.matches_tree.yview)
        match_scrollbar.grid(row=1, column=1, sticky="ns")
        self.matches_tree.configure(yscrollcommand=match_scrollbar.set)

        left_buttons = ttk.Frame(left)
        left_buttons.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        ttk.Button(left_buttons, text="新建比赛", command=self.create_match).pack(side="left")
        ttk.Button(left_buttons, text="删除比赛", command=self.delete_match).pack(side="left", padx=(8, 0))

        right = ttk.Frame(parent)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)
        right.rowconfigure(2, weight=1)

        detail = ttk.LabelFrame(right, text="比赛信息", padding=10)
        detail.grid(row=0, column=0, sticky="ew")
        for index in range(6):
            detail.columnconfigure(index, weight=1 if index in (1, 3, 5) else 0)

        ttk.Label(detail, text="名称").grid(row=0, column=0, sticky="w")
        ttk.Entry(detail, textvariable=self.match_name_var).grid(row=0, column=1, sticky="ew", padx=(6, 14))
        ttk.Label(detail, text="日期").grid(row=0, column=2, sticky="w")
        ttk.Entry(detail, textvariable=self.match_date_var).grid(row=0, column=3, sticky="ew", padx=(6, 14))
        ttk.Label(detail, text="备注").grid(row=0, column=4, sticky="w")
        ttk.Entry(detail, textvariable=self.match_note_var).grid(row=0, column=5, sticky="ew", padx=(6, 0))
        ttk.Button(detail, text="保存比赛信息", command=self.update_selected_match).grid(row=1, column=5, sticky="e", pady=(10, 0))

        assignments = ttk.LabelFrame(right, text="本场参赛球员与借调", padding=10)
        assignments.grid(row=1, column=0, sticky="nsew", pady=(10, 10))
        assignments.columnconfigure(0, weight=1)
        assignments.columnconfigure(2, weight=1)
        assignments.rowconfigure(1, weight=1)

        ttk.Label(assignments, textvariable=self.team_total_vars[TEAM_A]).grid(row=0, column=0, sticky="w", pady=(0, 6))
        ttk.Label(assignments, textvariable=self.team_total_vars[TEAM_B]).grid(row=0, column=2, sticky="w", pady=(0, 6))

        self.assignment_trees: dict[str, ttk.Treeview] = {}
        for column_index, team in ((0, TEAM_A), (2, TEAM_B)):
            team_frame = ttk.Frame(assignments)
            team_frame.grid(row=1, column=column_index, sticky="nsew")
            team_frame.columnconfigure(0, weight=1)
            team_frame.rowconfigure(0, weight=1)

            tree = ttk.Treeview(team_frame, columns=("name", "origin"), show="headings", height=10)
            tree.heading("name", text=f"{team}本场名单")
            tree.heading("origin", text="原始归属")
            tree.column("name", width=180, anchor="center")
            tree.column("origin", width=100, anchor="center")
            tree.grid(row=0, column=0, sticky="nsew")
            scrollbar = ttk.Scrollbar(team_frame, orient="vertical", command=tree.yview)
            scrollbar.grid(row=0, column=1, sticky="ns")
            tree.configure(yscrollcommand=scrollbar.set)
            self.assignment_trees[team] = tree

        swap_frame = ttk.Frame(assignments)
        swap_frame.grid(row=1, column=1, padx=10)
        ttk.Button(swap_frame, text="借调到 B队 →", command=lambda: self.swap_player(TEAM_A, TEAM_B)).pack(fill="x")
        ttk.Button(swap_frame, text="← 借调到 A队", command=lambda: self.swap_player(TEAM_B, TEAM_A)).pack(fill="x", pady=(8, 0))

        events = ttk.LabelFrame(right, text="技术统计事件", padding=10)
        events.grid(row=2, column=0, sticky="nsew")
        events.columnconfigure(0, weight=1)
        events.rowconfigure(1, weight=1)

        form = ttk.Frame(events)
        form.grid(row=0, column=0, sticky="ew")
        for index in range(8):
            form.columnconfigure(index, weight=1 if index in (1, 3, 5, 7) else 0)

        ttk.Label(form, text="类型").grid(row=0, column=0, sticky="w")
        ttk.Combobox(
            form,
            textvariable=self.event_type_var,
            state="readonly",
            values=list(EVENT_LABELS.values()),
        ).grid(row=0, column=1, sticky="ew", padx=(6, 14))
        ttk.Label(form, text="球员").grid(row=0, column=2, sticky="w")
        self.event_player_box = ttk.Combobox(form, textvariable=self.event_player_var, state="readonly")
        self.event_player_box.grid(row=0, column=3, sticky="ew", padx=(6, 14))
        ttk.Label(form, text="时间").grid(row=0, column=4, sticky="w")
        ttk.Entry(form, textvariable=self.event_minute_var).grid(row=0, column=5, sticky="ew", padx=(6, 14))
        ttk.Label(form, text="备注").grid(row=0, column=6, sticky="w")
        ttk.Entry(form, textvariable=self.event_note_var).grid(row=0, column=7, sticky="ew", padx=(6, 14))
        ttk.Button(form, text="添加事件", command=self.add_event).grid(row=0, column=8, sticky="e")

        self.events_tree = ttk.Treeview(
            events,
            columns=("minute", "type", "player", "team", "note"),
            show="headings",
            height=10,
        )
        self.events_tree.heading("minute", text="时间")
        self.events_tree.heading("type", text="类型")
        self.events_tree.heading("player", text="球员")
        self.events_tree.heading("team", text="归属球队")
        self.events_tree.heading("note", text="备注")
        self.events_tree.column("minute", width=80, anchor="center")
        self.events_tree.column("type", width=80, anchor="center")
        self.events_tree.column("player", width=120, anchor="center")
        self.events_tree.column("team", width=90, anchor="center")
        self.events_tree.column("note", width=220, anchor="w")
        self.events_tree.grid(row=1, column=0, sticky="nsew", pady=(10, 0))

        event_tools = ttk.Frame(events)
        event_tools.grid(row=2, column=0, sticky="e", pady=(8, 0))
        ttk.Button(event_tools, text="删除事件", command=self.delete_event).pack(side="right")

    def create_stats_tab(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(2, weight=1)

        toolbar = ttk.Frame(parent)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Button(toolbar, text="刷新榜单", command=self.refresh_stats_view).pack(side="left")
        ttk.Button(toolbar, text="导出 CSV", command=self.export_stats_csv).pack(side="left", padx=(8, 0))

        totals = ttk.Frame(parent)
        totals.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(totals, textvariable=self.team_total_vars[TEAM_A]).pack(side="left")
        ttk.Label(totals, text="    ").pack(side="left")
        ttk.Label(totals, textvariable=self.team_total_vars[TEAM_B]).pack(side="left")

        self.stats_tree = ttk.Treeview(
            parent,
            columns=("team", "number", "name", "appearances", "goals", "assists", "yellows", "reds"),
            show="headings",
        )
        columns = {
            "team": ("所属球队", 90),
            "number": ("号码", 70),
            "name": ("姓名", 140),
            "appearances": ("场次", 70),
            "goals": ("进球", 70),
            "assists": ("助攻", 70),
            "yellows": ("黄牌", 70),
            "reds": ("红牌", 70),
        }
        for column, (label, width) in columns.items():
            self.stats_tree.heading(column, text=label)
            self.stats_tree.column(column, width=width, anchor="center")
        self.stats_tree.grid(row=2, column=0, sticky="nsew")

        stats_scrollbar = ttk.Scrollbar(parent, orient="vertical", command=self.stats_tree.yview)
        stats_scrollbar.grid(row=2, column=1, sticky="ns")
        self.stats_tree.configure(yscrollcommand=stats_scrollbar.set)

    def create_help_tab(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)

        text = tk.Text(parent, wrap="word", height=20)
        text.grid(row=0, column=0, sticky="nsew")
        text.insert(
            "1.0",
            "\n".join(
                [
                    "支持导入 CSV 或 JSON 名单文件。",
                    "也支持在“球员名单”页单独添加球员。",
                    "赛季进行中途新增的球员，会自动出现在后续新建比赛中。",
                    "",
                    "CSV 表头示例：team,name,number",
                    "示例内容：",
                    "A队,张三,10",
                    "B队,李四,7",
                    "",
                    "JSON 也支持两种格式：",
                    '1) {"teams": {"A队": ["张三"], "B队": ["李四"]}}',
                    '2) {"players": [{"team": "A队", "name": "张三", "number": "10"}]}',
                    "",
                    "操作流程建议：",
                    "1. 导入球员名单",
                    "2. 新建比赛",
                    "3. 如有借调，在比赛页移动球员到另一队",
                    "4. 逐条录入进球、助攻、黄牌、红牌",
                    "5. 在“数据榜单”页查看汇总并导出 CSV",
                    "",
                    "项目内已提供示例名单文件：sample_roster.csv",
                ]
            ),
        )
        text.configure(state="disabled")

    def load_initial_data(self) -> None:
        if self.manager.load_autosave():
            self.status("已加载自动保存数据。")
        self.refresh_all_views()

    def status(self, message: str) -> None:
        self.status_var.set(message)

    def selected_match_id(self) -> str | None:
        selection = self.matches_tree.selection()
        return selection[0] if selection else None

    def selected_match(self):
        match_id = self.selected_match_id()
        if not match_id:
            return None
        try:
            return self.manager.get_match(match_id)
        except ValueError:
            return None

    def persist(self, message: str) -> None:
        self.manager.autosave()
        self.refresh_all_views()
        self.status(message)

    def new_season(self) -> None:
        if self.manager.data.players or self.manager.data.matches:
            confirmed = messagebox.askyesno("确认", "新建赛季会清空当前数据，是否继续？")
            if not confirmed:
                return
        self.current_file = None
        self.manager.reset()
        self.persist("已新建空白赛季。")

    def import_roster(self) -> None:
        if self.manager.data.players or self.manager.data.matches:
            confirmed = messagebox.askyesno("确认", "导入新名单会清空当前比赛数据，是否继续？")
            if not confirmed:
                return
        file_path = filedialog.askopenfilename(
            title="选择名单文件",
            filetypes=[("Roster files", "*.csv *.json"), ("CSV", "*.csv"), ("JSON", "*.json")],
        )
        if not file_path:
            return
        try:
            players = self.manager.import_roster(file_path)
        except Exception as error:
            messagebox.showerror("导入失败", str(error))
            return
        self.current_file = None
        self.persist(f"已导入 {len(players)} 名球员。")

    def add_player(self) -> None:
        try:
            player = self.manager.add_player(
                name=self.new_player_name_var.get(),
                base_team=self.new_player_team_var.get(),
                number=self.new_player_number_var.get(),
            )
        except Exception as error:
            messagebox.showerror("添加失败", str(error))
            return
        self.new_player_name_var.set("")
        self.new_player_number_var.set("")
        message = f"已添加球员：{player.base_team} {player.name}"
        if self.manager.data.matches:
            message += "；该球员会出现在后续新建比赛中。"
        self.persist(message)

    def open_season(self) -> None:
        file_path = filedialog.askopenfilename(
            title="打开赛季数据",
            filetypes=[("JSON", "*.json")],
        )
        if not file_path:
            return
        try:
            self.manager.load(file_path)
        except Exception as error:
            messagebox.showerror("打开失败", str(error))
            return
        self.current_file = Path(file_path)
        self.refresh_all_views()
        self.status(f"已打开：{self.current_file}")

    def save_season(self) -> None:
        if self.current_file is None:
            self.save_season_as()
            return
        try:
            self.manager.save(self.current_file)
        except Exception as error:
            messagebox.showerror("保存失败", str(error))
            return
        self.manager.autosave()
        self.status(f"已保存：{self.current_file}")

    def save_season_as(self) -> None:
        file_path = filedialog.asksaveasfilename(
            title="保存赛季数据",
            defaultextension=".json",
            filetypes=[("JSON", "*.json")],
        )
        if not file_path:
            return
        try:
            self.current_file = self.manager.save(file_path)
        except Exception as error:
            messagebox.showerror("保存失败", str(error))
            return
        self.manager.autosave()
        self.status(f"已保存：{self.current_file}")

    def create_match(self) -> None:
        try:
            match = self.manager.add_match(played_on=date.today().isoformat())
        except Exception as error:
            messagebox.showwarning("无法创建比赛", str(error))
            return
        self.persist(f"已创建比赛：{match.name}")
        self.matches_tree.selection_set(match.id)
        self.matches_tree.focus(match.id)
        self.on_match_selected()

    def update_selected_match(self) -> None:
        match_id = self.selected_match_id()
        if not match_id:
            messagebox.showwarning("提示", "请先选择一场比赛。")
            return
        try:
            self.manager.update_match(
                match_id=match_id,
                name=self.match_name_var.get(),
                played_on=self.match_date_var.get(),
                note=self.match_note_var.get(),
            )
        except Exception as error:
            messagebox.showerror("保存失败", str(error))
            return
        self.persist("比赛信息已更新。")
        self.matches_tree.selection_set(match_id)

    def delete_match(self) -> None:
        match_id = self.selected_match_id()
        if not match_id:
            messagebox.showwarning("提示", "请先选择一场比赛。")
            return
        confirmed = messagebox.askyesno("确认", "确定删除所选比赛及其全部事件吗？")
        if not confirmed:
            return
        self.manager.delete_match(match_id)
        self.persist("比赛已删除。")

    def on_match_selected(self, _event=None) -> None:
        match = self.selected_match()
        if match is None:
            self.match_name_var.set("")
            self.match_date_var.set("")
            self.match_note_var.set("")
            self.refresh_match_details()
            return
        self.match_name_var.set(match.name)
        self.match_date_var.set(match.played_on)
        self.match_note_var.set(match.note)
        self.refresh_match_details()

    def refresh_match_details(self) -> None:
        match = self.selected_match()
        player_map = self.manager.player_map()

        for team, tree in self.assignment_trees.items():
            tree.delete(*tree.get_children())
            if not match:
                continue
            ids = match.assignments.get(team, [])
            players = [player_map[player_id] for player_id in ids if player_id in player_map]
            for player in players:
                tree.insert("", "end", iid=player.id, values=(player.name, player.base_team))

        self.events_tree.delete(*self.events_tree.get_children())
        if match:
            for event in match.events:
                player_name = player_map[event.player_id].name if event.player_id in player_map else "未知球员"
                self.events_tree.insert(
                    "",
                    "end",
                    iid=event.id,
                    values=(
                        event.minute,
                        EVENT_LABELS.get(event.event_type, event.event_type),
                        player_name,
                        event.team,
                        event.note,
                    ),
                )
        self.refresh_player_options()
        self.refresh_team_summaries(match)

    def refresh_player_options(self) -> None:
        match = self.selected_match()
        player_map = self.manager.player_map()
        options: list[str] = []
        self.player_option_map = {}
        if match:
            for team in (TEAM_A, TEAM_B):
                for player_id in match.assignments.get(team, []):
                    player = player_map.get(player_id)
                    if not player:
                        continue
                    label = f"{team} | {player.name}"
                    if player.number:
                        label = f"{team} | {player.name} #{player.number}"
                    options.append(label)
                    self.player_option_map[label] = player.id
        self.event_player_box.configure(values=options)
        if self.event_player_var.get() not in self.player_option_map:
            self.event_player_var.set(options[0] if options else "")

    def swap_player(self, from_team: str, to_team: str) -> None:
        match_id = self.selected_match_id()
        if not match_id:
            messagebox.showwarning("提示", "请先选择一场比赛。")
            return
        tree = self.assignment_trees[from_team]
        selection = tree.selection()
        if not selection:
            messagebox.showwarning("提示", f"请先在 {from_team} 侧选择球员。")
            return
        player_id = selection[0]
        try:
            player = self.manager.get_player(player_id)
            self.manager.reassign_player(match_id, player_id, to_team)
        except Exception as error:
            messagebox.showerror("借调失败", str(error))
            return
        self.persist(f"已将 {player.name} 调整到 {to_team}。")
        self.matches_tree.selection_set(match_id)
        self.on_match_selected()

    def add_event(self) -> None:
        match_id = self.selected_match_id()
        if not match_id:
            messagebox.showwarning("提示", "请先选择一场比赛。")
            return
        player_id = self.player_option_map.get(self.event_player_var.get())
        if not player_id:
            messagebox.showwarning("提示", "请先选择球员。")
            return
        event_type = DISPLAY_TO_EVENT.get(self.event_type_var.get())
        if not event_type:
            messagebox.showwarning("提示", "请选择有效的事件类型。")
            return
        try:
            self.manager.add_event(
                match_id=match_id,
                player_id=player_id,
                event_type=event_type,
                minute=self.event_minute_var.get(),
                note=self.event_note_var.get(),
            )
        except Exception as error:
            messagebox.showerror("添加失败", str(error))
            return
        self.event_minute_var.set("")
        self.event_note_var.set("")
        self.persist("事件已添加。")
        self.matches_tree.selection_set(match_id)

    def delete_event(self) -> None:
        match_id = self.selected_match_id()
        selection = self.events_tree.selection()
        if not match_id or not selection:
            messagebox.showwarning("提示", "请先选择一条事件。")
            return
        self.manager.delete_event(match_id, selection[0])
        self.persist("事件已删除。")
        self.matches_tree.selection_set(match_id)

    def export_stats_csv(self) -> None:
        if not self.manager.data.players:
            messagebox.showwarning("提示", "当前没有可导出的数据。")
            return
        file_path = filedialog.asksaveasfilename(
            title="导出榜单 CSV",
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
        )
        if not file_path:
            return
        rows = self.manager.aggregate_player_stats()
        try:
            with Path(file_path).open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(["team", "number", "name", "appearances", "goals", "assists", "yellows", "reds"])
                for row in rows:
                    player = row["player"]
                    writer.writerow(
                        [
                            player.base_team,
                            player.number,
                            player.name,
                            row["appearances"],
                            row[EVENT_GOAL],
                            row[EVENT_ASSIST],
                            row[EVENT_YELLOW],
                            row[EVENT_RED],
                        ]
                    )
        except Exception as error:
            messagebox.showerror("导出失败", str(error))
            return
        self.status(f"已导出榜单：{file_path}")

    def show_storage_path(self) -> None:
        messagebox.showinfo("自动保存目录", str(self.manager.autosave_path.parent))

    def refresh_roster_view(self) -> None:
        grouped = self.manager.players_by_team()
        for team, tree in self.roster_trees.items():
            tree.delete(*tree.get_children())
            for player in grouped[team]:
                tree.insert("", "end", iid=player.id, values=(player.number, player.name))
            self.summary_vars[team].set(f"{team}：{len(grouped[team])} 人")

    def refresh_matches_view(self) -> None:
        current = self.selected_match_id()
        self.matches_tree.delete(*self.matches_tree.get_children())
        for match in self.manager.data.matches:
            score = self.manager.match_score(match)
            score_text = f"{score[TEAM_A]} : {score[TEAM_B]}"
            self.matches_tree.insert("", "end", iid=match.id, values=(match.name, match.played_on, score_text))
        if current and current in self.matches_tree.get_children():
            self.matches_tree.selection_set(current)
            self.matches_tree.focus(current)

    def refresh_stats_view(self) -> None:
        self.stats_tree.delete(*self.stats_tree.get_children())
        for row in self.manager.aggregate_player_stats():
            player = row["player"]
            self.stats_tree.insert(
                "",
                "end",
                iid=player.id,
                values=(
                    player.base_team,
                    player.number,
                    player.name,
                    row["appearances"],
                    row[EVENT_GOAL],
                    row[EVENT_ASSIST],
                    row[EVENT_YELLOW],
                    row[EVENT_RED],
                ),
            )

    def refresh_team_summaries(self, match=None) -> None:
        grouped = self.manager.players_by_team()
        totals = self.manager.team_event_totals()
        for team in (TEAM_A, TEAM_B):
            if match:
                match_count = len(match.assignments.get(team, []))
                score = self.manager.match_score(match)[team]
                self.team_total_vars[team].set(
                    f"{team} 本场 {match_count} 人 | 本场进球 {score} | 赛季进球 {totals[team][EVENT_GOAL]} | 助攻 {totals[team][EVENT_ASSIST]}"
                )
            else:
                self.team_total_vars[team].set(
                    f"{team} 共 {len(grouped[team])} 人 | 赛季进球 {totals[team][EVENT_GOAL]} | 助攻 {totals[team][EVENT_ASSIST]}"
                )

    def refresh_all_views(self) -> None:
        self.refresh_roster_view()
        self.refresh_matches_view()
        self.refresh_match_details()
        self.refresh_stats_view()
        if not self.selected_match():
            self.refresh_team_summaries()

    def on_close(self) -> None:
        try:
            self.manager.autosave()
        except Exception:
            pass
        self.destroy()


def launch() -> None:
    app = SoccerStatsApp()
    app.mainloop()
