"""Check the information available for the second decision, without external services."""

import unittest

import numpy as np
from threadpoolctl import threadpool_limits

from .replay_main import HERE, MAIN, LIT, Contrast, decide, process_embedding, read


class TestReplay(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        key = "LPBF/09"
        plan = read(MAIN / "choices_before_scoring.json")[key]
        literature = read(LIT / "choices_before_scoring.json")[key]
        cls.inputs = {
            "ids": list(plan["baseline_predictions"]),
            "start": plan["start"],
            "predictions": plan["baseline_predictions"],
            "coordinates": {k: process_embedding(record) for k, record in
                            read(HERE / "physical_descriptors.json").items() if k in plan["baseline_predictions"]},
            "readings": plan["revealed_for_second_trial"],
            "model": read(MAIN / "response_models.json")[plan["fold"]],
            "scale": np.asarray(read(MAIN / "protocol.json")["normalization"]["LPBF"]),
            "evidence": [Contrast(**edge) for edge in literature["evidence_by_version"]["R11"]]
        }
        cls.first = plan["first"]
        cls.second = literature["second_trial"]["R11"]
        cls.candidate = plan["remaining"][0]

    def test_reject_candidate_measurement(self):
        values = self.inputs["readings"] | {self.candidate: [900., 15.]}
        with self.assertRaisesRegex(ValueError, "revealed states"):
            decide(**(self.inputs | {"readings": values}))

    def test_removing_evidence_recovers_feedback(self):
        _, _, selected, scores, _ = decide(**(self.inputs | {"evidence": []}))
        self.assertEqual(selected["R5"], selected["R11"])
        self.assertEqual(scores["R5"], scores["R11"])

    def test_literature_changes_the_targeted_decision(self):
        first, _, selected, _, _ = decide(**self.inputs)
        self.assertEqual(first, self.first)
        self.assertNotEqual(selected["R5"], selected["R11"])
        self.assertEqual(selected["R11"], self.second)

    def test_start_only_is_blind_to_first_trial_reading(self):
        _, _, _, scores, _ = decide(**self.inputs)
        readings = self.inputs["readings"] | {self.first: [200., 5.]}
        _, _, _, changed, _ = decide(**(self.inputs | {"readings": readings}))
        self.assertEqual(scores["start_only"], changed["start_only"])
        self.assertNotEqual(scores["R5"], changed["R5"])


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        unittest.main()
