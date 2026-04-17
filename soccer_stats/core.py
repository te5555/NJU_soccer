from __future__ import annotations

import csv
import io
import json
import os
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

TEAM_A = "A队"
TEAM_B = "B队"
VALID_TEAMS = (TEAM_A, TEAM_B)

EVENT_GOAL = "goal"
EVENT_ASSIST = "assist"
EVENT_YELLOW = "yellow"
EVENT_RED = "red"

EVENT_LABELS = {
    EVENT_GOAL: "进球",
    EVENT_ASSIST: "助攻",
    EVENT_YELLOW: "黄牌",
    EVENT_RED: "红牌",
}
DISPLAY_TO_EVENT = {value: key for key, value in EVENT_LABELS.items()}
VALID_EVENT_TYPES = tuple(EVENT_LABELS)


def new_id() -> str:
    return uuid4().hex


def normalize_team_name(value: str) -> str:
    raw = str(value or "").strip()
    normalized = raw.lower().replace(" ", "")
    aliases = {
        TEAM_A: {TEAM_A.lower(), "a", "a队", "队a", "teama", "teama", "甲"},
        TEAM_B: {TEAM_B.lower(), "b", "b队", "队b", "teamb", "teamb", "乙"},
    }
    for team, candidates in aliases.items():
        if normalized in candidates:
            return team
    if raw in VALID_TEAMS:
        return raw
    raise ValueError(f"无法识别的队伍名称：{value}")


def read_text_with_fallback(path: Path) -> str:
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "gb18030", "gbk"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError as error:
            last_error = error
    raise ValueError(f"无法读取文件编码：{path}") from last_error


def app_data_dir() -> Path:
    if os.name == "nt" and os.getenv("APPDATA"):
        base = Path(os.environ["APPDATA"])
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path.home()
    target = base / "SoccerNJUStats"
    target.mkdir(parents=True, exist_ok=True)
    return target


@dataclass(slots=True)
class Player:
    id: str
    name: str
    base_team: str
    number: str = ""
    position: str = ""

    @classmethod
    def create(cls, name: str, base_team: str, number: str = "", position: str = "") -> "Player":
        clean_name = str(name or "").strip()
        if not clean_name:
            raise ValueError("球员姓名不能为空")
        return cls(
            id=new_id(),
            name=clean_name,
            base_team=normalize_team_name(base_team),
            number=str(number or "").strip(),
            position=str(position or "").strip(),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "base_team": self.base_team,
            "number": self.number,
            "position": self.position,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Player":
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            base_team=normalize_team_name(str(data["base_team"])),
            number=str(data.get("number", "")),
            position=str(data.get("position", "")),
        )


@dataclass(slots=True)
class MatchEvent:
    id: str
    player_id: str
    team: str
    event_type: str
    minute: str = ""
    note: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    @classmethod
    def create(
        cls,
        player_id: str,
        team: str,
        event_type: str,
        minute: str = "",
        note: str = "",
    ) -> "MatchEvent":
        if event_type not in VALID_EVENT_TYPES:
            raise ValueError("不支持的事件类型")
        return cls(
            id=new_id(),
            player_id=player_id,
            team=normalize_team_name(team),
            event_type=event_type,
            minute=str(minute or "").strip(),
            note=str(note or "").strip(),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "player_id": self.player_id,
            "team": self.team,
            "event_type": self.event_type,
            "minute": self.minute,
            "note": self.note,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MatchEvent":
        return cls(
            id=str(data["id"]),
            player_id=str(data["player_id"]),
            team=normalize_team_name(str(data["team"])),
            event_type=str(data["event_type"]),
            minute=str(data.get("minute", "")),
            note=str(data.get("note", "")),
            created_at=str(data.get("created_at", "")) or datetime.now().isoformat(timespec="seconds"),
        )


@dataclass(slots=True)
class MatchRecord:
    id: str
    name: str
    played_on: str
    note: str = ""
    assignments: dict[str, list[str]] = field(default_factory=dict)
    events: list[MatchEvent] = field(default_factory=list)

    @classmethod
    def create(
        cls,
        name: str,
        played_on: str,
        assignments: dict[str, list[str]],
        note: str = "",
    ) -> "MatchRecord":
        fixed_assignments = {
            team: list(assignments.get(team, []))
            for team in VALID_TEAMS
        }
        return cls(
            id=new_id(),
            name=str(name or "").strip(),
            played_on=str(played_on or "").strip(),
            note=str(note or "").strip(),
            assignments=fixed_assignments,
            events=[],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "played_on": self.played_on,
            "note": self.note,
            "assignments": self.assignments,
            "events": [event.to_dict() for event in self.events],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MatchRecord":
        assignments = {
            team: list(data.get("assignments", {}).get(team, []))
            for team in VALID_TEAMS
        }
        return cls(
            id=str(data["id"]),
            name=str(data.get("name", "")),
            played_on=str(data.get("played_on", "")),
            note=str(data.get("note", "")),
            assignments=assignments,
            events=[MatchEvent.from_dict(item) for item in data.get("events", [])],
        )


@dataclass(slots=True)
class SeasonData:
    players: list[Player] = field(default_factory=list)
    matches: list[MatchRecord] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "players": [player.to_dict() for player in self.players],
            "matches": [match.to_dict() for match in self.matches],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SeasonData":
        return cls(
            players=[Player.from_dict(item) for item in data.get("players", [])],
            matches=[MatchRecord.from_dict(item) for item in data.get("matches", [])],
        )


def load_roster_from_csv(path: Path) -> list[Player]:
    team_fields = ("team", "team_name", "队伍", "球队", "所属球队")
    name_fields = ("name", "player", "player_name", "球员", "姓名")
    number_fields = ("number", "no", "号码", "球衣号码")
    position_fields = ("position", "位置")
    content = read_text_with_fallback(path)
    reader = csv.DictReader(io.StringIO(content))
    if not reader.fieldnames:
        raise ValueError("CSV 文件缺少表头")
    players: list[Player] = []
    for row in reader:
        if not any((value or "").strip() for value in row.values()):
            continue
        team = first_value(row, team_fields)
        name = first_value(row, name_fields)
        number = first_value(row, number_fields, required=False)
        position = first_value(row, position_fields, required=False)
        players.append(Player.create(name=name, base_team=team, number=number, position=position))
    validate_players(players)
    return players


def load_roster_from_json(path: Path) -> list[Player]:
    data = json.loads(read_text_with_fallback(path))
    players: list[Player] = []
    if isinstance(data, dict) and isinstance(data.get("teams"), dict):
        for team_name, members in data["teams"].items():
            team = normalize_team_name(team_name)
            if not isinstance(members, list):
                raise ValueError("JSON 中 teams 字段的值必须是数组")
            for member in members:
                if isinstance(member, str):
                    players.append(Player.create(name=member, base_team=team))
                elif isinstance(member, dict):
                    players.append(
                        Player.create(
                            name=str(member.get("name") or member.get("player") or "").strip(),
                            base_team=team,
                            number=str(member.get("number", "")),
                            position=str(member.get("position", "")),
                        )
                    )
                else:
                    raise ValueError("JSON 球员格式不正确")
    elif isinstance(data, dict) and isinstance(data.get("players"), list):
        for item in data["players"]:
            if not isinstance(item, dict):
                raise ValueError("JSON players 数组中的元素必须是对象")
            players.append(
                Player.create(
                    name=str(item.get("name") or item.get("player") or "").strip(),
                    base_team=str(item.get("team") or item.get("base_team") or ""),
                    number=str(item.get("number", "")),
                    position=str(item.get("position", "")),
                )
            )
    else:
        raise ValueError("JSON 名单格式不支持")
    validate_players(players)
    return players


def first_value(row: dict[str, Any], field_names: tuple[str, ...], required: bool = True) -> str:
    normalized = {str(key).strip().lower(): value for key, value in row.items()}
    for field_name in field_names:
        value = normalized.get(field_name.lower())
        if value is not None and str(value).strip():
            return str(value).strip()
    if required:
        raise ValueError(f"缺少字段：{' / '.join(field_names)}")
    return ""


def validate_players(players: list[Player]) -> None:
    if not players:
        raise ValueError("名单为空")
    names = set()
    team_counter = defaultdict(int)
    for player in players:
        key = (player.base_team, player.name)
        if key in names:
            raise ValueError(f"名单中存在重复球员：{player.base_team} {player.name}")
        names.add(key)
        team_counter[player.base_team] += 1
    for team in VALID_TEAMS:
        if team_counter[team] == 0:
            raise ValueError(f"{team} 没有球员")


class SeasonManager:
    def __init__(self, data: SeasonData | None = None) -> None:
        self.data = data or SeasonData()

    @property
    def autosave_path(self) -> Path:
        return app_data_dir() / "autosave.json"

    def reset(self) -> None:
        self.data = SeasonData()

    def import_roster(self, path: str | Path) -> list[Player]:
        source = Path(path)
        if source.suffix.lower() == ".csv":
            players = load_roster_from_csv(source)
        elif source.suffix.lower() == ".json":
            players = load_roster_from_json(source)
        else:
            raise ValueError("仅支持导入 CSV 或 JSON 名单文件")
        self.data = SeasonData(players=players, matches=[])
        return players

    def add_player(self, name: str, base_team: str, number: str = "") -> Player:
        player = Player.create(name=name, base_team=base_team, number=number)
        for current in self.data.players:
            if current.base_team == player.base_team and current.name == player.name:
                raise ValueError(f"{player.base_team} 已存在同名球员：{player.name}")
        self.data.players.append(player)
        return player

    def player_map(self) -> dict[str, Player]:
        return {player.id: player for player in self.data.players}

    def players_by_team(self) -> dict[str, list[Player]]:
        buckets = {TEAM_A: [], TEAM_B: []}
        for player in self.data.players:
            buckets[player.base_team].append(player)
        for team in buckets:
            buckets[team].sort(key=lambda item: (item.number or "9999", item.name))
        return buckets

    def get_player(self, player_id: str) -> Player:
        for player in self.data.players:
            if player.id == player_id:
                return player
        raise ValueError("未找到球员")

    def get_match(self, match_id: str) -> MatchRecord:
        for match in self.data.matches:
            if match.id == match_id:
                return match
        raise ValueError("未找到比赛")

    def add_match(self, name: str = "", played_on: str = "", note: str = "") -> MatchRecord:
        if not self.data.players:
            raise ValueError("请先导入或添加球员名单")
        grouped_players = self.players_by_team()
        if not grouped_players[TEAM_A] or not grouped_players[TEAM_B]:
            raise ValueError("请先为 A队 和 B队 都添加至少 1 名球员")
        assignments = {
            TEAM_A: [player.id for player in grouped_players[TEAM_A]],
            TEAM_B: [player.id for player in grouped_players[TEAM_B]],
        }
        match = MatchRecord.create(
            name=name or f"第{len(self.data.matches) + 1}场",
            played_on=played_on or date.today().isoformat(),
            note=note,
            assignments=assignments,
        )
        self.data.matches.append(match)
        return match

    def update_match(self, match_id: str, name: str, played_on: str, note: str) -> MatchRecord:
        match = self.get_match(match_id)
        match.name = str(name or "").strip() or match.name
        match.played_on = str(played_on or "").strip() or match.played_on
        match.note = str(note or "").strip()
        return match

    def delete_match(self, match_id: str) -> None:
        self.data.matches = [match for match in self.data.matches if match.id != match_id]

    def assigned_team(self, match: MatchRecord, player_id: str) -> str | None:
        for team, member_ids in match.assignments.items():
            if player_id in member_ids:
                return team
        return None

    def reassign_player(self, match_id: str, player_id: str, target_team: str) -> MatchRecord:
        match = self.get_match(match_id)
        team_name = normalize_team_name(target_team)
        current_team = self.assigned_team(match, player_id)
        if current_team == team_name:
            return match
        if current_team is None:
            raise ValueError("当前比赛中找不到该球员")
        match.assignments[current_team] = [item for item in match.assignments[current_team] if item != player_id]
        if player_id not in match.assignments[team_name]:
            match.assignments[team_name].append(player_id)
        return match

    def add_event(
        self,
        match_id: str,
        player_id: str,
        event_type: str,
        minute: str = "",
        note: str = "",
    ) -> MatchEvent:
        match = self.get_match(match_id)
        team = self.assigned_team(match, player_id)
        if not team:
            raise ValueError("该球员未被分配到当前比赛")
        event = MatchEvent.create(
            player_id=player_id,
            team=team,
            event_type=event_type,
            minute=minute,
            note=note,
        )
        match.events.append(event)
        return event

    def delete_event(self, match_id: str, event_id: str) -> None:
        match = self.get_match(match_id)
        match.events = [event for event in match.events if event.id != event_id]

    def match_score(self, match: MatchRecord) -> dict[str, int]:
        score = {TEAM_A: 0, TEAM_B: 0}
        for event in match.events:
            if event.event_type == EVENT_GOAL:
                score[event.team] += 1
        return score

    def aggregate_player_stats(self) -> list[dict[str, Any]]:
        players = self.player_map()
        rows: dict[str, dict[str, Any]] = {}
        appearances = defaultdict(int)
        for player in self.data.players:
            rows[player.id] = {
                "player": player,
                EVENT_GOAL: 0,
                EVENT_ASSIST: 0,
                EVENT_YELLOW: 0,
                EVENT_RED: 0,
                "appearances": 0,
            }
        for match in self.data.matches:
            seen_in_match = set()
            for member_ids in match.assignments.values():
                for player_id in member_ids:
                    seen_in_match.add(player_id)
            for player_id in seen_in_match:
                appearances[player_id] += 1
            for event in match.events:
                if event.player_id in rows:
                    rows[event.player_id][event.event_type] += 1
        for player_id, count in appearances.items():
            if player_id in rows:
                rows[player_id]["appearances"] = count
        return sorted(
            rows.values(),
            key=lambda item: (
                -item[EVENT_GOAL],
                -item[EVENT_ASSIST],
                item[EVENT_YELLOW],
                item[EVENT_RED],
                item["player"].name,
            ),
        )

    def team_event_totals(self) -> dict[str, dict[str, int]]:
        totals = {
            TEAM_A: {event_type: 0 for event_type in VALID_EVENT_TYPES},
            TEAM_B: {event_type: 0 for event_type in VALID_EVENT_TYPES},
        }
        for match in self.data.matches:
            for event in match.events:
                totals[event.team][event.event_type] += 1
        return totals

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(self.data.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return target

    def load(self, path: str | Path) -> Path:
        source = Path(path)
        self.data = SeasonData.from_dict(json.loads(read_text_with_fallback(source)))
        return source

    def autosave(self) -> Path:
        return self.save(self.autosave_path)

    def load_autosave(self) -> bool:
        if not self.autosave_path.exists():
            return False
        self.load(self.autosave_path)
        return True
