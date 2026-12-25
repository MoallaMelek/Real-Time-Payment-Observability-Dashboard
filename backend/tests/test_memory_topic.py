import unittest
from app.chatbot.memory import ConversationMemory


class MemoryTopicTests(unittest.TestCase):
    def test_explicit_topic_change_drops_prior_output_frames(self):
        memory = ConversationMemory()
        memory.update_state("s", answer="Old topic", tool="old")
        self.assertEqual(len(memory.state("s").recent_outputs), 1)
        memory.update_state("s", result_summary={"operation": "set_topic", "object": "new"})
        frames = memory.state("s").recent_outputs
        self.assertEqual(len(frames), 1)
        self.assertNotIn("Old topic", repr(frames))
