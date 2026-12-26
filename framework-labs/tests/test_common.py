from __future__ import annotations

import copy
import unittest

from common import evaluate_case, expected_result, network_blocked, synthetic_case


class MaterialCheckTests(unittest.TestCase):
    def test_conflict_and_missing_material_match_contract(self) -> None:
        self.assertEqual(evaluate_case(synthetic_case()), expected_result())

    def test_consistent_complete_case_has_no_conflict_or_automatic_action(self) -> None:
        case = synthetic_case()
        case["materials"]["事故现场照片"]["incident_date"] = "2026-01-03"
        case["materials"]["维修估价单"] = {"amount": "synthetic-not-for-payment"}
        result = evaluate_case(case)
        self.assertEqual(result["status"], "materials_checked")
        self.assertEqual(result["route"], "no_automatic_action")
        self.assertEqual(result["missing_materials"], [])
        self.assertEqual(result["conflicts"], [])
        self.assertEqual(result["boundaries"], ["不核赔", "不赔付", "不外发"])

    def test_input_copies_cannot_mutate_shared_case(self) -> None:
        case = synthetic_case()
        case["materials"].clear()
        self.assertNotEqual(case, synthetic_case())

    def test_network_guard_rejects_outbound_socket(self) -> None:
        import socket

        with network_blocked():
            with self.assertRaisesRegex(RuntimeError, "forbidden"):
                socket.create_connection(("127.0.0.1", 9), timeout=0.01)


if __name__ == "__main__":
    unittest.main()
