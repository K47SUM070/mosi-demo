from pathlib import Path
import sys
root = Path(SPECPATH)
analysis = Analysis([str(root / 'run_demo_v2.py')], pathex=[str(root)],
                    datas=[(str(root / 'ui3/assets' / name), 'ui3/assets') for name in
                           ('k47sum070.png','mini_pau_master.png','mini_pau_portrait.png',
                            'mosi_symbol_16.png','mosi_symbol_32.png','mosi_symbol_48.png',
                            'mosi_symbol_64.png','mosi_symbol_128.png','mosi_symbol_256.png')] +
                          [(str(root / 'edition.json'), '.')])
archive = PYZ(analysis.pure)
exe = EXE(archive, analysis.scripts, analysis.binaries, analysis.datas, [],
          name='k47sum070', console=False, upx=False,
          icon=str(root / 'ui3/assets/k47sum070.ico') if sys.platform == 'win32' else None)