"""Check the information available for the second decision, without external services."""

import unittest

import numpy as np
from threadpoolctl import threadpool_limits

from .decision_process_features import encode_process
from .replay_main import HERE, MAIN, LIT, Contrast, decide, process_embedding, read


class TestTemperatureInputs(unittest.TestCase):
    def test_wang02_kelvin_to_celsius(self):
        """Liu et al., Acta Materialia 116 (2016), Table 3, DOI 10.1016/j.actamat.2016.06.063."""
        routes = read(HERE.parent / "routes.json")["Zenodo/02"]
        encoded = read(HERE.parent / "training/encoded_inputs.json")
        physical = read(HERE / "physical_descriptors.json")
        for suffix, kelvin, hours in [(31, 1123, 1.), (32, 1173, 5.)]:
            key = f"POOL|c771dd22|{suffix}"
            with self.subTest(route=key):
                celsius = kelvin - 273.15
                steps = routes[key]["ordered_process_steps"]
                self.assertAlmostEqual(steps[1]["temp_c"], celsius)
                self.assertEqual(steps[1]["hold_h"], hours)
                self.assertEqual(steps[1]["kind/age"], 1.)
                self.assertAlmostEqual(encoded[key]["stage2/temp_c"], celsius / 1000)
                expected = encode_process({
                    "steps": [{"kind": "cold_roll", "temp_c": 20., "reduction_pct": 60.},
                              {"kind": "age", "temp_c": celsius, "hold_h": hours}],
                    "status": {"homogenize": "no", "recrystallize": "no"},
                })
                self.assertEqual(physical[key].keys(), expected.keys())
                for field, value in expected.items():
                    self.assertAlmostEqual(physical[key][field], value, msg=field)
                exposure = "physical/thermal/temperature_hold"
                self.assertAlmostEqual(encoded[key][exposure], expected[exposure])


class TestMaterialInputs(unittest.TestCase):
    def test_wang04_composition(self):
        """Ming et al., DOI 10.1016/j.ijplas.2017.10.005, Wang rows 242, 243, 245, 247."""
        routes = read(HERE.parent / "routes.json")["Zenodo/04"]
        encoded = read(HERE.parent / "training/encoded_inputs.json")
        shares = {"Al": 3.6, "Co": 27.3, "Cr": 18.2, "Fe": 18.2, "Ni": 27.3, "Ti": 5.5}
        total = sum(shares.values())
        expected = {"element/" + e: v / total for e, v in shares.items()}
        self.assertEqual(set(routes), {f"POOL|c1a9370c|{n}" for n in range(82, 86)})
        for sid, route in routes.items():
            with self.subTest(route=sid):
                material = dict(route["material"])
                inputs = {k: v for k, v in encoded[sid].items() if k.startswith("element/")}
                self.assertEqual(set(material), set(expected))
                self.assertEqual(set(inputs), set(expected))
                for key, value in expected.items():
                    self.assertAlmostEqual(material[key], value, places=7)
                    self.assertAlmostEqual(inputs[key], value, places=12)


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
