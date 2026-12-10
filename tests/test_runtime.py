"""Exercise the copied Liumian algorithm through real GateCar services and C workers."""
import base64
from copy import deepcopy
import importlib.util
import os
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from gatecar_plugins.assembly import Application
from gatecar_plugins.scenario_plugins import normalize_import
from threewheel.workspace_controller import compile_workspace, find_compiler

ROOT = Path(os.environ['LIUMIAN_HOST_ROOT']).resolve()
PACKAGE = Path(__file__).resolve().parents[1]


def entry():
    spec = importlib.util.spec_from_file_location('liumian_test_entry', PACKAGE/'entry.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def config(model='differential', light=None):
    return dict(schema='gatecar.application.v1',
                plugins=[str(ROOT/'examples/plugins'/('engine-steering' if model=='front_steer' else 'engine-differential')),str(PACKAGE)],
                engine='engine.steering' if model=='front_steer' else 'engine.differential',
                session={'config':{'mode':'demo'},'services':{
                    'controller':{'service':'controller.liumian','parameters':{'gain':0}},
                    'processors':[] if light is None else [{'service':'sensor.liumian-lighting','parameters':light}]}},
                run={'ticks':9})


@pytest.mark.parametrize('shape',[(60,80),(120,188)])
def test_light_changes_pixels_without_changing_sample_identity(shape):
    module=entry().lighting
    params={key:spec['default'] for key,spec in module.PARAMETERS.items()}
    packet={'schema':'gatecar.sensor.sample.v1','sensor':'camera','engine':'differential',
            'unit':'gray8','sample_id':3,'sampled_at_s':.04,'delivered_at_s':.06,'valid':True,
            'value':{'width':shape[1],'height':shape[0],'pixels':[50]*(shape[0]*shape[1]),
                     'line_valid':True,'line_error':.1,'gap_hint':False}}
    before=deepcopy(packet)
    neutral=module.CameraLighting(SimpleNamespace(parameters=params))
    assert neutral.process(deepcopy(packet),.06)==packet
    params={**params,'exposure':2}
    lit=module.CameraLighting(SimpleNamespace(parameters=params))
    result=lit.process(packet,.06)
    assert result['value']['pixels']==[100]*(shape[0]*shape[1])
    result['value']['pixels']=before['value']['pixels']
    assert result==before and packet==before
    assert lit.process(None,.08) is None


def test_copied_lighting_spot_and_band_orientation():
    render=entry().lighting.render
    image=np.zeros((5,5),dtype=np.uint8)
    spot=render(image,{'point_intensity':1,'point_radius':.5,'point_power':2})
    assert spot[2,2]==255 and spot[0,0]<spot[1,1]<spot[2,2]
    horizontal=render(image,{'line_intensity':1,'line_angle':0,'line_width':.1})
    vertical=render(image,{'line_intensity':1,'line_angle':90,'line_width':.1})
    assert np.all(horizontal[2]==255) and horizontal[0,2]<10
    assert np.all(vertical[:,2]==255) and vertical[2,0]<10
    assert image.max()==0


@pytest.mark.skipif(not find_compiler(),reason='GCC/Clang required')
def test_c_lighting_adapter_matches_copied_python_model():
    module=entry()
    params={key:spec['default'] for key,spec in module.lighting.PARAMETERS.items()}
    params.update(exposure=.6,contrast=1.2,point_intensity=.3,point_x=.2,point_y=-.3,
                  point_radius=.5,point_power=3,line_intensity=.1,line_angle=25,line_offset=.2)
    header='\n'.join('#define GATECAR_PARAM_'+key.upper()+' '+str(value) for key,value in params.items())+'\n'
    worker,_=compile_workspace(module.workspace()+[{'path':'gatecar_plugin_parameters.h','text':header}])
    try:
        worker.reset({})
        frame=np.random.default_rng(42).integers(0,256,(120,188),dtype=np.uint8)
        result=worker.step(dict(frame_new=1,camera_gray=frame.tobytes(),time_s=0,frame_time_s=0,motor_max_speed_m_s=2))
        rgb=np.frombuffer(result['vision']['image_rgb'],dtype=np.uint8).reshape(120,188,3)
        plain=(rgb[:,:,0]==rgb[:,:,1])&(rgb[:,:,1]==rgb[:,:,2])
        expected=module.lighting.render(frame,params).astype(np.uint8)
        assert plain.sum()>188*120*.9
        assert np.abs(rgb[:,:,0][plain].astype(int)-expected[plain].astype(int)).max()<=1
    finally:worker.close()


@pytest.mark.skipif(not find_compiler(),reason='GCC/Clang required')
def test_real_c_algorithm_tracks_pixels_stops_on_loss_stale_and_kill():
    worker,diagnostics=compile_workspace(entry().workspace())
    try:
        assert 'warning:' not in diagnostics
        worker.reset({})
        def step(center=65,stamp=0,**extra):
            frame=np.zeros((120,188),dtype=np.uint8)
            if center is not None:frame[:,center-12:center+13]=220
            return worker.step(dict(frame_new=1,camera_gray=frame.tobytes(),time_s=stamp,frame_time_s=stamp,
                                    motor_max_speed_m_s=2,track_width_m=.16,differential=1,**extra))
        left=step()
        assert left['enabled'] and left['yaw_rate_deg_s']>0
        assert left['vision']['center_x'][100]==65
        assert len(left['vision']['image_rgb'])==188*120*3
        right=step(125,.02)
        assert right['yaw_rate_deg_s']<0
        assert not worker.step(dict(frame_new=0,time_s=.3,motor_max_speed_m_s=2))['enabled']
        assert not step(None,.32)['enabled']
        assert not step(65,.34,kill=1)['enabled']
        worker.reset({})
        assert not worker.step(dict(frame_new=0,time_s=0,motor_max_speed_m_s=2))['enabled']
    finally:worker.close()


@pytest.mark.skipif(not find_compiler(),reason='GCC/Clang required')
@pytest.mark.parametrize('model',['differential','front_steer'])
def test_plugin_camera_controller_and_lighting_in_both_native_engines(model):
    with Application(config(model),ROOT/'examples') as app:
        result=app.run()
        assert result['tick']==9 and result['error']==''
        vision=result['engine']['vision']
        assert (vision['width'],vision['height'])==(188,120)
        assert len(base64.b64decode(vision['raw']))==188*120
        assert len(base64.b64decode(vision['debug']['image_rgb']))==188*120*3
        assert any(x>=0 for x in vision['debug']['center_x'])
        assert result['engine']['state']['speed_m_s']>0
    with Application(config(model,{'exposure':.5}),ROOT/'examples') as app:
        changed=app.run()
        assert changed['error']==''
        dark=np.frombuffer(base64.b64decode(changed['engine']['vision']['raw']),dtype=np.uint8)
        # Native white pixels are <=255; the real controller must see the processed frame.
        assert dark.max()<=127 and dark.max()>0


@pytest.mark.skipif(not find_compiler(),reason='GCC/Clang required')
def test_failed_edited_build_keeps_the_previous_controller():
    value=config();value['builtins']=['storage.memory','application.telemetry','application.commands']
    with Application(value,ROOT/'examples') as app:
        app.run();session=app.kernel.root.get('simulation.session')
        before=session.snapshot()
        commands=app.kernel.root.get('application.commands')
        with pytest.raises(Exception,match='EXPECTED_LIUMIAN_BUILD_ERROR'):
            commands.execute('load_controller',{'language':'workspace','files':[{'path':'bad.c','text':'#error EXPECTED_LIUMIAN_BUILD_ERROR\n'}]})
        after=session.snapshot()
        assert after['tick']==before['tick'] and after['engine']['vision']['raw']==before['engine']['vision']['raw']
        assert session.step()['error']==''


@pytest.mark.skipif(not find_compiler(),reason='GCC/Clang required')
@pytest.mark.parametrize('model',['differential','front_steer'])
def test_edited_workspace_lighting_runs_on_unmodified_host(model):
    value=config(model)
    value['session']['services'].pop('controller')
    value['builtins']=['storage.memory','application.telemetry','application.commands']
    with Application(value,ROOT/'examples') as app:
        commands=app.kernel.root.get('application.commands')
        files=entry().workspace()+[{'path':'gatecar_plugin_parameters.h','text':'#define GATECAR_PARAM_EXPOSURE 0.5\n'}]
        commands.execute('load_controller',{'language':'workspace','files':files})
        result=commands.execute('step')
        assert result['error']=='' and result['engine']['config']['mode']=='user_code'
        vision=result['engine']['vision']
        assert vision['debug']['image_rgb']
        rgb=np.frombuffer(base64.b64decode(vision['debug']['image_rgb']),dtype=np.uint8).reshape(-1,3)
        gray=rgb[(rgb[:,0]==rgb[:,1])&(rgb[:,1]==rgb[:,2]),0]
        assert 0<gray.max()<=127


def test_package_is_installable_and_exposes_versioned_ui():
    package=normalize_import(PACKAGE)
    assert package['plugin']['id']=='liumian-vision'
    value=config();value['session']={'config':{'mode':'demo'}};value['builtins']=['ui.host']
    with Application(value,ROOT/'examples') as app:
        catalog=app.kernel.root.get('ui.host').catalog()
        panel=next(row for row in catalog['contributions'] if row['service']=='ui.panel.liumian')
        assert panel['descriptor']['kind']=='panel'
        asset=app.kernel.root.get('ui.host').asset(panel['descriptor']['entry'])
        assert b'image_process' in asset[0] and b'load_controller' in asset[0]
