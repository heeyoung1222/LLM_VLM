import sys,unittest,json
from pathlib import Path
from urllib.request import Request
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import evaluate_ios as e
class EvaluationTests(unittest.TestCase):
 def test_wait_is_correct_not_unclear(self):
  self.assertTrue(e.grade({'mode':'wait','step':'wait:photo'},{'mode':'wait','step':'wait:photo'}))
  self.assertFalse(e.grade({'mode':'unclear'},{'mode':'wait','step':'wait:photo'}))
 def test_wrong_target_rejected(self):
  self.assertFalse(e.grade({'mode':'point','box':[700,700,900,900]},{'mode':'point','target_region':[0,0,300,300]}))
 def test_payload_only_images_removed(self):
  body={'model':'same','options':{'temperature':0},'messages':[{'role':'user','content':'OCR','images':['image']}]}
  req=Request('http://127.0.0.1:11434/api/chat',json.dumps(body).encode(),{'Content-Type':'application/json','Content-Length':'999'})
  out=e.text_only_request(req);body['messages'][0].pop('images')
  self.assertEqual(json.loads(out.data),body);self.assertIsNone(out.get_header('Content-length'))
 def test_patches_restore_after_failure(self):
  infer=e.ios.infer_raw;opener=e.model.urlopen
  with patch.object(e.ios,'analyze_ios',side_effect=RuntimeError()):
   result=e.evaluate({'id':'test','goal':'test','expected':{'mode':'unclear'}},'x','A')
  self.assertFalse(result['passed']);self.assertIs(e.ios.infer_raw,infer);self.assertIs(e.model.urlopen,opener)
unittest.main()
