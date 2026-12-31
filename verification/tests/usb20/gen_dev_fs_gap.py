"""t_dev_fs_gap: turn-around of a full-speed device with real bit timing.

Test ID and title: t_dev_fs_gap (TEST-067) - full-speed device answers 2 to 6.5 bit times after the EOP
Priority and rationale: P1. Before BUG-093 the 8-bit build answered 1.2 bit times after the EOP of the host packet.
Purpose: data and handshakes of the device start at least 2 and at most 6.5 bit times after the EOP of the host.
Requirements and features: REQ-FUNC-006; USB 2.0 7.1.18; DEC-075; features ep_in, ep0_control.
DUT configuration and preconditions: real-timer builds dev_utmi8_axim_ts1 (ts1) and dev_utmi16_axim_ts1 (ts1 w16); device at full speed after a reset without chirp answer.
Software flow:
  1. Bring-up at full speed; bulk IN endpoint 4 armed with 3 packets.
  2. The host reads the 3 packets with ACK, then gets NAK.
  3. The host sends a SETUP packet.
Stimulus: serial PHY model of the harness (op FSP), the host waits 3 bit times; random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  DFG-IN | REQ-FUNC-006 | IN token | data packet after 2 bit times of J, toggle and payload correct | TB XD, a_fs_gap | 8000 CLK-PHY | gap too short, wrong data
  DFG-NAK | REQ-FUNC-006 | IN token without data | NAK after 2 bit times of J | TB XH, a_fs_gap | 4000 CLK-PHY | gap too short, no NAK
  DFG-SETUP | REQ-FUNC-006 | SETUP data | ACK after 2 bit times of J | TB XH, a_fs_gap | 4000 CLK-PHY | gap too short, no ACK
  DFG-ALL | REQ-FUNC-006 | end of the test | 5 packets, smallest gap and slowest answer in the limits | TB FSC | none | the model measured nothing or a limit is broken
Shared checkpoints also reached: DBU-VER, DBU-OFF, DBR-CHIRP, DBR-FS, DBU-ENUM.
Expected outcome: all answers are correct and inside the time window.
Known gaps (not checked, so not claimed): the ULPI builds; the time from TXValid to the first bit on the line belongs to the PHY.
Defect/fault targeted: BUG-093; mutant M65.
Checker/oracle: serial line model of the harness, independent of the DUT; payload bytes chosen by the script.
Reproducibility: cd tests/usb20; python gen_dev_fs_gap.py 1 ts1; from verification: python env/scripts/regress.py full t_dev_fs_gap
Waveform: none (not in the R-283 list).
Evidence: runs of t_dev_fs_gap in sim/index.csv; BUG-093 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys
from usb2lib import *
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
s = Scn('dev_fs_gap', seed=seed)
EP, MPS = 4, 64
s.emit('WD', 300000)
d, speed = dev_bringup(s, address=9, hub_chirp=False, sof=False)
assert speed == 'fs' and TS == 1
pk = [s.rnd(MPS) for _ in range(3)]
arm_in(s, EP, sum(pk, []), MPS, 0x4000, set_d0=1)
s.idle_bus(100)
s.fsp(1, 3)

s.chk('DFG-IN')
for i in range(3):
    s.token(IN, d.addr, EP)
    s.xd(DATA1 if i & 1 else DATA0, pk[i], 8000)
    s.hs(ACK)

s.chk('DFG-NAK')
s.token(IN, d.addr, EP)
s.xh(NAK, 4000)

s.chk('DFG-SETUP')
s.token(SETUP, d.addr, 0)
s.data(DATA0, [0x80, 6, 0, 1, 0, 0, 18, 0])
s.xh(ACK, 4000)

s.chk('DFG-ALL')
s.fsc(5, 200, 650)
print(s.save('ops/dev_fs_gap%s_s%d.ops' % ('_w16' if W == 16 else '', seed)))
