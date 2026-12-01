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

class UpdateAssets(unittest.TestCase):
    def setUp(self):
        self.release = u.RELEASES_URL + '/tag/v2.1.2'
        self.download = u.RELEASES_URL + '/download/v2.1.2/NghiaTypePlugin-2.1.2.zip'
        self.asset = dict(name='NghiaTypePlugin-2.1.2.zip', state='uploaded', browser_download_url=self.download)
    def check(self, assets, installed='2.1.1', **changes):
        data=dict(tag_name='v2.1.2', prerelease=False, draft=False, assets=assets)
        data.update(changes)
        return u.check_latest_details(installed,lambda *a,**k:io.BytesIO(json.dumps(data).encode()))
    def test_exact_asset(self):
        self.assertEqual(self.check([self.asset]),('available','2.1.2',self.release,self.download))
    def test_missing_asset(self):
        for assets in ([],None,{},[None]):
            self.assertEqual(self.check(assets),('available','2.1.2',self.release,''))
    def test_wrong_name_or_url(self):
        for asset in (dict(self.asset,name='source.zip'),dict(self.asset,browser_download_url='https://example.org/file.zip'),dict(self.asset,state='new')):
            self.assertEqual(self.check([asset])[-1],'')
    def test_current_and_ahead(self):
        self.assertEqual(self.check([self.asset],'2.1.2'),('current','2.1.2',self.release,''))
        self.assertEqual(self.check([self.asset],'2.1.3'),('ahead','2.1.2',self.release,''))
    def test_preview_to_stable(self):
        self.assertEqual(self.check([self.asset],'2.1.2-beta.1')[-1],self.download)
    def test_draft_and_prerelease(self):
        for changes in (dict(draft=True),dict(prerelease=True)):
            self.assertEqual(self.check([self.asset],**changes),('invalid','',u.RELEASES_URL,''))
    def test_211_release(self):
        name='NghiaTypePlugin-2.1.1.zip'
        url=u.RELEASES_URL+'/download/v2.1.1/'+name
        self.assertEqual(self.check([dict(name=name,state='uploaded',browser_download_url=url)],'2.1.0',tag_name='v2.1.1'),('available','2.1.1',u.RELEASES_URL+'/tag/v2.1.1',url))
    def test_7z_release(self):
        name='NghiaTypePlugin-2.1.1.7z'
        url=u.RELEASES_URL+'/download/v2.1.1/'+name
        asset=dict(name=name,state='uploaded',browser_download_url=url)
        self.assertEqual(self.check([asset],'2.1.0',tag_name='v2.1.1'),('available','2.1.1',u.RELEASES_URL+'/tag/v2.1.1',url))
    def test_prefer_7z(self):
        asset=dict(self.asset,name=self.asset['name'].replace('.zip','.7z'),browser_download_url=self.download.replace('.zip','.7z'))
        self.assertEqual(self.check([self.asset,asset])[-1],asset['browser_download_url'])
    def test_invalid_7z_falls_back_to_zip(self):
        asset=dict(self.asset,name=self.asset['name'].replace('.zip','.7z'),browser_download_url='https://example.org/wrong.7z')
        self.assertEqual(self.check([asset,self.asset])[-1],self.download)
        self.assertEqual(self.check([asset])[-1],'')
    def test_timeout(self):
        def fail(*a,**k): raise TimeoutError()
        self.assertEqual(u.check_latest_details('2.1.1',fail),('network','',u.RELEASES_URL,''))

class UpdateControls(unittest.TestCase):
    """Execute the actual settings callbacks with simple widget doubles."""
    def setUp(self):
        import ast
        tree=ast.parse((ROOT/'NghiaType.py').read_text())
        settings=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='open_studio_settings')
        names={'show_update_result','open_download','open_release'}
        nodes=[n for n in ast.walk(settings) if isinstance(n,ast.FunctionDef) and n.name in names]
        self.assertEqual(len(nodes),3)
        class Button:
            def setVisible(self,value): self.visible=value
        self.opened=[]
        self.state={}
        self.buttons=[Button(),Button(),Button()]
        self.env=dict(update_state=self.state,download_update=self.buttons[0],check_update=self.buttons[1],view_release=self.buttons[2],update_status=O(),_nt_tr=lambda s:s,_nt_ui=lambda obj,method,text:setattr(obj,'text',text),Q=O(QDesktopServices=O(openUrl=lambda url:self.opened.append(url) or True)),QtCore=O(QUrl=lambda url:url))
        exec(compile(ast.Module(body=nodes,type_ignores=[]),'update callbacks','exec'),self.env)
    def visibility(self): return tuple(b.visible for b in self.buttons)
    def test_actions_and_reset(self):
        show=self.env['show_update_result']; dl=self.env['open_download']; release=self.env['open_release']
        show(('available','2.1.2','release','zip'))
        self.assertEqual(self.visibility(),(True,False,True))
        dl(); release(); self.assertEqual(self.opened,['zip','release'])
        show(('network','','releases',''))
        self.assertEqual(self.visibility(),(False,True,False))
        dl(); release(); self.assertEqual(self.opened,['zip','release'])
    def test_missing_zip_keeps_release(self):
        self.env['show_update_result'](('available','2.1.2','release',''))
        self.assertEqual(self.visibility(),(False,True,True))
        self.env['open_download'](); self.env['open_release']()
        self.assertEqual(self.opened,['release'])
    def test_current_hides_update_actions(self):
        self.env['show_update_result'](('current','2.1.1','release',''))
        self.assertEqual(self.visibility(),(False,True,False))

if __name__=='__main__': unittest.main()
