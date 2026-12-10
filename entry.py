"""Liumian algorithms and lighting, exposed through GateCar's existing V2 APIs."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(__name__ + '_lighting', ROOT / 'lighting.py')
lighting = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lighting)

CONTROL_PARAMETERS = {
    'speed_m_s': {'type': 'number', 'min': 0, 'max': 1, 'default': .25},
    'gain': {'type': 'number', 'min': 0, 'max': 5, 'default': 1},
    'use_perspective': {'type': 'integer', 'min': 0, 'max': 1, 'default': 0},
    'preview_binary': {'type': 'integer', 'min': 0, 'max': 1, 'default': 0},
}


def workspace():
    paths = [*sorted(ROOT.glob('*.c')), *sorted(ROOT.glob('*.h')), *sorted((ROOT/'code').rglob('*'))]
    return [{'path': path.relative_to(ROOT).as_posix(), 'text': path.read_text(encoding='utf-8-sig')}
            for path in paths if path.is_file() and path.suffix in ('.c', '.h')]


def setup(ctx):
    files = workspace()
    ctx.provide('controller.liumian', {
        'schema': 'gatecar.controller.v1', 'name': '流眄 · 大津法与扫线（C）',
        'language': 'workspace', 'requires': {'engines': ['differential', 'front_steer']},
        'parameters': {**CONTROL_PARAMETERS, **lighting.PARAMETERS}, 'files': files,
    })
    ctx.provide('sensor.liumian-lighting', {
        'schema': 'gatecar.sensor.processor.v1', 'name': '流眄 · 曝光、光斑与反光',
        'sensor': 'camera', 'parameters': lighting.PARAMETERS, 'create': lighting.CameraLighting,
    })
    bootstrap = ('const TEMPLATE = ' + json.dumps(files, ensure_ascii=False) + ';\n'
                 + 'const LIGHT_FIELDS = ' + json.dumps(lighting.PARAM_SPECS, ensure_ascii=False) + ';\n'
                 + 'const CONTROL_FIELDS = ' + json.dumps(CONTROL_PARAMETERS) + ';\n')
    assets = {'panel.js': {'body': bootstrap + (ROOT/'panel.js').read_text(encoding='utf-8'),
                           'mime': 'text/javascript'},
              'vendor/codemirror.js': {'body': (ROOT/'vendor/codemirror.js').read_text(encoding='utf-8'),
                                        'mime': 'text/javascript'}}
    ctx.provide('ui.panel.liumian', {
        'schema': 'gatecar.ui.v1', 'kind': 'panel', 'title': '流眄视觉开发套件',
        'slot': 'panels', 'order': 80, 'entry': 'panel.js',
        'assets': assets,
    })
