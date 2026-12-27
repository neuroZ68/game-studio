"""Makes portrait.png and eyes.png of the ferry captain with one command:   python make.py          (small and quick: python make.py quick)
Needs: Blender 4.4+ (variable BLENDER, or `blender` on the path) and a graphics card; Python with numpy, scipy, pillow; scan.npz and dl/ in the folder
REAL_HOME (or beside this file); from dl/ it uses st_fagans_interior_2k.hdr, caban, wood_table_worn, painted_plaster_wall (each _diff _rough _nor _disp .jpg; Poly Haven, CC0). Everything lands in REAL_HOME/out. About 5 to 8 minutes. To get another person change captain.py, not this file."""
import os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); W = os.path.abspath(os.environ.get('REAL_HOME', H)); env = dict(os.environ, REAL_HOME=W); B = os.environ.get('BLENDER', 'blender'); quick = 'quick' in sys.argv
for need in ('scan.npz', 'dl'):
    if not os.path.exists(os.path.join(W, need)): sys.exit(f'{need} is missing in {W}: set REAL_HOME to the folder that holds scan.npz and dl/ (how to make them: top of real.py)')
run = lambda *c: subprocess.run(c, check=True, env=env)
run(sys.executable, os.path.join(H, 'maps.py'))
for shot in ('portrait', 'eyes'):                               # one at a time: less memory, and a stop costs only one picture
    out = os.path.join(W, 'out', ('q_' if quick else 'raw_') + shot + '.png')
    if os.path.exists(out): os.remove(out)
    run(B, '-b', '--python', os.path.join(H, 'captain.py'), '--', 'quick' if quick else 'full', shot)
    if not os.path.exists(out): sys.exit(f'Blender made no {shot}: read its messages above')
if not quick: run(sys.executable, os.path.join(H, 'lens.py'))
