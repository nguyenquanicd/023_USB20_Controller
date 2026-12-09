"""t_axs_coreoff: core disable and enable with transmit data queued by the AXI4 slave windows.

Test ID and title: t_axs_coreoff (TEST-044) - u2_ctrl.core_en = 0 empties the transmit queues of the write windows
Priority and rationale: P1. A queue that survives the core disable sends old data as the next transfer (BUG-062), without any error flag.
Purpose: show that clearing core_en with two packets queued by the external DMA drops them, that the requests are withdrawn and a write
  to the disabled window is refused, and that after core_en = 1 the whole region is free again and only new data is sent.
Requirements and features: REQ-FUNC-042; REQ-IF-007, 009; REQ-ERR-001; DEC-050. Features axi_slave, fifo_mgr, dev_token_addr.
DUT configuration and preconditions: build dev_utmi8_axis (m_usb2_top_utmi_axis); high-speed device at address 5; endpoint 1 region of
  64 words; window 0 writes it; request threshold 16 words.
Software flow:
  1. Bring-up; hsts.win_en, dma_cfg.req_thr, dma_map 0; arm endpoint 1 for four packets; the external DMA writes two of them.
  2. Soft disconnect, core_en = 0; one window write while disabled.
  3. core_en = 1, reconnect, bus reset, ep_dis, re-arm for four packets of new data.
  4. The external DMA fills the region; the host reads the first packets.
Stimulus: INCR bursts of 16 rows with random data, one burst to the disabled window, bus reset after the re-enable, IN tokens.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  AXC-QUEUE | REQ-IF-007 | endpoint armed, two bursts written | both bursts OKAY, the request is raised before each | TB DR, AW | 2000 bus cycles | no request or an error response
  AXC-OFF | DEC-050 | core_en = 0 | o_dma_req low | TB DR | 100 bus cycles | the request stays high
  AXC-REFUSE | REQ-ERR-001 | burst to the window while the core is disabled | SLVERR and irq_raw.axi_err = 1 | TB AW, R | burst completes | OKAY or no flag
  AXC-ROOM | REQ-FUNC-042 | core_en = 1, endpoint re-armed | four bursts of 16 rows are accepted: the whole region is free | TB DR, AW | 2000 bus cycles per burst | a burst is held or no request
  AXC-NEW | REQ-FUNC-042 | IN tokens after the re-enable | DATA0, DATA1, DATA0, DATA1 with the new bytes only | TB XD | 400 CLK-PHY | bytes of the dropped packets
  AXC-CLEAN | REQ-ERR-001 | end of the test | irq_raw fifo_ovf, fifo_udf, axi_err, dma_err all 0 | TB R | end | an error flag set
  a_dmareq | REQ-IF-009 | every cycle | a request falls only on acknowledge, burst or core disable | TB assertion | same cycle | any other fall
Shared checkpoints also reached: DBU-VER, DBR-CHIRP, DBR-HS, DBU-ENUM.
Expected outcome: no byte written before the disable is ever sent; no error flag after the one refused burst is cleared.
Defect/fault targeted: queue in CLK-PHY not emptied on core disable while the credit counter is restored to the full size (BUG-062).
Checker/oracle: payload bytes written by the script itself, harness AXI master and USB monitor.
Reproducibility: cd tests/usb20; python gen_axs_coreoff.py 1; from verification:
  python env/scripts/regress.py full t_axs_coreoff
Waveform: none (not in the R-283 list).
Evidence: runs of t_axs_coreoff in sim/index.csv; review row in docs/testcase_review.csv.
AI-generated candidate (R-117).
"""
import sys
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
s = Scn('axs_coreoff', seed=seed)
R = s.rng
ADDR = 5
s.emit('WD', 20000)
d, _ = dev_bringup(s, address=ADDR, ep_regions=((0, 16), (1, 64), (2, 64), (3, 16), (4, 64)))


def windows():
    s.w('hsts', win_en=1)
    s.w('dma_cfg', burst_len=16, req_thr=16)
    s.w('dma_map', 0, region=1, dir_in=1, ch_en=1)


def arm():
    s.w('epi_xfr', 1, xsize=4 * 64, pkt_cnt=4)
    s.w('epi_ctl', 1, mps=64, type=BULK, ep_en=1, set_d0=1)
    s.idle_bus(200)


def put(data, resp=0):
    rows = [sum(data[4 * i + j] << (8 * j) for j in range(4)) for i in range(16)]
    s.emit('AW', 1, 0x0000, 16, resp, *rows)
    s.idle_bus(100)


windows()
arm()
s.chk('AXC-QUEUE')
for k in range(2):
    s.emit('DR', 0, 1, 2000)
    put(s.rnd(64))
s.emit('SG', 0, 0)
s.linestate(1)
s.w('dctrl', dev_addr=0, soft_conn=0)
s.idle_bus(600)
s.w('ctrl', core_en=0, dma_en=1, ahb_err_stop=1)
s.idle_bus(600)
s.chk('AXC-OFF')
s.emit('DR', 0, 0, 100)
s.wraw('irq_raw', 0, IRQ_ALL)
s.chk('AXC-REFUSE')
put(s.rnd(64), resp=2)
s.r('irq_raw', axi_err=1)
s.wraw('irq_raw', 0, IRQ_ALL)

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
s.w('epi_ctl', 1, mps=64, type=BULK, ep_dis=1)
s.poll('epi_ctl', 1, tries=400, active=0)
s.w('epi_int', 1, ep_dis=1)
s.wraw('irq_raw', 0, IRQ_ALL)
arm()
new = [s.rnd(64) for _ in range(4)]
s.chk('AXC-ROOM')
for k in range(4):
    s.emit('DR', 0, 1, 2000)
    put(new[k])
s.idle_bus(600)
s.chk('AXC-NEW')
d.tog_in[1] = 0
for k in range(4):
    d.in_(1, new[k])
    s.idle_bus(100)
s.chk('AXC-CLEAN')
s.r('irq_raw', fifo_ovf=0, fifo_udf=0, axi_err=0, dma_err=0)
print(s.save('ops/axs_coreoff_s%d.ops' % seed))
