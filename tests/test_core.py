from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from soccer_stats.core import EVENT_ASSIST, EVENT_GOAL, EVENT_RED, TEAM_A, TEAM_B, SeasonManager


class SeasonManagerTests(unittest.TestCase):
    def create_csv(self, directory: Path) -> Path:
        path = directory / "roster.csv"
        path.write_text(
            "\n".join(
                [
                    "team,name,number",
                    "A队,张三,10",
                    "A队,王五,8",
                    "B队,李四,9",
                    "B队,赵六,4",
                ]
            ),
            encoding="utf-8",
        )
        return path

    def test_import_roster_and_create_match(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            manager = SeasonManager()
            roster_path = self.create_csv(Path(tmp_dir))
            players = manager.import_roster(roster_path)

            self.assertEqual(4, len(players))
            match = manager.add_match(name="首轮", played_on="2026-04-15")
            self.assertEqual("首轮", match.name)
            self.assertEqual(2, len(match.assignments[TEAM_A]))
            self.assertEqual(2, len(match.assignments[TEAM_B]))

    def test_swap_player_keeps_event_team_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            manager = SeasonManager()
            roster_path = self.create_csv(Path(tmp_dir))
            manager.import_roster(roster_path)
            match = manager.add_match()

            player_a = match.assignments[TEAM_A][0]
            manager.add_event(match.id, player_a, EVENT_GOAL, minute="12")
            manager.reassign_player(match.id, player_a, TEAM_B)
            manager.add_event(match.id, player_a, EVENT_ASSIST, minute="27")

            self.assertEqual(TEAM_A, match.events[0].team)
            self.assertEqual(TEAM_B, match.events[1].team)

    def test_aggregate_stats_and_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            manager = SeasonManager()
            roster_path = self.create_csv(base)
            manager.import_roster(roster_path)
            match = manager.add_match(name="第一场")

            scorer = match.assignments[TEAM_A][0]
            helper = match.assignments[TEAM_A][1]
            defender = match.assignments[TEAM_B][0]
            manager.add_event(match.id, scorer, EVENT_GOAL, minute="10")
            manager.add_event(match.id, helper, EVENT_ASSIST, minute="10")
            manager.add_event(match.id, defender, EVENT_RED, minute="65")

            rows = manager.aggregate_player_stats()
            first = rows[0]
            self.assertEqual(1, first[EVENT_GOAL])
            self.assertEqual("张三", first["player"].name)

            save_path = base / "season.json"
            manager.save(save_path)

            loaded = SeasonManager()
            loaded.load(save_path)
            self.assertEqual(4, len(loaded.data.players))
            self.assertEqual(1, len(loaded.data.matches))
            self.assertEqual(3, len(loaded.data.matches[0].events))

    def test_import_json_formats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            directory = Path(tmp_dir)
            path = directory / "roster.json"
            path.write_text(
                json.dumps(
                    {
                        "teams": {
                            "A队": [{"name": "甲球员", "number": "1"}],
                            "B队": ["乙球员"],
                        }
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            manager = SeasonManager()
            players = manager.import_roster(path)
            self.assertEqual(2, len(players))
            self.assertEqual({"甲球员", "乙球员"}, {player.name for player in players})

    def test_add_player_without_import(self) -> None:
        manager = SeasonManager()
        manager.add_player(name="张三", base_team=TEAM_A, number="10")
        manager.add_player(name="李四", base_team=TEAM_B, number="9")

        match = manager.add_match(name="手动名单首场", played_on="2026-04-15")

        self.assertEqual(2, len(manager.data.players))
        self.assertEqual(1, len(match.assignments[TEAM_A]))
        self.assertEqual(1, len(match.assignments[TEAM_B]))

    def test_add_player_rejects_duplicate_name_in_same_team(self) -> None:
        manager = SeasonManager()
        manager.add_player(name="张三", base_team=TEAM_A, number="10")

        with self.assertRaises(ValueError):
            manager.add_player(name="张三", base_team=TEAM_A, number="11")


if __name__ == "__main__":
    unittest.main()
