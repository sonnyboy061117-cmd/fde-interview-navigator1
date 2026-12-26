from __future__ import annotations

import unittest

from common import expected_result
from crewai_lab import run as run_crewai
from langchain_lab import run as run_langchain
from langgraph_lab import run as run_langgraph
from litellm_lab import run as run_litellm
from llamaindex_lab import run as run_llamaindex


class FrameworkContractTests(unittest.TestCase):
    def test_langchain_real_fake_llm_chain(self) -> None:
        self.assertEqual(run_langchain(), expected_result())

    def test_langgraph_real_state_graph(self) -> None:
        self.assertEqual(run_langgraph(), expected_result())

    def test_llamaindex_real_index_and_retriever(self) -> None:
        result, materials = run_llamaindex()
        self.assertEqual(result, expected_result())
        self.assertEqual(
            set(materials), {"报案记录", "事故现场照片", "维修估价单"}
        )

    def test_crewai_real_crew_calls_custom_base_llm(self) -> None:
        result, calls = run_crewai()
        self.assertEqual(result, expected_result())
        self.assertGreaterEqual(calls, 1)

    def test_litellm_real_mock_response_api(self) -> None:
        self.assertEqual(run_litellm(), expected_result())


if __name__ == "__main__":
    unittest.main()
