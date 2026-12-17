"""t_dma_cfg_live: u2_dma_cfg written while an AXI address waits for READY.

Test ID and title: t_dma_cfg_live - AXI address attributes stable until the handshake (TEST-049)
Priority and rationale: P2. Before BUG-067 AxLEN, AxCACHE and AxPROT followed the register at once, so a write of u2_dma_cfg while
  the subordinate held READY low changed the address phase in flight: an AXI protocol error, and a hang with an interconnect that
  samples before the handshake.
Purpose: show that writes of u2_dma_cfg during a held AWREADY and a held ARREADY do not change the pending address phase, that the
  data still move correctly, and that the new values apply to the next burst.
Requirements and features: REQ-IF-006 (AXI3 text REF-010: address and control stable while VALID waits for READY); DEC-057;
  feature axi_master_dma.
DUT configuration and preconditions: builds dev_utmi8_axim and dev_utmi16_axim (argument w16, 64-bit AXI).
Software flow:
  1. Bring-up of devlib with address 5 (burst_len 16).
  2. AWREADY held low (op AXH) for 4000 CLK-BUS cycles; a 64-byte OUT packet (16 beats); while rx_idle = 0, u2_dma_cfg is written
     three times with other burst_len, axi_cache and axi_prot values; the data reach memory after the hold.
  3. The same with ARREADY held low and a 64-byte IN transfer; the partner reads the data after the hold.
  4. burst_len 4 is left in place; a 64-byte OUT packet is stored with bursts of 4 beats.
Stimulus: op AXH of the harness; register writes; OUT and IN transactions; random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  DCL-AW | REQ-IF-006, DEC-057 | u2_dma_cfg written while AWVALID waits | AWLEN, AWCACHE, AWPROT unchanged until AWREADY; memory holds the packet | TB a_axim, R, P, MC | 4000 bus cycles of hold, then 400 polls | an attribute changes before the handshake or data wrong
  DCL-AR | REQ-IF-006, DEC-057 | u2_dma_cfg written while ARVALID waits | ARLEN, ARCACHE, ARPROT unchanged until ARREADY; the partner reads the buffer | TB a_axim, R, XD, P | 4000 bus cycles of hold, then 400 polls | an attribute changes before the handshake or data wrong
  DCL-NEXT | REQ-IF-006 | burst_len 4 after the writes | the next packet is stored correctly | TB MC, P | 400 polls | the new value is lost or data wrong
Expected outcome: no AXI stability error; the data of every transfer are correct.
Defect/fault targeted: BUG-067 (AXI address attributes taken combinationally from the live u2_dma_cfg).
Checker/oracle: the AXI stability checker (a_axim) and the memory model of the harness; the payloads of this script.
Reproducibility: python env/scripts/regress.py full t_dma_cfg_live (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dma_cfg_live in sim/index.csv; BUG-067 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
s = Scn('dma_cfg_live', seed=seed)
MPS = 64
HOLD = 4000
CFGS = ((4, 0x3, 0x2), (8, 0xF, 0x7), (1, 0x0, 0x0))


def live_writes():
    for bl, ca, pr in CFGS:
        s.w('dma_cfg', burst_len=bl, axi_cache=ca, axi_prot=pr, req_thr=0x10)
        s.idle_bus(20)


s.emit('WD', 20000)
d, _ = dev_bringup(s, address=5)

# ---- write address held
s.chk('DCL-AW')
arm_out(s, 1, MPS, 1, MPS, 0x40000, set_d0=1)
d.tog_out[1] = 0
p1 = s.rnd(MPS)
s.emit('AXH', 0, HOLD)
d.out(1, p1)
s.idle_bus(100)
s.r('sts', rx_idle=0)                                     # the packet waits at the address phase
live_writes()
s.idle_bus(HOLD)
s.poll('sts', tries=400, rx_idle=1)
s.mc(0x40000, p1)
s.poll('epo_int', 1, tries=400, done=1)

# ---- read address held
s.chk('DCL-AR')
s.w('dma_cfg', burst_len=16, req_thr=0x10)
p2 = s.rnd(MPS)
s.mw(0x10000, p2)
s.emit('AXH', 1, HOLD)
s.w('epi_dma', 2, addr=0x10000)
s.w('epi_xfr', 2, xsize=MPS, pkt_cnt=1)
s.w('epi_ctl', 2, mps=MPS, type=BULK, ep_en=1, set_d0=1)
d.tog_in[2] = 0
s.idle_bus(100)
s.r('sts', tx_idle=0)                                     # the read waits at the address phase
live_writes()
s.idle_bus(HOLD)
s.poll('sts', tries=400, tx_idle=1)
d.in_(2, p2)
s.poll('epi_int', 2, tries=400, done=1)

# ---- the last written value applies to the next packet
s.chk('DCL-NEXT')
s.w('dma_cfg', burst_len=4, req_thr=0x10)
s.w1c('epo_int', 1, done=1)
arm_out(s, 1, MPS, 1, MPS, 0x41000, set_d0=1)
d.tog_out[1] = 0
p3 = s.rnd(MPS)
d.out(1, p3)
s.poll('sts', tries=400, rx_idle=1)
s.mc(0x41000, p3)
s.poll('epo_int', 1, tries=400, done=1)
tag = '_w16' if W == 16 else ''
print(s.save('ops/dma_cfg_live%s_s%d.ops' % (tag, seed)))
