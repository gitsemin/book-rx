import sys, os, importlib
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from lib import *
import designs_a
importlib.reload(designs_a)
ALL = dict(designs_a.ALL_A)
try:
    import designs_b
    ALL.update(designs_b.ALL_B)
except ImportError:
    pass

try:
    import designs_c
    ALL.update(designs_c.ALL_C)
except ImportError:
    pass

try:
    import designs_d
    ALL.update(designs_d.ALL_D)
except ImportError:
    pass

try:
    import designs_e
    ALL.update(designs_e.ALL_E)
except ImportError:
    pass

try:
    import designs_f
    ALL.update(designs_f.ALL_F)
except ImportError:
    pass

try:
    import designs_g
    ALL.update(designs_g.ALL_G)
except ImportError:
    pass

if __name__ == '__main__':
    cover, photo = load_assets()
    c = dict(CONTENT, cover=cover, photo=photo)
    sel = sys.argv[1:] or list(ALL)
    for k in sel:
        try:
            ALL[k](c).save(os.path.join(here, k + '.png'))
            print('ok', k)
        except Exception as e:
            import traceback; traceback.print_exc(); print('FAIL', k, e)
