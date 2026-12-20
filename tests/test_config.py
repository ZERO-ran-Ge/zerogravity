"""Standard-library checks for launch settings and recording validation."""

import csv
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import run
from docs.analyze_capture import first_round
from settings import BODY_LIMITS, DEFAULT, load, population, validate


def config(*options):
    with patch.object(sys, "argv", ["run.py", *options]):
        return run.scene_config(run.arguments())


class SettingsTests(unittest.TestCase):
    def test_preset_and_seed(self):
        lab = config("--mount", "free", "--speed", "0.12", "--manual")
        self.assertEqual((lab["mount"], lab["speed"], lab["catch"]), ("free", 0.12, "Manual"))
        self.assertEqual(lab["demo_mount"], DEFAULT["demo_mount"])
        demo = config("--demo", "--mount", "free", "--seed", "0", "--speed", "0.11")
        self.assertEqual((demo["demo_mount"], demo["seed"]), ("free", 0))
        self.assertEqual((demo["demo_min"], demo["demo_max"]), (0.11, 0.11))
        self.assertEqual(demo["mount"], DEFAULT["mount"])
        self.assertEqual(config("--test"), DEFAULT)

    def test_range_and_repeated_scene(self):
        with self.assertRaises(ValueError):
            config("--demo", "--speed-min", "0.16", "--speed-max", "0.12")
        scene = config("--no-robot", "--seed", "8930")
        self.assertEqual(scene["robots"], 0)
        self.assertEqual(list(population(scene)), list(population(scene)))

    def test_explicit_and_generated_bodies_share_limits(self):
        obj = dict(shape="Cube", position=[0, 0, 0], color=[1, 0, 0])
        for key, (low, high) in BODY_LIMITS.items():
            for value in (low, high):
                validate({**DEFAULT, key: value, "objects": [{**obj, key: value}]})
            for value in (low - 0.001, high + 0.001):
                with self.subTest(key=key, value=value):
                    with self.assertRaises(ValueError):
                        validate({**DEFAULT, key: value})
                    with self.assertRaises(ValueError):
                        validate({**DEFAULT, "objects": [{**obj, key: value}]})

    def test_shipped_configs(self):
        for path in (run.ROOT / "configs").glob("*.json"):
            with self.subTest(path=path):
                load(path)


class RecordingTests(unittest.TestCase):
    def read_round(self, rows):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "motion.csv"
            with path.open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["round", "time_s", "body"])
                writer.writerows(rows)
            return list(first_round(path, {"target": None}))

    def test_boundary_and_invalid_samples(self):
        rows = [(1, i / 60, "target") for i in range(361)]
        self.assertEqual(len(self.read_round(rows + [(2, 6, "target")])), 361)
        for bad in (rows[1:], rows[:-1], [rows[0], *rows], [(1, 0, "other"), *rows[1:]]):
            with self.assertRaises(ValueError):
                self.read_round(bad)


if __name__ == "__main__":
    unittest.main()
