import unittest
from agent import (
    robust_or_formulator,
    robust_or_coder,
    formulator_tool,
    coder_tool,
    blogger_agent
)

class TestORAgentWorkflow(unittest.TestCase):
    
    def test_formulator_graph_structure(self):
        """Verify the formulator graph compiles successfully and contains expected nodes."""
        self.assertIsNotNone(robust_or_formulator)
        graph = robust_or_formulator.get_graph()
        self.assertIsNotNone(graph)
        nodes = list(graph.nodes.keys())
        self.assertIn("formulator", nodes)
        self.assertIn("validator", nodes)

    def test_coder_graph_structure(self):
        """Verify the coder graph compiles successfully and contains expected nodes."""
        self.assertIsNotNone(robust_or_coder)
        graph = robust_or_coder.get_graph()
        self.assertIsNotNone(graph)
        nodes = list(graph.nodes.keys())
        self.assertIn("coder", nodes)
        self.assertIn("validator", nodes)

    def test_tools_configuration(self):
        """Verify formulator_tool and coder_tool are instantiated correctly with correct schemas."""
        self.assertEqual(formulator_tool.name, "formulator_tool")
        self.assertIn("mathematical model", formulator_tool.description.lower())
        
        self.assertEqual(coder_tool.name, "coder_tool")
        self.assertIn("python script", coder_tool.description.lower())
        
        self.assertIsNotNone(formulator_tool.args_schema)
        self.assertIsNotNone(coder_tool.args_schema)
        
        # Check input schemas
        self.assertIn("problem_description", formulator_tool.args_schema.model_fields)
        self.assertIn("math_formulation", coder_tool.args_schema.model_fields)

    def test_root_agent_compilation(self):
        """Verify the root OR agent is compiled."""
        self.assertIsNotNone(blogger_agent)

if __name__ == "__main__":
    unittest.main()
