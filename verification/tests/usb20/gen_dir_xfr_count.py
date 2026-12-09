"""t_dir_xfr_count: remaining size and packet count of large transfers on every endpoint and every host channel.

Test ID and title: t_dir_xfr_count - wide transfer sizes and packet counts are counted down and reported on all 15 device endpoints or
  all 16 host channels
Priority and rationale: P1. Traffic tests use transfers of a few packets, so the upper bits of xsize (19 bits) and pkt_cnt (10 bits) and
  their path back to software never change; a lost or swapped bit of that path would pass every other test.
Purpose: show that software reads back exactly the remainder that hardware must report after one packet of a large transfer, per instance.
Requirements and features: REQ-FUNC-004, REQ-REG-002, REQ-IF-008; features dev_endpoints, host_channels, dma.
DUT configuration and preconditions: argument ep (build dev_utmi8_axim_epmax, NUM_EP 15) or hc (build host_utmi8_axim_hcmax_ts16,
  NUM_HC 16); plusarg +mem_alias.
Software flow:
  1. Bring-up of devlib or hostlib.
  2. Device, per endpoint and per pattern of (xsize, pkt_cnt): OUT with short_end and one short packet; IN with xsize of one packet and
     the wide packet count; last an OUT and an IN transfer of exactly one packet that leave 0. The IN xsize bits above one packet are
     not exercised: ending such a transfer needs the abort that fails today (BUG-054, test t_dir_abort_tx).
  3. Host, per channel and per pattern: IN with short_end and one short packet; last a transfer of exactly one packet that leaves 0.
Stimulus: three bit patterns for the size and count (all ones, 0x2AAAA/0x155, 0x55555/0x2AA), random payloads and short lengths.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  DXC-OUT | REQ-FUNC-004 | short OUT packet of a large transfer | done flag; xsize = programmed - received, pkt_cnt = programmed - 1 | TB XH, P, R | 400 polls | another remainder
  DXC-OUTMEM | REQ-FUNC-004 | same | the payload at the programmed address | TB MC | 600 CLK-BUS | lost or changed data
  DXC-IN | REQ-FUNC-004 | IN packet of one packet length with a large packet count | memory data on the bus, done flag; xsize 0, pkt_cnt = programmed - 1 | TB XD, P, R | 400 polls | wrong data or remainder
  DXC-KEEP | REQ-REG-002 | traffic on endpoint or channel n | the remainder of instance n-1 is unchanged (0 after its last transfer) | TB R | one APB read | instances alias
  DXC-ZERO | REQ-FUNC-004 | transfer of exactly one packet | xsize 0 and pkt_cnt 0 | TB P, R | 400 polls | a bit stays set
  DXC-HIN | REQ-FUNC-004 | host IN channel, short packet of a large transfer | done flag; xsize = programmed - received, pkt_cnt = programmed - 1, pid DATA1 | TB XT, XH, P, R | 900 polls | another remainder or pid
  DXC-HMEM | REQ-FUNC-004 | same | the payload at the programmed address, channel disabled | TB MC, R | 600 CLK-BUS | lost data, channel stays enabled
Expected outcome: the remainders follow the register descriptions of spec/csr/regs_usb2.json ("number of bytes still to move",
  "number of packets still to move", short_end "xsize then holds the bytes not received").
Defect/fault targeted: truncated or swapped bit of the counters or of their crossing to software, update of the wrong instance.
Checker/oracle: values computed by this generator from the programmed numbers and the packet length; harness operations.
Reproducibility: python env/scripts/regress.py full t_dir_xfr_count (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dir_xfr_count in sim/index.csv.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *
import hostlib

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
role = sys.argv[2] if len(sys.argv) > 2 else 'ep'
s = Scn('dir_xfr_count_%s' % role, seed=seed)
MPS = 64
PATTERNS = ((0x7FFFF, 0x3FF), (0x2AAAA, 0x155), (0x55555, 0x2AA))
UPPER = (0xFFF, 0x000, 0xAAA, 0x555, 0xCCC, 0x333, 0xF0F, 0x0F0, 0x800, 0x7FF, 0x001, 0xFFE, 0x5A5, 0xA5A, 0x123, 0xEDC, 0x996)


def window(inst):
    hi = UPPER[inst] << 20
    s.emit('WIN', hi, hi | 0xFFFFF)
    return hi


if role == 'ep':
    ADDR = s.rng.randrange(1, 128)
    s.emit('WD', 120000)
    regions = [(0, 16)] + [(e, 32) for e in range(1, 16)]
    d, _ = dev_bringup(s, address=ADDR, rx_size=0x100, ep_regions=regions)
    ALL = 0x3FF
    for e in range(1, 16):
        hi = window(e)
        for xsize, pkts in PATTERNS:
            n = s.rng.randrange(1, MPS)
            po = s.rnd(n)
            arm_out(s, e, xsize, pkts, MPS, hi | 0x02000 | (e << 8), set_d0=1, short_end=1)
            d.tog_out[e] = 0
            s.chk('DXC-OUT')
            d.out(e, po)
            s.poll('epo_int', e, tries=400, done=1)
            s.r('epo_xfr', e, xsize=xsize - n, pkt_cnt=pkts - 1)
            s.chk('DXC-OUTMEM')
            s.idle_bus(600)
            s.mc(0x02000 | (e << 8), po)
            if e > 1:
                s.chk('DXC-KEEP')
                s.r('epo_xfr', e - 1, xsize=0, pkt_cnt=0)
            s.wraw('epo_int', e, ALL)
            # IN: only the packet count is wide. An IN transfer whose xsize is larger than the data sent cannot be ended by
            # software at present (BUG-054, t_dir_abort_tx), so xsize is one packet and the upper IN xsize bits are not exercised.
            pi = s.rnd(MPS)
            arm_in(s, e, pi, MPS, hi | 0x08000 | (e << 8), pkts=pkts, wait=900, set_d0=1)
            d.tog_in[e] = 0
            s.chk('DXC-IN')
            d.in_(e, pi)
            s.poll('epi_int', e, tries=400, done=1)
            s.r('epi_xfr', e, xsize=0, pkt_cnt=pkts - 1)
            s.wraw('epi_int', e, ALL)
            s.wraw('irq_raw', 0, IRQ_ALL)
            s.idle_bus(100)
        # exactly one packet in each direction: both counters must return to 0
        po = s.rnd(MPS)
        arm_out(s, e, MPS, 1, MPS, hi | 0x02000 | (e << 8), set_d0=1)
        d.tog_out[e] = 0
        s.chk('DXC-ZERO')
        d.out(e, po)
        s.poll('epo_int', e, tries=400, done=1)
        s.r('epo_xfr', e, xsize=0, pkt_cnt=0)
        s.wraw('epo_int', e, ALL)
        pi = s.rnd(MPS)
        arm_in(s, e, pi, MPS, hi | 0x08000 | (e << 8), wait=900, set_d0=1)
        d.tog_in[e] = 0
        d.in_(e, pi)
        s.poll('epi_int', e, tries=400, done=1)
        s.r('epi_xfr', e, xsize=0, pkt_cnt=0)
        s.wraw('epi_int', e, ALL)
        s.wraw('irq_raw', 0, IRQ_ALL)
        s.idle_bus(100)
else:
    s.emit('WD', 160000)
    hostlib.host_bringup(s)
    ALL = 0x1FFF

    def clear(ch):
        s.wraw('hc_int', ch, ALL)
        s.wraw('irq_raw', 0, IRQ_ALL)
        s.idle_bus(20)

    for ch in range(16):
        dev = (ch * 17 + 5) & 0x7F
        ep = ch
        p = hostlib.DevPartner(s, dev)
        s.wraw('hc_ien', ch, ALL)
        hi = window(ch)
        for xsize, pkts in PATTERNS:
            n = s.rng.randrange(1, MPS)
            pi = s.rnd(n)
            hostlib.hc_program(s, ch, dev, ep, 1, BULK, MPS, xsize, pkts, hi | 0x01000 | (ch << 8), pid=0, short_end=1)
            s.chk('DXC-HIN')
            p.in_(ep, DATA0, pi)
            s.poll('hc_int', ch, tries=900, done=1)
            s.r('hc_xfer', ch, xsize=xsize - n, pkt_cnt=pkts - 1, pid=1)
            s.chk('DXC-HMEM')
            s.idle_bus(600)
            s.mc(0x01000 | (ch << 8), pi)
            s.r('hc_ctrl', ch, ch_en=0)
            if ch > 0:
                s.chk('DXC-KEEP')
                s.r('hc_xfer', ch - 1, xsize=0, pkt_cnt=0)
            clear(ch)
        pz = s.rnd(MPS)
        hostlib.hc_program(s, ch, dev, ep, 1, BULK, MPS, MPS, 1, hi | 0x01000 | (ch << 8), pid=0, short_end=0)
        s.chk('DXC-ZERO')
        p.in_(ep, DATA0, pz)
        s.poll('hc_int', ch, tries=900, done=1)
        s.r('hc_xfer', ch, xsize=0, pkt_cnt=0)
        clear(ch)
print(s.save('ops/dir_xfr_count_%s_s%d.ops' % (role, seed)))
