"""Synthetic acceptance and failure cases for the offline review contract."""

import copy
import hashlib
import json
import math
import unittest

from tools.replication_review import review


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def report(**groups):
    return review({"units": "test-unit", "tolerance": 0.125, **groups})


def single(name, **record):
    result = report(**{name: [{"id": "example", **record}]})
    return result["groups"][name][0]


class FacadeTests(unittest.TestCase):
    def test_two_faces_do_not_fill_each_others_missing_height(self):
        result = report(facades=[
            {"id": "pine", "face": "street", "expected": [[-3, 6]], "observed": [[-3, 6]]},
            {"id": "fir", "face": "court", "expected": [[-3, 6]],
             "observed": [[-3, -2], [5, 6]]},
        ])
        pine, fir = result["groups"]["facades"]
        self.assertEqual(pine["status"], "PASS")
        self.assertEqual(fir["status"], "FAILED")
        self.assertEqual(fir["gaps"], [[-2, 5]])
        self.assertEqual(result["summary"]["facades"]["FAILED"], 1)

    def test_order_independent_contiguous_pieces_and_designed_joint(self):
        result = single("facades", face="court", expected=[[1, 3], [4, 8]],
                        observed=[[4, 8], [2, 3], [1, 2]])
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["gaps"], [])
        self.assertEqual(result["overlaps"], [])

    def test_bridged_reveal_and_nested_overlap_report_distinct_errors(self):
        result = single("facades", face="street", expected=[[1, 3], [4, 8]],
                        observed=[[1, 8], [5, 7], [6, 7]])
        self.assertEqual(result["outside"], [[3, 4]])
        self.assertEqual(result["overlaps"], [[5, 7]])
        self.assertEqual(result["checks"], {"vertical": "FAILED", "overlap": "FAILED"})

    def test_tolerance_does_not_remove_raw_difference(self):
        item = single("facades", face="gable", expected=[[1, 8]],
                      observed=[[1, 2], [2.125, 8]])
        self.assertEqual(item["status"], "PASS")
        self.assertEqual(item["gaps"], [[2, 2.125]])

    def test_unobserved_is_not_an_empty_observation(self):
        absent = single("facades", face="gable", expected=[[11, 17]])
        empty = single("facades", face="gable", expected=[[11, 17]], observed=[])
        self.assertEqual(absent["status"], "UNKNOWN")
        self.assertIsNone(absent["gaps"])
        self.assertEqual(empty["status"], "FAILED")
        self.assertEqual(empty["gaps"], [[11, 17]])

    def test_missing_face_and_malformed_intervals_are_rejected(self):
        with self.assertRaises(ValueError):
            single("facades", expected=[], observed=[])
        for interval in ([8, 8], [2, -2], [True, 2], [math.nan, 3], ["1", 3], [5]):
            with self.subTest(interval=interval), self.assertRaises(ValueError):
                single("facades", face="court", expected=[interval], observed=[])


class RelationshipTests(unittest.TestCase):
    def test_touching_is_not_a_topological_join(self):
        detached = single("walls", gap=0, native_join=False)
        unknown = single("walls", gap=0)
        joined = single("walls", gap=0, native_join=True)
        self.assertEqual(detached["checks"], {"contact": "PASS", "native_join": "FAILED"})
        self.assertEqual(unknown["status"], "UNKNOWN")
        self.assertEqual(joined["status"], "PASS")

    def test_join_flag_does_not_override_separation_or_penetration(self):
        for gap in (1, -1):
            with self.subTest(gap=gap):
                result = single("walls", gap=gap, native_join=True)
                self.assertEqual(result["checks"]["contact"], "FAILED")

    def test_connected_service_can_lack_support_and_have_wrong_elevation(self):
        item = single("routes", linked=True, compatible=True, support_gap=1,
                      actual_z=4.75, target_z=5.25, same_datum=True)
        self.assertEqual(item["checks"], {
            "connection": "PASS", "support": "FAILED", "elevation": "FAILED",
        })
        self.assertEqual(item["delta_z"], -0.5)

    def test_perfect_support_does_not_imply_valid_flow_path_or_shared_datum(self):
        item = single("routes", linked=True, compatible=False, support_gap=0,
                      actual_z=4.75, target_z=4.75, same_datum=False)
        self.assertEqual(item["checks"], {
            "connection": "FAILED", "support": "PASS", "elevation": "UNKNOWN",
        })
        self.assertIsNone(item["delta_z"])

    def test_missing_measurements_are_preserved(self):
        result = single("routes", linked=True)
        self.assertEqual(set(result["checks"].values()), {"UNKNOWN"})
        self.assertEqual(result["status"], "UNKNOWN")


class ProtectionAndEvidenceTests(unittest.TestCase):
    def test_baseline_missing_changed_or_identical(self):
        before = digest("frozen")
        rows = [{"id": "missing", "before": before},
                {"id": "changed", "before": before, "after": digest("edited")},
                {"id": "intact", "before": before, "after": before.upper()}]
        results = report(protected=rows)
        self.assertEqual(results["status"], "FAILED")
        self.assertEqual([r["status"] for r in results["groups"]["protected"]],
                         ["FAILED", "FAILED", "PASS"])
        self.assertTrue(results["groups"]["protected"][0]["missing"])

    def test_cannot_skip_protected_comparison_or_supply_invalid_fingerprint(self):
        with self.assertRaises(ValueError):
            single("protected", before=digest("frozen"), state="EXCLUDED")
        with self.assertRaises(ValueError):
            single("protected", before="invalid")

    def test_trace_does_not_grant_engineering_acceptance(self):
        evidence = [{
            "source_sha256": digest("fictional drawing"),
            "handle": "synthetic-edge", "instance_path": ["sample", "surface"],
            "transform_chain": [], "raw_value": "original observation",
            "rule_version": "test", "reviewer_disposition": "PENDING",
        }]
        rows = [{"id": "a", "gap": 0, "native_join": True, "evidence": evidence},
                {"id": "b", "gap": 0, "native_join": True}]
        original = copy.deepcopy(rows)
        result = report(walls=rows)
        self.assertEqual(rows, original)
        self.assertEqual(result["status"], "PASS")
        self.assertFalse(result["engineering_acceptance"])
        self.assertEqual(result["evidence_status"], "UNKNOWN")
        self.assertEqual(result["groups"]["walls"][0]["evidence_status"], "PASS")
        self.assertEqual(json.loads(json.dumps(result)), result)
        result["groups"]["walls"][0]["evidence"][0]["transform_chain"].append("test")
        self.assertEqual(rows, original)

    def test_empty_raw_evidence_is_not_traceable_but_zero_is(self):
        for value, expected in [(None, "UNKNOWN"), (" ", "UNKNOWN"), ({}, "UNKNOWN"),
                                ([], "UNKNOWN"), (0, "PASS")]:
            evidence = [{"source_sha256": digest("fixture"), "handle": "edge",
                         "instance_path": ["sample"], "transform_chain": [],
                         "raw_value": value, "rule_version": "test",
                         "reviewer_disposition": "PENDING"}]
            result = report(walls=[{"id": "joint", "evidence": evidence}])
            self.assertEqual(result["evidence_status"], expected)

    def test_empty_duplicate_or_pretagged_pass(self):
        self.assertEqual(report()["status"], "UNKNOWN")
        with self.assertRaises(ValueError):
            report(walls=[{"id": "a"}, {"id": "a"}])
        with self.assertRaises(ValueError):
            single("walls", state="PASS")

    def test_states_remain_reconcilable(self):
        rows = [{"id": name, "state": name}
                for name in ("UNKNOWN", "FAILED", "PENDING", "EXCLUDED")]
        data = report(walls=rows)
        summary = data["summary"]["walls"]
        self.assertEqual(summary["total"], len(rows))
        for row in rows:
            self.assertEqual(summary[row["state"]], 1)

    def test_malformed_input_is_not_interpreted_as_success(self):
        for bad in (-1, math.inf, None, False):
            with self.subTest(tolerance=bad), self.assertRaises(ValueError):
                review({"units": "test-unit", "tolerance": bad})
        with self.assertRaises(ValueError):
            single("routes", linked="false")
        with self.assertRaises(ValueError):
            single("walls", gap=math.nan)


if __name__ == "__main__":
    unittest.main()
