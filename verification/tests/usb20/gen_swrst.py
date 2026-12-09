"""t_swrst: software reset after, and in the middle of, data traffic.

Test ID and title: t_swrst (TEST-045) - u2_ctrl.swrst empties both sides of the data path and the following transfers are correct
Priority and rationale: P1. swrst is the error recovery step S18; without a reset of both clock domains of the bus port every later IN
  transfer sends wrong data (BUG-063), without any error flag.
Purpose: show that after completed traffic, with transmit data queued, with a received packet on its way to memory (AXI4 master) and
  with a write burst held on a full region (AXI4 slave), swrst finishes, no AXI burst is broken and the next transfers are correct.
Requirements and features: REQ-RESET-001; REQ-FUNC-004, 042; REQ-IF-007, 009; REQ-ERR-001; DEC-053. Features axi_master, axi_slave,
  fifo_mgr, soft_reset.
DUT configuration and preconditions: build dev_utmi8_axim (argument none) or dev_utmi8_axis (argument axis); high-speed device at
  address 5.
Software flow (step S18 of section 11.2, then the sequence restarts):
  1. Soft disconnect; u2_ctrl.core_en = 0; u2_ctrl.swrst = 1; poll until 0.
  2. core_en = 1, soft connect, bus reset, set the address, arm the endpoints again.
Stimulus: one to five IN and OUT transfers before each reset; four IN packets left queued; an OUT packet of 512 bytes with 90 % memory
  back pressure and the reset written at once (AXI4 master); a held fifth write burst on a region of four packets and an unread OUT
  packet (AXI4 slave).
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  SWR-TRAFFIC | REQ-FUNC-004 | transfers before the reset | correct data, toggles and handshakes | TB XD, XH, MC, AR | 400 CLK-PHY | wrong data
  SWR-DONE | REQ-RESET-001 | swrst = 1 | swrst reads 0 and sts.rstbusy 0 | TB P, R | 400 polls | the reset does not finish
  SWR-AFTER | DEC-053 | transfers after the reset | the new data only, in order | TB XD, XH, MC, AR | 400 CLK-PHY | old or shifted bytes
  SWR-QUEUED | REQ-FUNC-042 | reset with four packets queued | the next IN returns the new data | TB XD | 400 CLK-PHY | a queued byte appears
  SWR-DRAIN | DEC-053 | reset while the DMA writes a received packet | the packet is complete in memory and the reset finishes | TB MC, P | 400 polls | partial packet or hang
  SWR-HELD | DEC-053, AMBA AXI4 A3.4 | reset while a write burst is held | the burst completes with SLVERR, the reset finishes | TB AWS, AWJ, P | 20000 bus cycles | the burst or the reset hangs
  SWR-UNREAD | DEC-053 | reset with an unread OUT packet | no read request afterwards | TB DR | 200 bus cycles | a request for the dropped packet
  SWR-CLEAN | REQ-ERR-001 | end of the test | irq_raw fifo_ovf, fifo_udf, dma_err all 0 | TB R | end | an error flag set
Shared checkpoints also reached: DBU-VER, DBR-CHIRP, DBR-HS, DBU-ENUM.
Expected outcome: every transfer after a reset carries exactly the bytes of that transfer.
Defect/fault targeted: bus port crossing reset on one side only (BUG-063); reset in the middle of a burst.
Checker/oracle: bytes written by the script itself, harness AXI memory or AXI master, USB monitor.
Reproducibility: cd tests/usb20; python gen_swrst.py SEED [axis]; from verification:
  python env/scripts/regress.py full t_swrst
Waveform: none (not in the R-283 list).
Evidence: runs of t_swrst in sim/index.csv; review row in docs/testcase_review.csv.
AI-generated candidate (R-117).
"""
import sys
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1
AXIS = 'axis' in sys.argv
s = Scn('swrst' + ('_axis' if AXIS else ''), seed=seed)
R = s.rng
ADDR = 5
MPS = 64
s.emit('WD', 40000)
d, _ = dev_bringup(s, address=ADDR, ep_regions=((0, 16), (1, 64), (2, 64), (3, 16), (4, 64)))
addr_in = 0x10000
addr_out = 0x40000


def words(data):
    return [sum(data[4 * i + j] << (8 * j) for j in range(4)) for i in range(len(data) // 4)]


def windows():
    s.w('hsts', win_en=1)
    s.w('dma_cfg', burst_len=16, req_thr=16)
    s.w('dma_map', 0, region=1, dir_in=1, ch_en=1)
    s.w('dma_map', 2, region=2, dir_in=0, ch_en=1)


def arm_in_axis(pkts):
    s.w('epi_xfr', 1, xsize=pkts * MPS, pkt_cnt=pkts)
    s.w('epi_ctl', 1, mps=MPS, type=BULK, ep_en=1, set_d0=1)
    d.tog_in[1] = 0
    s.idle_bus(200)


def put(data, resp=0):
    s.emit('DR', 0, 1, 2000)
    s.emit('AW', 1, 0x0000, 16, resp, *words(data))
    s.idle_bus(100)


def send_in():
    global addr_in
    data = s.rnd(MPS)
    if AXIS:
        arm_in_axis(1)
        put(data)
        s.idle_bus(300)
    else:
        arm_in(s, 1, data, MPS, addr_in, wait=900, set_d0=1)
        d.tog_in[1] = 0
        addr_in += 0x400
    d.in_(1, data)
    s.poll('epi_int', 1, done=1)
    s.w('epi_int', 1, done=1)
    s.idle_bus(100)


def arm_out_one(length):
    global addr_out
    a = addr_out
    addr_out += 0x400
    if AXIS:
        s.w('epo_xfr', 2, xsize=length, pkt_cnt=1)
        s.w('epo_ctl', 2, mps=length, type=BULK, ep_en=1, set_d0=1)
        s.idle_bus(300)
    else:
        arm_out(s, 2, length, 1, length, a, set_d0=1)
    d.tog_out[2] = 0
    return a


def read_out(data):
    s.emit('DR', 2, 1, 600)
    args = []
    for w in words(data):
        args += [w, 0xFFFFFFFF]
    s.emit('AR', 1, 0x2000, len(data) // 4, 0, *args)


def send_out():
    a = arm_out_one(MPS)
    data = s.rnd(MPS)
    d.out(2, data)
    s.idle_bus(300)
    if AXIS:
        read_out(data)
    else:
        s.poll('epo_int', 2, done=1)
        s.mc(a, data)
    s.poll('epo_int', 2, done=1)
    s.w('epo_int', 2, done=1)
    s.idle_bus(100)


def traffic(checkpoint, n):
    s.chk(checkpoint)
    for _ in range(n):
        send_in()
        send_out()


def swrst(held=False):
    s.w('ctrl', core_en=0, dma_en=1, ahb_err_stop=1)
    s.w('ctrl', swrst=1, ahb_err_stop=1)
    if held:
        s.emit('AWJ', 20000)
    s.chk('SWR-DONE')
    s.poll('ctrl', tries=400, swrst=0)
    s.r('sts', rstbusy=0)


def restart():
    s.emit('SG', 0, 0)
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
    s.w('dctrl', dev_addr=ADDR, soft_conn=1)
    s.idle_bus(400)
    d.addr = ADDR
    s.wraw('irq_raw', 0, IRQ_ALL)
    if AXIS:
        windows()


if AXIS:
    windows()

# 1. reset after completed traffic, three times with different amounts of traffic
for n in (R.randrange(1, 3), R.randrange(2, 4), R.randrange(3, 6)):
    traffic('SWR-TRAFFIC', n)
    swrst()
    restart()
    traffic('SWR-AFTER', 2)

# 2. reset with four transmit packets queued
s.chk('SWR-QUEUED')
if AXIS:
    arm_in_axis(4)
    for _ in range(4):
        put(s.rnd(MPS))
else:
    arm_in(s, 1, s.rnd(4 * MPS), MPS, addr_in, wait=900, set_d0=1)
    addr_in += 0x400
    s.r('sts', tx_idle=1)                                        # the four packets are queued
if AXIS:
    # 3a. a fifth burst is held on the full region while the reset is written
    s.chk('SWR-HELD')
    stale = words(s.rnd(MPS))
    s.emit('AWN', 1, 0x0000, 16, 2, *stale)
    s.emit('AWS', 200)
    swrst(held=True)
else:
    swrst()
restart()
traffic('SWR-AFTER', 2)

if AXIS:
    # 4a. an OUT packet that the external DMA has not read is dropped by the reset
    s.chk('SWR-UNREAD')
    arm_out_one(MPS)
    d.out(2, s.rnd(MPS))
    s.idle_bus(300)
    s.emit('DR', 2, 1, 600)
    swrst()
    restart()
    s.emit('DR', 2, 0, 200)
    traffic('SWR-AFTER', 2)
else:
    # 3b. the reset is written while the DMA writes a received packet into slow memory
    for _ in range(3):
        a = arm_out_one(512)
        data = s.rnd(512)
        s.emit('BP', 90)
        s.chk('SWR-DRAIN')
        d.out(2, data)
        s.wait(R.randrange(1, 60))
        swrst()
        s.emit('BP', 0)
        s.mc(a, data)
        restart()
        traffic('SWR-AFTER', 1)

s.chk('SWR-CLEAN')
s.r('irq_raw', fifo_ovf=0, fifo_udf=0, dma_err=0)
print(s.save('ops/swrst%s_s%d.ops' % ('_axis' if AXIS else '', seed)))
