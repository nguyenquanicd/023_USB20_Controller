"""t_dma_mps0: a transmit job whose packets would have 0 bytes makes no AXI access.

Test ID and title: t_dma_mps0 - maximum packet size 0 and zero-length transmit descriptor (TEST-048)
Priority and rationale: P1. Before BUG-066 an armed IN endpoint with mps = 0 (the reset value) made the DMA issue ARLEN = 0xFF:
  a 256-beat read across 4 KB, about 512 KB read without FIFO credit, outside the DMA window.
Purpose: show that mps = 0 with bytes left ends the job with dma_err and no AXI read, that a transmit descriptor with len = 0 ends
  the transfer without reading its buffer, and that the DMA serves the next job normally.
Requirements and features: REQ-IF-006, REQ-IF-014, REQ-FUNC-036; section 9 descriptor ("a transmit descriptor with len = 0 ends the
  transfer"); DEC-056; features axi_master_dma, sg_dma.
DUT configuration and preconditions: build dev_utmi8_axim (PARA_USB2_SG_EN = 1).
Software flow:
  1. Bring-up of devlib with address 5; the harness window monitor (op WIN) allows AXI bursts only in 0x0000 to 0x7FFF.
  2. Arm IN endpoint 1 with mps = 0, xsize = 64 and the buffer at 0x10000 (outside the monitor window).
  3. Poll irq_raw.dma_err; tx_idle = 1; software disables endpoint 1 (the USB-side answer of an endpoint with mps = 0 is not
     specified and is not checked here).
  4. Arm IN endpoint 2 with mps = 64 and a buffer at 0x4000; the partner reads the packet.
  5. sg_mode = 1; descriptor list at 0x6000 whose first descriptor has len = 0 and a buffer at 0x20000; arm IN endpoint 3.
  6. The len 0 descriptor is a descriptor error (BUG-073, DEC-064): dma_err; tx_idle = 1; the descriptor is written back with
     done + err and epi_dma of endpoint 3 moves by 8; an IN token is answered NAK.
Stimulus: register writes, IN tokens of the partner; random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  DMZ-MPS0 | REQ-IF-006, REQ-IF-014, DEC-056 | IN endpoint 1 armed with mps = 0 and xsize = 64 | irq_raw.dma_err = 1; no AXI burst (window monitor, AXI checker); tx_idle = 1 | TB P, a_axim, a_axim_win | 400 polls | ARLEN above 15, a read at 0x10000, no dma_err or data sent
  DMZ-NEXT | REQ-IF-006 | IN endpoint 2 armed with mps = 64 after the error | the packet carries the buffer data; done | TB XD, P | 400 polls | the DMA is stuck or the data are wrong
  DMZ-SGZERO | REQ-FUNC-036, section 9, ERR-012, DEC-064 | IN endpoint 3 with a first descriptor of len = 0 | no read of the buffer; dma_err; tx_idle = 1; descriptor written back done + err; epi_dma + 8; IN answered NAK | TB P, R, MC, XH, a_axim, a_axim_win | 400 polls | a buffer read, ARLEN above 15, no dma_err or no write-back
Expected outcome: no AXI burst outside the window and no protocol error; mps = 0 and the len 0 descriptor are reported with dma_err.
Defect/fault targeted: BUG-066 (m_usb2_dma computed ARLEN = 0 - 1 for a packet of 0 rows).
Checker/oracle: the AXI checker and the window monitor of the harness, the register reads of this script.
Reproducibility: python env/scripts/regress.py full t_dma_mps0 (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dma_mps0 in sim/index.csv; BUG-066 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
s = Scn('dma_mps0', seed=seed)
MPS = 64
DMA_ERR = 1 << 16


def le32(v):
    return [(v >> (8 * i)) & 0xFF for i in range(4)]


s.emit('WD', 20000)
d, _ = dev_bringup(s, address=5)
s.emit('WIN', 0x0, 0x7FFF)                                 # harness monitor: every AXI burst must lie in 0x0000 to 0x7FFF
s.wraw('irq_raw', 0, IRQ_ALL)

# ---- step 2 and 3: maximum packet size 0
s.chk('DMZ-MPS0')
s.mw(0x10000, s.rnd(MPS))
s.w('epi_dma', 1, addr=0x10000)
s.w('epi_xfr', 1, xsize=MPS, pkt_cnt=1)
s.w('epi_ctl', 1, mps=0, type=BULK, ep_en=1, set_d0=1)
s.poll('irq_raw', tries=400, dma_err=1)
s.poll('sts', tries=400, tx_idle=1)
s.wraw('irq_raw', 0, DMA_ERR)
s.w('epi_ctl', 1, mps=0, type=BULK, ep_dis=1)              # software retires the misconfigured endpoint
s.idle_bus(600)

# ---- step 4: the next job is served
s.chk('DMZ-NEXT')
p2 = s.rnd(MPS)
arm_in(s, 2, p2, MPS, 0x4000, set_d0=1)
d.tog_in[2] = 0
d.in_(2, p2)
s.poll('epi_int', 2, tries=400, done=1)
s.r('irq_raw', dma_err=0)

# ---- step 5 and 6: zero-length transmit descriptor
s.chk('DMZ-SGZERO')
s.w('hsts', sg_mode=1)
s.idle_bus(200)
s.mw(0x20000, s.rnd(MPS))
s.mw(0x6000, le32(0x20000) + le32(0))
s.w('epi_dma', 3, addr=0x6000)
s.w('epi_xfr', 3, xsize=MPS, pkt_cnt=1)
s.w('epi_ctl', 3, mps=MPS, type=BULK, ep_en=1, set_d0=1)
s.poll('irq_raw', tries=400, dma_err=1)
s.idle_bus(600)
s.poll('sts', tries=400, tx_idle=1)
s.mc(0x6000, le32(0x20000) + le32((1 << 24) | (1 << 25)))     # written back done + err, 0 bytes (BUG-073)
s.r('epi_dma', 3, addr=0x6008)
d.in_(3, expect=NAK)
print(s.save('ops/dma_mps0_s%d.ops' % seed))
