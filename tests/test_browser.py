"""Real browser acceptance: edit/build C, inspect frames, apply lighting and export."""
import base64
import json
import os
from pathlib import Path

import pytest

from gatecar_plugins.assembly import Application
from gatecar_plugins.scenario_plugins import normalize_import
from threewheel.workspace_controller import find_compiler

ROOT=Path(os.environ['LIUMIAN_HOST_ROOT']).resolve()
PACKAGE=Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not find_compiler(),reason='GCC/Clang required')
def test_liumian_browser_workflow(tmp_path):
    playwright=pytest.importorskip('playwright.sync_api')
    config=json.loads((ROOT/'examples/browser.json').read_text(encoding='utf-8'))
    for service in ('storage.file','distribution.local','legacy.host','updates.github','storage.replays'):
        folder='installed' if service in ('distribution.local','legacy.host') else service
        config.setdefault('parameters',{}).setdefault(service,{})['root']=str(tmp_path/folder)
    output=ROOT/'build/verification';output.mkdir(parents=True,exist_ok=True)
    with Application(config,ROOT/'examples') as app, playwright.sync_playwright() as p:
        # Install the ZIP after ordinary host startup, exactly as the market does.
        import zipfile
        package=tmp_path/'liumian-vision.zip'
        plugin=PACKAGE
        with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED) as archive:
            for path in plugin.rglob('*'):
                if path.is_file() and not {'.git','.pytest_cache','__pycache__','work','build','dist'}.intersection(path.relative_to(plugin).parts):
                    archive.write(path,path.relative_to(plugin).as_posix())
        runtime=app.kernel.root.get('application.workbench').plugins
        runtime.plugins.install(normalize_import(package))
        runtime.plugin_host.rescan()
        assert runtime.plugin_host.enable('liumian-vision')
        scene=os.environ.get('LIUMIAN_SCENE_PLUGIN_ROOT')
        if scene:
            runtime.plugins.install(normalize_import(Path(scene)))
            runtime.plugin_host.rescan()
            assert runtime.plugin_host.enable('thread-the-needle')
        browser=p.chromium.launch()
        try:
            page=browser.new_page(viewport={'width':1440,'height':1100},accept_downloads=True)
            errors=[]
            expected_build_error=False
            page.on('pageerror',lambda error:errors.append(str(error)))
            def console(message):
                expected=expected_build_error and any('status of '+str(code) in message.text for code in (400,409))
                if message.type=='error' and not expected:
                    errors.append(message.text)
            page.on('console',console)
            endpoint=app.kernel.root.get('transport.http').endpoint
            page.goto(endpoint)
            launch=page.get_by_role('button',name='流眄视觉',exact=True)
            launch.wait_for(state='visible',timeout=30000)
            assert launch.evaluate('(button)=>button.parentElement.matches(".primary-nav")')
            if scene:
                lab=page.get_by_role('button',name='场地工作室',exact=True)
                lab.wait_for(state='visible')
                assert lab.evaluate('(button)=>button.parentElement.matches(".primary-nav")')
                lab.click()
                lab_dialog=page.get_by_role('dialog',name='穿针引线场地工作室',exact=True)
                playwright.expect(lab_dialog).to_be_visible()
                lab_dialog.get_by_role('button',name='关闭',exact=True).click()
            page.screenshot(path=str(output/'liumian-navigation.png'))
            launch.click()
            panel=page.get_by_role('dialog',name='流眄视觉开发套件',exact=True)
            panel.wait_for(state='visible',timeout=30000)
            page.keyboard.press('Escape')
            playwright.expect(panel).not_to_be_visible()
            launch.click()
            playwright.expect(panel).to_be_visible()
            status=panel.get_by_label('流眄操作结果')
            panel.get_by_label('C 源文件',exact=True).select_option('lm_gatecar.c')
            playwright.expect(panel.locator('.cm-lineNumbers')).to_be_visible()
            colors=panel.locator('.cm-line span').evaluate_all('(spans)=>[...new Set(spans.filter(s=>s.textContent.trim()).map(s=>getComputedStyle(s).color))]')
            assert len(colors)>=3, colors
            panel.get_by_role('button',name='编译载入并复位',exact=True).click()
            playwright.expect(status).to_contain_text('C 算法已载入',timeout=45000)
            panel.get_by_role('button',name='单步查看',exact=True).click()
            playwright.expect(status).to_contain_text('已完成一个仿真步',timeout=10000)
            state=page.request.get(endpoint+'/api/state').json()
            assert state['error']=='' and state['engine']['config']['mode']=='user_code'
            assert state['engine']['vision']['debug']['image_rgb']
            assert panel.get_by_label('算法输入 / 二值图 · 绿左 / 蓝右 / 红中').evaluate('(c)=>Array.from(c.getContext("2d").getImageData(0,0,c.width,c.height).data).some((v,i)=>i%4!==3&&v>0)')
            panel.screenshot(path=str(output/'liumian-desktop.png'))

            panel.get_by_label('C 源文件',exact=True).select_option('code/camera.c')
            editor=panel.get_by_label('流眄 C 源码',exact=True)
            original=(PACKAGE/'code/camera.c').read_text(encoding='utf-8')
            editor.fill(original+'\n#error LIUMIAN_EDITOR_ERROR\n')
            expected_build_error=True
            panel.get_by_role('button',name='编译载入并复位',exact=True).click()
            playwright.expect(status).to_contain_text('LIUMIAN_EDITOR_ERROR',timeout=45000)
            expected_build_error=False
            after=page.request.get(endpoint+'/api/state').json()
            assert after['tick']==state['tick'] and after['engine']['vision']['raw']==state['engine']['vision']['raw']
            panel.screenshot(path=str(output/'liumian-compile-error.png'))
            editor.fill(original)
            panel.get_by_role('button',name='编译载入并复位',exact=True).click()
            playwright.expect(status).to_contain_text('C 算法已载入',timeout=45000)

            panel.get_by_label('曝光（整体亮度）',exact=True).fill('0.5')
            panel.get_by_role('button',name='应用光照并复位',exact=True).click()
            playwright.expect(status).to_contain_text('光照已应用并复位',timeout=45000)
            catalog=page.request.get(endpoint+'/api/catalog').json()
            assert catalog['selected'].get('processors',[])==[]
            panel.get_by_role('button',name='单步查看',exact=True).click()
            playwright.expect(status).to_contain_text('已完成一个仿真步',timeout=10000)
            state=page.request.get(endpoint+'/api/state').json()
            pixels=base64.b64decode(state['engine']['vision']['debug']['image_rgb'])
            gray=[pixels[i] for i in range(0,len(pixels),3) if pixels[i]==pixels[i+1]==pixels[i+2]]
            assert 0<max(gray)<=127
            with page.expect_download() as download:
                panel.get_by_role('button',name='导出工作区',exact=True).click()
            path=download.value.path()
            files=json.loads(Path(path).read_text(encoding='utf-8'))
            assert any(row['path']=='code/camera.c' and row['text']==original for row in files)
            page.set_viewport_size({'width':430,'height':932})
            panel.scroll_into_view_if_needed()
            panel.screenshot(path=str(output/'liumian-mobile.png'))
            assert panel.evaluate('(el)=>el.scrollWidth<=el.clientWidth+1')
            panel.get_by_role('button',name='关闭',exact=True).click()
            playwright.expect(panel).not_to_be_visible()
            launch.click()
            playwright.expect(panel).to_be_visible()
            with page.expect_download() as reopened:
                panel.get_by_role('button',name='导出工作区',exact=True).click()
            assert json.loads(Path(reopened.value.path()).read_text(encoding='utf-8'))==files
            assert errors==[]
            assert runtime.plugin_host.disable('liumian-vision')
            playwright.expect(panel).to_have_count(0,timeout=10000)
            playwright.expect(launch).to_have_count(0)
            assert app.kernel.root.get('simulation.session').snapshot()['error']==''
        finally:browser.close()
