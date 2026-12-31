"""t_axs_fifo_flush: receive flush with packets queued behind an AXI4 slave read window.

Test ID and title: t_axs_fifo_flush (TEST-064) - u2_fifo_ctl.fl_rx removes the queued packets and their DMA request
Priority and rationale: P1. The window kept the events of flushed packets, so the external DMA read data that no longer exists (BUG-086).
Purpose: show that after the flush no request is pending and that the next packets are read complete and in order.
Requirements and features: REQ-FUNC-027; REQ-IF-007, 008, 009; DEC-073. Features axi_slave, fifo_mgr.
DUT configuration and preconditions: build dev_utmi8_axis; high-speed device; receive region of 64 words; window 2 reads endpoint 2.
Software flow:
  1. Bring-up; hsts.win_en for window 2; arm endpoint 2; the packets are queued and not read.
  2. Set u2_fifo_ctl.fl_rx, poll it until it is 0; arm endpoint 2 again.
  3. Receive six packets; the external DMA reads each one when o_dma_req[2] is high.
Stimulus: argument 2 = number of packets of 64 bytes queued before the flush (0 is the control), then six packets, each read at once.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  FAX-QUEUE | REQ-FUNC-004 | OUT packets with free room | ACK | TB XH, GAP | 400 CLK-PHY | no ACK
  FAX-FLUSH | REQ-IF-008, DEC-073 | fl_rx = 1 | fl_rx returns to 0, then o_dma_req low | TB P, DX | 400 polls | the bit stays 1 or the request stays high
  FAX-AFTER | REQ-FUNC-027 | six packets after the flush | ACK, request, read burst with exactly the new bytes | TB XH, DR, AR | 600 bus cycles | NAK, no request or old data
  a_dmareq | REQ-IF-009 | every cycle | a request falls only on acknowledge, burst, core disable or, for a read window, after fl_rx = 1 | TB assertion | same cycle | any other fall
Shared checkpoints also reached: DBU-VER, DBU-OFF, DBR-CHIRP, DBR-HS, DBU-ENUM.
Expected outcome: every packet after the flush is delivered; no request for a flushed packet.
Known gaps (not checked, so not claimed): a flush during a read burst of the window.
Defect/fault targeted: packet events kept on the bus side after a receive flush (BUG-086).
Checker/oracle: payload bytes chosen by the script, harness AXI master and USB monitor.
Reproducibility: cd tests/usb20; python gen_axs_fifo_flush.py 1 1; from verification: python env/scripts/regress.py full t_axs_fifo_flush
Waveform: none (not in the R-283 list).
Evidence: runs of t_axs_fifo_flush in sim/index.csv; review row in docs/testcase_review.csv.
AI-generated candidate (R-117).
"""
import sys
from devlib import *
n = int(sys.argv[2])
s = Scn('axs_fifo_flush', seed=int(sys.argv[1]))
s.emit('WD', 20000)
ADDR = s.rng.randrange(1, 128); MPS = 64
d, _ = dev_bringup(s, address=ADDR, rx_size=0x40, ep_regions=((0, 16), (1, 64), (2, 64)))
s.w('hsts', win_en=1)
s.w('dma_map', 2, region=2, dir_in=0, ch_en=1)
arm_out(s, 2, 640, 12, MPS, 0, set_d0=1)
def rd(p):
    s.emit('DR', 2, 1, 600)
    a = []
    for i in range(0, len(p), 4):
        a += [sum(p[i + j] << (8 * j) for j in range(4)), 0xFFFFFFFF]
    s.emit('AR', 1, 0x2000, len(p) // 4, 0, *a)
for k in range(n):
    if k == 0: s.chk('FAX-QUEUE')
    d.out(2, s.rnd(MPS)); s.idle_bus(100)
s.chk('FAX-FLUSH')
s.w('fifo_ctl', fl_rx=1)
s.poll('fifo_ctl', fl_rx=0)
s.idle_bus(200)
s.emit('DX', 2, 0)
s.chk('FAX-AFTER')
for k in range(6):
    p = s.rnd(MPS); d.out(2, p); rd(p); s.idle_bus(100)
print(s.save('ops/axs_fifo_flush_%d_s%s.ops' % (n, sys.argv[1])))
