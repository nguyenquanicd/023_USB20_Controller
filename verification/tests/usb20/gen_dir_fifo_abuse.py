"""t_fifo_abuse: flush of a FIFO region that is in use, a packet longer than the free room, and a RAM parity error on a sent packet.

Test ID and title: t_fifo_abuse (TEST-064, parity modes TEST-035) - the FIFO manager keeps its counters and never delivers wrong data
Priority and rationale: P1. Each fault here was silent: wrong bytes in memory or on the bus without any error flag (BUG-083 to BUG-086).
Purpose: show that a transmit flush during a transaction waits for its end, that a babbling packet cannot overwrite stored data, that a
  receive flush removes the queued packets on both clock sides, and that data with a parity error is never accepted by the receiver.
Requirements and features: REQ-FUNC-027, REQ-FUNC-040; REQ-IF-008; DEC-050, DEC-073. Feature fifo_mgr.
DUT configuration and preconditions: any UTMI+ or ULPI AXI-master build (device modes: high-speed device at a random address; host modes:
  high-speed device behind the port); the parity modes need a fault build and +par_nth=N +par_bit=B (N-th read of the RAM).
Software flow:
  1. Bring-up; program the endpoint or channel and the DMA; run the good transfers that come first.
  2. Set u2_fifo_ctl.fl_tx or fl_rx in the situation of the mode (or let the fault model flip one RAM bit); poll the flush bit until it is 0.
  3. Program the endpoint or channel again and run the transfers after the fault; compare the memory and poll done.
Stimulus: argument 2 = mode; ts16, w16 and ulpi select the build:
  txackN / htxackN      IN / OUT data packet sent, fl_tx = 1, handshake N cycles later; then three good transfers
  txmid / htxmid        fl_tx = 1 while the 512 data bytes are on the bus; then three good transfers
  rxfullN               three packets of 64 bytes stored, then a packet of 64 + N bytes with room for 64
  rxflushN / hrxflushN  N packets queued with the DMA disabled, fl_rx = 1, DMA enabled, new transfers
  rxopen                fl_rx = 1 while the 512 bytes of an OUT packet are received
  rxhalt                fl_rx = 1 with a packet queued behind a DMA that stopped on an AXI error
  parin / hparin        one bit flip in the RAM read of a sent packet; the packet is repeated
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  FAB-INFLIGHT | REQ-FUNC-027 | flush during the transaction | the packet on the bus is complete, fl_tx returns to 0 | TB XD, P | 400 polls | the packet is cut or fl_tx stays 1
  FAB-AGAIN | REQ-FUNC-027 | three transfers after the flush | only the new bytes, done = 1 | TB XD, P | 400 polls | zeros or stale rows
  FAB-FILL | REQ-FUNC-027 | three packets of 64 bytes with the DMA disabled | ACK for each | TB XH | 200 CLK-PHY | NAK or no handshake
  FAB-KEPT | REQ-FUNC-027 | DMA enabled after the long packet | the three stored packets are unchanged in memory | TB MC | 2500 bus cycles | a byte overwritten
  FAB-BABBLE | REQ-FUNC-026 | packet longer than mps | no handshake | TB XN | 100 CLK-PHY | a handshake
  FAB-NEXT | REQ-FUNC-027 | good packet after the long one | ACK and correct memory | TB XH, MC | 1500 bus cycles | wrong data
  FAB-RXFL | REQ-FUNC-027, REQ-IF-008 | fl_rx = 1 | fl_rx returns to 0, sts.rx_idle = 1 | TB P, R | 400 polls | the bit stays 1
  FAB-GONE | REQ-FUNC-027 | DMA enabled after the flush | the memory of the flushed packets is not written | TB MC | 2500 bus cycles | an old byte arrives
  FAB-AFTER | REQ-FUNC-027 | five (host: two) transfers after the flush | ACK and correct memory each time | TB XH, MC | 1500 bus cycles | NAK or misplaced data
  FAB-PARITY | REQ-FUNC-040 | packet with the faulty row | inverted CRC16 with exactly the injected difference, ram_par = 1 | TB XDB, R | 2000 CLK-PHY | a good CRC16
  FAB-RETRY | REQ-FUNC-040 | no handshake to the bad packet | the same packet again, correct, done = 1 | TB XD, P | 400 polls | wrong data or no retry
Shared checkpoints also reached: DBU-VER, DBU-OFF, DBR-CHIRP, DBR-HS, DBU-ENUM or HBU-VER, HBU-CONN, HBU-RSTDRV, HBU-CHIRP, HBU-RST50, HBU-RECOV.
Expected outcome: no wrong byte is accepted by the partner or written to memory; every flush bit clears.
Known gaps (not checked, so not claimed): the handshake of the packet that is received during fl_rx = 1 is not checked (rxopen).
Defect/fault targeted: BUG-083 (row count underflow), BUG-084 (bad data with a good CRC16), BUG-085 (row written without a free-row test),
  BUG-086 (length queue and packet events kept by a receive flush).
Checker/oracle: payload bytes chosen by the script, harness memory and USB monitor, fault model with a known flipped bit.
Reproducibility: cd tests/usb20; python gen_dir_fifo_abuse.py 1 MODE [ts16] [w16] [ulpi]; from verification:
  python env/scripts/regress.py full t_fifo_abuse
Waveform: none (not in the R-283 list).
Evidence: runs of t_fifo_abuse in sim/index.csv; review row in docs/testcase_review.csv.
AI-generated candidate (R-117).
"""
import sys
from devlib import *
import hostlib
from hostlib import TMO

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
part = sys.argv[2] if len(sys.argv) > 2 else 'txack20'
tags = sys.argv[3:]
s = Scn('dir_fifo_abuse_' + part, seed=seed)
s.emit('WD', 20000)
ADDR = s.rng.randrange(1, 128)
CORE = dict(core_en=1, ahb_err_stop=1)
OLD = 0xA5
HOST = part.startswith('h')
mode_ = part[1:] if HOST else part
num = int(''.join(c for c in part if c.isdigit()) or 0)


def rxflush():
    s.chk('FAB-RXFL')
    s.w('fifo_ctl', fl_rx=1)
    s.poll('fifo_ctl', fl_rx=0)
    s.idle_bus(300)


if HOST:
    MPS = 512 if mode_ == 'txmid' else 64
    hostlib.host_bringup(s)
    p = hostlib.DevPartner(s, ADDR)
    if mode_.startswith('tx'):
        a = s.rnd(MPS)
        s.mw(0x10000, a)
        s.chk('FAB-INFLIGHT')
        hostlib.hc_program(s, 0, ADDR, 1, 0, BULK, MPS, MPS, 1, 0x10000)
        if mode_ == 'txmid':
            s.idle_bus(600)                              # the data is in the FIFO; the flush falls into the OUT packet or its ACK
            s.xt(OUT, ADDR, 1, TMO)
            s.w('fifo_ctl', tx_sel=0x10, fl_tx=1)
            s.xd(DATA0, a, tmo=TMO)
        else:
            s.xt(OUT, ADDR, 1, TMO)
            s.xd(DATA0, a, tmo=TMO)
            s.w('fifo_ctl', tx_sel=0x10, fl_tx=1)
            s.wait(num)
        s.hs(ACK)
        s.poll('fifo_ctl', fl_tx=0)
        s.poll('hc_int', 0, tries=400, done=1)
        for k in range(3):
            b = s.rnd(MPS)
            s.mw(0x20000 + 0x1000 * k, b)
            s.wraw('hc_int', 0, 0x1FFF)
            s.chk('FAB-AGAIN')
            hostlib.hc_program(s, 0, ADDR, 1, 0, BULK, MPS, MPS, 1, 0x20000 + 0x1000 * k)
            p.out(1, DATA0, b, answer=ACK)
            s.poll('hc_int', 0, tries=400, done=1)
    elif mode_.startswith('rxflush'):
        s.mw(0x2000, [OLD] * (4 * MPS))
        s.w('ctrl', dma_en=0, **CORE)
        hostlib.hc_program(s, 0, ADDR, 1, 1, BULK, MPS, num * MPS, num, 0x2000)
        for k in range(num):
            p.in_(1, DATA1 if k & 1 else DATA0, s.rnd(MPS))
        s.idle_bus(200)
        rxflush()
        s.w('hc_ctrl', 0, ch_dis=1, mps=MPS, ep_num=1, ep_dir=1, ep_type=BULK, dev_addr=ADDR)
        s.idle_bus(300)
        s.w('ctrl', dma_en=1, **CORE)
        s.idle_bus(2500)
        s.chk('FAB-GONE')
        s.mc(0x2000, [OLD] * (4 * MPS))
        s.chk('FAB-AFTER')
        for k in range(2):
            b = s.rnd(MPS)
            s.wraw('hc_int', 1, 0x1FFF)
            hostlib.hc_program(s, 1, ADDR, 2, 1, BULK, MPS, MPS, 1, 0x3000 + k * MPS)
            p.in_(2, DATA0, b)
            s.poll('hc_int', 1, tries=400, done=1)
            s.idle_bus(300)
            s.mc(0x3000 + k * MPS, b)
    else:                                                # hparin: OUT packet with a parity error, then the retry
        a = s.rnd(MPS)
        s.mw(0x10000, a)
        hostlib.hc_program(s, 0, ADDR, 1, 0, BULK, MPS, MPS, 1, 0x10000)
        s.chk('FAB-PARITY')
        s.xt(OUT, ADDR, 1, TMO)
        s.xdb(DATA0, a, tmo=TMO)
        s.wait(40)                                       # the event crosses to CLK-BUS
        s.r('irq_raw', ram_par=1)
        s.chk('FAB-RETRY')
        p.out(1, DATA0, a, answer=ACK)
        s.poll('hc_int', 0, tries=400, done=1)
elif part.startswith('tx'):
    MPS = 512 if part == 'txmid' else 64
    d, _ = dev_bringup(s, address=ADDR, ep_regions=((0, 16), (1, 128), (2, 64)))
    a = s.rnd(MPS)
    arm_in(s, 1, a, MPS, 0x10000, set_d0=1)
    s.chk('FAB-INFLIGHT')
    s.token(IN, ADDR, 1)
    if part == 'txmid':
        s.wait(60 * 8 // W)
        s.w('fifo_ctl', tx_sel=1, fl_tx=1)
        s.xd(DATA0, a)
    else:
        s.xd(DATA0, a)
        s.w('fifo_ctl', tx_sel=1, fl_tx=1)
        s.wait(num)
    s.hs(ACK)
    s.poll('fifo_ctl', fl_tx=0)
    s.idle_bus(300)
    for k in range(3):
        b = s.rnd(MPS)
        s.wraw('epi_int', 1, 0x3FF)
        s.chk('FAB-AGAIN')
        arm_in(s, 1, b, MPS, 0x20000 + 0x1000 * k, set_d0=1)
        s.token(IN, ADDR, 1)
        s.xd(DATA0, b)
        s.hs(ACK)
        s.poll('epi_int', 1, tries=400, done=1)
elif part.startswith('rxfull'):
    MPS = 64
    d, _ = dev_bringup(s, address=ADDR, rx_size=0x40, ep_regions=((0, 16), (1, 64), (2, 64)))
    s.w('ctrl', dma_en=0, **CORE)
    arm_out(s, 1, 4 * MPS, 4, MPS, 0x2000, set_d0=1)
    ps = [s.rnd(MPS) for _ in range(4)]
    s.chk('FAB-FILL')
    for q in ps[:3]:
        d.out(1, q)
        s.idle_bus(100)
    s.chk('FAB-BABBLE')
    s.token(OUT, ADDR, 1)
    s.data(DATA1, s.rnd(MPS + num))
    s.xn(100)                                            # short: the device must see an SOF within the scaled 3 ms
    s.idle_bus(100)
    s.chk('FAB-KEPT')
    s.w('ctrl', dma_en=1, **CORE)
    s.idle_bus(2500)
    for k, q in enumerate(ps[:3]):
        s.mc(0x2000 + k * MPS, q)
    s.chk('FAB-NEXT')
    d.out(1, ps[3])
    s.idle_bus(1500)
    s.mc(0x2000 + 3 * MPS, ps[3])
elif part.startswith('rx'):
    MPS = 512 if part == 'rxopen' else 64
    d, _ = dev_bringup(s, address=ADDR, rx_size=0x100 if part == 'rxopen' else 0x40, ep_regions=((0, 16), (1, 64), (2, 64)))
    s.mw(0x2000, [OLD] * (4 * MPS))
    if part != 'rxhalt':
        s.w('ctrl', dma_en=0, **CORE)
    arm_out(s, 1, 8 * MPS, 8, MPS, 0x2000, set_d0=1)
    if part == 'rxopen':
        s.token(OUT, ADDR, 1)
        s.w('fifo_ctl', fl_rx=1)
        s.data(DATA0, s.rnd(MPS))
        s.wait(200)
        s.emit('FLUSH')
        s.chk('FAB-RXFL')
        s.poll('fifo_ctl', fl_rx=0)
    elif part == 'rxhalt':
        s.emit('AXE', 0, 0, 2)                           # the write burst of the first packet answers SLVERR: the DMA stops
        d.out(1, s.rnd(MPS))
        s.idle_bus(1000)
        s.r('irq_raw', dma_err=1)
        s.mw(0x2000, [OLD] * (4 * MPS))
        d.out(1, s.rnd(MPS))                             # this packet stays queued
        s.idle_bus(300)
        rxflush()
        s.wraw('irq_raw', 0, IRQ_ALL)
        s.w('ctrl', dma_en=0, **CORE)
        s.idle_bus(40)
    else:
        for k in range(num):
            d.out(1, s.rnd(MPS))
            s.idle_bus(100)
        rxflush()
    s.w('ctrl', dma_en=1, **CORE)
    s.idle_bus(2500)
    s.chk('FAB-GONE')
    s.mc(0x2000, [OLD] * (4 * MPS))
    s.r('sts', rx_idle=1)
    s.chk('FAB-AFTER')
    s.w1c('epo_int', 1, done=1)
    arm_out(s, 1, 5 * MPS, 5, MPS, 0x4000, set_d0=1)
    d.tog_out[1] = 0
    for k in range(5):
        q = s.rnd(MPS)
        d.out(1, q)
        s.idle_bus(3000)
        s.mc(0x4000 + k * MPS, q)
    s.r('sts', rx_idle=1)
else:                                                    # parin
    MPS = 64
    d, _ = dev_bringup(s, address=ADDR)
    a = s.rnd(MPS)
    arm_in(s, 2, a, MPS, 0x4000, set_d0=1)
    s.chk('FAB-PARITY')
    s.token(IN, ADDR, 2)
    s.xdb(DATA0, a, wrong=0 if 'pbit' in tags else 1)
    s.wait(400 * 8 // W)                                 # no ACK: the device waits for the time-out (less than 3 ms / 256 of idle)
    s.r('irq_raw', ram_par=1)
    s.chk('FAB-RETRY')
    d.tog_in[2] = 0
    d.in_(2, a)
    s.poll('epi_int', 2, tries=400, done=1)
print(s.save('ops/dir_fifo_abuse_%s_s%d.ops' % ('_'.join([part] + tags), seed)))
