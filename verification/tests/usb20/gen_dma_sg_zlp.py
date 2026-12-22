"""t_dma_sg_zlp: a zero-length OUT packet in scatter-gather mode consumes its descriptor.

Test ID and title: t_dma_sg_zlp - zero-length OUT packet on a scatter-gather list (TEST-054)
Priority and rationale: P2. Before BUG-072 the receive drain released a zero-length packet with no descriptor read and no
  write-back, so the descriptor list did not show the packet that ends a transfer whose length is a multiple of mps, and the list
  pointer did not move; a driver walking the list could not find the end of the transfer.
Purpose: show that in scatter-gather mode a zero-length OUT packet reads its descriptor, writes it back with done (short when the
  descriptor length is not 0, bytes not transferred = len, software bits kept) without touching the buffer, and moves the pointer by
  8 (section 9, DEC-013, DEC-063); and that a zero-length packet whose list pointer is misaligned is reported with dma_err.
Requirements and features: REQ-FUNC-036; section 9; DEC-013, DEC-063; features axi_master_dma, sg_dma.
DUT configuration and preconditions: builds dev_utmi8_axim (32-bit AXI) and dev_utmi16_axim (argument w16; 64-bit AXI);
  hsts.sg_mode = 1.
Software flow:
  1. Bring-up of devlib with address 7; hsts.sg_mode = 1.
  2. OUT endpoint 1, list 0x5200 of three descriptors (buffers 0x5900, 0x5940, 0x5980, len 64, software bits 1, 2, 3);
     xsize 192, pkt_cnt 3.
  3. OUT packets of 64, 64 and 0 bytes: the transfer ends on the zero-length packet.
  4. Descriptors 1 and 2 written back done with 0 bytes not transferred; descriptor 3 done + short with 64 bytes not transferred;
     the buffer at 0x5980 untouched; epo_dma 0x5218; no dma_err.
  5. A list of one descriptor with len 0 and a zero-length packet: written back done, not short, 0 bytes; epo_dma moved by 8.
  6. epo_dma set to a misaligned list pointer 0x5304 and a zero-length packet: dma_err, memory at 0x5300 unchanged.
Stimulus: register writes, OUT transactions of the partner with random payloads and zero-length packets.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  SZL-DATA | REQ-FUNC-036 | two full OUT packets | buffers 0x5900 and 0x5940 hold them | TB MC | after the packets | data missing
  SZL-ZLP | REQ-FUNC-036, DEC-063 | zero-length OUT packet ends the transfer | descriptor 3 done + short, notx 64, software bits 3; buffer untouched | TB MC | 1500 bus cycles | no write-back or a buffer write
  SZL-PTR | REQ-FUNC-036, section 9 | the same | epo_dma = 0x5218; done; no dma_err | TB R | one read | pointer not moved
  SZL-LEN0 | DEC-063 | zero-length packet on a descriptor of len 0 | written back done, not short, 0 bytes; epo_dma + 8 | TB MC, R | 1500 bus cycles | short set or no write-back
  SZL-BAD | ERR-020, DEC-063 | zero-length packet with a misaligned list pointer | dma_err = 1; memory unchanged | TB R, MC | 1500 bus cycles | silent drop or an access
Expected outcome: every OUT packet of a scatter-gather list, zero-length included, has its descriptor written back.
Defect/fault targeted: BUG-072 (m_usb2_dma dropped zero-length packets in scatter-gather mode).
Checker/oracle: register reads and memory compares of this script; the AXI checker of the harness.
Reproducibility: python env/scripts/regress.py full t_dma_sg_zlp (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dma_sg_zlp in sim/index.csv; BUG-072 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
s = Scn('dma_sg_zlp', seed=seed)
MPS = 64
DONE, ERRB, SHORT = 1 << 24, 1 << 25, 1 << 26


def le32(v):
    return [(v >> (8 * i)) & 0xFF for i in range(4)]


def desc(buf, length, sw=0):
    return le32(buf) + le32(length | (sw << 16))


s.emit('WD', 40000)
d, _ = dev_bringup(s, address=7)
s.w('hsts', sg_mode=1)
s.idle_bus(200)
s.wraw('irq_raw', 0, IRQ_ALL)
s.idle_bus(40)

# ---- steps 2 to 4: 64 + 64 + zero-length packet
LIST = 0x5200
bufs = [0x5900, 0x5940, 0x5980]
tbl = []
for i, b in enumerate(bufs):
    tbl += desc(b, MPS, i + 1)
s.mw(LIST, tbl)
s.mw(0x5980, [0xEE] * MPS)
s.w('epo_dma', 1, addr=LIST)
s.w('epo_xfr', 1, xsize=MPS * 3, pkt_cnt=3)
s.w('epo_ctl', 1, mps=MPS, type=BULK, ep_en=1, set_d0=1)
s.idle_bus(600)
d.tog_out[1] = 0
s.chk('SZL-DATA')
p = [s.rnd(MPS), s.rnd(MPS)]
for x in p:
    d.out(1, x)
    s.idle_bus(1200)
s.mc(0x5900, p[0])
s.mc(0x5940, p[1])
s.chk('SZL-ZLP')
d.out(1, [])
s.idle_bus(1500)
s.mc(LIST, desc(bufs[0], 0, 1)[:4] + le32(0 | (1 << 16) | DONE) +
     desc(bufs[1], 0, 2)[:4] + le32(0 | (2 << 16) | DONE) +
     desc(bufs[2], 0, 3)[:4] + le32(MPS | (3 << 16) | DONE | SHORT))
s.mc(0x5980, [0xEE] * MPS)
s.chk('SZL-PTR')
s.r('epo_dma', 1, addr=LIST + 24)
s.r('epo_int', 1, done=1)
s.r('irq_raw', dma_err=0)
s.w1c('epo_int', 1, done=1)

# ---- step 5: descriptor of len 0 and a zero-length packet
s.chk('SZL-LEN0')
LIST2 = 0x5280
s.mw(LIST2, desc(0x5A00, 0, 0x55))
s.w('epo_dma', 1, addr=LIST2)
s.w('epo_xfr', 1, xsize=MPS, pkt_cnt=1)
s.w('epo_ctl', 1, mps=MPS, type=BULK, ep_en=1)
s.idle_bus(600)
d.out(1, [])
s.idle_bus(1500)
s.mc(LIST2, desc(0x5A00, 0, 0x55)[:4] + le32((0x55 << 16) | DONE))
s.r('epo_dma', 1, addr=LIST2 + 8)
s.r('irq_raw', dma_err=0)
s.w1c('epo_int', 1, done=1)

# ---- step 6: misaligned list pointer
s.chk('SZL-BAD')
m0 = desc(0x5B00, MPS, 0x11) + desc(0x5B40, MPS, 0x22)
s.mw(0x5300, m0)
s.w('epo_dma', 1, addr=0x5304)
s.w('epo_xfr', 1, xsize=MPS, pkt_cnt=1)
s.w('epo_ctl', 1, mps=MPS, type=BULK, ep_en=1)
s.idle_bus(600)
d.out(1, [])
s.idle_bus(1500)
s.r('irq_raw', dma_err=1)
s.mc(0x5300, m0)
s.w1c('irq_raw', dma_err=1)
tag = '_w16' if W == 16 else ''
print(s.save('ops/dma_sg_zlp%s_s%d.ops' % (tag, seed)))
