from pathlib import Path
root = Path(SPECPATH)
analysis = Analysis([str(root / 'run_demo_v2.py')], pathex=[str(root)],
                    datas=[(str(root / 'ui3/assets' / name), 'ui3/assets') for name in
                           ('mini_pau_master.png','mini_pau_portrait.png',
                            'mosi_symbol_16.png','mosi_symbol_32.png','mosi_symbol_48.png',
                            'mosi_symbol_64.png','mosi_symbol_128.png','mosi_symbol_256.png')] +
                          [(str(root / 'edition.json'), '.')])
archive = PYZ(analysis.pure)
exe = EXE(archive, analysis.scripts, analysis.binaries, analysis.datas, [],
          name='MOSI-DEMO', console=False, upx=False)