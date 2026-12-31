"""t_axs_burst: AXI4 slave read bursts that are shorter or longer than the received packet.

Test ID and title: t_axs_burst (TEST-065) - one packet read by several bursts, by a longer burst, and a zero-length packet
Priority and rationale: P1. A read address loaded the row count of the whole packet again, and a burst past the packet end never got RVALID (BUG-090, BUG-091).
Purpose: show that every split of a packet over read bursts gives the packet once, that the packet is released once, and that no burst hangs.
Requirements and features: REQ-IF-007, 009; DEC-074. Features axi_slave, fifo_mgr.
DUT configuration and preconditions: builds dev_utmi8_axis and dev_ulpi_axis; high-speed device; receive region of 512 words; window 2 reads endpoint 2.
Software flow:
  1. Bring-up; hsts.win_en for window 2; arm endpoint 2 for the packets of the case.
  2. The host sends the packets; the external DMA waits for o_dma_req[2] and reads with the bursts of the case.
  3. Read irq_raw at the end.
Stimulus: argument 2 = case: ax512 (32 rows of 512 bytes in bursts of 16), ax100 (25 rows in two bursts of 16), axshort (18 bytes in a burst
  of 16), axzlp (zero-length packets, burst of 1 and 16), axone (single beats, two bursts), axctl (one burst per packet, the control).
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  AXB-DATA | REQ-IF-007, DEC-074 | read bursts of the case | the rows of the packet in order, zero after its last row, OKAY | TB AR | 4000 bus cycles | wrong data, SLVERR or no RVALID
  AXB-REQ | REQ-IF-009 | packet not completely read; packet completely read | o_dma_req high; high only if another packet waits | TB DR, DX | 600 bus cycles | early release or no release
  AXB-IRQ | REQ-IF-007 | end of the case | no fifo_ovf, axi_err or dma_err | TB R | end of test | a flag is set
Shared checkpoints also reached: DBU-VER, DBU-OFF, DBR-CHIRP, DBR-HS, DBU-ENUM.
Expected outcome: every received byte is read exactly once.
Known gaps (not checked, so not claimed): bursts of two windows that interleave inside one packet.
Defect/fault targeted: BUG-090 (row count loaded again by each read address), BUG-091 (no response past the packet end).
Checker/oracle: payload bytes chosen by the script, harness AXI master and USB monitor.
Reproducibility: cd tests/usb20; python gen_axs_burst.py 1 ax100; from verification: python env/scripts/regress.py full t_axs_burst
Waveform: none (not in the R-283 list).
Evidence: runs of t_axs_burst in sim/index.csv; review row in docs/testcase_review.csv.
AI-generated candidate (R-117).
"""
import sys
from devlib import *
case = sys.argv[2]
s = Scn('axs_burst_' + case, seed=int(sys.argv[1]))
s.emit('WD', 60000)


def words(b):
    b = list(b) + [0] * ((-len(b)) % 4)
    return [sum(b[4 * i + j] << (8 * j) for j in range(4)) for i in range(len(b) // 4)]


# ------------------------------------------------ AXI slave read window
def ax_setup(mps, lens):
    global d, ADDR
    ADDR = 9
    d, _ = dev_bringup(s, address=ADDR, rx_size=0x200, ep_regions=((0, 16), (1, 64), (2, 64), (3, 16), (4, 64)))
    s.w('hsts', win_en=1)
    s.w('dma_map', 2, region=2, dir_in=0, ch_en=1)
    s.w('dma_map', 3, region=4, dir_in=0, ch_en=1)
    s.w('epo_xfr', 2, xsize=sum(lens), pkt_cnt=len(lens))
    s.w('epo_ctl', 2, mps=mps, type=BULK, ep_en=1, set_d0=1)
    s.idle_bus(300)


def ax_out(p, tog):
    s.token(OUT, ADDR, 2); s.data(DATA1 if tog else DATA0, p); s.xh(ACK, tmo=400); s.idle_bus(150)


def ax_burst(w, first, beats, nbytes, ch=2):
    """One read burst: rows of the packet, zeros after its end; the last partial row is compared without its undefined bytes."""
    args = []
    for i in range(first, first + beats):
        if i < len(w):
            m = 0xFFFFFFFF
            if i == len(w) - 1 and nbytes % 4:
                m = (1 << (8 * (nbytes % 4))) - 1
            args += [w[i] & m, m]
        else:
            args += [0, 0xFFFFFFFF]
    s.emit('AR', 1, ch * 0x1000, beats, 0, *args)


def ax_read(p, bursts, more):
    w = words(p); i = 0
    for k, b in enumerate(bursts):
        s.emit('DR', 2, 1, 600)
        ax_burst(w, i, b, len(p)); i += b
    s.idle_bus(60)
    s.chk('AXB-REQ')
    s.emit('DX', 2, 1 if more else 0)


AX = {'ax512': (512, [(512, [16] * 8), (512, [16] * 8)]),
      'ax100': (512, [(100, [16, 16]), (64, [16]), (7, [2])]),
      'axshort': (64, [(18, [16]), (64, [16])]),
      'axzlp': (64, [(0, [1]), (64, [16]), (0, [16]), (8, [2])]),
      'axone': (64, [(16, [1, 1, 1, 1]), (12, [2, 2])]),
      'axctl': (64, [(64, [16]), (12, [3])])}

mps, pk = AX[case]
ax_setup(mps, [n for n, _ in pk])
data = [s.rnd(n) for n, _ in pk]
for i in range(0, len(pk), 2):                   # two packets are queued before the read
    grp = list(range(i, min(i + 2, len(pk))))
    s.chk('AXB-DATA')
    for k in grp:
        ax_out(data[k], k & 1)
    for k in grp:
        ax_read(data[k], pk[k][1], k != grp[-1])
s.chk('AXB-IRQ')
s.r('irq_raw', fifo_ovf=0, axi_err=0, dma_err=0)
print(s.save('ops/axs_burst_%s_s%s.ops' % ('_'.join(sys.argv[2:]), sys.argv[1])))
