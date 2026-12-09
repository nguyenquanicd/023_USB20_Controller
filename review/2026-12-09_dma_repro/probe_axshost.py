"""AXI slave windows in host role: does the request of a write window of a host region follow that region? argv: ctrl|bug"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'verification', 'tests', 'usb20'))
from usb2lib import *

var = sys.argv[1]
s = Scn('probe_axshost_%s' % var, seed=1)
s.w('fifo_rx', start=0, size=0x100)
s.w('fifo_hnp', start=0x100, size=0x100)
s.w('epi_buf', 1, start=0x200, size=0x40)
s.w('fifo_hpt', start=0x200, size=0)              # the reset size is 0x100: the periodic region gets no room here
s.w('dma_cfg', burst_len=16, req_thr=32)
s.w('ctrl', core_en=1, dma_en=1)
s.w('hsts', win_en=1)
s.w('dma_map', 0, region=1 if var == 'ctrl' else 31, dir_in=1, ch_en=1)
s.idle_bus(200)
s.emit('DR', 0, 1 if var == 'ctrl' else 0, 2000)   # region 31 has no size: no request
print(s.save('ops/axshost_%s.ops' % var))
