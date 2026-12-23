"""t_dev_fs_ack: full-speed device waits for the host ACK with real full-speed bit timing.

Test ID and title: t_dev_fs_ack - ACK time-out of a full-speed device, 16 to 18 bit times on the wire (TEST-056)
Priority and rationale: P1. Before BUG-074 the ACK time-out of a full-speed device ran 17 bit times from the last TXReady, but the
  PHY still sends the last byte and the EOP then, and RXActive rises only after the SYNC of the ACK, so no real full-speed ACK was
  ever accepted and no IN transfer could complete (review PB-02).
Purpose: show that an ACK whose SYNC starts 2, 7 and 15 bit times after the EOP of the device is accepted and moves the toggle, that a
  missing ACK is a time-out before the next token of the host at 19 bit times (same packet sent again), and that a glitch on the line
  after the EOP does not block the endpoint.
Requirements and features: REQ-FUNC-025, REQ-FUNC-004, REQ-FUNC-024; USB 2.0 7.1.19.1; DEC-065; features data_toggle, hs_chirp.
DUT configuration and preconditions: real-timer builds dev_utmi8_axim_ts1 (argument ts1) and dev_utmi16_axim_ts1 (arguments ts1 w16);
  the scaled builds would take the SE0 of an EOP for a bus reset. LineState is driven by this script through SYNC and EOP; a bit
  time is 5 cycles at 60 MHz and 2.5 cycles at 30 MHz.
Software flow:
  1. Bring-up without the host chirp (full speed); IN endpoint 4 armed with five packets of 64 bytes.
  2. Packets 0, 1 and 2 are acknowledged 2, 7 and 15 bit times after the EOP; epi_int.timeout stays 0.
  3. Packet 3 gets no ACK; the next IN token starts 19 bit times after the EOP: packet 3 again, same PID; epi_int.timeout = 1; ACK.
  4. Packet 4 gets no ACK but 2 bit times of K after the EOP; later the host asks again: packet 4 again; ACK; done.
Stimulus: IN tokens and ACK packets of the partner with the SYNC and EOP on LineState; random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  FAK-2BT | REQ-FUNC-025 | ACK 2 bit times after the EOP | DATA0 with packet 0 | TB XD | 4000 CLK-PHY | wrong data
  FAK-7BT | REQ-FUNC-025, REQ-FUNC-004 | next IN, ACK after 7 bit times | DATA1 with packet 1 | TB XD | 4000 CLK-PHY | the first ACK was lost (DATA0 again)
  FAK-15BT | REQ-FUNC-025 | next IN, ACK after 15 bit times | DATA0 with packet 2; then no time-out flag | TB XD, R | 4000 CLK-PHY | time-out before 16 bit times
  FAK-NOACK | REQ-FUNC-025 | no ACK, next IN token at 19 bit times | DATA1 with packet 3 twice; epi_int.timeout = 1 | TB XD, R | 4000 CLK-PHY | no time-out within 18 bit times
  FAK-GLITCH | REQ-FUNC-025 | K for 2 bit times after the EOP, no packet | DATA0 with packet 4 twice; epi_int.timeout = 1 | TB XD, R | 4000 CLK-PHY | the endpoint hangs
  FAK-DONE | REQ-FUNC-004 | last ACK | epi_int.done = 1 | TB P | 400 polls | transfer not complete
Expected outcome: a full-speed IN transfer completes with real bit timing and a lost ACK is recovered.
Defect/fault targeted: BUG-074 (time-out of m_usb2_dev counted from the last TXReady to the end of the ACK).
Checker/oracle: USB 2.0 7.1.19.1 timing in this script; data, PID and register checks of the harness.
Reproducibility: python env/scripts/regress.py full t_dev_fs_ack (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dev_fs_ack in sim/index.csv; BUG-074 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
s = Scn('dev_fs_ack', seed=seed)
EP, MPS = 4, 64
SE0, J, K = 0, 1, 2


def bt(n):
    """n full-speed bit times in CLK-PHY cycles."""
    return int(n * CLK_PHY_MHZ / 12 + 0.5)


def line(state, bits):
    s.emit('LS', state)
    s.wait(bt(bits))


def own_eop():
    """After TXValid falls the PHY still sends the last byte (transitions, K included) and the EOP."""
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
    """ACK whose SYNC starts `turn` bit times after the EOP; RXActive is high for the PID and the SE0."""
    s.wait(bt(turn))
    sync()
    s.emit('RXH', bt(9), 1, 0xD2)
    s.emit('LS', J)
    s.wait(bt(4))


def in_token(d):
    sync()
    s.token(IN, d.addr, EP)
    s.emit('LS', J)


def data(pid, payload):
    s.xd(pid, payload, 4000)
    own_eop()


s.emit('WD', 100000)
d, speed = dev_bringup(s, address=9, hub_chirp=False, sof=False)
assert speed == 'fs' and TS == 1
pk = [s.rnd(MPS) for _ in range(5)]
arm_in(s, EP, sum(pk, []), MPS, 0x4000, set_d0=1)
s.wraw('epi_int', EP, 0xFFFFFFFF)
s.idle_bus(100)

for i, (turn, name) in enumerate(((2, 'FAK-2BT'), (7, 'FAK-7BT'), (15, 'FAK-15BT'))):
    s.chk(name)
    in_token(d)
    data(DATA1 if i & 1 else DATA0, pk[i])
    ack(turn)
    s.idle_bus(300)
s.r('epi_int', EP, timeout=0)

s.chk('FAK-NOACK')
in_token(d)
data(DATA1, pk[3])
s.wait(bt(19))                                             # the host waits at least 18 bit times, then sends the next token
in_token(d)
data(DATA1, pk[3])
ack(7)
s.idle_bus(300)
s.r('epi_int', EP, timeout=1)
s.wraw('epi_int', EP, 0xFFFFFFFF)
s.idle_bus(100)

s.chk('FAK-GLITCH')
in_token(d)
data(DATA0, pk[4])
s.wait(bt(5))
line(K, 2)
s.emit('LS', J)
s.idle_bus(3000)
s.r('epi_int', EP, timeout=1, done=0)
in_token(d)
data(DATA0, pk[4])
ack(2)
s.chk('FAK-DONE')
s.poll('epi_int', EP, tries=400, done=1)
print(s.save('ops/dev_fs_ack%s_s%d.ops' % ('_w16' if W == 16 else '', seed)))
