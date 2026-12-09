"""t_host_chq: every host OUT channel sends its own data, with shared class queues and with one queue per channel.

Test ID and title: t_host_chq - order, NAK independence, refill, abort and AXI windows of the host OUT queues (TEST-043)
Priority and rationale: P1. A queue that mixes two channels delivers data to the wrong endpoint.
Purpose: show that every endpoint receives the data of its channel; with one queue per channel a NAKed channel does not hold the
  others; in AXI-slave builds the request and the flush of a window follow the queue of its region.
Requirements and features: REQ-FUNC-046, REQ-IF-016, REQ-FUNC-042; features host_channels, dma, axi_slave; DEC-050, DEC-051.
DUT configuration and preconditions: argument shared (host_utmi8_axim_ts16), chq (host_utmi8_axim_chq_ts16, queues of 64 words),
  axis (host_utmi8_axis) or axischq (host_utmi8_axis_chq); every build takes the argument ts16.
Software flow:
  Master builds: channel 1 is answered with NAK and channel 0 is armed after it; several channels armed with the SOF disabled; a
  transfer of eight packets (longer than a queue of 256 bytes); a channel with queued data is disabled and armed again while
  another one runs. With one queue per channel also: channel 0 is answered with NAK and channel 1 sends in the same microframe.
  Slave builds: windows of two channel regions, data written, request checked, packets on the bus; a halted channel's region is
  flushed through u2_fifo_ctl and written again.
Stimulus: tokens answered by the partner; random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  HCQ-ORDER | REQ-FUNC-046 | a second OUT channel armed while the first one retries | each endpoint receives the data of its channel | TB XD | 30000 CLK-PHY | data of the other channel
  HCQ-THREE | REQ-FUNC-046 | channels armed before the SOF is enabled (three with own queues, two with shared) | the channels in turn, each with its own data | TB XD, P | 30000 CLK-PHY | mixed or missing data
  HCQ-LONG | REQ-FUNC-046 | transfer longer than its queue | all eight packets in order | TB XD, P | 30000 CLK-PHY | a packet lost or repeated
  HCQ-NAKFREE | REQ-FUNC-046 | channel 0 NAKed, channel 1 armed (one queue per channel) | channel 1 completes before the retry of channel 0 | TB XD, P | 30000 CLK-PHY | channel 1 waits
  HCQ-ABORT | REQ-FUNC-042 | ch_dis of a channel with queued data, new data | only the new data; the other channel unaffected | TB XD, P | 30000 CLK-PHY | old data
  HCQ-AXIS | REQ-IF-016 | window writes for two regions | request follows each region; the channel sends the written bytes | TB DR, AW, XD | 2000 bus cycles | no request or wrong data
  HCQ-AXFL | REQ-IF-016 | flush of a filled region, new write | request returns; only the new bytes are sent | TB DR, AW, XD | 2000 bus cycles | request stays low or old bytes
Expected outcome: USB data as written for each channel.
Defect/fault targeted: shared queue without owner (BUG-057), window request on the wrong queue (BUG-060), credit not restored.
Checker/oracle: payloads of this generator; harness operations.
Reproducibility: python env/scripts/regress.py full t_host_chq (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_host_chq in sim/index.csv; docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
import hostlib

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
mode_ = sys.argv[2] if len(sys.argv) > 2 else 'shared'
s = Scn('host_chq_%s' % mode_, seed=seed)
MPS = 64
s.emit('WD', 40000)
hostlib.host_bringup(s)
p = hostlib.DevPartner(s, 9)


def out_xfer(ch, ep, n, addr):
    data = s.rnd(n * MPS)
    s.mw(addr, data)
    hostlib.hc_program(s, ch, 9, ep, 0, BULK, MPS, len(data), n, addr, pid=0)
    return data


def packets(ep, data, first=0):
    for k in range(first, len(data) // MPS):
        p.out(ep, DATA1 if k & 1 else DATA0, data[k * MPS:(k + 1) * MPS])


def done(ch):
    s.poll('hc_int', ch, tries=400, done=1)
    s.wraw('hc_int', ch, 0x1FFF)


def sof(on):
    s.w('hport', oc_en=1, vbus_drv=1, sof_en=on)


if mode_ in ('shared', 'chq'):
    a = out_xfer(1, 2, 1, 0x10000)
    p.out(2, DATA0, a, answer=NAK)
    s.chk('HCQ-ORDER')
    b = out_xfer(0, 1, 1, 0x11000)
    if mode_ == 'shared':                                  # the owner of the class queue goes first
        packets(2, a)
        packets(1, b)
    else:
        packets(1, b)
        packets(2, a)
    done(0)
    done(1)

    sof(0)
    s.idle_bus(2000)
    s.emit('FLUSH')
    n = 3 if mode_ == 'chq' else 2                         # shared queue: with three the DMA order is not defined
    x = [out_xfer(ch, ch + 1, 1, 0x12000 + 0x1000 * ch) for ch in range(n)]
    s.idle_bus(2000)
    s.chk('HCQ-THREE')
    sof(1)
    for ch in range(n):
        packets(ch + 1, x[ch])
    for ch in range(n):
        done(ch)

    s.chk('HCQ-LONG')
    a = out_xfer(0, 1, 8, 0x16000)
    packets(1, a)
    done(0)

    if mode_ == 'chq':
        a = out_xfer(0, 1, 2, 0x18000)
        p.out(1, DATA0, a[:MPS], answer=NAK)
        p.out(1, DATA0, a[:MPS], answer=NAK)               # the retry at the start of a microframe
        s.chk('HCQ-NAKFREE')
        b = out_xfer(1, 2, 1, 0x19000)
        packets(2, b)
        packets(1, a)
        done(1)
        done(0)

    s.chk('HCQ-ABORT')
    old = out_xfer(0, 1, 4, 0x1A000)
    p.out(1, DATA0, old[:MPS], answer=NAK)
    s.w('hc_ctrl', 0, mps=MPS, ep_num=1, ep_dir=0, ep_type=BULK, speed=0, dev_addr=9, ch_dis=1)
    s.poll('hc_int', 0, tries=400, ch_halt=1)
    s.wraw('hc_int', 0, 0x1FFF)
    s.idle_bus(600)
    s.emit('FLUSH')
    b = out_xfer(1, 2, 2, 0x1B000)
    packets(2, b)
    done(1)
    new = out_xfer(0, 1, 2, 0x1C000)
    packets(1, new)
    done(0)
    s.poll('sts', tries=400, tx_idle=1)
else:
    chq = mode_ == 'axischq'
    reg0, reg1 = (16, 17) if chq else (30, 30)
    s.w('dma_cfg', burst_len=16, req_thr=32)
    s.w('hsts', win_en=1)
    s.w('dma_map', 0, region=reg0, dir_in=1, ch_en=1)
    s.w('dma_map', 1, region=reg1, dir_in=1, ch_en=1)
    s.idle_bus(300)

    def words(b):
        return [sum(b[4 * i + j] << (8 * j) for j in range(4)) for i in range(len(b) // 4)]

    def fill(win, data):
        s.emit('AW', 1, win * 0x1000, len(data) // 4, 0, *words(data))
        s.idle_bus(200)

    def arm(ch, ep, n):
        s.w('hc_xfer', ch, xsize=n * MPS, pkt_cnt=n, pid=0)
        s.w('hc_ctrl', ch, mps=MPS, ep_num=ep, ep_dir=0, ep_type=BULK, speed=0, dev_addr=9, ch_en=1)

    s.chk('HCQ-AXIS')
    s.emit('DR', 0, 1, 2000)
    s.emit('DR', 1, 1, 2000)
    a, b = s.rnd(MPS), s.rnd(MPS)
    if chq:                                                # the second channel's region is written first
        fill(1, b)
        arm(1, 2, 1)
        p.out(2, DATA0, b)
        done(1)
        fill(0, a)
        arm(0, 1, 1)
        p.out(1, DATA0, a)
        done(0)
    else:
        fill(0, a)
        arm(0, 1, 1)
        p.out(1, DATA0, a)
        done(0)
        fill(1, b)
        arm(1, 2, 1)
        p.out(2, DATA0, b)
        done(1)
    s.chk('HCQ-AXFL')
    stale = s.rnd(MPS)
    fill(0, stale)                                         # written, never sent
    s.w('fifo_ctl', tx_sel=0x10)
    s.w('fifo_ctl', tx_sel=0x10, fl_tx=1)
    s.poll('fifo_ctl', fl_tx=0)
    s.idle_bus(600)
    s.emit('DR', 0, 1, 2000)
    new = s.rnd(MPS)
    fill(0, new)
    arm(0, 1, 1)
    p.out(1, DATA0, new)
    done(0)
print(s.save('ops/host_chq_%s_s%d.ops' % (mode_, seed)))
