"""t_dma_abort: transmit jobs of the device role are independent and end cleanly.

Test ID and title: t_dma_abort - abort, flush, pause and core disable of the transmit DMA, plain and scatter-gather (TEST-040)
Priority and rationale: P1. A job that blocks the others stops the IP; a job that survives an abort sends old data to the host.
Purpose: a transfer larger than its region does not delay other endpoints; ep_dis, flush and core_en end the job at any point of the
  fill; dma_en only pauses; a descriptor list of an ended job is not written any more.
Requirements and features: REQ-FUNC-042, REQ-FUNC-043, REQ-FUNC-036, REQ-FUNC-009; features dev_endpoints, dma, sg; DEC-050.
DUT configuration and preconditions: device AXI-master build with SG_EN = 1 (dev_utmi8_axim), IN regions of 64 words (endpoint 0: 16).
Software flow:
  1. Arm endpoint 1 with 1024 bytes and do not read it; endpoint 0 and endpoint 2 transfer.
  2. ep_dis, flush, arm endpoint 1 again with new data.
  3. Eight rounds with random time of the abort and random number of packets read before it.
  4. Flush without ep_dis: NAK afterwards. dma_en = 0 and 1 in the middle of a transfer.
  5. Scatter-gather: abort a list of eight descriptors, run a new list.
  6. core_en = 0 during a transfer, enable and reset the bus again, run a new transfer.
Stimulus: IN tokens of the partner; random payloads and abort times (seeded).
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  DABT-EP0 | REQ-FUNC-043 | endpoint 0 armed while endpoint 1 waits for room | endpoint 0 sends its data | TB XD, P | 400 polls | NAK
  DABT-OTHER | REQ-FUNC-043 | endpoint 2 armed while endpoint 1 waits for room | endpoint 2 sends its data | TB XD, P | 400 polls | NAK
  DABT-AGAIN | REQ-FUNC-042 | ep_dis, flush, endpoint 1 armed with new data | only the new data on the bus | TB XD, P | 400 polls | old bytes
  DABT-RACE | REQ-FUNC-042 | abort at a random time of the fill | new data complete and correct in every round | TB XD, P | 400 polls | old bytes, NAK or no done
  DABT-FLUSH | REQ-FUNC-042 | flush of the region of an enabled endpoint | NAK, then a new transfer is correct | TB XH, XD | 400 CLK-PHY | the job refills the region
  DABT-PAUSE | REQ-FUNC-042 | dma_en = 0 during a transfer, then 1 | queued packets go out, NAK, then the rest of the same buffer | TB XD, XH | 400 CLK-PHY | the job is lost or data skipped
  DABT-SG | REQ-FUNC-042, REQ-FUNC-036 | abort of a descriptor list, new list | new data; new descriptors written back; pointer of the new list | TB XD, MC, R | 400 polls | old pointer written, old data
  DABT-CORE | REQ-FUNC-042 | core_en = 0 during a transfer, new bus reset | tx_idle = 1 and a new transfer is correct | TB R, XD | 400 polls | old job resumes
Expected outcome: USB data as programmed after every abort.
Defect/fault targeted: single blocking job (BUG-054, BUG-055), job not cancelled (BUG-056), late rows after a flush (BUG-059).
Checker/oracle: payloads of this generator; harness operations; descriptor layout of section 9.
Reproducibility: python env/scripts/regress.py full t_dma_abort (seeds 1 2 3 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dma_abort in sim/index.csv; docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
s = Scn('dma_abort', seed=seed)
R = s.rng
MPS = 64
s.emit('WD', 40000)
d, _ = dev_bringup(s, address=5)


def in_xfer(ep, data):
    """The host takes the whole transfer and the endpoint reports done."""
    d.tog_in[ep] = 0
    for k in range(0, len(data), MPS):
        d.in_(ep, data[k:k + MPS])
        s.idle_bus(300)
    s.poll('epi_int', ep, tries=400, done=1)
    s.wraw('epi_int', ep, 0x3FF)


def abort(ep):
    s.w('epi_ctl', ep, mps=MPS, type=BULK, ep_dis=1)
    s.poll('epi_ctl', ep, tries=400, active=0, ep_dis=0)
    s.w('fifo_ctl', tx_sel=ep)
    s.w('fifo_ctl', tx_sel=ep, fl_tx=1)
    s.poll('fifo_ctl', fl_tx=0)
    s.wraw('epi_int', ep, 0x3FF)


def send_new(ep, n, addr):
    new = s.rnd(n * MPS)
    arm_in(s, ep, new, MPS, addr, wait=900, set_d0=1)
    in_xfer(ep, new)


long = s.rnd(1024)
arm_in(s, 1, long, MPS, 0x10000, wait=900, set_d0=1)
s.chk('DABT-EP0')
send_new(0, 1, 0x18000)
s.chk('DABT-OTHER')
send_new(2, 3, 0x20000)
s.chk('DABT-AGAIN')
abort(1)
send_new(1, 4, 0x30000)

s.chk('DABT-RACE')
for i in range(8):
    long = s.rnd(1024)
    taken = R.randrange(0, 3)
    arm_in(s, 1, long, MPS, 0x10000, wait=900 if taken else R.randrange(1, 400), set_d0=1)
    d.tog_in[1] = 0
    for k in range(taken):
        d.in_(1, long[k * MPS:(k + 1) * MPS])
        s.idle_bus(R.randrange(1, 60))
    abort(1)
    send_new(1, R.randrange(1, 5), 0x30000 + 0x400 * i)
    if i & 1:
        send_new(2, 1, 0x20000)

s.chk('DABT-FLUSH')
long = s.rnd(1024)
arm_in(s, 1, long, MPS, 0x10000, wait=900, set_d0=1)
s.w('fifo_ctl', tx_sel=1)
s.w('fifo_ctl', tx_sel=1, fl_tx=1)
s.poll('fifo_ctl', fl_tx=0)
s.idle_bus(900)
d.in_(1, expect=NAK)
abort(1)
send_new(1, 2, 0x38000)

s.chk('DABT-PAUSE')
long = s.rnd(8 * MPS)
arm_in(s, 1, long, MPS, 0x10000, wait=900, set_d0=1)
s.w('ctrl', core_en=1, dma_en=0, ahb_err_stop=1)
d.tog_in[1] = 0
for k in range(4):                                       # the region holds four packets
    d.in_(1, long[k * MPS:(k + 1) * MPS])
    s.idle_bus(300)
s.idle_bus(900)
d.in_(1, expect=NAK)
s.w('ctrl', core_en=1, dma_en=1, ahb_err_stop=1)
s.idle_bus(900)
for k in range(4, 8):
    d.in_(1, long[k * MPS:(k + 1) * MPS])
    s.idle_bus(300)
s.poll('epi_int', 1, tries=400, done=1)
s.wraw('epi_int', 1, 0x3FF)

s.chk('DABT-SG')
DONE = 1 << 24


def le32(v):
    return [(v >> (8 * i)) & 0xFF for i in range(4)]


def sg_arm(lst, bufs):
    tbl, data = [], []
    for i, b in enumerate(bufs):
        p = s.rnd(MPS)
        s.mw(b, p)
        data.append(p)
        tbl += le32(b) + le32(MPS | ((1 if i == len(bufs) - 1 else 0) << 16))
    s.mw(lst, tbl)
    s.w('epi_dma', 1, addr=lst)
    s.w('epi_xfr', 1, xsize=MPS * len(bufs), pkt_cnt=len(bufs))
    s.w('epi_ctl', 1, mps=MPS, type=BULK, ep_en=1, set_d0=1)
    s.idle_bus(2000)
    d.tog_in[1] = 0
    return data


s.w('hsts', sg_mode=1)
s.idle_bus(200)
old = sg_arm(0x8000, [0x40000 + 0x100 * i for i in range(8)])
d.in_(1, old[0])
s.idle_bus(300)
abort(1)
bufs = [0x50000, 0x50100]
new = sg_arm(0x8100, bufs)
for p in new:
    d.in_(1, p)
    s.idle_bus(1500)
s.poll('epi_int', 1, tries=400, done=1)
s.poll('sts', tries=400, tx_idle=1)
s.mc(0x8100, le32(bufs[0]) + le32(DONE) + le32(bufs[1]) + le32((1 << 16) | DONE))
s.r('epi_dma', 1, addr=0x8100 + 16)
s.wraw('epi_int', 1, 0x3FF)
s.w('hsts', sg_mode=0)
s.idle_bus(200)

s.chk('DABT-CORE')
long = s.rnd(1024)
arm_in(s, 1, long, MPS, 0x10000, wait=900, set_d0=1)
s.w('ctrl', core_en=0, dma_en=1, ahb_err_stop=1)
s.idle_bus(600)
s.poll('sts', tries=400, tx_idle=1)
s.emit('SG', 0, 0)                                      # the partner stops its SOF packets
s.linestate(1)
s.w('dctrl', dev_addr=0, soft_conn=0)
s.idle_bus(600)
s.w('ctrl', core_en=1, dma_en=1, ahb_err_stop=1)
s.wp(0, mode(1, 0, 1), MODE_MASK, 2000)
s.w('dctrl', dev_addr=0, soft_conn=1)
s.idle_bus(400)
dev_bus_reset(s)
s.emit('FLUSH')
s.emit('SG', 1, 300)
s.w('dctrl', dev_addr=5, soft_conn=1)
s.idle_bus(400)
d.addr = 5
send_new(1, 3, 0x30000)
print(s.save('ops/dma_abort_s%d.ops' % seed))
