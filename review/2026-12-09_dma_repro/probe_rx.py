import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'verification', 'tests', 'usb20'))
from usb2lib import *
from devlib import *
var = sys.argv[1]
s = Scn('probe_rxdone_%s' % var, seed=1)
s.emit('WD', 20000)
d, _ = dev_bringup(s, address=5)
po = s.rnd(512)
arm_out(s, 1, 512, 1, 512, 0x40000, set_d0=1)
d.tog_out[1] = 0
d.out(1, po)
s.poll('epo_int', 1, tries=400, done=1)
if var == 'wait':
    s.idle_bus(600)
elif var == 'idle':                    # fixed RTL: software waits for the receive path to be empty
    s.poll('sts', tries=400, rx_idle=1)
s.mc(0x40000, po)                      # software reads the buffer when it sees done
print(s.save('ops/rxdone_%s.ops' % var))
