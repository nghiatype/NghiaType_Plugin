import unittest, importlib.util, json, io
from pathlib import Path
from types import SimpleNamespace as O
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[1]
def load(name,path):
    s=importlib.util.spec_from_file_location(name,ROOT/path); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
u=load('updates','ui/UpdateChecker.py')
class Updates(unittest.TestCase):
    def fake(self,tag,pre=False,draft=False): return lambda *a,**kw:io.BytesIO(json.dumps(dict(tag_name=tag,prerelease=pre,draft=draft)).encode())
    def test_stable_new(self): self.assertEqual(u.check_latest('2.0.0',self.fake('v2.1.0'))[0],'available')
    def test_current(self): self.assertEqual(u.check_latest('2.0.0',self.fake('v2.0.0'))[0],'current')
    def test_alpha_ahead(self): self.assertEqual(u.check_latest('2.1.0-alpha.1',self.fake('v2.0.0'))[0],'ahead')
    def test_beta35_to_release(self):
        self.assertEqual(u.check_latest('2.1.0-beta.35',self.fake('v2.1.0')),('available','2.1.0',u.RELEASES_URL+'/tag/v2.1.0'))
    def test_release_current(self): self.assertEqual(u.check_latest('2.1.0',self.fake('v2.1.0'))[0],'current')
    def test_alpha_upgrade(self): self.assertEqual(u.check_latest('2.1.0-alpha.1',self.fake('v2.1.0'))[0],'available')
    def test_preview_rejected(self): self.assertEqual(u.check_latest('2.0.0',self.fake('v2.1.0-alpha.1',True))[0],'invalid')
    def test_draft(self): self.assertEqual(u.check_latest('2.0.0',self.fake('v2.1.0',draft=True))[0],'invalid')
    def test_timeout(self):
        def fail(*a,**k): raise TimeoutError()
        self.assertEqual(u.check_latest('2.1.0-alpha.1',fail)[0],'network')
    def test_404(self):
        def fail(*a,**k): raise HTTPError(u.API_URL,404,'not found',{},None)
        self.assertEqual(u.check_latest('2.0.0',fail)[0],'not_found')
if __name__=='__main__': unittest.main()
