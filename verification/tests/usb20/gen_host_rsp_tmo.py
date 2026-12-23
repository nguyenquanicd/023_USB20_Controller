"""t_host_rsp_tmo: response time-out of the host with real bit timing (argument hs, fs or ls).

Test ID and title: t_host_rsp_tmo - host response time-out in high, full and low speed (TEST-057)
Priority and rationale: P1. Before BUG-075 the host waited 160 CLK-PHY cycles for the END of a handshake in every speed and width: no
  low-speed response could arrive in time, full-speed handshakes were lost, and high speed timed out later than 816 bit times
  (review PB-03).
Purpose: (fs, ls) a response whose SYNC starts 2, 7 and 17 bit times after the EOP of the host is accepted, and a missing response is
  retried only after at least 18 bit times; (hs) a missing response is retried after 736 to 816 bit times plus the handler latency.
Requirements and features: REQ-FUNC-025, REQ-FUNC-004, REQ-FUNC-016; USB 2.0 7.1.19.1 and 7.1.19.2; features data_toggle, port_reset.
DUT configuration and preconditions: real-timer builds host_utmi8_axim_ts1 (argument ts1) and host_utmi16_axim_ts1 (ts1 w16).
  LineState is driven by this script through SYNC and EOP (fs, ls). Bit time: fs 5 / 2.5 cycles, ls 40 / 20 cycles (60 / 30 MHz).
Software flow:
  1. Bring-up in the requested speed; SOF enabled.
  2. (fs, ls) three OUT packets (bulk, or control type in low speed) of one channel, ACK after 2, 7 and 17 bit times; the toggle moves.
  3. (fs, ls) an IN transaction answered with data 7 bit times after the EOP.
  4. An OUT packet without a response: the host sends the token again; then ACK; done.
Stimulus: answers of the device with SYNC and EOP on LineState; random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  HRT-2BT | REQ-FUNC-025 | ACK 2 bit times after the EOP (fs, ls) | next packet DATA1 | TB XT, XD | 30000 CLK-PHY | packet repeated
  HRT-7BT | REQ-FUNC-025, REQ-FUNC-004 | ACK after 7 bit times (fs, ls) | next packet DATA0 | TB XT, XD | 30000 CLK-PHY | packet repeated
  HRT-17BT | REQ-FUNC-025 | ACK after 17 bit times (fs, ls) | hc_int.done, no time-out flag | TB P, R | 400 polls | time-out before 18 bit times
  HRT-IN | REQ-FUNC-025 | data 7 bit times after the IN token (fs, ls) | host ACK, data in memory | TB XH, MC | 4000 CLK-PHY | data lost
  HRT-NORSP | REQ-FUNC-025 | no response | same packet again; fs, ls: not before 18 bit times after the EOP; hs: 736 to 816 bit times and at most 16 cycles of handler latency | TB XT, GAPB, XD | 30000 CLK-PHY | retry too early or too late
  HRT-DONE | REQ-FUNC-004 | ACK of the repeated packet | hc_int.done | TB P | 400 polls | transfer not complete
Shared checkpoints also reached: HBU-VER, HBU-CONN, HBU-RSTDRV, HBU-CHIRP, HBU-RST50, HBU-RECOV (hs, fs).
Expected outcome: every response that starts in time is received, a missing one is a time-out in the legal window.
Defect/fault targeted: BUG-075 (one constant host time-out for all speeds and widths, measured to the end of a handshake).
Checker/oracle: USB 2.0 7.1.19 timing in this script; token, data, gap and register checks of the harness.
Reproducibility: python env/scripts/regress.py full t_host_rsp_tmo (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_host_rsp_tmo in sim/index.csv; BUG-075 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys
from hostlib import *
from usb2lib import CLK_PHY_MHZ, TS, W

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
spd = next(a for a in ('hs', 'fs', 'ls') if a in sys.argv)
s = Scn('host_rsp_tmo_' + spd, seed=seed)
assert TS == 1
SPD = {'hs': 0, 'fs': 1, 'ls': 2}[spd]
SE0 = 0
J, K = (2, 1) if spd == 'ls' else (1, 2)                    # a low-speed device pulls D- up: J is D- high
MPS = {'hs': 512, 'fs': 64, 'ls': 8}[spd]
RATE = {'hs': 480, 'fs': 12, 'ls': 1.5}[spd]
TYP = CTRL if spd == 'ls' else BULK                         # low speed has no bulk endpoints


def bt(n):
    return int(n * CLK_PHY_MHZ / RATE + 0.5)


def line(state, bits):
    s.emit('LS', state)
    s.wait(bt(bits))


def eop():
    """After TXValid falls the PHY still sends the last byte (transitions) and the EOP."""
    if spd != 'hs':
        line(K, 4)
        line(J, 2)
        line(K, 2)
        line(SE0, 2)
        s.emit('LS', J)


def sync():
    for state in (K, J, K, J, K, J):
        line(state, 1)
    line(K, 2)


def ack(turn):
    if spd == 'hs':
        s.wait(8)
        s.hs(ACK)
        return
    s.wait(bt(turn))
    sync()
    s.emit('RXH', bt(9), 1, 0xD2)
    s.emit('LS', J)


def ls_bringup():
    s.w('fifo_rx', start=0, size=0x100); s.w('fifo_hnp', start=0x100, size=0x100); s.w('fifo_hpt', start=0x200, size=0x100)
    s.w('dma_cfg', burst_len=16)
    s.wraw('irq_en', 0, IRQ_ALL)
    s.w('ctrl', core_en=1, dma_en=1, ahb_err_stop=1)
    s.w('hport', oc_en=1, vbus_drv=1)
    s.linestate(2)
    s.wait(us(105000))
    s.poll('hsts', port_conn=1, tries=2000)
    s.w('hport', oc_en=1, vbus_drv=1, prst=1)
    s.wp(0, mode(0, 0, 0, pd=1), MODE_MASK, 4000)
    s.emit('LSR', 0, 2)
    s.wp(0, mode(2, 1, 0, pd=1), MODE_MASK, us(60000))
    s.emit('LSR', 2, 2)
    s.poll('irq_raw', enum=1, tries=3000)
    s.r('hsts', port_en=1, port_speed=2)
    s.wait(us(10500))
    s.w('hport', oc_en=1, vbus_drv=1, sof_en=1)
    s.wraw('irq_raw', 0, IRQ_ALL)


s.emit('WD', 600000)
if spd == 'ls':
    ls_bringup()
else:
    assert host_bringup(s, hs=(spd == 'hs')) == spd
    if spd == 'fs':
        s.linestate(J)

if spd != 'hs':
    pk = [s.rnd(MPS) for _ in range(3)]
    s.mw(0x1000, sum(pk, []))
    hc_program(s, 0, 0, 1, 0, TYP, MPS, 3 * MPS, 3, 0x1000, pid=0, speed=SPD)
    for i, (turn, name) in enumerate(((2, 'HRT-2BT'), (7, 'HRT-7BT'), (17, 'HRT-17BT'))):
        s.xt(OUT, 0, 1, TMO * 4)
        s.xd(DATA1 if i & 1 else DATA0, pk[i], tmo=TMO)
        s.chk(name)
        eop()
        ack(turn)
    s.poll('hc_int', 0, done=1)
    s.r('hc_int', 0, timeout=0)
    s.wraw('hc_int', 0, 0xFFFFFFFF)
    s.chk('HRT-IN')
    pi = s.rnd(MPS - 1)
    hc_program(s, 1, 0, 2, 1, TYP, MPS, MPS - 1, 1, 0x2000, pid=0, speed=SPD, short_end=1)
    s.xt(IN, 0, 2, TMO * 4)
    eop()
    s.wait(bt(7))
    sync()
    s.data(DATA0, pi)
    s.emit('LS', J)
    s.xh(ACK, 4000)
    s.poll('hc_int', 1, done=1)
    s.mc(0x2000, pi)
    s.wraw('hc_int', 1, 0xFFFFFFFF)

s.chk('HRT-NORSP')
po = s.rnd(MPS)
s.mw(0x3000, po)
hc_program(s, 2, 0, 3, 0, TYP, MPS, MPS, 1, 0x3000, pid=0, speed=SPD)
s.xt(OUT, 0, 3, TMO * 4)
s.xd(DATA0, po, tmo=TMO)
eop()
s.xt(OUT, 0, 3, TMO * 4)
if spd == 'hs':
    s.gapb(bt(736), bt(816) + 16)
else:
    s.gapb(bt(10 + 18), bt(200))                            # 8 bits of the last byte and 2 of the EOP, then at least 18 bit times
s.xd(DATA0, po, tmo=TMO)
eop()
ack(2)
s.chk('HRT-DONE')
s.poll('hc_int', 2, done=1)
print(s.save('ops/host_rsp_tmo_%s%s_s%d.ops' % (spd, '_w16' if W == 16 else '', seed)))
