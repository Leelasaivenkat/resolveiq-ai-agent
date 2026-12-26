import unittest
from resolveiq.local_transport import llama_cpp_transport,fetch_local
class LocalTransportTest(unittest.TestCase):
 def test_translation(self):
  def fake(path,body):
   self.assertEqual(path,"/v1/chat/completions");self.assertFalse(body["stream"]);self.assertEqual(body["response_format"],{"type":"json_schema","schema":{"type":"object"}});self.assertEqual(body["temperature"],0);self.assertEqual(body["max_tokens"],192)
   return {"choices":[{"message":{"content":"{}"},"finish_reason":"stop"}],"usage":{"prompt_tokens":12,"completion_tokens":5},"model":"qwen-local"}
  r=llama_cpp_transport({"model":"qwen-local","messages":[],"format":{"type":"object"},"options":{"num_predict":192}},fake)
  self.assertEqual(r["message"]["content"],"{}");self.assertEqual(r["prompt_eval_count"],12);self.assertEqual(r["runtime_model"],"qwen-local")
 def test_no_arbitrary_endpoint(self):
  with self.assertRaises(ValueError):fetch_local("https://example.com")
