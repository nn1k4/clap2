import sys, pickle
sys.argv = ['x', '--n', '260']
sys.path.insert(0, 'baza')
import analiz_130_dop as M
class Stop(Exception): pass
def fake(T, D, OP, H, R, bez_fl=False, DV=None, k_ot=3, k_do=6):
    pickle.dump({'T': T, 'D': D, 'OP': OP, 'H': H, 'R': R, 'DV': DV, 'bez_fl': bez_fl}, open('cap.pkl', 'wb'))
    raise Stop()
M.ostrova = fake
try:
    M.main()
except Stop:
    print('captured')
