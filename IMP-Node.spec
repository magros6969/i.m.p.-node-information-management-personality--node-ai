# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all

datas = [
    ('assets', 'assets'),
    ('characters', 'characters'),
    ('core_dialogue_repository', 'core_dialogue_repository'),
    ('models', 'models'),
    ('repos', 'repos'),
    ('save_slots', 'save_slots'),
    ('systems', 'systems'),
]

tmp_datas, binaries, hiddenimports = collect_all('customtkinter')
datas += tmp_datas

a = Analysis(
    ['run_imp_node.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=['pyinstaller_runtime_hook.py'],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='IMP-Node',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
)
