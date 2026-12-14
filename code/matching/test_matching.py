"""Positive and negative checks for the archived R11 cohort."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay


class MatchingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = replay.load_groups()
        cls.sources = replay.current_protocol()["sources"]

    def test_reproduce_and_reject_reversed_sign(self):
        matches = replay.regenerate()
        replay.check(matches)
        original = matches["LPBF/09"][0]
        matches["LPBF/09"][0] = replace(original, sign=-original.sign)
        with self.assertRaisesRegex(ValueError, "sign"):
            replay.check(matches)

    def test_corrected_source_locators(self):
        matches = replay.regenerate()
        self.assertIn("Table 1 and Figure 7", matches["Zenodo/06"][0].reference)
        self.assertIn("Section 4", matches["LPBF/08"][0].reference)
        matches["Zenodo/06"][0] = replace(matches["Zenodo/06"][0], reference="wrong")
        with self.assertRaisesRegex(ValueError, "reference"):
            replay.check(matches)

    def test_blocked_dois(self):
        blocked = {entry["doi"] for entry in self.sources.values()}
        for dataset, points, observations in self.groups.values():
            self.assertFalse(replay.analog_contrasts(dataset, points, observations, self.sources, blocked))

    def test_thermal_gate(self):
        dataset, points, observations = self.groups["Zenodo/07"]
        flat = {sid: [900.] for sid in observations}
        result = replay.analog_contrasts(dataset, points, flat, self.sources, set())
        self.assertEqual(len(result), 2)
        for edge in result:
            self.assertIsNone(edge.delta)
            self.assertIsNone(edge.transfer_sd)

    def test_hip_requires_tensile_orientation(self):
        dataset, points, observations = self.groups["LPBF/09"]
        without = {sid: (material, steps, {k: v for k, v in context.items()
                                         if not k.startswith("test/direction/")})
                   for sid, (material, steps, context) in points.items()}
        self.assertFalse(replay.analog_contrasts(dataset, without, observations, self.sources, set()))


if __name__ == "__main__":
    unittest.main()
