"""t_dma_sg_len0: a transmit descriptor with len 0 is reported as a descriptor error.

Test ID and title: t_dma_sg_len0 - len 0 transmit descriptor in the middle of a transfer (TEST-055)
Priority and rationale: P2. Before BUG-073 the transmit fill ended the job on a descriptor with len = 0 and nothing else happened:
  no dma_err, no endpoint event, no write-back, epi_dma and epi_xfr unchanged, and the host received NAK for ever, so a driver
  waiting for the end of the transfer hung (review PB-59).
Purpose: show that a len 0 transmit descriptor reached before the end of the transfer is handled as a descriptor error (ERR-012,
  DEC-064): its buffer is not read, it is written back with done and err, the pointer moves by 8, dma_err is set, no queue credit is
  lost, and the endpoint works again after software re-arms it.
Requirements and features: REQ-FUNC-036, REQ-IF-014; section 9; ERR-012; DEC-056, DEC-064; features axi_master_dma, sg_dma.
DUT configuration and preconditions: builds dev_utmi8_axim (32-bit AXI) and dev_utmi16_axim (argument w16; 64-bit AXI);
  hsts.sg_mode = 1; harness window monitor 0x0000-0x7FFF.
Software flow:
  1. Bring-up of devlib with address 6; sg_mode = 1; window monitor 0x0000-0x7FFF.
  2. IN endpoint 3, list 0x6000: descriptor 0 (buffer 0x6800, len 64, software bits 1), descriptor 1 (buffer 0x20000 outside the
     monitor window, len 0, software bits 0x5A); xsize 128, pkt_cnt 2.
  3. The host reads the first packet: data of 0x6800, DATA0.
  4. dma_err = 1; descriptor 0 written back done, descriptor 1 written back done + err with 0 bytes not transferred and its software
     bits; epi_dma 0x6010; tx_idle = 1; the next IN is answered NAK.
  5. Software clears dma_err, disables the endpoint and arms it again on list 0x6100 (one descriptor, buffer 0x6A00, len 64,
     xsize 64): the packet is sent with DATA1, done, epi_dma 0x6108, no dma_err.
Stimulus: register writes, IN tokens of the partner; random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  SL0-FIRST | REQ-FUNC-036 | first descriptor of len 64 | packet equal to the buffer | TB XD | one IN | data wrong
  SL0-ERR | ERR-012, DEC-064 | second descriptor of len 0 | irq_raw.dma_err = 1; no AXI access at 0x20000 | TB P, a_axim_win | 400 polls | no dma_err (silent end) or a buffer read
  SL0-WB | DEC-064, section 9 | the same | descriptor 1 word 1 = done + err + software bits, 0 bytes; epi_dma = 0x6010 | TB MC, R | one read | no write-back or pointer unchanged
  SL0-NAK | ERR-012 | IN token after the error | NAK; tx_idle = 1 | TB XH, P | one IN | data sent
  SL0-REARM | ERR-017, DEC-060 | endpoint re-armed on a good list | 64 bytes sent; done; epi_dma = 0x6108; no dma_err | TB XD, P, R | 400 polls | NAK (credit lost) or wrong data
Expected outcome: the len 0 descriptor is visible to software as a descriptor error and the endpoint recovers.
Defect/fault targeted: BUG-073 (m_usb2_dma ended a transfer on a len 0 descriptor without any status).
Checker/oracle: register reads and memory compares of this script; the AXI checker and window monitor of the harness.
Reproducibility: python env/scripts/regress.py full t_dma_sg_len0 (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dma_sg_len0 in sim/index.csv; BUG-073 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
s = Scn('dma_sg_len0', seed=seed)
MPS = 64
DONE, ERRB = 1 << 24, 1 << 25


def le32(v):
    return [(v >> (8 * i)) & 0xFF for i in range(4)]


def desc(buf, length, sw=0):
    return le32(buf) + le32(length | (sw << 16))


s.emit('WD', 40000)
d, _ = dev_bringup(s, address=6)
s.w('hsts', sg_mode=1)
s.idle_bus(200)
s.emit('WIN', 0x0, 0x7FFF)                                 # harness monitor: every AXI burst must lie in 0x0000 to 0x7FFF
s.wraw('irq_raw', 0, IRQ_ALL)
s.idle_bus(40)

# ---- steps 2 and 3: a good packet, then a len 0 descriptor
s.chk('SL0-FIRST')
p = s.rnd(MPS)
s.mw(0x6800, p)
s.mw(0x20000, s.rnd(MPS))
s.mw(0x6000, desc(0x6800, MPS, 1) + desc(0x20000, 0, 0x5A))
s.w('epi_dma', 3, addr=0x6000)
s.w('epi_xfr', 3, xsize=MPS * 2, pkt_cnt=2)
s.w('epi_ctl', 3, mps=MPS, type=BULK, ep_en=1, set_d0=1)
s.idle_bus(3000)
d.tog_in[3] = 0
d.in_(3, p)

# ---- step 4: the len 0 descriptor is a descriptor error
s.chk('SL0-ERR')
s.poll('irq_raw', tries=400, dma_err=1)
s.idle_bus(600)
s.chk('SL0-WB')
s.mc(0x6000, desc(0x6800, 0, 1)[:4] + le32((1 << 16) | DONE) + desc(0x20000, 0, 0x5A)[:4] + le32((0x5A << 16) | DONE | ERRB))
s.r('epi_dma', 3, addr=0x6010)
s.chk('SL0-NAK')
s.poll('sts', tries=400, tx_idle=1)
d.in_(3, expect=NAK)

# ---- step 5: software re-arms the endpoint on a good list
s.chk('SL0-REARM')
s.wraw('irq_raw', 0, IRQ_ALL)
s.idle_bus(40)
s.w('epi_ctl', 3, mps=MPS, type=BULK, ep_dis=1)
s.idle_bus(600)
s.wraw('epi_int', 3, 0xFFFFFFFF)
p2 = s.rnd(MPS)
s.mw(0x6A00, p2)
s.mw(0x6100, desc(0x6A00, MPS, 2))
s.w('epi_dma', 3, addr=0x6100)
s.w('epi_xfr', 3, xsize=MPS, pkt_cnt=1)
s.w('epi_ctl', 3, mps=MPS, type=BULK, ep_en=1)
s.idle_bus(3000)
d.in_(3, p2)
s.poll('epi_int', 3, tries=400, done=1)
s.r('epi_dma', 3, addr=0x6108)
s.r('irq_raw', dma_err=0)
tag = '_w16' if W == 16 else ''
print(s.save('ops/dma_sg_len0%s_s%d.ops' % (tag, seed)))
