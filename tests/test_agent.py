import unittest
from typing import Literal

from clerqe_adk import Agent


class AgentToolsTest(unittest.TestCase):
    def test_schema_and_local_validation(self):
        agent = Agent("Test", "Help", client=object())
        @agent.tool
        def lookup(order_id: str, count: int = 1, tags: list[str] | None = None, mode: Literal["a", "b"] = "a"):
            return order_id
        tool = agent._tools["lookup"]
        self.assertEqual(tool.declaration["parameters"]["required"], ["order_id"])
        self.assertEqual(tool.arguments({"order_id": "A", "count": 2, "tags": ["x"], "mode": "b"})["count"], 2)
        for value in ({}, {"order_id": 5}, {"order_id": "A", "count": True},
                      {"order_id": "A", "tags": [1]}, {"order_id": "A", "mode": "c"}, {"order_id": "A", "extra": 1}):
            with self.assertRaises(ValueError):
                tool.arguments(value)
        with self.assertRaises(ValueError):
            agent.tool(lookup)

    def test_errors_are_sanitized(self):
        agent = Agent("Test", "Help", client=object())
        @agent.tool
        def fail(value: str):
            raise RuntimeError("private detail")
        self.assertEqual(agent._call({"name": "fail", "arguments": {"value": "x"}}), {"error": "tool_failed"})
        self.assertEqual(agent._call({"name": "fail", "arguments": {"value": 2}}), {"error": "invalid_arguments"})
