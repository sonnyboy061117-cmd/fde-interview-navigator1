from __future__ import annotations

import copy
import unittest

from dify_validate import DifyStructureError, load_dsl, validate_dsl


class DifyStructureTests(unittest.TestCase):
    def setUp(self) -> None:
        self.document = load_dsl()

    def test_workflow_structure_and_safety_contract(self) -> None:
        summary = validate_dsl(self.document)
        self.assertEqual(summary["node_count"], 3)
        self.assertEqual(summary["edge_count"], 2)
        self.assertEqual(summary["node_types"], ["code", "end", "start"])

    def test_rejects_external_http_node(self) -> None:
        document = copy.deepcopy(self.document)
        document["workflow"]["graph"]["nodes"][1]["data"]["type"] = "http-request"
        with self.assertRaisesRegex(DifyStructureError, "code|forbidden"):
            validate_dsl(document)

    def test_rejects_dangling_edge(self) -> None:
        document = copy.deepcopy(self.document)
        document["workflow"]["graph"]["edges"][0]["target"] = "missing"
        with self.assertRaisesRegex(DifyStructureError, "unknown node"):
            validate_dsl(document)

    def test_rejects_disconnected_end_node(self) -> None:
        document = copy.deepcopy(self.document)
        document["workflow"]["graph"]["edges"] = []
        with self.assertRaisesRegex(DifyStructureError, "reachable"):
            validate_dsl(document)

    def test_rejects_non_workflow_app(self) -> None:
        document = copy.deepcopy(self.document)
        document["app"]["mode"] = "chat"
        with self.assertRaisesRegex(DifyStructureError, "workflow mode"):
            validate_dsl(document)


if __name__ == "__main__":
    unittest.main()
