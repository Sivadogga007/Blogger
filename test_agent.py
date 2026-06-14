import unittest
from agent import (
    robust_blog_planner,
    robust_blog_writer,
    planner_tool,
    writer_tool,
    blogger_agent
)

class TestBloggerWorkflow(unittest.TestCase):
    
    def test_planner_graph_structure(self):
        """Verify the planner graph compile successfully and contains expected nodes."""
        self.assertIsNotNone(robust_blog_planner)
        graph = robust_blog_planner.get_graph()
        self.assertIsNotNone(graph)
        nodes = list(graph.nodes.keys())
        self.assertIn("planner", nodes)
        self.assertIn("validator", nodes)

    def test_writer_graph_structure(self):
        """Verify the writer graph compiles successfully and contains expected nodes."""
        self.assertIsNotNone(robust_blog_writer)
        graph = robust_blog_writer.get_graph()
        self.assertIsNotNone(graph)
        nodes = list(graph.nodes.keys())
        self.assertIn("writer", nodes)
        self.assertIn("validator", nodes)

    def test_tools_configuration(self):
        """Verify planner_tool and writer_tool are instantiated correctly with correct schemas."""
        self.assertEqual(planner_tool.name, "planner_tool")
        self.assertIn("outline", planner_tool.description.lower())
        
        self.assertEqual(writer_tool.name, "writer_tool")
        self.assertIn("blog post", writer_tool.description.lower())
        
        self.assertIsNotNone(planner_tool.args_schema)
        self.assertIsNotNone(writer_tool.args_schema)
        
        # Check input schemas
        self.assertIn("topic", planner_tool.args_schema.model_fields)
        self.assertIn("outline", writer_tool.args_schema.model_fields)

    def test_root_agent_compilation(self):
        """Verify the root blogger agent is compiled."""
        self.assertIsNotNone(blogger_agent)

if __name__ == "__main__":
    unittest.main()
