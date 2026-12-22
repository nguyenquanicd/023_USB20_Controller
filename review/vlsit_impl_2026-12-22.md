# Implementation review of m_usb2 (023_USB20_Controller) - 2026-12-22

Severity scale of this file: the gate scale. Blocker = Critical, Major = High, Minor = Medium, Observation = Low. The bilingual report review/reference/impl_2026-12-22/REVIEW_USB20_IMPL_2026-12-22.md uses the Blocker scale (rule R-012). Incremental review: it supersedes review/vlsit_impl_2026-12-17.md, whose IDs are kept; RI-96 to RI-101, PB-59, F-064 and F-065 are new.

## 1. Summary

| Item | Value |
|---|---|
| Design | `m_usb2` (four wrappers), baseline 94dbf4b |
| Review | Implementation review |
| Date | 2026-12-22 |
| Review items | 101 |
| Items with issues | 58 |
| Potential bugs | 59 |
| Findings | 65 |
| Critical | 0 |
| High | 18 |
| Medium | 38 |
| Low | 9 |
| Waivable | 2 |
| Fixable | 62 |
| Engineer confirmed | 0 |
| Pending confirmation | 124 |

Incremental implementation review of the parameterised dual-role USB 2.0 controller (four wrappers: UTMI+ or ULPI, AXI4 master DMA or AXI slave windows) at HEAD 94dbf4b, after the 2026-12-17 review of b4e14d2. Since then only m_usb2_dma.sv (+74/-20 lines), m_usb2_lnkrx.sv (+12/-4) and 39 specification lines changed, for the formal fixes BUG-065 to BUG-068 and decisions DEC-055 to DEC-059. Those changes were reviewed line by line and are correct (RI-96 to RI-100). All 101 review items were re-checked at HEAD (40 pass, 58 issue, 3 not assessable); 59 potential bugs are open (6 Blocker, 30 Major) and 65 further findings. None of the 121 items open on 2026-12-17 was fixed or decided by the engineer; the code of 114 of them is byte-identical. Approved tests: Verilator lint adds no warning (T1); an unaligned buffer at the window top does not leave the window, refuting a candidate bug, but the DMA drives an unaligned ARADDR (T2, PB-51); the scatter-gather window credit leak PB-47 is confirmed on HEAD (T3c); a zero-length transmit descriptor ends a transfer with no status (T4, new PB-59); the BUG-067 hardening costs 24 flip-flops (T5). The six Blockers (PB-02, PB-03, PB-22, PB-34, PB-36, PB-41) remain, lint/SDC/synthesis are older than the RTL, no CDC or RDC run exists and the verification report is on INTEGRITY HOLD. Verdict: Not ready.

Verdict: Not ready.

## 2. Review items

| Item | Title | Result | Related |
|---|---|---|---|
| RI-01 | PID complement check, classification and undefined/unsupported PID handling | pass | none |
| RI-02 | CRC5 generator/checker: polynomial, seed, bit order, token and split widths | pass | none |
| RI-03 | CRC16 receive residual and transmit generation, 1 or 2 bytes per cycle | pass | none |
| RI-04 | RXError (bit-stuff) and EOP handling in the receiver | issue | PB-05 |
| RI-05 | Maximum data length 1024 bytes, babble, low-speed 8-byte limit | issue | PB-06, F-004 |
| RI-06 | Device turn-around: response start within 192 bit times, at least 8 bit times | issue | PB-01, F-002, F-003 |
| RI-07 | Host inter-packet delays: >=8 bit times after receive, >=88 between own packets, &lt;=192 response; FS/LS >=2 bit times | issue | PB-01, F-006 |
| RI-08 | Device response time-out window (ACK after IN data) in HS and FS | issue | PB-02, F-003 |
| RI-09 | Host response time-out window (PARA_USB2_RSP_TMO) in HS, FS, LS | issue | PB-03, F-002, F-003 |
| RI-10 | UTMI+ transmit: TXReady back-pressure, TXValid continuity, 16-bit TXValidH packing, abort | issue | PB-04, PB-07, F-005 |
| RI-11 | UTMI+ receive lanes 8/16-bit, odd byte counts, LineState pass-through, PIPE_PHY_IN | pass | none |
| RI-12 | Link loopback (lpbk): stream mux, PHY pins idle, good/bad counters | pass | PB-06 |
| RI-13 | Receive pipeline parameters PARA_USB2_PIPE_RX and PARA_USB2_PIPE_CRC: alignment and latency | pass | PB-01, F-002 |
| RI-14 | Link error events to the interrupt status (pid, crc, stuff, babble, timeout, FIFO underflow) | issue | PB-05, PB-07 |
| RI-15 | Token address and endpoint match, uninitialized endpoint, function address reset | issue | F-007, PB-18 |
| RI-16 | Data toggle on SETUP, OUT toggle mismatch and IN retry after a lost ACK | pass | none |
| RI-17 | PING and NYET rules of the high-speed bulk/control OUT endpoint | pass | none |
| RI-18 | STALL, halt and the protocol stall of a control endpoint after the next SETUP | issue | PB-10 |
| RI-19 | High-bandwidth isochronous PID sequencing (DATA2/DATA1/DATA0/MDATA) and isochronous PIDs | issue | PB-09, PB-15, F-009, F-008 |
| RI-20 | LPM EXT token decode, answer and L1 entry timing | issue | PB-11 |
| RI-21 | Test mode selectors, entry, exit and Test_SE0_NAK answer | issue | PB-16 |
| RI-22 | FIFO regions, pointer wrap, full/empty and NAK when no space | issue | PB-13 |
| RI-23 | Flush and ep_dis racing an in-flight transaction (software abort sequence) | issue | PB-08, PB-14, F-014 |
| RI-24 | Double buffering, dbuf and buf_cur | issue | F-010 |
| RI-25 | Automatic zero-length packet after a full last packet (zlp_en) | pass | F-011 |
| RI-26 | End on short packet and xsize residual of an OUT endpoint | pass | none |
| RI-27 | iso_inc for isochronous IN without data and received isochronous errors | issue | PB-17 |
| RI-28 | FIFO RAM parity: generation, check and abort behaviour | issue | PB-12, F-012, F-013 |
| RI-29 | Endpoint command edges (set_d0/set_d1/ep_en/set_nak) in the same cycle as a transaction commit | issue | PB-19 |
| RI-30 | SOF timer, SOF period, frame number rollover and microframe count | issue | PB-28, F-024 |
| RI-31 | Phase-locked SOF across selective suspend and L1 | issue | F-017, PB-30 |
| RI-32 | Channel scheduler: periodic before non-periodic, priority and pick pipeline | issue | F-016, PB-33 |
| RI-33 | 'Cannot finish before next SOF' check and 80 %/90 % periodic budget, frm_ovr | issue | F-015, PB-28 |
| RI-34 | SPLIT token fields, NYET and ERR handshakes from the hub, LS preamble path | issue | PB-26, F-019, PB-32 |
| RI-35 | Periodic (interrupt / isochronous) split transactions | issue | PB-22, PB-23, PB-24 |
| RI-36 | Bulk / control split transactions: SS retry, CS retry, 3-strike count, CS priority | issue | PB-25, PB-26, F-020 |
| RI-37 | Interval polling: poll_en, interval, NAK retry, poll_rep re-arm, poll_miss | issue | PB-27, F-018, PB-20 |
| RI-38 | ch_dis -> ch_halt | issue | PB-29 |
| RI-39 | Host OUT queue ordering with PARA_USB2_HOST_CHQ_EN = 0 / 1 | pass | none |
| RI-40 | Babble detection, no ACK, halt and report | issue | PB-21 |
| RI-41 | Error count and retry on time-out and CRC error, response time-out, data toggle, NAK/NYET/PING | issue | PB-20, PB-03, PB-31 |
| RI-42 | Host root-port reset length and reset recovery | issue | F-029, PB-36 |
| RI-43 | Host high-speed detection handshake (listen window, host chirp, end of sequence) | issue | PB-34, PB-35, PB-36, F-027 |
| RI-44 | Device chirp, K-J-K-J-K-J detection, speed after reset | pass | none |
| RI-45 | Host connect/disconnect detection in FS/LS and HS | issue | PB-37, F-030, F-027 |
| RI-46 | Device suspend entry and HS reversion | pass | none |
| RI-47 | Device remote wakeup idle time and resume length | issue | PB-38 |
| RI-48 | Host resume, remote-wake detection in suspend, SOF after resume | pass | PB-44 |
| RI-49 | Dual-role selection and role-change rule | pass | PB-37, PB-39 |
| RI-50 | Over-current filter, power-off latch and restore | pass | none |
| RI-51 | DrvVbus follow (UTMI+ pin and ULPI OTG Control) | pass | F-032 |
| RI-52 | ULPI TX CMD, RX CMD decode, register read/write and aborts | issue | PB-39, PB-40, PB-42, F-031 |
| RI-53 | ULPI response time through the adapter | not-assessable | none |
| RI-54 | ULPI low power entry, wake detector and exit | issue | PB-41, PB-40, F-026, F-027 |
| RI-55 | PHY mode rows (XcvrSelect, TermSelect, OpMode, pull-downs) and change on idle | issue | PB-43, PB-44 |
| RI-56 | ULPI ID from RX CMD bit 6 and OTG Control initialization | issue | PB-39, F-028 |
| RI-57 | UTMI+ SuspendM wake without CLK-PHY (m_usb2_utmilp) | issue | PB-45 |
| RI-58 | Timer constants at 60/30 MHz and with PARA_USB2_TSCALE | issue | PB-46 |
| RI-59 | Completeness of the BUG-050..053 and BUG-064 fixes | pass | none |
| RI-60 | AXI4 master address/data handshake and burst shape (INCR, &lt;=16 beats, 4 KB, WLAST) | issue | PB-51 |
| RI-61 | BRESP/RRESP error handling and recovery of the AXI4 master | issue | PB-48, F-034, F-040 |
| RI-62 | Scatter-gather descriptor read, write-back, pointer +8 and end of chain | issue | PB-47, PB-48, PB-52, F-035, F-036, PB-59 |
| RI-63 | DMA address window check before any AXI access | pass | PB-47 |
| RI-64 | End of a transmit job on ep_dis, ch_dis, halt, core_en fall and flush (BUG-054..062 fixes) | issue | PB-53 |
| RI-65 | Transmit job scheduling: no wait inside a job, EP0 first, host class queue owner | pass | none |
| RI-66 | rx_idle / tx_idle status and busy-to-idle causes | pass | F-041, PB-14 |
| RI-67 | AXI4 slave windows: FIXED/INCR bursts, SLVERR outside windows, multi-burst packets | issue | PB-49, PB-50, F-038 |
| RI-68 | o_dma_req / i_dma_ack handshake | issue | F-037 |
| RI-69 | Write window request versus free room, and flush during a write | pass | PB-53 |
| RI-70 | Bus-port CDC FIFOs and outstanding read bookkeeping | pass | none |
| RI-71 | Soft reset (swrst) with an AXI burst in progress | pass | none |
| RI-72 | Receive flush (fl_rx) with packets already announced to the bus side | issue | PB-14 |
| RI-73 | Isochronous IN throughput of the transmit fill | pass | F-039 |
| RI-74 | APB4 completer timing, PSLVERR, PSTRB and PPROT handling of m_vlsit_csr_usb2 | pass | F-048, F-055 |
| RI-75 | w1c versus hardware set and rwi versus hardware load in the same cycle | pass | none |
| RI-76 | o_int_usb registered level output | pass | PB-54 |
| RI-77 | Ordering of u2_irq_raw.ep_xfer/hc_xfer against the per-endpoint and per-channel flags | issue | PB-54 |
| RI-78 | i_ovrcur_n synchronizer, 16-cycle filter and o_vbus_pwr_en | pass | none |
| RI-79 | xq_free reporting and xq_ovf drop rule of the register command FIFO | pass | F-054 |
| RI-80 | Generation-tag rule for stale hardware updates | issue | PB-55, F-043, F-044 |
| RI-81 | Whole-word crossing and structures of every CLK-PHY/CLK-BUS crossing | pass | F-045, F-052 |
| RI-82 | Reset synchronizers and the soft reset (including BUG-063 fix for both FIFO sides) | pass | F-045, PB-55 |
| RI-83 | Test-mode reset override, scan clock-gate enable and FIFO RAM bypass | issue | PB-58, F-047 |
| RI-84 | m_usb2_cfgchk coverage of illegal parameter values | issue | PB-56, F-051 |
| RI-85 | HDS delivery configurations against the configuration check | issue | F-042 |
| RI-86 | Role and feature generate gating (unused logic absent) | issue | PB-57, F-050 |
| RI-87 | Derivation of the CSR bank counts | pass | none |
| RI-88 | HDS 6.2 port list and section 8 parameters against the four wrappers | pass | F-046, F-056 |
| RI-89 | PARA_USB2_TSCALE default and delivered-netlist rule | pass | F-053 |
| RI-90 | o_phy_rst_n reset value and u2_ctrl.phy_rst | issue | F-049 |
| RI-91 | RTL rule compliance evidence | not-assessable | F-052 |
| RI-92 | Verification environment requirements (checkers, BFMs, interoperability) | not-assessable | F-057 |
| RI-93 | Operation with asynchronous CLK-PHY (60/30 MHz) and CLK-BUS | pass | none |
| RI-94 | Timing constraints cover the RTL of 2026-12-09 | issue | F-058, F-059 |
| RI-95 | Implementation evidence is current for the reviewed RTL | issue | F-060, F-061, F-062, F-063 |
| RI-96 | BUG-065 fix: receive bytes outside RXActive (DEC-055) | pass | none |
| RI-97 | BUG-066 fix: transmit job with mps 0 and descriptor with len 0 (DEC-056, ERR-018) | issue | PB-59, F-064 |
| RI-98 | BUG-067 fix: AxLEN, AxCACHE and AxPROT held while an address waits for READY (DEC-057) | pass | none |
| RI-99 | BUG-068 fix: DMA window checked on whole AXI beats and start above wlim rejected (DEC-058) | pass | PB-51 |
| RI-100 | DEC-059 hardening: received packet with a tag outside the current role dropped (ERR-019) | pass | none |
| RI-101 | Evidence after the BUG-065..068 fixes (regression, formal, lint, test portability) | issue | F-062, F-063, F-065 |

### RI-01 PID complement check, classification and undefined/unsupported PID handling

- Scope: REQ-FUNC-002, REQ-ERR-001 (group A, link layer and UTMI+ interface)
- RTL: `rtl/m_usb2_lnkrx.sv:214-249`, `rtl/m_usb2_lnkrx.sv:283-309`, `rtl/m_usb2_lnkrx.sv:413-422`, `rtl/m_usb2_lnkrx.sv:475-480`, `rtl/m_usb2_lnkrx.sv:485-527`, `rtl/m_usb2_dev.sv:258-268`
- Behaviour: The first byte with RXValid[0]=1 after reg_got_pid=0 is the PID (w_first, lnkrx:214); reg_got_pid is cleared at the falling edge of RXActive (w_eop). w_pid_ok = (pid[3:0] == ~pid[7:4]) (lnkrx:276). p_com_cls maps all 16 PID codes: OUT/IN/SETUP/SOF/PING -> TOK, SPLIT -> SPLIT, 0000B -> EXT, DATA0/1/2/MDATA -> DATA, ACK/NAK/STALL/NYET/ERR(PRE) -> HS; any check failure forces CLS_NONE (lnkrx:299-300). At SOP with a bad check field reg_err_pid pulses one cycle later (lnkrx:471-472). A packet of class NONE produces no tok/spl/hs/dat event at EOP (default branch lnkrx:515-517), so it is ignored. After a valid EXT token reg_ext_pend forces the next packet to class ETK whatever its PID (lnkrx:280-281, 426-430). Every 4-bit code is a defined PID in REF-001 Table 8-1 plus the LPM EXT, so the default (undefined) branch of the case is unreachable; tokens of an unsupported type are filtered by the engines (device: w_tk_match requires ~i_tok_ext and an address match, dev:259-268; SPLIT never reaches the engines because o_spl_vld of lnkrx is not exported by m_usb2_lnk).
- Expected: REQ-FUNC-002 / REF-001 8.3.1: ignore packets whose check field is not the complement or whose PID is undefined; HDS section 9 line 1117 and ERR-001 (section 12 line 5305): packet ignored, pid_err event.
- Result: `pass`
- Related: none

### RI-02 CRC5 generator/checker: polynomial, seed, bit order, token and split widths

- Scope: REQ-FUNC-003 (group A, link layer and UTMI+ interface)
- RTL: `rtl/m_usb2_crc5.sv:32-42`, `rtl/m_usb2_lnkrx.sv:334-372`, `rtl/m_usb2_lnkrx.sv:492-504`, `rtl/m_usb2_lnktx.sv:137-155`
- Behaviour: m_usb2_crc5 runs an unrolled MSb-first LFSR with seed 11111B and poly 00101B (x^5 implicit, i.e. X^5+X^2+1), consuming i_data[0] first, which matches the LSb-first order of ADDR/ENDP and frame number. o_crc = ~reversed(remainder) so o_crc[0] is the inverted high-order remainder bit, the first CRC bit on the bus (crc5:41). The receiver builds {h1[2:0],h0} (11 bits) or {h2[2:0],h1,h0} (19 bits) from the first payload bytes (p_com_hdr, lnkrx:327-349) and compares the computed field with the received bits h1[7:3] / h2[7:3] (lnkrx:486, 492) instead of the residual 01100B; comparing the regenerated CRC is mathematically equivalent to the residual check. A token must also have exactly 2 bytes after the PID (w_cnt_fin==2) and a split exactly 3, else crc_err. The transmitter places the same o_crc in bits [15:11] (token) or [23:19] (split) of w_fb (lnktx:153-154). Formal equivalence t_fml_crc (a_crc5) is in the vplan.
- Expected: REQ-FUNC-003, REF-001 8.3.5.1: X^5+X^2+1, seed all ones, residual 01100B, inverted remainder sent high-order first; HDS section 9 line 1121.
- Result: `pass`
- Related: none

### RI-03 CRC16 receive residual and transmit generation, 1 or 2 bytes per cycle

- Scope: REQ-FUNC-003 (group A, link layer and UTMI+ interface)
- RTL: `rtl/m_usb2_crc16.sv:40-77`, `rtl/m_usb2_lnkrx.sv:311-332`, `rtl/m_usb2_lnkrx.sv:511-519`, `rtl/m_usb2_lnktx.sv:171-182`, `rtl/m_usb2_lnktx.sv:204-208`, `rtl/m_usb2_lnktx.sv:331-338`
- Behaviour: f_step8 shifts each byte LSb first into an MSb-first register with poly 0x8005 (X^16+X^15+X^2+1). The receiver seeds 0xFFFF at SOP in the same cycle (w_crc_base, lnkrx:306), runs the CRC over every payload byte including the two CRC bytes (lane 1 only when w_s_n==2), and at EOP declares data ok when the remainder equals 0x800D (=1000000000001101B), length >= 2 and no RXError (lnkrx:505-506). The two CRC bytes never reach the consumer thanks to the two-byte delay line (p_com_win, lnkrx:368-382). The transmitter seeds 0xFFFF when the request is taken in IDLE (lnktx:327), updates over payload chunks (lnktx:336-337, high lane only when w_pay_n==2) and sends o_tx_lo = rev(~crc[15:8]) then o_tx_hi = rev(~crc[7:0]), i.e. the inverted remainder MSb first inside LSb-first bytes (crc16:76-77). Zero-length: PID -> CRC with the seed gives 00 00 on the bus, which is the correct USB ZLP CRC. Odd lengths in 16-bit mode: the last chunk is one byte and i_high_en=0.
- Expected: REQ-FUNC-003, REF-001 8.3.5.2: X^16+X^15+X^2+1, seed all ones, residual 800DH; HDS section 9 line 1122.
- Result: `pass`
- Related: none

### RI-04 RXError (bit-stuff) and EOP handling in the receiver

- Scope: REQ-ERR-001, REQ-IF-001 (group A, link layer and UTMI+ interface)
- RTL: `rtl/m_usb2_lnkrx.sv:208-219`, `rtl/m_usb2_lnkrx.sv:413-422`, `rtl/m_usb2_lnkrx.sv:485-527`, `rtl/m_usb2_lnkrx.sv:532`
- Behaviour: EOP is the falling edge of RXActive as seen by the link (w_eop = reg_act_d & ~w_in_active, lnkrx:215). RXError sets reg_err_seen (at SOP it is loaded with the error of that cycle, later errors set it, lnkrx:411-414). At EOP, only if reg_in_pkt or a SOP in the same cycle (lnkrx:477), reg_err_stuf pulses with reg_err_seen/w_s_err and the tok/spl/hs valid pulses are suppressed and dat_ok forced to 0; a damaged token or data packet usually also raises crc_err in the same cycle (allowed by section 12 'simultaneous errors set their own flags'). reg_err_seen is not cleared at EOP; it is overwritten at the next SOP. Consequence: when the PHY raises RXError while RXActive=1 but before any RXValid byte (bit-stuff error inside SYNC/PID), no SOP happens, reg_in_pkt is still 0 from the previous packet, the EOP condition at lnkrx:477 is false, and the stuf_err event is lost (PB-05). RXValid without RXActive is formal item 1 and is not re-reported.
- Expected: HDS 6.3 line 940: RXError ends the packet as errored; section 12 ERR-003 line 5307: PHY RXError/bit-stuff error -> packet dropped, stuf_err; REQ-ERR-001 requires the bit-stuff event to reach the interrupt status.
- Result: `issue`
- Related: PB-05

### RI-05 Maximum data length 1024 bytes, babble, low-speed 8-byte limit

- Scope: REQ-FUNC-008, REQ-ERR-001 (group A, link layer and UTMI+ interface)
- RTL: `rtl/m_usb2_lnkrx.sv:59-61`, `rtl/m_usb2_lnkrx.sv:311-317`, `rtl/m_usb2_lnkrx.sv:490`, `rtl/m_usb2_lnkrx.sv:511-519`, `rtl/m_usb2_lnk.sv:196-215`, `rtl/m_usb2_dev.sv:304-306`, `rtl/m_usb2_host.sv:458`
- Behaviour: The 13-bit byte counter (PID excluded) saturates at 4095 (lnkrx:308-309). At EOP of a DATA packet, count > 1026 (1024 payload + 2 CRC) pulses o_err_babble (lnkrx:507-508); otherwise a residual mismatch pulses crc_err. o_dat_len = count-2 (12 bits, max 4093). o_dat_ok is computed only from length>=2, residual and RXError (lnkrx:505-506) and does NOT include the babble condition, so a >1026-byte packet with a correct CRC ends with dat_end=1, dat_ok=1 and err_babble=1 in the same cycle. The engines mask this with their own mps checks (dev w_o_bab dev:304, host w_bab host:458), but the loopback counters count that packet as both good and bad (lnk:199-200) (PB-06). There is no low-speed specific limit anywhere in the link or host: an LS channel relies only on the software-programmed mps for the 8-byte rule (F-004). Payload bytes are streamed to the FIFO as they arrive; the link has no overflow stop (HDS FSM 10.1.3 'rx error or overflow -> ERR' is not implemented as such, F-001).
- Expected: REQ-FUNC-008 / REF-001 8.3.4, 8.4.4: 0..1024 bytes, LS payload &lt;= 8 bytes; HDS section 9 line 1123; DEC-043 (babble flag for > 1024 bytes).
- Result: `issue`
- Related: PB-06, F-004

### RI-06 Device turn-around: response start within 192 bit times, at least 8 bit times

- Scope: REQ-FUNC-006 (group A, link layer and UTMI+ interface)
- RTL: `rtl/m_usb2_lnkrx.sv:219`, `rtl/m_usb2_lnkrx.sv:485-498`, `rtl/m_usb2_dev.sv:370-379`, `rtl/m_usb2_dev.sv:391-394`, `rtl/m_usb2_dev.sv:474-499`, `rtl/m_usb2_dev.sv:519-524`, `rtl/m_usb2_lnktx.sv:217-251`, `rtl/m_usb2_lnktx.sv:266-309`, `rtl/m_usb2_lnktx.sv:351-383`
- Behaviour: Cycle count from the cycle t0 in which the link sees RXActive low (PIPE_* = 0). Handshake after OUT data: t1 o_dat_end; dev OUT_RX sets reg_tx_req (t2); lnktx IDLE->PID (t3); 8-bit: PID emitted, TXValid at t4; 16-bit: the PID is only staged in reg_stg (packer default branch lnktx:245-248), FLUSH emits it at t4, TXValid at t5. IN data: t1 o_tok_vld; dev goes to IN_PREP with reg_prep=PARA_USB2_PREP_CYC=4 (dev:478), tx_req is set when reg_prep==1 (dev:492-497) -> t6; lnktx PID at t7; 8-bit TXValid at t8; 16-bit PID staged at t7, first word {d0,PID} emitted at t8, TXValid at t9. Each of PARA_USB2_PIPE_PHY_IN, PIPE_RX, PIPE_CRC adds one cycle. Lower bound (8 bit times HS / 2 FS) is always met in HS (>= 4 CLK). HDS 13 (line 5337-5343) budgets 14 CLK for the link at 8-bit and 4 CLK at 16-bit, and claims link paths of 3 (handshake) and 4 (IN data) stages. Actual: 8-bit 4/8 CLK (fits 14), 16-bit 5/9 CLK: 9 CLK + RX end delay 6 + TX start 2 = 17 CLK = 272 bit times > 192 for IN data, and 13 CLK for a handshake (PB-01). m_usb2_cfgchk does not forbid PIPE options with UTMI_W=16.
- Expected: REQ-FUNC-006, REF-001 7.1.18.2: device response within 192 bit times (12 CLK at 30 MHz); HDS section 13 turnaround table line 5339-5343 and ASM-028.
- Result: `issue`
- Related: PB-01, F-002, F-003

### RI-07 Host inter-packet delays: >=8 bit times after receive, >=88 between own packets, &lt;=192 response; FS/LS >=2 bit times

- Scope: REQ-FUNC-014 (group A, link layer and UTMI+ interface)
- RTL: `rtl/m_usb2_host.sv:87-91`, `rtl/m_usb2_host.sv:307-308`, `rtl/m_usb2_host.sv:721-768`, `rtl/m_usb2_host.sv:772-785`, `rtl/m_usb2_host.sv:809-817`, `rtl/m_usb2_lnktx.sv:384-385`
- Behaviour: After i_tx_done of an own packet the host loads reg_b2b with 7 (8-bit) or 2 (16-bit) in high-speed only and 0 in FS/LS (host:724, 752, 763), counts it down while reg_tx_pnd is set and then pulses reg_tx_req (host:810-817); with the lnktx IDLE->PID->emit latency this gives the measured 96 bit times of DEC-047 in 8-bit and about 7 CLK x 16 = 112 bit times in 16-bit, both >= 88. Host ACK after good IN data: w_data_ok at i_dat_end -> reg_tx_req next cycle (host:779-784) -> same 4 (8-bit) / 5 (16-bit) CLK link path as the device handshake, so the 16-bit host ACK has the same budget problem as RI-06 (PB-01). The 8 bit-time minimum after a received packet is met by construction in HS. In FS/LS there is no counter for the 2 bit-time idle minimum: b2b is 0 and the response path is 4-5 CLK (&lt; 1 FS bit time) after RXActive falls; the RTL relies on the PHY RX-end/EOP timing, which the HDS does not state (F-006).
- Expected: REQ-FUNC-014 / REF-001 7.1.18.1: HS >= 8 bit times after receive, >= 88 between own packets, &lt;= 192 response; FS/LS >= 2 bit times idle, &lt;= 7.5 bit times response; DEC-047.
- Result: `issue`
- Related: PB-01, F-006

### RI-08 Device response time-out window (ACK after IN data) in HS and FS

- Scope: REQ-FUNC-025, REQ-ERR-001 (group A, link layer and UTMI+ interface)
- RTL: `rtl/m_usb2_dev.sv:53-57`, `rtl/m_usb2_dev.sv:254`, `rtl/m_usb2_dev.sv:361-379`, `rtl/m_usb2_dev.sv:395-400`, `rtl/m_usb2_dev.sv:498-514`, `rtl/m_usb2_lnktx.sv:301-304`, `rtl/m_usb2_lnktx.sv:384-385`
- Behaviour: reg_tmo is reloaded with w_ack_tmo every cycle of IN_PREP and IN_TX (dev:498, 501) and counts down only in IN_ACK, entered on i_tx_done (dev:395-397). i_tx_done is the cycle after the PHY accepted the last byte with TXReady (lnktx:384-385), i.e. BEFORE the PHY has serialized that byte and the EOP. IN_ACK is left on w_ack_rx (i_hs_vld with PID ACK, which comes after the EOP of the host ACK plus one register stage), on w_wait_end (reg_tmo==0) or on a data SOP (dev:373); the timer does not stop when the host packet starts (RXActive). HS: 97 CLK (8-bit) / 48 CLK (16-bit) = 776/768 bit times from tx_done; minus the PHY tail this lands inside 736..816 and an HS ACK (48 bit times long, sent within 192) is always seen in time: pass. FS: 85 CLK (8-bit) / 42 CLK (16-bit) = 17 FS bit times from tx_done. A full-speed ACK alone lasts SYNC 8 + PID 8 + EOP 2-3 = 18-19 bit times (90-95 CLK) and the host turn-around adds >= 2 bit times, so i_hs_vld can never arrive before reg_tmo reaches 0: every non-isochronous FS IN ends in time-out, txr_cancel, epi_int.timeout (PB-02). The test bench does not pace TXReady at the FS byte rate, so this is not seen in simulation (F-003).
- Expected: REQ-FUNC-025 / REF-001 7.1.19.1: FS device times out between 16 and 18 bit times after its EOP measured to the START of the response (SYNC); HS 736..816 bit times; ERR-004.
- Result: `issue`
- Related: PB-02, F-003

### RI-09 Host response time-out window (PARA_USB2_RSP_TMO) in HS, FS, LS

- Scope: REQ-FUNC-025, REQ-ERR-001 (group A, link layer and UTMI+ interface)
- RTL: `rtl/m_usb2_host.sv:46-49`, `rtl/m_usb2_host.sv:453`, `rtl/m_usb2_host.sv:461-468`, `rtl/m_usb2_host.sv:520-545`, `rtl/m_usb2_host.sv:759-774`, `rtl/m_usb2_host.sv:786-789`, `rtl/m_usb2_core.sv:1260-1267`
- Behaviour: reg_tmo is reloaded with the constant PARA_USB2_RSP_TMO (default 160, not overridden by m_usb2_core:1260-1267, legal range 32..1023) in TOKEN/DATA/LPM_TOK and counts down in WAIT_HS/WAIT_IN after i_tx_done; for WAIT_IN the count stops once i_dat_sop has been seen (reg_rx_go, BUG-039). The value is independent of port speed (w_hs_mode) and of PARA_USB2_UTMI_W. HS 8-bit: 160 CLK = 1280 bit times; HS 16-bit: 160 CLK at 30 MHz = 2560 bit times; both exceed the 816 bit-time upper bound (should be 92..102 / 46..51 CLK). LS (bit = 40 CLK at 60 MHz): 160 CLK = 4 LS bit times, shorter than an LS SYNC (8 bit times = 320 CLK); the earliest i_dat_sop of an LS device is about (tail 11 + turn-around 2..6.5 + SYNC/PID 16) x 40 = 1160..1340 CLK, larger even than the maximum legal parameter 1023, so every LS IN, OUT or SETUP transaction times out. FS: WAIT_HS waits for i_hs_vld (end of the handshake) with no rx_go hold: tail ~11 + turn-around 2..7.5 + handshake 18-19 bit times = 31..37.5 bit times = 155..190 CLK, so a compliant FS device answering after ~2 bit times is borderline and later answers are timed out (PB-03). DEC-047 and DEC-043 do not cover this; the parameter is not in HDS section 8 (F-002).
- Expected: REQ-FUNC-025 / REF-001 7.1.19.1-2, 8.7.2: HS host time-out after >= 736 and &lt;= 816 bit times; FS/LS host waits at least 18 bit times; HDS line 209.
- Result: `issue`
- Related: PB-03, F-002, F-003

### RI-10 UTMI+ transmit: TXReady back-pressure, TXValid continuity, 16-bit TXValidH packing, abort

- Scope: REQ-IF-001, REQ-IF-002, REQ-ERR-001 (group A, link layer and UTMI+ interface)
- RTL: `rtl/m_usb2_lnktx.sv:119-135`, `rtl/m_usb2_lnktx.sv:215-251`, `rtl/m_usb2_lnktx.sv:266-309`, `rtl/m_usb2_lnktx.sv:351-387`, `rtl/m_usb2_phyif_utmi.sv:146-150`, `rtl/m_usb2_core.sv:898-902`, `rtl/m_usb2_core.sv:984-986`
- Behaviour: reg_o_data/reg_o_valid hold until i_tx_ready; a new word is loaded in the acceptance cycle (w_out_free = ~valid / ready), so TXValid stays high across a packet as long as the generator has a chunk every cycle. 16-bit: the packer pairs bytes, the PID is staged first, only the last word may have valid=01 (TXValidH=0), so odd byte counts are correct and TXValidH is never low inside a packet. phyif_utmi drives pins straight from the link flops; TXValidH and the high byte are forced to 0 in 8-bit builds. Abort sources: i_tx_abort (tied to 0 in the UTMI build, core:902) and a 16-cycle starvation of the payload source in PAY (lnktx:121). (a) If the PHY never raises TXReady, lnktx stays in PID..WAIT with TXValid high forever, o_tx_done/o_tx_fail never pulse, the device engine sits in RSP/IN_TX and the host in TOKEN/DATA; there is no time-out and no PHY error flag although HDS 6.3 line 939 requires 'count a timeout, report PHY error' (PB-04, F-005). (b) If the payload source drops i_src_vld for 1..15 cycles inside PAY, w_step=0, the held word is accepted and reg_o_valid falls (lnktx:379): TXValid drops mid-packet (the PHY sends EOP), then when the source returns the remaining payload and CRC are sent as a new TXValid burst without a PID; o_starve/fifo_udf only fire at 16 cycles and only in device builds (host has no starve input, core:1245 sets w_dev_evt_udf=0 without device) (PB-07). The design intent is that the FIFO only starts a packet when the whole payload is stored, so (b) needs a FIFO/RAM-arbitration fault to trigger.
- Expected: HDS 6.3 line 939 and SVA-001: TXValid stays high until TXReady accepted every byte; PHY dropping TXReady -> hold data, count a time-out, report PHY error; UTMI+ (REF-006) TXValid low ends the packet; REQ-ERR-001 FIFO underflow event.
- Result: `issue`
- Related: PB-04, PB-07, F-005

### RI-11 UTMI+ receive lanes 8/16-bit, odd byte counts, LineState pass-through, PIPE_PHY_IN

- Scope: REQ-IF-001, REQ-IF-002 (group A, link layer and UTMI+ interface)
- RTL: `rtl/m_usb2_phyif_utmi.sv:115-144`, `rtl/m_usb2_phyif_utmi.sv:152-159`, `rtl/m_usb2_lnkrx.sv:213-235`, `rtl/m_usb2_lnkrx.sv:374-390`
- Behaviour: phyif_utmi forwards DataIn, {RXValidH & wide, RXValid}, RXActive, RXError and LineState, optionally through one register stage (PARA_USB2_PIPE_PHY_IN); in 8-bit builds the high lane and RXValidH are forced to 0, DataBus16_8 = wide. The link takes lane 1 only when both RXValid and RXValidH are high (w_v1, lnkrx:213); in the first cycle of a packet the low byte is the PID and the high byte (if valid) is payload byte 0 ({w_first,v1,v0}=111 -> one payload byte from [15:8]); in the last cycle of an odd-length packet RXValidH=0 gives one byte. The delay line holds the last two bytes of the stream (w_tot-w_out_n), so CRC bytes split across lanes are dropped correctly in both alignments. LineState is passed unfiltered to the speed engine, i.e. the link relies on the PHY filtering of UTMI+ Table 1 as REQ-IF-002 states. BitStuffEnable is 1 and BitStuffEnableH = wide. Sim evidence: t_rand_dev16_traffic odd/even lengths (vplan REQ-IF-002, passing).
- Expected: REQ-IF-002 / REF-006 2.1.1: 8-bit 60 MHz or 16-bit 30 MHz, RXValidH qualifies the high byte, LineState used after PHY filtering; HDS 6.3 line 940.
- Result: `pass`
- Related: none

### RI-12 Link loopback (lpbk): stream mux, PHY pins idle, good/bad counters

- Scope: REQ-FUNC-035 (group A, link layer and UTMI+ interface)
- RTL: `rtl/m_usb2_lnk.sv:114-122`, `rtl/m_usb2_lnk.sv:196-219`, `rtl/m_usb2_spd.sv:908-913`, `rtl/m_usb2_core.sv:1004-1007`, `rtl/m_usb2_core.sv:1386-1405`, `rtl/m_usb2_core.sv:1744`, `rtl/m_usb2_core.sv:1780`
- Behaviour: With u2_ctrl.lpbk=1 the internal TXReady is forced to 1, o_phy_tx_valid is forced to 00 (TXValid idle) and the receiver gets the transmit word stream with RXActive = tx_valid[0] and RXError=0 (lnk:116-122). Because ready=1, the packer emits a word every cycle, so RXActive is continuous inside a packet and falls after the last word, giving a clean EOP; in 16-bit the staging cycle of the PID precedes the first word so no gap appears. The speed engine forces XcvrSelect 01b, TermSelect 1, OpMode 01b (non-driving), matching HDS 6.3 table row line 982. Counters: 12-bit, saturating at 4095, cleared by the rising edge of u2_lpbk_sts.clr (core:1405); good = tok/spl/hs valid or data end with ok; bad = pid/crc/stuf/babble error or data end with ~ok. A data packet longer than 1026 bytes with a correct CRC increments both counters (dat_ok does not exclude babble, PB-06); normal loopback traffic (&lt;= 1024 bytes) is counted once. Evidence: t_dir_loopback (r0528) in the vplan.
- Expected: REQ-FUNC-035, ASM-023, HDS line 982 and WF-037: transmit bytes looped into the receiver, PHY pins idle (non-driving), 12-bit good/bad counters saturating at 4095.
- Result: `pass`
- Related: PB-06

### RI-13 Receive pipeline parameters PARA_USB2_PIPE_RX and PARA_USB2_PIPE_CRC: alignment and latency

- Scope: REQ-FUNC-006, REQ-IF-002 (group A, link layer and UTMI+ interface)
- RTL: `rtl/m_usb2_lnkrx.sv:193-211`, `rtl/m_usb2_lnkrx.sv:237-280`, `rtl/m_usb2_lnkrx.sv:393-441`, `rtl/m_usb2_lnk.sv:124-129`, `rtl/m_usb2_core.sv:989-993`
- Behaviour: PIPE_RX registers data/valid/active/err together before stage A, so reg_act_d, w_first and w_eop are all computed on the delayed signals and stay aligned. PIPE_CRC registers the stage-A results (sop, PID byte, lane count, lane bytes, eop, err) as one group (reg_s_*), so the SOP initialisation of count/CRC/header/delay line and the EOP decision see the same cycle relationship as without the stage; reg_in_pkt and the event block use only w_s_* signals. o_rx_busy uses the un-piped w_in_active/reg_act_d/reg_in_pkt and therefore stays high through the extra stage. Each option adds exactly one CLK to every response path (RI-06). The parameters are passed through core and lnk unchanged. Functionally consistent; the only concern is the turn-around budget in 16-bit mode (PB-01) and the missing section 8 entries and cfgchk guard (F-002).
- Expected: DEC-003 (HDS line 5833): each option adds one cycle; 16-bit configuration needs no extra pipeline stage (section 13 line 5343).
- Result: `pass`
- Related: PB-01, F-002

### RI-14 Link error events to the interrupt status (pid, crc, stuff, babble, timeout, FIFO underflow)

- Scope: REQ-ERR-001 (group A, link layer and UTMI+ interface)
- RTL: `rtl/m_usb2_lnkrx.sv:465-527`, `rtl/m_usb2_lnk.sv:187-190`, `rtl/m_usb2_core.sv:1213-1214`, `rtl/m_usb2_core.sv:1245`, `rtl/m_usb2_core.sv:1755-1770`
- Behaviour: The link error pulses o_err_pid/crc/stuf/babble are one-cycle registered pulses that go straight into w_set_irq_raw bits 8, 9, 10, 12 (core:1768-1769); timeout (bit 11) is the OR of the device epi_int and host hc_int timeout sets; fifo_udf (bit 14) is w_dev_evt_udf, derived from the link o_tx_starve only in device-capable builds (core:1213-1214); in a host-only build it is tied 0 (core:1245) so a host OUT payload starvation is never reported as underflow (PB-07). axi_err/dma_err (bits 15-16) are 0 in the CLK-PHY vector and come from the bus side (outside group A). Bit-stuff errors occurring before the PID byte are lost (PB-05). Each flag is W1C in u2_irq_raw as in the CSR JSON.
- Expected: REQ-ERR-001 and section 12 ERR-001..ERR-006: PID, CRC, bit-stuff, time-out, babble, FIFO overflow/underflow flags in the interrupt status.
- Result: `issue`
- Related: PB-05, PB-07

### RI-15 Token address and endpoint match, uninitialized endpoint, function address reset

- Scope: REQ-FUNC-001, REQ-FUNC-007 (group B, device engine and FIFO manager)
- RTL: `rtl/m_usb2_dev.sv:256-272`, `rtl/m_usb2_dev.sv:274-281`, `rtl/m_usb2_dev.sv:300-306`, `rtl/m_usb2_dev.sv:317-350`, `rtl/m_usb2_dev.sv:459-469`, `rtl/m_usb2_dev.sv:679-682`, `rtl/m_usb2_core.sv:1147-1219`, `rtl/m_usb2_core.sv:1776`
- Behaviour: w_tk_match (dev:259-260) = tok_vld & ~tok_ext & i_dev_act & (tok_fld[6:0] == u2_dctrl.dev_addr) & (EP &lt; PARA_USB2_NEP1); a token to an endpoint number the build does not have is ignored (no answer, BUG-005 fix). A token to an endpoint that exists in hardware but was never configured/armed is NOT ignored: OUT latches reg_o_accept = 0 (act=0 at reset, nak=1 at reset) and is answered NAK by p_com_rsp default branch; IN finds reg_have_i = 0 and answers NAK (or ZLP DATA0 if type field = iso); PING answers NAK. Exception: an OUT with data to an endpoint whose mps field is still 0 hits w_o_bab (len > 0 > mps) and gets no handshake at all. dev_addr comes straight from the CSR shadow; the only hardware clear of u2_dctrl is rmt_wake (core:1776), so a USB bus reset does not return the function address to 0 nor reset endpoint state; the driver must do it on the busrst interrupt (10 ms TRSTRCY is available). SETUP is matched on any endpoint number without a type check (dev:262, 468): a SETUP to a bulk/interrupt endpoint is written into the receive region, ACKed and raises epo_int.setup, but the toggle/NAK update of dev:679-682 is done only for EP0. EP0 is always present (NEP1 >= 2 by the parameter range) but its control nature depends on the software type field (reset 0 = control).
- Expected: REQ-FUNC-001 / USB 2.0 8.3.2 and 9.1.1: the device returns to the Default state with address 0 on bus reset and ignores tokens whose address or endpoint does not match an initialized endpoint. DEC-042 (FND-001) accepts NAK for an existing never-enabled endpoint, but the requirement text was not updated. USB 2.0 8.5.3: SETUP is defined only for control endpoints.
- Result: `issue`
- Related: F-007, PB-18

### RI-16 Data toggle on SETUP, OUT toggle mismatch and IN retry after a lost ACK

- Scope: REQ-FUNC-004 (group B, device engine and FIFO manager)
- RTL: `rtl/m_usb2_dev.sv:299-306`, `rtl/m_usb2_dev.sv:317-350`, `rtl/m_usb2_dev.sv:360-363`, `rtl/m_usb2_dev.sv:486-518`, `rtl/m_usb2_dev.sv:652-740`, `rtl/m_usb2_fifo.sv:591-653`
- Behaviour: SETUP: w_pid_ok requires DATA0 (dev:300); reg_o_accept for SETUP ignores act/nak/stall and needs only w_o_space (dev:468); the commit (w_commit) raises w_hit_setup and, for EP0 only, forces reg_dpid_i[0]=1, reg_dpid_o[0]=1 and clears both NAK flags (dev:679-682, 725-728) so the data/status stage starts with DATA1; xsize/pkt_cnt are untouched because w_hit_o_commit excludes SETUP. A SETUP without room is not answered (case 5'b001?? sends only when accepted), so the host retries. OUT: a toggle mismatch with reg_o_accept=1 takes branch 5'b0001? = ACK while o_rxw_ok=0 rolls the packet back in the FIFO and no counter or toggle changes (correct duplicate handling after a lost ACK). IN: the toggle flips only on reg_txr_commit, which is generated on the host ACK in IN_ACK (dev:510-511); a time-out (reg_tmo 97/48 HS, 85/42 FS cycles, from tx_done) gives txr_cancel, reader reg_rd_act=0 and reg_rptr unchanged, so the next IN resends the same rows with the same PID. Leaving IN_ACK because a new token arrives also leaves the toggle unchanged (no commit); the stale reader is re-initialised by the next txr_start. Time-out values sit inside 736-816 HS bit times as claimed.
- Expected: REQ-FUNC-004, USB 2.0 8.6.1-8.6.4: SETUP always DATA0, ACK, sequence bits of both directions set so the next data stage is DATA1; a retried packet keeps its toggle; a duplicate OUT is ACKed and discarded.
- Result: `pass`
- Related: none

### RI-17 PING and NYET rules of the high-speed bulk/control OUT endpoint

- Scope: REQ-FUNC-005 (group B, device engine and FIFO manager)
- RTL: `rtl/m_usb2_dev.sv:274-281`, `rtl/m_usb2_dev.sv:307-315`, `rtl/m_usb2_dev.sv:339-343`, `rtl/m_usb2_dev.sv:470-473`, `rtl/m_usb2_dev.sv:532-538`, `rtl/m_usb2_fifo.sv:246-249`, `rtl/m_usb2_fifo.sv:489-494`
- Behaviour: PING (dev:532-538): STALL when the endpoint stall bit is set, ACK when act & ~nak & w_o_space (registered free rows of queue 0 >= ceil(mps/row bytes) and a free entry in the 8-deep packet length queue), else NAK; the FSM goes IDLE->RSP->IDLE on tx_done. OUT data accepted: branch 5'b00001 answers NYET when i_speed_hs & type in {control, bulk} & i_rx_free &lt; rows of one mps, else ACK; interrupt and iso endpoints never get NYET. i_rx_free is the registered value of size - committed rows - rows of the open packet, so at i_dat_end it excludes the last partial row still in the assembler and the PLQ fullness is not considered; the result can be ACK where NYET would be exact. This is only advisory: the next OUT/PING evaluates w_o_space again and NAKs, so no data is lost and no protocol rule is broken (USB 8.5.1 allows ACK followed by NAK). NYET is reported in epo_int.nyet only with a commit. DEC-026 double-subtraction fix is in place (w_free_after = i_rx_free).
- Expected: REQ-FUNC-005, USB 2.0 8.5.1 and Table 8-1: HS bulk/control OUT answers PING with ACK/NAK (STALL when halted) and answers accepted data with NYET when it cannot take another max packet.
- Result: `pass`
- Related: none

### RI-18 STALL, halt and the protocol stall of a control endpoint after the next SETUP

- Scope: REQ-FUNC-004, REQ-FUNC-007 (group B, device engine and FIFO manager)
- RTL: `rtl/m_usb2_dev.sv:277`, `rtl/m_usb2_dev.sv:284`, `rtl/m_usb2_dev.sv:324-330`, `rtl/m_usb2_dev.sv:371-376`, `rtl/m_usb2_dev.sv:525-531`, `rtl/m_usb2_dev.sv:742-758`, `rtl/m_usb2_core.sv:1781`
- Behaviour: The stall bit [13] of u2_epi_ctl / u2_epo_ctl is read directly from the CSR shadow (dev:277, 284). IN token with stall -> STALL handshake and epi_int.stall (dev:525-531, 587); OUT data to a stalled endpoint -> STALL after a good data packet (bad CRC still no answer) and epo_int.stall; PING -> STALL; SETUP is exempt (reg_o_stall & ~reg_is_setup, accept ignores stall), which is right. The hardware never clears the stall bit: the command clear masks o_epi_ctrl_clr / o_epo_ctrl_clr only cover bits 22:17 (dev:757-758) and the core wires only those masks (core:1781). Cycle trace: EP0 IN stall=1 left from a protocol stall of the previous request; host sends SETUP (accepted, ACKed, dpid_i[0]=1); host sends IN for the data stage a few microseconds later; w_i_stall is still 1 -> STALL is returned before the driver could see the setup flag through the update FIFO scanner (up to ~190 CLK-PHY cycles) and the interrupt, so the new control transfer fails.
- Expected: CSR workbook u2_epi_ctl.stall / u2_epo_ctl.stall: 'hardware clears it for a control endpoint after the next SETUP'; USB 2.0 8.5.3.4: a protocol stall lasts until the next SETUP.
- Result: `issue`
- Related: PB-10

### RI-19 High-bandwidth isochronous PID sequencing (DATA2/DATA1/DATA0/MDATA) and isochronous PIDs

- Scope: REQ-FUNC-009 (group B, device engine and FIFO manager)
- RTL: `rtl/m_usb2_dev.sv:283-293`, `rtl/m_usb2_dev.sv:299-302`, `rtl/m_usb2_dev.sv:474-480`, `rtl/m_usb2_dev.sv:617-639`, `rtl/m_usb2_dev.sv:683-690`
- Behaviour: IN: w_mult = (mult field == 0) ? 1 : mult field (dev:292, 628), w_rem = w_mult - reg_txn_i; PID = DATA2 if rem>=3, DATA1 if rem==2, else DATA0, used only when type==iso and high speed (w_hb). reg_txn_i is cleared on every SOF and incremented on each commit; w_have_c forbids a packet when reg_txn_i >= w_mult, so the extra IN gets a zero-length DATA0 and iso_inc. Hence field value 3 gives DATA2,DATA1,DATA0; value 2 gives only DATA1,DATA0 then ZLP; value 1 gives DATA0 only. The CSR workbook defines mult as 'transactions minus one' (0=1, 1=2, 2=3, 3 reserved) and WF-028 says mult=2 produces DATA2,DATA1,DATA0; DEC-017 and the tests (gen_dev_iso_int_mix.py mult=3) use the RTL encoding. Full-speed iso IN (w_hb=0) takes the PID from reg_dpid_i, which toggles on every iso commit (dev:689), so successive FS iso packets alternate DATA0/DATA1. OUT: w_pid_ok = 1 for iso, mult is not used, MDATA/DATAx sequence is not checked and a missing transaction of a high-bandwidth microframe is not flagged.
- Expected: REQ-FUNC-009, USB 2.0 5.9.2 and Table 8-1; CSR u2_epi_ctl.mult (minus-one encoding); WF-028; USB 2.0 5.6/8.6.5: full-speed isochronous uses DATA0 only.
- Result: `issue`
- Related: PB-09, PB-15, F-009, F-008

### RI-20 LPM EXT token decode, answer and L1 entry timing

- Scope: REQ-FUNC-021 (group B, device engine and FIFO manager)
- RTL: `rtl/m_usb2_dev.sv:266-272`, `rtl/m_usb2_dev.sv:371-376`, `rtl/m_usb2_dev.sv:481-485`, `rtl/m_usb2_dev.sv:539-545`, `rtl/m_usb2_spd.sv:375-381`, `rtl/m_usb2_spd.sv:398-408`, `rtl/m_usb2_spd.sv:555-567`
- Behaviour: w_tk_lpm needs the extended token (i_tok_ext), SubPID 0011b, i_dev_act, lpm_cfg.lpm_en_rt, the EXT token address == dev_addr with endpoint 0 (i_tok_efld) and resp != 3 (no response). bmAttributes are decoded as bLinkState [3:0], HIRD [7:4], bRemoteWake [8]. Answer: STALL when bLinkState != 0001b or resp=2, NYET for resp=1, ACK for resp=0; reg_lpm_vld pulses only for ACK with L1 and is issued in the same edge as the ACK request. In m_usb2_spd the pulse sets reg_l1_go and loads reg_htmr with 5 us; only the DV_HS state tests reg_l1_go & htmr==0 (spd:401-405) and enters DV_SUSP, i.e. about 5 us after the ACK, inside the 10 us of the requirement. The DV_FS state (spd:376-381) tests only the reset SE0 and the 3 ms idle; reg_l1_go is not cleared there. So a full-speed device ACKs the LPM token (and reports lpm_evt) but stays active and enters ordinary suspend only after 3 ms of idle; l1_state is not set and the L1 timing is violated.
- Expected: REQ-FUNC-021 and LPM ECN (REF-008 2.1, 2.2, 4.1): after an ACK the device begins L1 within 10 us; LPM applies to high-speed and full-speed devices.
- Result: `issue`
- Related: PB-11

### RI-21 Test mode selectors, entry, exit and Test_SE0_NAK answer

- Scope: REQ-FUNC-022 (group B, device engine and FIFO manager)
- RTL: `rtl/m_usb2_spd.sv:267-274`, `rtl/m_usb2_spd.sv:398-408`, `rtl/m_usb2_spd.sv:623-646`, `rtl/m_usb2_spd.sv:981-985`, `rtl/m_usb2_dev.sv:525-531`, `rtl/m_usb2_dev.sv:630-632`, `rtl/m_usb2_core.sv:1042-1073`
- Behaviour: w_test_mode = u2_dctrl.test_mode (device) and w_test_on = mode != 0 & core_en & mode &lt;= 4 (device) or &lt;= 5 (host); reserved selectors are ignored (BUG-020). Entry is immediate once the CSR write reaches CLK-PHY; the invalid-selector request error is a driver duty (SetFeature is handled by software). DV_HS holds while w_test_on. Test_Packet: a 53-byte DATA0 packet through the link every 100 us (spd:623-646) and the device engine is idle (o_dev_act=0). Test_SE0_NAK: o_dev_act stays 1 and o_test_nak forces reg_have_i to 0, so a bulk/interrupt IN gets NAK, but an iso IN gets a zero-length DATA0 and a stalled IN gets STALL (dev:525-531). w_test_on is a combinational function of the live CSR field and core_en, so writing test_mode=0 (or clearing core_en) leaves the test mode without reset or power cycle.
- Expected: REQ-FUNC-022 and USB 2.0 7.1.20 / 9.4.9: the mode is left only by power cycle or reset (OP-011 'stay until reset'); Test_SE0_NAK answers any valid IN with NAK.
- Result: `issue`
- Related: PB-16

### RI-22 FIFO regions, pointer wrap, full/empty and NAK when no space

- Scope: REQ-FUNC-026, REQ-FUNC-027 (group B, device engine and FIFO manager)
- RTL: `rtl/m_usb2_fifo.sv:231-239`, `rtl/m_usb2_fifo.sv:246-249`, `rtl/m_usb2_fifo.sv:288-306`, `rtl/m_usb2_fifo.sv:407-415`, `rtl/m_usb2_fifo.sv:418-484`, `rtl/m_usb2_fifo.sv:530-585`, `rtl/m_usb2_fifo.sv:591-653`, `rtl/m_usb2_core.sv:1356-1375`, `rtl/m_usb2_dev.sv:274-281`, `rtl/m_usb2_dev.sv:617-639`
- Behaviour: One RAM, regions from u2_fifo_rx, u2_epi_buf, u2_fifo_hnp/hpt converted from words to rows (core:1356-1375, fifo:231-239). Pointers are region-relative and wrap with wrap_ptr (sum >= size -> sum - size). Receive: an OUT/SETUP is accepted only when registered free rows >= ceil(mps/row) and the PLQ has a free entry (else NAK); each full row is written only while size - cnt - open rows != 0, otherwise ovf is set and the packet rolls back (fifo:448-459). Transmit: the device starts an IN only when the committed rows of the queue cover the packet (reg_have_i); bus writes wait while cnt + wpend >= size (w_bus_q_full); rows are released only on the ACK commit. Gap: the end-of-packet partial-row flush (fifo:465-478) writes the last 1..3 (or 1..7) bytes without the free-row test. With an oversize packet of floor(len/row) full rows = exactly the free rows (e.g. mps=512, free=128 rows, host sends 513..515 bytes) no full-row overflow fires, and the partial row is written to row base+wptr+128, i.e. onto the oldest unread row of the ring; the packet is then rolled back (bab), but the RAM row of an earlier, still unread packet is corrupted.
- Expected: REQ-FUNC-027 (never overwrite unread data, NAK when no space), SVA-004, HDS 10.4 backpressure, 10.5 collisions.
- Result: `issue`
- Related: PB-13

### RI-23 Flush and ep_dis racing an in-flight transaction (software abort sequence)

- Scope: REQ-FUNC-027 (group B, device engine and FIFO manager)
- RTL: `rtl/m_usb2_dev.sv:486-518`, `rtl/m_usb2_dev.sv:749-751`, `rtl/m_usb2_dev.sv:757`, `rtl/m_usb2_core.sv:1391-1404`, `rtl/m_usb2_fifo.sv:497-526`, `rtl/m_usb2_fifo.sv:540-583`, `rtl/m_usb2_fifo.sv:591-626`, `rtl/m_usb2_fifo.sv:672-687`
- Behaviour: ep_dis: the edge clears reg_act_i at once and raises epi_int.ep_dis in the same cycle (dev:751), while an IN already in IN_PREP/IN_TX/IN_ACK continues. The HDS 11.2 abort sequence is 'set ep_dis, wait for ep_dis, flush the transmit region'. A flush (register path core:1391-1404 or ordered OP_FLUSH) resets reg_wptr/rptr/cnt/wpend/cr of the queue (fifo:558-563) but not the reader (reg_rd_act, reg_rd_q, reg_rd_rows). When the host ACK then arrives, reg_txr_commit -> w_txc_q -> reg_cnt &lt;= 0 - reg_rd_rows wraps to a huge value, reg_rptr &lt;= rd_rows, reg_cr += rd_rows (spurious credit). Afterwards reg_have_i is true for any length (stale rows are sent on the next arm) and w_bus_q_full stays true (DMA write stalls). Receive side: fl_rx (core:1391, 1404 -> queue 0) resets reg_cnt[0], reg_wptr[0], reg_rptr[0] and reg_rd_off but not the packet length queue (reg_plq_rd/wr/cnt/rep, fifo:497-526) nor reg_rx_rows/reg_rx_wptr; each later OP_POP of a stale PLQ entry subtracts w_rows_head from reg_cnt[0]=0 (underflow), and a packet open during the flush commits reg_wptr[0] &lt;= old reg_rx_wptr while rptr=0.
- Expected: REQ-FUNC-027: never read unwritten data or overwrite unread data; CSR fl_rx 'discards all data in the receive region'; CSR ep_dis 'stops the endpoint after the current packet'; DEC-050 flush semantics.
- Result: `issue`
- Related: PB-08, PB-14, F-014

### RI-24 Double buffering, dbuf and buf_cur

- Scope: REQ-FUNC-029 (group B, device engine and FIFO manager)
- RTL: `rtl/m_usb2_dev.sv:162`, `rtl/m_usb2_dev.sv:168`, `rtl/m_usb2_dev.sv:690`, `rtl/m_usb2_dev.sv:733`, `rtl/m_usb2_dev.sv:743-746`, `rtl/m_usb2_fifo.sv:530-585`
- Behaviour: There is no split of a region into two buffers: dbuf [25] and PARA_USB2_DBUF_EN are not read anywhere in m_usb2_dev or m_usb2_fifo. reg_buf_i / reg_buf_o toggle on every committed packet regardless of dbuf (dev:690, 733) and are published as buf_cur [27] (dev:743-746). The overlap of refill and bus use comes from the ring queue: a region of two or more max packets lets the DMA write packet n+1 while packet n is sent, because reads use committed rows and writes wait only on cnt+wpend >= size. This is the behaviour decided in DEC-040 (dbuf/buf_cur informational). With dbuf=0 buf_cur still toggles, which contradicts its CSR text 'read for debug when dbuf is 1' only cosmetically.
- Expected: REQ-FUNC-029 / OP-016 / HDS 10.4 'Double buffering and polling' text: split the region in two buffers when dbuf=1 and report the buffer in buf_cur; DEC-040 replaces this by the ring mechanism but the requirement, OP-016 and CSR texts were not revised.
- Result: `issue`
- Related: F-010

### RI-25 Automatic zero-length packet after a full last packet (zlp_en)

- Scope: REQ-FUNC-030 (group B, device engine and FIFO manager)
- RTL: `rtl/m_usb2_dev.sv:283-297`, `rtl/m_usb2_dev.sv:606-615`, `rtl/m_usb2_dev.sv:620-632`, `rtl/m_usb2_dev.sv:685-695`
- Behaviour: w_i_done = commit & (pkt_cnt == 1 / (xsize_next == 0 & ~(zlp_en & len == mps & len != 0))). For xsize = k*mps (k>=1) with zlp_en=1 the k-th full packet leaves xsize=0 but does not end the transfer; w_have_c then needs 0 rows (w_len_h = 0) so the next IN sends a zero-length DATA PID with the next toggle; its commit gives len=0 and ends the transfer (done, act=0, nak=1). xsize=0 armed sends one ZLP and ends (allowed: zero-length transfer). zlp_en=0 ends on the last full packet. Caveat: the pkt_cnt==1 term has priority, so when software programs pkt_cnt = k (the data packets only) the transfer ends on the k-th packet and no ZLP is sent; the tests program pkt_cnt = k+1 (gen_dev_sg_dma.py pkts=3) or 0 (no limit, DEC-007). This rule is not in the CSR text of pkt_cnt/zlp_en.
- Expected: REQ-FUNC-030 and USB 2.0 5.8.3: one ZLP after the last full packet when the size is a non-zero multiple of mps.
- Result: `pass`
- Related: F-011

### RI-26 End on short packet and xsize residual of an OUT endpoint

- Scope: REQ-FUNC-031 (group B, device engine and FIFO manager)
- RTL: `rtl/m_usb2_dev.sv:303-315`, `rtl/m_usb2_dev.sv:612`, `rtl/m_usb2_dev.sv:729-737`, `rtl/m_usb2_dev.sv:747-754`
- Behaviour: w_o_done = commit & ~SETUP & (pkt_cnt == 1 / (short_end & len &lt; mps) / xsize &lt;= len). With short_end=1 a packet shorter than mps, including a zero-length packet, ends the transfer: done flag (epo_int bit 0), act cleared, nak set. xsize is decremented by the received length with saturation at 0 (w_xs_o_nxt), so after a short packet xsize holds the bytes not received, and pkt_cnt is decremented (unless 0). With short_end=0 a short packet does not end the transfer (BUG-007 behaviour) unless xsize is used up. Oversize packets (> mps) are dropped by w_o_bab before any counter changes; a toggle-mismatched retry does not change counters. Published through o_epo_xfer_pub.
- Expected: REQ-FUNC-031, USB 2.0 5.8.3: end at the first short or zero-length packet, set done, leave the residual in xsize.
- Result: `pass`
- Related: none

### RI-27 iso_inc for isochronous IN without data and received isochronous errors

- Scope: REQ-FUNC-033 (group B, device engine and FIFO manager)
- RTL: `rtl/m_usb2_dev.sv:303-306`, `rtl/m_usb2_dev.sv:525-531`, `rtl/m_usb2_dev.sv:574-580`, `rtl/m_usb2_dev.sv:584-588`, `rtl/m_usb2_dev.sv:749-754`, `rtl/m_usb2_core.sv:1755-1768`
- Behaviour: IN token on an iso endpoint without data (not stalled): w_hit_iso_i -> epi_int.iso_inc and a zero-length DATA0, no retry (iso has no IN_ACK state). Iso OUT: w_hit_iso_o = dat_end in OUT_RX & iso & ~(dat_ok & accept): set for a CRC/stuff error and for a packet not accepted for lack of room (also ovf). No handshake for iso (p_com_rsp guarded by ~reg_o_iso). The global flag u2_irq_raw.iso_inc ORs bit 9 of every epi/epo set (core:1760, 1767). Gap: an iso OUT packet longer than mps with good CRC has dat_ok=1 and accept=1, so w_hit_iso_o=0, w_o_bab blocks the commit and o_rxw_ok=0 rolls it back: the packet is lost silently (no iso_inc, no ovf, no done). An iso OUT token whose data packet never arrives leaves OUT_WAIT on the next token with no flag either.
- Expected: REQ-FUNC-033: iso_inc in the endpoint and global registers when an iso IN finds no data or a received iso packet has an error; no retry. DEC-047 counts an oversize OUT as a bad packet.
- Result: `issue`
- Related: PB-17

### RI-28 FIFO RAM parity: generation, check and abort behaviour

- Scope: REQ-FUNC-040 (group B, device engine and FIFO manager)
- RTL: `rtl/m_usb2_fifo.sv:373-405`, `rtl/m_usb2_fifo.sv:591-653`, `rtl/m_usb2_fifo.sv:672-692`, `rtl/m_usb2_core.sv:1474-1475`, `rtl/m_usb2_core.sv:1767`, `rtl/m_usb2_dev.sv:486-518`
- Behaviour: With PARA_USB2_RAM_PAR_EN=1 the RAM word is {^data, data} and the read side flags w_par_bad = ^word & (reg_rd_pend / reg_bp_rsp_v), registered into o_par_err (one-cycle pulse) which only sets u2_irq_raw.ram_par (core:1767). Nothing else consumes it: the packet reader still loads the faulty row into reg_cur/reg_nxt and the link sends it with a CRC16 computed over the wrong bytes, so the host receives a good-CRC packet with corrupted data and ACKs it; m_usb2_dev commits, toggles and counts down as normal. On the bus port the faulty row goes to the DMA/AXI slave unchanged (o_bp_rsp_data). For OUT the parity can only be checked when the bus side drains the rows, after the packet was already ACKed, so 'NAK (OUT)' is not achievable by construction. t_fi_ram_parity checks only the flag and the recovery; its header lists 'no wrong data is sent' as not verified.
- Expected: REQ-FUNC-040, ERR-015, SVA-015, TEST-035: parity error sets ram_par, aborts the packet being read or received, no handshake/no good packet on IN, NAK on OUT; HDS section 18 says the parity is checked before the CRC is generated.
- Result: `issue`
- Related: PB-12, F-012, F-013

### RI-29 Endpoint command edges (set_d0/set_d1/ep_en/set_nak) in the same cycle as a transaction commit

- Scope: REQ-FUNC-004 (group B, device engine and FIFO manager)
- RTL: `rtl/m_usb2_dev.sv:641-697`, `rtl/m_usb2_dev.sv:699-740`
- Behaviour: In p_ff_in/p_ff_out the command edges are evaluated first and the commit block last in the same always_ff, so on a same-cycle collision the commit wins: set_d0/set_d1 edge with w_hit_i_commit -> reg_dpid &lt;= ~old toggle (software value lost); ep_en edge with the commit of the last packet of the previous transfer -> reg_xs/reg_pc are overwritten with the old-transfer remainder and act/nak are set back to 0/1, so the new arm is lost although ep_en was already cleared by the clear mask; clr_nak edge with a done commit -> nak=1. ep_dis edge with a commit: both write act=0, the ep_dis and done flags are both set, consistent. The trigger needs a software write while the endpoint is still active (DEC-042 FND-006 forbids re-arming before ep_en reads 0, but ep_en is cleared immediately, not at transfer end), so it is a corner case.
- Expected: USB 2.0 8.6: software-forced toggle must take effect; CSR command bits act on their edge; no lost command.
- Result: `issue`
- Related: PB-19

### RI-30 SOF timer, SOF period, frame number rollover and microframe count

- Scope: REQ-FUNC-010 (group C, host engine and scheduler)
- RTL: `rtl/m_usb2_host.sv:309-315`, `rtl/m_usb2_host.sv:600-633`, `rtl/m_usb2_host.sv:483-490`, `rtl/m_usb2_host.sv:676-692`, `rtl/m_usb2_host.sv:1070`, `rtl/m_usb2_core.sv:1742`
- Behaviour: w_sof_en = i_host_act & u2_hport.sof_en (309). While w_sof_en=0 reg_uf_cnt is forced to 0 and reg_sof_pend cleared (611-613). With w_sof_en=1 and reg_uf_cnt==0 (w_uf_end, 315) the counter reloads with uf_len>>log2(TSCALE) in HS or 8x that in FS/LS (313-314), reg_sof_pend&lt;=~i_host_quiet, reg_tick pulses. Otherwise it decrements by 1. The period is therefore reload+1 cycles (7501 cycles for uf_len=7500 = 125.0167 us at 60 MHz, 60001 cycles = 1000.017 us in FS), inside +/-0.0625 us and +/-0.5 us. HS: reg_uf_idx increments each tick, reg_frame increments when reg_uf_idx was 7, so the frame number is repeated 8 times; the first frame after sof_en is sent only 7 times (idx 1..7). FS: reg_frame increments every tick; 11-bit reg_frame wraps 7FFh->0 naturally. In IDLE the SOF has priority over LPM and channels (483-489); the SOF token carries reg_frame (690). The SOF is only issued when the FSM is IDLE: if a transaction is still running at the tick the SOF waits until the FSM returns to IDLE, so the SOF timing depends on the 'fits before next SOF' estimate of RI-33 (PB-28). o_frame = {reg_uf_idx, reg_frame} (1070) feeds u2_hsts.frame_num; in FS the microframe field keeps a stale value.
- Expected: REQ-FUNC-010 / REF-001 8.4.3: SOF every 1.00 ms +/-0.0005 ms (FS) and 125 us +/-0.0625 us (HS), 11-bit frame number rolling over after 7FFh and repeated 8 times in HS. CSR u2_sof_cfg.uf_len: 'number of CLK-PHY cycles in one microframe'.
- Result: `issue`
- Related: PB-28, F-024

### RI-31 Phase-locked SOF across selective suspend and L1

- Scope: REQ-FUNC-037 (group C, host engine and scheduler)
- RTL: `rtl/m_usb2_host.sv:309`, `rtl/m_usb2_host.sv:611-627`, `rtl/m_usb2_spd.sv:986-991`
- Behaviour: o_host_act = role_host & port_en & ~test (spd 986) and o_host_quiet = role_host & (HP_SUSP / HP_RESM) (spd 990-991). During suspend/L1 the port stays enabled, so w_sof_en stays 1 as long as software keeps u2_hport.sof_en=1: reg_uf_cnt keeps counting, reg_frame/reg_uf_idx keep advancing, and a SOF due while quiet is dropped (reg_sof_pend&lt;=~i_host_quiet, 616). After resume the first SOF follows at the next timer end, i.e. in phase. Two conditions break this: (1) if software clears sof_en (the CSR text of sof_en says 'clear before suspend'), the branch at 611-613 forces reg_uf_cnt to 0 and the next sof_en=1 restarts the timer immediately with an arbitrary phase; (2) the whole timer runs on i_clk_phy; in HP_SUSP the PHY row drives SuspendM low (HDS 6.3) and a UTMI+ PHY may stop CLKOUT, freezing the counter for the whole suspend, so the phase after resume is shifted by the suspend length modulo the frame. No free-running reference in an always-on clock exists.
- Expected: REQ-FUNC-037 (USB 2.0 Phase-locked SOFs ECN): the microframe timer shall keep counting through the suspend or L1 interval and SOFs resume phase-locked.
- Result: `issue`
- Related: F-017, PB-30

### RI-32 Channel scheduler: periodic before non-periodic, priority and pick pipeline

- Scope: REQ-FUNC-015 (group C, host engine and scheduler)
- RTL: `rtl/m_usb2_host.sv:344-401`, `rtl/m_usb2_host.sv:404-419`, `rtl/m_usb2_host.sv:426-445`, `rtl/m_usb2_host.sv:483-489`, `rtl/m_usb2_host.sv:676-715`
- Behaviour: p_com_elig computes per channel w_elig = armed & ~reg_wait & ~ch_dis(shadow) & (poll not enabled or pcnt==0 or non-periodic) & time-left & (for OUT) data available, and w_elig_p for periodic (ISO=1, INT=3) channels (361-400). Both vectors are registered (reg_elig, 435-436). p_com_pick picks the lowest-index non-periodic channel, then overrides with the lowest-index periodic channel (404-419), so any eligible periodic channel wins; the pick is registered (reg_pick_vld/ch) and masked for 3 cycles after a transaction (reg_done_p, reg_done_d, reg_done_d2, 444, 484). After each tick the SOF goes first (483-485), then the periodic channels whose interval counter reached 0. There is no rotation: within a class the lowest index always wins, so a non-periodic channel that is always ready (e.g. bulk OUT with a full queue and an ACKing device) starves every higher-index non-periodic channel until its transfer ends. The datapath decode in p_ff_trans (676-677) omits the ~reg_sof_pend term of the next-state decode (484), see PB-33.
- Expected: REQ-FUNC-015 periodic before non-periodic; HDS 10.4 line 5121: 'within each class the channel with the lowest index first, then rotate after a transaction to avoid starvation of high indexes'.
- Result: `issue`
- Related: F-016, PB-33

### RI-33 'Cannot finish before next SOF' check and 80 %/90 % periodic budget, frm_ovr

- Scope: REQ-FUNC-015, REQ-FUNC-010 (group C, host engine and scheduler)
- RTL: `rtl/m_usb2_host.sv:376-383`, `rtl/m_usb2_host.sv:1031-1047`, `rtl/m_usb2_host.sv:1018`, `rtl/m_usb2_host.sv:1048-1049`
- Behaviour: Per channel the RTL estimates w_est = (w_len_c + PARA_USB2_HOST_OVH=48) cycles in HS, x40 (= &lt;&lt;5 + &lt;&lt;3) when the port is not HS, then >>log2(TSCALE) (376-381). A channel is eligible only if reg_uf_cnt > w_est (383). w_len_c = min(reg_xs, mps) also for IN, although the device may return up to mps bytes. The x40 factor is the FS byte time at 60 MHz and is used for LS too (LS byte = 320 cycles). The HS overhead of 48 cycles is smaller than the response time-out alone (PARA_USB2_RSP_TMO=160). A periodic channel that is eligible except for time sets reg_blkp (w_blk, 382, 1040-1041) and frm_ovr is pulsed at the next tick (1018). Nothing accumulates the periodic time of a microframe; there is no 80 % / 90 % limit, no check at arming time, and ch_en is never refused: o_hc_ctrl_clr clears ch_en/ch_dis at every rising edge (1048-1049) independent of budget, and the channel stays armed after frm_ovr.
- Expected: REQ-FUNC-015 (REF-001 5.7.4): no transaction that cannot finish before the next SOF; periodic &lt;= 80 % of a HS microframe and 90 % of a FS/LS frame; refuse to arm a periodic channel exceeding the limit (ch_en cleared, frm_ovr set). DEC-008 line 5838 lists the 80/90 % limit as 'not implemented'.
- Result: `issue`
- Related: F-015, PB-28

### RI-34 SPLIT token fields, NYET and ERR handshakes from the hub, LS preamble path

- Scope: REQ-FUNC-017 (group C, host engine and scheduler)
- RTL: `rtl/m_usb2_host.sv:699-708`, `rtl/m_usb2_host.sv:511-527`, `rtl/m_usb2_host.sv:558-588`, `rtl/m_usb2_host.sv:743-757`, `rtl/m_usb2_lnkrx.sv:291-303`, `rtl/m_usb2_spd.sv:809-892`
- Behaviour: At pick, reg_use_split = hc_spl.split_en; reg_spl_fld = {ET=ep_type, E=0, S=(speed==LS), port[6:0], SC=reg_csplit, hub[6:0]} (706-707), which matches the 19-bit SPLIT layout (hub 7, SC 1, port 7, S 1, E 1, ET 2). PREP sends the SPLIT (kind SPLIT, PID 8) then the normal token after the HS back-to-back gap (743-757). NYET: in WAIT_HS / WAIT_IN a NYET gives RES_NYET; with split the channel waits for the next microframe (980-981). The ERR handshake (PID 1100b) is classified by m_usb2_lnkrx as a handshake (lnkrx 293-295) and arrives as i_hs_vld, but p_com_res has no ERR term: in WAIT_HS the casez on {ack,nak,nyet,stall,wait_end} gives RES_NONE, in WAIT_IN also RES_NONE; the FSM goes to DONE; no flag, no error count, no wait, and the channel is immediately eligible again. hc_spl.xact_pos [15:14] and the E bit are never used. The LS preamble path: the speed engine drives XcvrSelect 00b/01b/10b only (spd 809-892), never 11b, and the per-channel speed field is used only for the S bit, so a LS device behind a FS hub cannot be reached. After good CS IN data the host sends an ACK (RSP state).
- Expected: REQ-FUNC-017: SPLIT token (PID 1000B), accept NYET and the ERR handshake from the hub, UTMI+ level 3 preamble path for LS devices behind a hub. REF-001 8.4.2.2, 11.17-11.21: ERR from the TT is a transaction error counted against the 3-strike limit.
- Result: `issue`
- Related: PB-26, F-019, PB-32

### RI-35 Periodic (interrupt / isochronous) split transactions

- Scope: REQ-FUNC-038 (group C, host engine and scheduler)
- RTL: `rtl/m_usb2_host.sv:521-545`, `rtl/m_usb2_host.sv:558-583`, `rtl/m_usb2_host.sv:805-808`, `rtl/m_usb2_host.sv:853-869`, `rtl/m_usb2_host.sv:953-958`, `rtl/m_usb2_host.sv:979-995`, `rtl/m_usb2_host.sv:1017-1021`
- Behaviour: Start-split IN: SPLIT, IN token, then WAIT_IN. The channel moves to complete-split only on w_start_ok = done & use_split & ~is_cs & res==ACK (859-860). In WAIT_IN an ACK/NYET handshake gives ACK for a start-split (577-578); a silent hub gives w_wait_end -> RES_ERR (580). A periodic start-split has no handshake on the HS bus, so with a compliant hub the interrupt IN start-split always ends in RES_ERR: reg_err++, no wait, immediate retry, third time ch_halt+timeout; an isochronous IN start-split becomes w_iso_err (slot lost, iso_inc) and never reaches complete-split. Interrupt OUT start-split: DATA then WAIT_HS, same timeout -> halt. Iso OUT start-split: DATA -> DONE with res forced ACK (805-807), so w_start_ok fires and a complete-split is sent in the next microframe; it times out -> RES_ERR & iso -> w_iso_err -> xsize not decremented, iso_inc set, for every packet. Complete-splits: after start-split ACK, reg_wait=1 so the first CS goes at the next tick (one microframe after SS). NYET or ERR increments reg_cscnt; after the third the channel restarts with a SS (986-994). A CS answered with an error (timeout/CRC) does not set reg_wait (only NYET does, 980), so the next CS is sent in the same microframe. There is no microframe-position logic (no Y6 rule, no check that SS is not issued in microframe 6/7), hc_spl.xact_pos is ignored (no 188-byte segmentation, E=0, S=0 for FS iso OUT), and an iso IN CS returning MDATA is treated as complete (upd_hit, csplit cleared).
- Expected: REQ-FUNC-038 / REF-001 11.18.4, 11.20, 11.21: one SS in the microframe before the budget, CSs in following microframes (two for interrupt plus a third unless Y6), never more than one CS per microframe, never a CS for FS isochronous OUT; periodic SS has no handshake phase.
- Result: `issue`
- Related: PB-22, PB-23, PB-24

### RI-36 Bulk / control split transactions: SS retry, CS retry, 3-strike count, CS priority

- Scope: REQ-FUNC-039 (group C, host engine and scheduler)
- RTL: `rtl/m_usb2_host.sv:794-799`, `rtl/m_usb2_host.sv:859-869`, `rtl/m_usb2_host.sv:953-1007`, `rtl/m_usb2_host.sv:714`
- Behaviour: SS OUT: SPLIT, OUT, DATA, WAIT_HS. ACK -> w_start_ok -> reg_csplit=1, reg_wait=1, reg_err=0 (953-958); at the same DONE the queue rows are committed (797, ~reg_is_cs and res ACK). NAK on SS -> wait one microframe, err cleared, data cancelled and kept (798). Timeout on SS -> RES_ERR, reg_err++, immediate retry with the same toggle; the third error halts (869) - matches 'until the error count reaches three'. CS: SPLIT(SC=1) + token, WAIT_HS (OUT) or WAIT_IN (IN); txr_start is not issued (714). ACK/data -> w_upd_hit: xs/pid updated, csplit=0. NYET -> wait to the next microframe, csplit kept. NAK on CS: res NAK -> reg_wait=1 but reg_csplit is NOT cleared (no assignment at 996-1003), so the channel sends another complete-split each microframe for a transaction the TT has already finished; for OUT the data was already committed at the SS ACK, so a restart with a new SS would have no data. ERR handshake on CS -> RES_NONE (see RI-34): retried at once without counting. A CS timeout counts as an error and halts at three. No logic gives a channel in its complete phase priority over other split channels (pick is lowest index, 404-419).
- Expected: REQ-FUNC-039 / REF-001 11.17.1-11.17.3: retry SS on NAK or error until error count 3; retry CS on NYET or error; retry a failed CS before other bulk/control split transactions. REF-001 11.17: a CS answered NAK ends the split; the next attempt starts again with a SS.
- Result: `issue`
- Related: PB-25, PB-26, F-020

### RI-37 Interval polling: poll_en, interval, NAK retry, poll_rep re-arm, poll_miss

- Scope: REQ-FUNC-032 (group C, host engine and scheduler)
- RTL: `rtl/m_usb2_host.sv:374-375`, `rtl/m_usb2_host.sv:935-939`, `rtl/m_usb2_host.sv:959-977`, `rtl/m_usb2_host.sv:996-999`, `rtl/m_usb2_host.sv:1018`, `rtl/m_usb2_host.sv:1031-1047`, `rtl/m_usb2_host.sv:713`
- Behaviour: reg_pcnt counts down at each tick (935-938). A periodic channel with poll_en (hc_cfg[3]) is eligible only when reg_pcnt==0 (374-375); the first transaction after ch_en goes at once (pcnt reset to 0 at arm, 950). After ACK (w_upd_hit) of a periodic channel: reg_pcnt &lt;= hc_cfg[4] (poll_rep) ? interval : 0 (973-974). So with poll_en=1, poll_rep=0 and pkt_cnt>1 the following packets are not paced by the interval at all (pcnt=0, no wait) and are sent back-to-back in the same microframe while time is left. With poll_rep=1 the packets of the transfer are paced, but at the end of the transfer w_last clears reg_act (976-977) - nothing re-arms the channel (hc_cfg[4] is used nowhere else). NAK: reg_wait=1 and pcnt &lt;= interval (996-999) -> retry one interval later (correct). poll_miss (bit 11) = reg_tick & reg_due; reg_due is set at a tick for an armed polled periodic channel with pcnt&lt;=1 and cleared by any result of that channel (1036-1045): it means 'due and not served in this microframe'. Data consumption is not checked: an IN is issued even without receive space (reg_rx_acc only gates the FIFO write, 713), the returned data is dropped as RES_ERR and the channel halts after three such polls (PB-20).
- Expected: REQ-FUNC-032 / CSR hc_cfg.poll_rep: issue once every interval, retry NAK/NYET in the next interval, re-arm automatically after a completed transfer when poll_rep=1, set poll_miss when the previous packet was not consumed at the next interval (ERR-014: next transaction deferred).
- Result: `issue`
- Related: PB-27, F-018, PB-20

### RI-38 ch_dis -> ch_halt

- Scope: REQ-FUNC-045 (group C, host engine and scheduler)
- RTL: `rtl/m_usb2_host.sv:884-902`, `rtl/m_usb2_host.sv:940-941`, `rtl/m_usb2_host.sv:374`, `rtl/m_usb2_host.sv:426-445`, `rtl/m_usb2_host.sv:1027`, `rtl/m_usb2_host.sv:1048-1049`
- Behaviour: w_edge = shadow hc_ctrl & ~previous (905). A rising ch_dis clears reg_act at the next edge (940-941), sets reg_dis_pend (897) and clears the CSR bits via o_hc_ctrl_clr (1048-1049). w_dis_done = reg_dis_pend & ~(FSM != IDLE & reg_ch == this channel) (888); it drives ch_halt (1027) and clears reg_dis_pend; ch_en in the same write wins (895-896). The shadow ch_dis bit also removes the channel from w_elig combinationally (374). Race: the pick is two registers away from w_elig (reg_elig, reg_pick_vld). If ch_dis appears at cycle t, w_elig drops at t, but reg_pick_vld at t+1 still holds a pick computed from reg_elig(t)=w_elig(t-1). If the FSM is IDLE at t+1 (e.g. at t the pick was masked by reg_done_d2 or a pending SOF), w_dis_done=1 raises ch_halt at t+1 and in the same cycle the FSM accepts the stale pick (IDLE->PREP, reg_ch&lt;=channel, txr_start). The transaction then runs on a channel that already reported ch_halt; its w_upd_hit/w_halt_hit still update reg_xs/reg_pid, and an OUT reads the class/channel queue that software may now flush. IDLE does not recheck reg_act of the picked channel (483-489, 693-715).
- Expected: REQ-FUNC-045 (DEC-050): ch_dis sets ch_halt as soon as no transaction of the channel is running; after ch_halt the channel may be armed again at once (11.2) so no transaction may start after ch_halt.
- Result: `issue`
- Related: PB-29

### RI-39 Host OUT queue ordering with PARA_USB2_HOST_CHQ_EN = 0 / 1

- Scope: REQ-FUNC-046 (group C, host engine and scheduler)
- RTL: `rtl/m_usb2_host.sv:329-340`, `rtl/m_usb2_host.sv:361-372`, `rtl/m_usb2_host.sv:384-398`, `rtl/m_usb2_host.sv:1063-1066`, `rtl/m_usb2_core.sv:1260-1267`
- Behaviour: CHQ_EN=1: w_srv=1 and w_dat_ok = rows in the channel's own queue (i_q_cnt[ch*17 +: 17]) >= ceil(len/bytes-per-row); o_txr_q = HQ_NP + reg_ch (1063), so each channel only reads its own queue and other channels are never blocked. CHQ_EN=0 with HQ_OWN_EN=1 (AXI-master builds, core 1265): the class queue (non-periodic or periodic, LPARA_PQ_LSB=17) must hold the rows and i_hq_own (bits 3:0 NP, 7:4 P) must name this channel unless the packet has no data (391-394); o_txr_q selects the class queue by reg_periodic. CHQ_EN=0 with HQ_OWN_EN=0 (AXI-slave builds): only the lowest armed OUT channel of each class (w_head_np / w_head_p, 364-371) may be served (DEC-008 head of line). Commit/cancel at DONE remove or keep the rows. o_hq_busy holds a flush of the queue while an OUT transaction of the host is not idle (1066). The data sent is always taken from the queue that holds data of that channel only. Split CS phases bypass the data check via reg_csplit (397). TEST-043 covers both modes and both bus types.
- Expected: REQ-FUNC-046 (DEC-051): an OUT channel sends only data written for it; shared class queue owned by one channel at a time (CHQ_EN=0), one queue per channel (CHQ_EN=1).
- Result: `pass`
- Related: none

### RI-40 Babble detection, no ACK, halt and report

- Scope: REQ-ERR-002 (group C, host engine and scheduler)
- RTL: `rtl/m_usb2_host.sv:458`, `rtl/m_usb2_host.sv:538-545`, `rtl/m_usb2_host.sv:572-574`, `rtl/m_usb2_host.sv:591-597`, `rtl/m_usb2_host.sv:818-822`, `rtl/m_usb2_host.sv:864-869`, `rtl/m_usb2_host.sv:1020`, `rtl/m_usb2_fifo.sv:460-464`, `rtl/m_usb2_fifo.sv:285-286`, `rtl/m_usb2_fifo.sv:508-512`, `rtl/m_usb2_lnkrx.sv:515-516`
- Behaviour: w_bab = i_dat_end & (i_dat_len > reg_mps) (458). In WAIT_IN, a packet end with w_bab goes to DONE without RSP (540), so no ACK; w_res_nxt = RES_ERR (573); reg_bab latched (821). w_halt_hit = ERR & reg_bab halts on the first babble also for isochronous (869), and u2_hc_int.babble (bit 8) is set (1020); w_iso_err excludes babble. The global flag for > 1024 bytes comes from m_usb2_lnkrx (507-508, counter saturating at 4095). However the receive path to the FIFO is not gated by babble: o_rxw_end is raised at the packet end and o_rxw_ok = i_dat_ok & w_pid_ok (596) without ~w_bab; m_usb2_fifo latches reg_end_ok &lt;= i_rxw_ok (460-463) and commits the packet when reg_end_ok & ~reg_rx_ovf (285-286, 508). A babble packet with a good CRC and the expected PID, longer than mps but fitting in the receive region, is therefore committed and handed to the DMA as a good packet of that channel, although the channel is halted and the transfer counters were not updated.
- Expected: REQ-ERR-002 (DEC-043, DEC-046): a packet longer than the channel mps is not acknowledged, the channel halts and babble is reported; DEC-043: the packet 'is dropped'.
- Result: `issue`
- Related: PB-21

### RI-41 Error count and retry on time-out and CRC error, response time-out, data toggle, NAK/NYET/PING

- Scope: REQ-FUNC-039, REQ-ERR-002 (group C, host engine and scheduler)
- RTL: `rtl/m_usb2_host.sv:49`, `rtl/m_usb2_host.sv:453`, `rtl/m_usb2_host.sv:684`, `rtl/m_usb2_host.sv:759-774`, `rtl/m_usb2_host.sv:786-789`, `rtl/m_usb2_host.sv:959-1007`, `rtl/m_usb2_host.sv:779-784`, `rtl/m_usb2_host.sv:713`
- Behaviour: Time-out: reg_tmo is loaded with PARA_USB2_RSP_TMO=160 (core does not override it) in TOKEN/DATA and decremented in WAIT_HS/WAIT_IN until the device starts a data packet (773, 453); a handshake packet does not stop it. Expiry gives RES_ERR with reg_to=1 -> u2_hc_int.timeout; a bad CRC gives RES_ERR without reg_to -> xact_err. reg_err counts errors and the third halts a non-isochronous channel (869); ACK, NAK and toggle mismatch clear it. Retry is immediate (no wait) with the same toggle and, for OUT, the cancelled (kept) queue rows. 160 cycles is 4 LS bit times at 60 MHz (LS bit = 40 cycles) while the LS SYNC alone is 8 bit times before RXActive, so every LS response times out; in HS 160 cycles = 1280 bit times > 816. IN data without receive room (reg_rx_acc=0, 713) is not acknowledged and counted as an error. Toggle: ACK on OUT and non-split NYET toggle reg_pid; IN with an unexpected PID is ACKed (779) and discarded (RES_TOG, tog_err); the toggle also alternates DATA0/DATA1 for isochronous channels (967). NAK -> wait one (micro)frame; HS OUT NYET -> data accepted, next uses PING (971-972); PING ACK clears it.
- Expected: USB 2.0 8.6.4 / 8.5.1 toggle and PING; REQ-FUNC-025 (REF-001 7.1.19): HS host times out within 816 bit times, FS/LS host waits at least 18 bit times; 3-strike error rule; HDS 10.4: full receive region causes channel deferral (host); 5.6: FS isochronous uses DATA0.
- Result: `issue`
- Related: PB-20, PB-03, PB-31

### RI-42 Host root-port reset length and reset recovery

- Scope: REQ-FUNC-011 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_spd.sv:70-71`, `rtl/m_usb2_spd.sv:452-478`, `rtl/m_usb2_spd.sv:596-602`, `rtl/m_usb2_spd.sv:867-882`
- Behaviour: HP_CONN takes the port-reset command edge (w_edge_prst, hport[0] gated by reg_clr_prst) and enters HP_SE0; on that transition reg_htmr is loaded with LPARA_T_HRSE0 (3000 us x MHz >> log2 TSCALE) and reg_atmr with LPARA_T_HRST (50000 us x MHz, 3,000,000 cycles at 60 MHz, 1,500,000 at 30 MHz, fits the 28-bit timer). HP_SE0, HP_LISTK, HP_CHIRP and HP_RSTW never reload reg_atmr (BUG-047 fix), and HP_RSTW exits to HP_EN only when reg_atmr reaches 0, so the reset is one continuous SE0 of 50 ms + 1 cycle under the host HS row 00/0/00 (the chirp states use 00/0/10). There are no gaps, so the 10 ms per-segment and 3 ms gap rules are trivially met. No hardware timer enforces the 10 ms reset recovery: HP_EN sets port_en and o_host_act at once; SOF and transfers start when software sets sof_en / enables a channel. The test HBU-RECOV relies on software not setting sof_en for 10 ms.
- Expected: HDS REQ-FUNC-011 / USB 2.0 7.1.7.5: root port reset TDRSTR >= 50 ms (segments >= 10 ms, gaps &lt; 3 ms), then TRSTRCY 10 ms recovery before the first request. HDS OP-005 'Reset 50 ms, recovery 10 ms'.
- Result: `issue`
- Related: F-029, PB-36

### RI-43 Host high-speed detection handshake (listen window, host chirp, end of sequence)

- Scope: REQ-FUNC-012 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_spd.sv:458-478`, `rtl/m_usb2_spd.sv:596-619`, `rtl/m_usb2_spd.sv:790-794`, `rtl/m_usb2_spd.sv:867-882`
- Behaviour: Cycle by cycle from the reset command: HP_SE0 holds the 00/0/00 row for LPARA_T_HRSE0 = 3 ms and does not look at the line at all. Then HP_LISTK (00/0/10) runs a 2.5 ms window (reg_htmr = LPARA_T_CHWAIT); a K stable for LPARA_T_FILT = 3 us (reg_flt reloaded on every LineState change) moves to HP_CHIRP in the same cycle, with no check that the device chirp K has ended. HP_CHIRP drives 50 us units (LPARA_T_HCHIRP, 3000 cycles at 60 MHz, 1500 at 30 MHz): reg_hchirp_j toggles at each unit end and reg_cnt_kj counts completed K-J pairs; the exit condition (cnt >= 6) & reg_hchirp_j fires in the first cycle of the 7th J, so the host sends 7 K and 6 J chirps (~650 us) plus one cycle of J, then HP_RSTW holds plain SE0 (00/0/00) until reg_atmr (50 ms from the start) expires. Consequences: (a) a device chirp K that ends before 3 ms after T0 is never seen (a full-speed idle device starts its chirp 2.5 us after T0 and may stop after 1.0 ms; this IP's own device stops at 1.2 ms), so the port falls back to full speed; (b) the host chirp overlaps the device chirp K whenever the device K lasts more than 3 us into the window; (c) the sequence ends ~45 ms before the reset ends instead of 100-500 us, so an HS device sees > 3 ms of HS idle during the reset, reverts to FS, detects SE0 as a new reset and chirps again into a host that no longer listens; the device ends FS while the host enables the port at HS (reg_cnt_kj >= 6 keeps reg_speed 0, lines 749-753). Chirp unit 50 us is inside 40-60 us at both clocks.
- Expected: HDS REQ-FUNC-012 and USB 2.0 7.1.7.5: detect device Chirp K >= 2.5 us anywhere from T0 (device chirp may end as early as T0+1.0 ms, TUCH, and must end by TUCHEND = 7.0 ms), start the alternating K/J sequence within 100 us after the device chirp ends (TWTDCH), each chirp 40-60 us (TDCHBIT), and continue it until 100-500 us before the end of reset (TDCHSE0). HDS 10.1.2 CHIRP_TX: 'ends 100 to 500 us before reset end'.
- Result: `issue`
- Related: PB-34, PB-35, PB-36, F-027

### RI-44 Device chirp, K-J-K-J-K-J detection, speed after reset

- Scope: REQ-FUNC-013, REQ-FUNC-024 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_spd.sv:54-60`, `rtl/m_usb2_spd.sv:376-411`, `rtl/m_usb2_spd.sv:535-552`, `rtl/m_usb2_spd.sv:574-594`, `rtl/m_usb2_spd.sv:697-721`, `rtl/m_usb2_spd.sv:824-837`
- Behaviour: DV_FS reloads reg_dtmr with LPARA_T_RSTDET (3 us) on every non-SE0 cycle, so DV_RST is entered after 3 us of continuous SE0 (no reset while reg_rev_wait). DV_RST goes to DV_CHK in the next cycle unless dctrl[13] (hs disable) is set, in which case it waits in RST and returns to DV_FS at the end of SE0. DV_CHK drives 0x00 bytes with OpMode 10b (00/1/10 row) for LPARA_T_CHIRPK = 1.2 ms (72,000 cycles at 60 MHz, 36,000 at 30 MHz), i.e. T0+3 us to T0+1.203 ms; from a HS idle reset the chirp starts after 3 ms idle + 400 us check and ends at ~4.6 ms; from suspend with a 5.6 ms PHY clock restart it ends at ~6.8 ms; all within 1.0-7.0 ms. DV_CHJ loads reg_dtmr = 2.5 ms and counts each K or J that is stable for 3 us and differs from the previous one; 6 alternations (reg_cnt_kj >= 6) enter DV_HS in the next cycle (TermSelect 0, speed 0, enum event), else after 2.5 ms DV_FS (speed 1, enum event) with reg_rev_wait so the remaining SE0 does not restart the chirp. The first CHJ cycles still show the device's own chirp K through the PHY receive latency, so that K is counted as the first alternation and the first hub K is not; the net requirement is still hub K-J-K-J-K-J (count reaches 6 on the third hub J), so no defect. reg_hs/reg_speed change only on the CHJ->HS or ->FS transitions, so the speed after reset follows the handshake result (REQ-FUNC-024).
- Expected: HDS REQ-FUNC-013/024, 10.1.1 CHIRP_K/CHIRP_WAIT; USB 2.0 7.1.7.5: chirp K 1.0-7.0 ms from T0 (TUCH, TUCHEND), HS within 500 us of K-J-K-J-K-J, FS fallback if not seen 1.0-2.5 ms (TWTFS) after the chirp; HS only on handshake success.
- Result: `pass`
- Related: none

### RI-45 Host connect/disconnect detection in FS/LS and HS

- Scope: REQ-FUNC-016 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_spd.sv:442-457`, `rtl/m_usb2_spd.sv:479-497`, `rtl/m_usb2_spd.sv:728-747`, `rtl/m_usb2_phyif_utmi.sv:168`, `rtl/m_usb2_phyif_ulpi.sv:496-503`
- Behaviour: HP_OFF -> HP_DBNC on any non-SE0; HP_DBNC returns to OFF on SE0 or reaches HP_CONN after LPARA_T_DBNC = 100 ms, sampling the speed from the line (K = low speed). HP_CONN reports a disconnect on SE0 stable for 3 us (reg_flt). HP_SUSP reports a disconnect on SE0 stable 3 us after the 4 ms reversion window. HP_EN, the operational state, has only one disconnect term: i_hostdisc & (reg_speed == 0). For a full-speed or low-speed enabled port there is no SE0 term, so when the device is unplugged the line stays SE0 under the pull-downs and the FSM stays in HP_EN for ever: no disc event, port_en stays 1, the host keeps scheduling SOF/transfers into an empty port, and the dual-role switch (which needs HP_OFF) is blocked. The HS term samples HostDisconnect as a level at any time in HP_EN (UTMI pin straight, or the ULPI RX CMD RxEvent 10b), not only at the SOF EOP; on HP_OFF the row returns to the FS row 01/1/00, as required. reg_speed keeps 0 (HS) while disconnected until the next HP_CONN.
- Expected: HDS REQ-FUNC-016 and 10.1.2 (EN_FS/EN_LS -> NODEV on 'SE0 > 2.5 us'); USB 2.0 7.1.7.3 TDDIS 2-2.5 us for FS/LS; UTMI+/ULPI HostDisconnect for HS evaluated at the SOF EOP; switch to FS terminations on an HS disconnect.
- Result: `issue`
- Related: PB-37, F-030, F-027

### RI-46 Device suspend entry and HS reversion

- Scope: REQ-FUNC-018 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_spd.sv:60-64`, `rtl/m_usb2_spd.sv:376-381`, `rtl/m_usb2_spd.sv:400-411`, `rtl/m_usb2_spd.sv:551-559`, `rtl/m_usb2_spd.sv:838-845`, `rtl/m_usb2_spd.sv:955-965`
- Behaviour: reg_atmr (LPARA_T_IDLE = 3000 us) is reloaded in device role on i_bus_act (rx_busy / tx_busy, core:1093), on non-J in DV_FS and in every state other than DV_FS/DV_HS. DV_FS -> DV_SUSP when reg_atmr = 0 and the line is J, i.e. after 3.0 ms + 1 cycle of idle. DV_HS -> DV_FSCHK after 3.0 ms + 1 cycle without activity (inside the 3.0-3.125 ms reversion window); DV_FSCHK applies the FS row 01/1/00 (pull-up on) and samples the line once after LPARA_T_REVERT = 400 us (inside 100-875 us): SE0 -> DV_RST (chirp), else DV_SUSP. In DV_SUSP the row is 01/1/00 and SuspendM = (reg_sq != 0): reg_sq counts 8 quiet cycles of the register crossing (BUG-053) and only the first fall waits, so SuspendM falls within a few hundred CLK-PHY cycles, far below 10 ms. Timer constants at 30 MHz: 90,000 and 12,000 cycles; at TSCALE 16 the values shift right by 4.
- Expected: HDS REQ-FUNC-018, 10.1.1 SUSPEND; USB 2.0 7.1.7.6: suspend after > 3.0 ms idle, suspend current within 10 ms; HS device reverts no later than 3.125 ms (TWTREV) and samples 100-875 us later (TWTRSTHS).
- Result: `pass`
- Related: none

### RI-47 Device remote wakeup idle time and resume length

- Scope: REQ-FUNC-019 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_spd.sv:61`, `rtl/m_usb2_spd.sv:64`, `rtl/m_usb2_spd.sv:68`, `rtl/m_usb2_spd.sv:414-425`, `rtl/m_usb2_spd.sv:537-552`, `rtl/m_usb2_spd.sv:580-584`, `rtl/m_usb2_spd.sv:846-850`
- Behaviour: On entry to DV_SUSP reg_dtmr is loaded with LPARA_T_RWIDLE = 1800 us. A remote wake request (w_edge_rwake, or reg_rw_pend if written earlier) with rmt_wake_en (dctrl[9]) enters DV_RWAKE only when reg_dtmr = 0. DV_RWAKE drives K (0x00, OpMode 10b, FS row 01/1/10) for LPARA_T_RWAKE = 10 ms, then DV_RESM waits for the host's EOP. Idle before the K: from HS the path is 3.0 ms idle + 0.4 ms FSCHK + 1.8 ms = 5.2 ms (meets 5 ms); from full speed the path is DV_FS -> DV_SUSP after 3.0 ms + 1 cycle, then 1.8 ms, so the K starts 4.8 ms + 2 cycles after the end of the last bus activity (288,002 cycles at 60 MHz instead of >= 300,000). The 10 ms drive is inside 1-15 ms. The comment at lines 62-63 assumes the HS path only.
- Expected: HDS REQ-FUNC-019; USB 2.0 7.1.7.7: a device must not drive resume before the bus has been idle for 5 ms (TWTRSM) and drives it 1-15 ms (TDRSMUP).
- Result: `issue`
- Related: PB-38

### RI-48 Host resume, remote-wake detection in suspend, SOF after resume

- Scope: REQ-FUNC-020 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_spd.sv:72-75`, `rtl/m_usb2_spd.sv:479-501`, `rtl/m_usb2_spd.sv:609-610`, `rtl/m_usb2_spd.sv:754-755`, `rtl/m_usb2_spd.sv:795-799`, `rtl/m_usb2_spd.sv:887-900`, `rtl/m_usb2_spd.sv:986-991`
- Behaviour: HP_EN -> HP_SUSP on port_susp (or host LPM ack); HP_SUSP loads reg_htmr = 4 ms. In HP_SUSP the port_res edge, or a K of the port speed (01b on a low-speed port) stable for 3 us, enters HP_RESM; the host K therefore starts ~3 us + 1 cycle after the device K, well inside the 1 ms limit. HP_RESM loads 20 ms (1,200,000 cycles at 60 MHz), drives 0x00 with OpMode 10b on the FS/LS row (01/1/10 or 10/1/10), then HP_EN: an HS port goes straight to the HS row 00/0/00 (transition to HS idle), an FS/LS port to its normal row; the EOP after a FS/LS resume is left to the PHY at the end of the OpMode-10 transmit. o_host_quiet holds SOF only in SUSP/RESM, so the first SOF follows within one frame, far below 3 ms. reg_evt_resume is set on RESM -> EN. The OpMode/XcvrSelect change happens in the same cycle as TXValid falls (see PB-44).
- Expected: HDS REQ-FUNC-020 and 10.1.2 RESUME; USB 2.0 7.1.7.7: resume >= 20 ms (TDRSMDN), end with LS EOP (FS/LS) or HS idle (HS), SOF within 3 ms (TRSMRCY), reflect a remote wake within 1 ms (TURSM).
- Result: `pass`
- Related: PB-44

### RI-49 Dual-role selection and role-change rule

- Scope: REQ-FUNC-023 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_spd.sv:262-265`, `rtl/m_usb2_spd.sv:689-695`, `rtl/m_usb2_spd.sv:808-815`, `rtl/m_usb2_spd.sv:977-980`
- Behaviour: w_role_host is 1/0 for fixed-role builds; for PARA_USB2_ROLE = 2 it is ctrl[4] when the override ctrl[3] is set, else ~i_iddig (iddig 0 = mini-A = host). reg_role_host follows w_role_host only in a cycle where both FSMs are in their OFF state, and then pulses reg_evt_role. The device FSM is OFF only when soft_conn, VBUS valid, core_en or the device role is missing; the host FSM is OFF when port power, VBUS valid, core_en or pwr_en is missing, or after a disconnect. Thus a device->host switch needs the B-session to end (VBUS lost) or soft disconnect; a host->device switch needs a detach or port power off. o_drv_vbus is reg_role_host & vbus_drv & pwr_en, so VBUS drops as soon as the role becomes device; id_pullup is driven in dual-role builds. The rule 'after session end and detach' is met for UTMI+; it depends on the FS/LS disconnect detection in HP_EN (PB-37: an FS device on an enabled port never lets HP_EN reach OFF, so the role stays host until software removes port power), and on the ULPI ID decode (PB-39).
- Expected: HDS REQ-FUNC-023, DEC-009 (role changes only while detached); OTG 2.0 ID semantics (mini-A host, mini-B device), CSR override.
- Result: `pass`
- Related: PB-37, PB-39

### RI-50 Over-current filter, power-off latch and restore

- Scope: REQ-FUNC-034 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_ocp.sv:54-111`, `rtl/m_usb2_core.sv:640-663`, `rtl/m_usb2_spd.sv:436-440`
- Behaviour: i_ovrcur_n passes the library 2FF synchronizer (reset value 1 = inactive). w_oc_in = ~sync & oc_en. reg_cnt increments on every active cycle and clears on any inactive cycle; when reg_cnt >= PARA_USB2_OC_FILT-1 (15) in an active cycle, w_act_nxt = 1, so reg_act and reg_off rise and reg_pwr_en falls at the same edge: with the pin sampled low at edges E0..E15, o_vbus_pwr_en is low after E16 (1 cycle after the 16th low sample, 2 sync cycles included in the 16), within the 2-cycle limit. A 15-cycle glitch never reaches the threshold. o_oc_evt is the one-cycle rising edge of the filtered flag; oc_act = reg_act. reg_off holds while the flag is active (BUG-003) and clears only when ocur (CSR flag) and vbus_drv are both 0; o_vbus_pwr_en = vbus_drv & ~off, so power returns only after software clears ocur and writes vbus_drv 0 then 1. pwr_en crosses to CLK-PHY by a 2FF (core:654-663) and forces the host FSM to HP_OFF (spd:438). Reset puts power off (safe).
- Expected: HDS REQ-FUNC-034, 6.3 over-current row, CDC-006; USB 2.0 7.2.1.2.1.
- Result: `pass`
- Related: none

### RI-51 DrvVbus follow (UTMI+ pin and ULPI OTG Control)

- Scope: REQ-FUNC-041 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_spd.sv:974-979`, `rtl/m_usb2_phyif_utmi.sv:162`, `rtl/m_usb2_phyif_ulpi.sv:180-192`, `rtl/m_usb2_phyif_ulpi.sv:203-219`, `rtl/m_usb2_core.sv:951-954`
- Behaviour: o_drv_vbus = reg_role_host & hport[3] & i_pwr_en (pwr_en synchronized into CLK-PHY by 2 flops), combinational to o_utmi_drvvbus: the pin follows the power-off state 2 CLK-PHY cycles after o_vbus_pwr_en falls (limit 4). In ULPI, w_otg_want bit 5 = DrvVbus and bit 6 = DrvVbus & ext_vbus; a mismatch with the shadow reg_otg_wr makes w_op_start schedule an OTG Control write (after any pending Function Control write) as soon as the adapter is idle, dir is low, the link is idle and the PHY is not asleep (w_lp_hold). While the PHY is in low power (port suspended, clock stopped) the write waits for a wake, and no wake source includes the over-current event (wake request = rmt_wake/port_res/soft reset only), so with option B of HDS 14.5 (CPEN switching VBUS) the power stays on until software resumes the port.
- Expected: HDS REQ-FUNC-041 (UTMI+ within 4 CLK-PHY cycles; ULPI register write as soon as the PHY clock runs, o_vbus_pwr_en alone until then); HDS 14.5.6 item 2 option B.
- Result: `pass`
- Related: F-032

### RI-52 ULPI TX CMD, RX CMD decode, register read/write and aborts

- Scope: REQ-IF-003 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_phyif_ulpi.sv:176-200`, `rtl/m_usb2_phyif_ulpi.sv:221-287`, `rtl/m_usb2_phyif_ulpi.sv:292-395`, `rtl/m_usb2_phyif_ulpi.sv:421-456`, `rtl/m_usb2_phyif_ulpi.sv:476-528`
- Behaviour: IDLE starts a transmit (w_tx_go: stream valid, dir and the previous dir low, no pending mode write) by driving TX CMD 0x40 / i_tx_data[3:0] and consuming the first stream byte (o_tx_ready=1); TXCMD waits for nxt, then each nxt loads the next byte; nxt with no more data sets stp for one cycle (STP state). dir high in TXCMD/TXDATA aborts (o_tx_abort, bus value 0, back to IDLE). Register operations start only from IDLE with a free bus and an idle link: immediate command 0x80/0xC0 / addr, or extended 0xAF/0xEF + address byte; write data on nxt then stp; read: RRD1 waits for the turnaround (dir rises with nxt low) and captures the data in RRD2; dir with nxt (USB receive) or a time-out of PARA_USB2_ULPI_RD_TMO cycles aborts and the operation is retried because its request stays pending. Function Control (04h) = {0, SuspendM, Reset 0, OpMode, TermSelect, XcvrSelect} and OTG Control (0Ah) = {UseExtVbusInd 0, DrvVbusExt, DrvVbus, ChrgVbus, DischrgVbus, DmPd, DpPd, IdPullup} are rewritten whenever the wanted value differs from the shadow; the shadows start at FFh so both are written after hard reset. RX CMD: w_rx_cmd = dir & dir_d & ~nxt (not in RRD2): LineState [1:0], VbusState [3:2], RxEvent [5:4] (01 active, 11 error, 10 HostDisconnect), ID = ~data[6]. The output enable is the registered ~dir, so the link stops driving at the end of the turnaround cycle. Defects: the RX CMD decode is not gated in low power, when dir is high and data carries the low-power signals (PB-40); the ID bit is inverted (PB-39); a stream whose first byte is FFh (Test_J) is sent with TX CMD 0x4F instead of NOPID 0x40 (PB-42).
- Expected: HDS REQ-IF-003, 6.3 ULPI rows, 10.1.7; ULPI 1.1 sections 3.8 (TX CMD 01b+PID, NOPID 40h; RX CMD byte Table 7; register read/write; abort by dir), 4.
- Result: `issue`
- Related: PB-39, PB-40, PB-42, F-031

### RI-53 ULPI response time through the adapter

- Scope: REQ-IF-004 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_phyif_ulpi.sv:189-192`, `rtl/m_usb2_phyif_ulpi.sv:222-225`, `rtl/m_usb2_phyif_ulpi.sv:477-505`
- Behaviour: Receive: data bytes are registered once (reg_rx_d/reg_rx_dv) and RxActive falls on the cycle after dir falls or on an RX CMD with RxActive 0, so the link sees the packet end 1-2 cycles after the PHY. Transmit: a stream request starts the TX CMD in the next cycle if the bus is free and no mode write is pending. A pending Function/OTG Control write or a user register operation that started before the request delays the TX CMD by up to the length of that operation (3-4 cycles for a write, up to RCMD + PARA_USB2_ULPI_RD_TMO + 2 cycles for a read that times out). User register operations are gated by i_link_idle at their start only. Whether the 192 bit-time HS limit holds with the PHY pipeline and a worst-case register read in front of a handshake is a timing measurement that cannot be decided from the code alone; TEST-004 claims it.
- Expected: HDS REQ-IF-004, REQ-FUNC-006/014 (8-192 bit-time turnaround incl. PHY delay).
- Result: `not-assessable`
- Related: none

### RI-54 ULPI low power entry, wake detector and exit

- Scope: REQ-IF-011, REQ-RESET-002 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_phyif_ulpi.sv:188-198`, `rtl/m_usb2_phyif_ulpi.sv:460-474`, `rtl/m_usb2_phyif_ulpi.sv:496-503`, `rtl/m_usb2_phyif_ulpi.sv:509-512`, `rtl/m_usb2_ulpilp.sv:31-99`, `rtl/m_usb2_core.sv:951-963`, `rtl/m_usb2_core.sv:1741`
- Behaviour: Entry: the speed engine drives SuspendM 0 in DV_SUSP/HP_SUSP after 8 quiet crossing cycles; the adapter writes Function Control with bit 6 = 0 and the shadow reg_fc_wr[6] becomes 0, so o_lp_active = 1 and w_lp_hold = 1 (no register operation starts). Exit: m_usb2_ulpilp (CLK-BUS) sets reg_stp when its synchronized lp flag is 1 and i_wake_req = (rmt_wake & rmt_wake_en & device) / (port_res & host) / soft_busy; o_ulpi_stp = reg_stp / (stp_lp & w_lp_hold) is therefore driven asynchronously; when dir falls (CLK-PHY running again) reg_lp_woke sets and the gate releases stp in the next cycle, and ulpilp clears its flop after seeing synchronized dir high then low. One wake per low power period. Gaps: ulpilp has only i_ulpi_dir as pin input (DEC-004); LineState on data[1:0] and the interrupt on data[3] are not watched, so a host resume K, a bus reset SE0, a device remote-wake K or a disconnect cannot wake a PHY that stopped its clock (PB-41); a suspended ULPI device therefore cannot be reset from suspend (REQ-RESET-002) or resumed by the host. While dir is high in low power the RX CMD decoder keeps sampling data[7:0] as RX CMDs (PB-40). For UTMI+ builds REQ-RESET-002 is met: DV_SUSP -> DV_RST on SE0 stable 3 us after J (reg_susp_j), with m_usb2_utmilp raising SuspendM on the SE0.
- Expected: HDS REQ-IF-011, 6.3 'ULPI low power mode' row, 10.1.7 UL_LP/UL_WAKE, 14.5.5 (link reads LineState on DATA0/1 and int on DATA3 through ulpilp); ULPI 1.1 3.9; REQ-RESET-002 / USB 2.0 7.1.7.5 reset from suspend.
- Result: `issue`
- Related: PB-41, PB-40, F-026, F-027

### RI-55 PHY mode rows (XcvrSelect, TermSelect, OpMode, pull-downs) and change on idle

- Scope: REQ-IF-012 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_spd.sv:808-914`, `rtl/m_usb2_spd.sv:917-950`, `rtl/m_usb2_spd.sv:1015-1020`, `rtl/m_usb2_phyif_ulpi.sv:176-192`
- Behaviour: p_com_mode gives, per state: DV_OFF 01/0/01 pd 00; DV_FS/RST/FSCHK/RESM 01/1/00; DV_CHK/CHJ 00/1/10; DV_HS 00/0/00; DV_SUSP 01/1/00 SuspendM by reg_sq; DV_RWAKE 01/1/10; HP_OFF/DBNC/CONN 01/1/00 pd 11; HP_SE0/RSTW 00/0/00; HP_LISTK/CHIRP 00/0/10; HP_EN 00/0/00, 01/1/00 or 10/1/00 by speed; HP_SUSP 01/1/00 or 10/1/00; HP_RESM 01/1/10 or 10/1/10; test streams force OpMode 10; loopback 01/1/01. OpMode 11b and XcvrSelect 11b are never produced; the PIPE_MODE reset value is the non-driving row; every row matches the HDS 6.3 table (BUG-050/051 fixes complete). The chirp/resume/test streams start only one cycle after OpMode 10b is on the pins (reg_mode_rdy) and the ULPI transmit waits for the mode write (BUG-027). Not met: (a) HP_EN -> HP_SUSP / HP_SE0 follow the CSR edge in the same cycle, without checking that the link is idle, so a packet in flight sees XcvrSelect/TermSelect change (PB-43); (b) at DV_RWAKE -> DV_RESM and HP_RESM -> HP_EN, TXValid falls and OpMode/XcvrSelect change in the same cycle (PIPE_MODE 0), while the HDS row says OpMode returns to 00b only after the TX end delay (PB-44).
- Expected: HDS REQ-IF-012, table of 6.3, DEC-048; UTMI 1.05 / ULPI 1.1 Table 40; UTMI+ rule: no OpMode/XcvrSelect change while transmitting (6.3 UTMI+ transmit row).
- Result: `issue`
- Related: PB-43, PB-44

### RI-56 ULPI ID from RX CMD bit 6 and OTG Control initialization

- Scope: REQ-IF-013 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_phyif_ulpi.sv:180`, `rtl/m_usb2_phyif_ulpi.sv:486`, `rtl/m_usb2_phyif_ulpi.sv:496-503`, `rtl/m_usb2_phyif_ulpi.sv:521`, `rtl/m_usb2_spd.sv:263-265`, `rtl/m_usb2_spd.sv:813-815`
- Behaviour: OTG Control is written automatically: IdPullup = 1 in dual-role builds (w_id_pullup), DpPulldown/DmPulldown = reg_role_host, DrvVbus as in RI-51. reg_iddig resets to 1 (B-device) and is loaded on every RX CMD with ~i_ulpi_data[6]. The speed engine takes host role when iddig = 0. Thus an RX CMD with ID = 1 (ID pin floating, mini-B or no cable, which is what the ULPI ID bit reports, and also what the project's ULPI PHY BFM sends: rxcmd = {0, v_iddig, ...} with v_iddig = 1 for mini-B) makes reg_iddig = 0 and the core a host; a mini-A plug (ID = 0) makes it a device. There is no 50 ms qualification after IdPullup is written: the first RX CMD after reset is used at once (only the 'both FSMs OFF' rule limits the effect). ULPI builds in the regression are device-only or host-only, so the decode is never exercised (TEST-031 runs in host_ulpi_axim).
- Expected: HDS REQ-IF-013; ULPI 1.1 Table 7 RX CMD bit 6 'ID: value of IdGnd (UTMI+ IdDig), valid 50 ms after IdPullup = 1'; HDS 4.x i_utmi_iddig: 0 = mini-A, 1 = mini-B.
- Result: `issue`
- Related: PB-39, F-028

### RI-57 UTMI+ SuspendM wake without CLK-PHY (m_usb2_utmilp)

- Scope: REQ-IF-015 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_utmilp.sv:70-181`, `rtl/m_usb2_phyif_utmi.sv:156`, `rtl/m_usb2_spd.sv:955-969`, `rtl/m_usb2_core.sv:889-896`, `rtl/m_usb2_core.sv:1741`
- Behaviour: LineState and the CLK-PHY flop reg_suspend_n cross by 2FF library synchronizers into CLK-BUS. While synchronized suspend_n = 1 all state clears. When it is 0, the settle step arms only after LineState has been stable and non-SE0 for 4 cycles, storing it as the idle value; armed, a line different from idle for 4 cycles sets o_wake (line wake); a line wake with the engine still suspended clears after 4 cycles back at idle; the software request (rmt_wake & rmt_wake_en for a device, port_res for a host) sets o_wake once per suspend period. o_utmi_suspend_n = engine flop OR o_wake, and o_wake clears only when the synchronized engine flop is 1, so the pin cannot glitch low at the hand-off. Delay ~7 CLK-BUS cycles. Gap: the settle step never arms while the line is SE0; in HP_SUSP of a high-speed port the line is SE0 until the device reverts (up to 3.125 ms). If the device is unplugged during that window the line stays SE0, the detector never arms and never wakes, SuspendM is already low (reg_sq expired) and a PHY that stops CLK-PHY leaves HP_SUSP (and its 'SE0 after 4 ms = disconnect' exit) frozen: the disconnect is not reported until software resumes the port (PB-45).
- Expected: HDS REQ-IF-015, 6.3 SuspendM table, CDC-008, SVA-017; UTMI 1.05 p.21/p.48; REQ-FUNC-016 'a suspended port shall report a disconnect after SE0 for 2.5 us'.
- Result: `issue`
- Related: PB-45

### RI-58 Timer constants at 60/30 MHz and with PARA_USB2_TSCALE

- Scope: REQ-FUNC-011, REQ-FUNC-013, REQ-FUNC-016, REQ-FUNC-018 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_spd.sv:53-81`, `rtl/m_usb2_core.sv:132`, `rtl/m_usb2_cfgchk.sv:105-106`
- Behaviour: All times are (us x PARA_USB2_CLK_MHZ) >> $clog2(TSCALE); CLK_MHZ is 60 for 8-bit and 30 for 16-bit UTMI (core:132). At TSCALE 1 every constant matches its HDS value at both clocks (RSTDET/FILT 3 us = 180/90 cycles, CHIRPK 1.2 ms, CHWAIT 2.5 ms, IDLE 3 ms, REVERT 400 us, RWIDLE 1.8 ms, RWAKE 10 ms, HCHIRP 50 us, HRSE0 3 ms, HRST 50 ms, HRSM 20 ms, HSUSPW 4 ms, DBNC 100 ms = 6,000,000 cycles &lt; 2^28). LPARA_T_L1 (5 us) is not scaled, by design. The microsecond filters are scaled too: at TSCALE 256 and 60 MHz LPARA_T_RSTDET = LPARA_T_FILT = 180 >> 8 = 0 (also at 4096, and at 30 MHz). With reg_dtmr reloaded to 0 in DV_FS, any SE0 cycle, including the 2-bit SE0 of every full-speed EOP, satisfies w_ls_se0 & w_se0_det and moves the device to DV_RST; every 3-us filter (K detect, disconnect, chirp K/J) becomes 0. m_usb2_cfgchk accepts 256 and 4096.
- Expected: HDS section 8 PARA_USB2_TSCALE (1, 16, 256, 4096; divides the millisecond timers), REQ-VER-002 ('every millisecond-scale timer'), DEC-009.
- Result: `issue`
- Related: PB-46

### RI-59 Completeness of the BUG-050..053 and BUG-064 fixes

- Scope: REQ-IF-012, REQ-IF-015, REQ-IF-011 (group D, speed, power, ULPI and over-current)
- RTL: `rtl/m_usb2_spd.sv:749-753`, `rtl/m_usb2_spd.sv:808-914`, `rtl/m_usb2_spd.sv:925-965`, `rtl/m_usb2_utmilp.sv:99-160`, `rtl/m_usb2_phyif_ulpi.sv:188-198`, `rtl/m_usb2_phyif_ulpi.sv:433-474`, `rtl/m_usb2_core.sv:904-954`
- Behaviour: BUG-050: all five rows and the PIPE_MODE reset row are as in DEC-048 (checked state by state, RI-55); OTG bit 6 = DrvVbus & ext_vbus. BUG-051: HP_RSTW -> HP_EN without a handshake keeps LS (reg_speed 2) else FS, no line sampling. BUG-052: m_usb2_utmilp present and wired (o_utmi_suspend_n = engine OR wake); G-1 HP_SUSP exits on K of the port speed and on SE0 after 4 ms; G-2 chirp 1.2 ms. Residual: the detector cannot arm on SE0 (PB-45). BUG-053: reg_sq waits for 8 quiet crossing cycles only for the first fall in a suspend period. BUG-064: u_phyif is reset by w_rst_n_phy only; i_soft_phy sets reg_resync and the shadows are reset to FFh from an idle adapter with an awake PHY (reg_fc_wr[6] = 1); while SuspendM is 0 and dir has not fallen, w_lp_hold blocks w_op_start and passes the low-power stp; the soft reset joins the ulpilp wake request. After a soft reset of a sleeping PHY the engine wants SuspendM 1, the FC write happens after the wake (lp_woke), then the resync rewrites both registers; the sequence closes. The fixes are complete for what they target; they do not address the missing ULPI line wake (PB-41).
- Expected: verification/docs/bugs.md BUG-050..053, BUG-064; DEC-048, DEC-049, DEC-054.
- Result: `pass`
- Related: none

### RI-60 AXI4 master address/data handshake and burst shape (INCR, &lt;=16 beats, 4 KB, WLAST)

- Scope: REQ-IF-006 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_dma.sv:421`, `rtl/m_usb2_dma.sv:455-466`, `rtl/m_usb2_dma.sv:469-481`, `rtl/m_usb2_dma.sv:565-579`, `rtl/m_usb2_dma.sv:597-649`, `rtl/m_usb2_dma.sv:653-707`, `rtl/m_usb2_dma.sv:1046-1064`, `rtl/m_usb2_dma.sv:1075-1136`
- Behaviour: Write side: AWVALID = (rx state R_AW) / write-back address state; it depends only on state registers, never on AWREADY, and the state leaves R_AW only on AWREADY, so VALID is held until READY. AWADDR=reg_r_addr and AWLEN=w_r_nb_calc-1 come from reg_r_left/reg_r_addr, which change only on o_rs_pop (R_W) or at the descriptor read (R_DRD), so they are stable in R_AW (AWLEN/AWCACHE/AWPROT from live u2_dma_cfg = formal item 3, not re-reported). Burst length = min(burst_len clamped 1..16, rows left, (4096-addr[11:0])>>BSH clamped to 16): &lt;=16 beats and no 4 KB crossing for a row-aligned address. reg_r_nb is captured every R_AW cycle and WLAST = (reg_r_beat == reg_r_nb-1); reg_r_beat resets in R_AW and counts pops, so exactly AWLEN+1 beats with WLAST on the last. WVALID = R_W & i_rs_vld; i_rs_vld comes from the response FIFO and only falls on a pop, which needs WREADY, so WVALID/WDATA are stable until WREADY. Last-beat strobes keep len mod row bytes. Read side: ARVALID = T_AR / descriptor-read states; ARADDR/ARLEN from reg_t_addr/reg_t_left (changed only by accepted R beats) are stable; RREADY = T_R & bus-port grant (READY depending on VALID is legal). One outstanding read and one outstanding write; IDs 0. No alignment check of reg_r_addr/reg_t_addr or of a descriptor word 0: an address in the last row of a page (0xFFE on 32-bit) gives (4096-0xFFE)>>2 = 0, nb=0 and AxLEN=0xFF (PB-51). (line numbers of rtl/m_usb2_dma.sv remapped to HEAD 94dbf4b)
- Expected: REQ-IF-006 / HDS 6.3 line 944: INCR &lt;=16 beats, aligned full-width beats, no 4 KB crossing; AMBA AXI (REF-010): VALID held until READY with stable payload, VALID not dependent on READY; bursts must not cross 4 KB.
- Result: `issue`
- Related: PB-51

### RI-61 BRESP/RRESP error handling and recovery of the AXI4 master

- Scope: REQ-IF-006 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_dma.sv:1290-1315`, `rtl/m_usb2_dma.sv:508-514`, `rtl/m_usb2_dma.sv:613-616`, `rtl/m_usb2_dma.sv:677-686`, `rtl/m_usb2_dma.sv:1103-1106`, `rtl/m_usb2_dma.sv:1186-1194`, `rtl/m_usb2_dma.sv:584`, `rtl/m_usb2_dma.sv:859-861`
- Behaviour: reg_axi_err is a one-cycle pulse on any accepted B (bvalid&bready) or R beat (rvalid&rready) whose response is not OKAY; reg_dma_err follows one cycle later. reg_halt is set by reg_axi_err & ahb_err_stop and cleared only while dma_en=0; it is tested only in w_rx_go and w_pick, so the packet in progress always completes. A write burst with SLVERR still proceeds (next burst, UPD, POP): the packet is released and the buffer address advanced, data lost with only the global flag. A read data beat with SLVERR is written into the transmit queue and the packet committed (accepted by DEC-042 FND-003, so it is sent on USB). A descriptor read (R_DRD/T_DRD) with SLVERR/DECERR is decoded exactly like a good one: w_d_w0/w_d_w1 from i_axim_rdata of the errored beats immediately select the buffer address, the length and the next state (R_AW for receive, T_CRED->T_AR for transmit), see PB-48. err_stop=1 halts all endpoints (global), not 'the endpoint', and no per-endpoint flag exists. Recovery: dma_en 0 then 1 clears the halt; no ERR state as drawn in HDS 10.1.8. (line numbers of rtl/m_usb2_dma.sv remapped to HEAD 94dbf4b)
- Expected: HDS 6.3 line 944 'Stop the channel, set DMA error status, raise interrupt'; 10.1.8 DESC_RD/RDATA/BRESP -> ERR on an error response; ERR-007 'DMA stops when ahb_err_stop = 1; endpoint or channel flag'; DEC-042 FND-003 accepts commit of a data read burst with error. AXI REF-010: data of a beat with SLVERR/DECERR is not valid.
- Result: `issue`
- Related: PB-48, F-034, F-040

### RI-62 Scatter-gather descriptor read, write-back, pointer +8 and end of chain

- Scope: REQ-FUNC-036 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_dma.sv:485-565`, `rtl/m_usb2_dma.sv:600-631`, `rtl/m_usb2_dma.sv:653-720`, `rtl/m_usb2_dma.sv:768-776`, `rtl/m_usb2_dma.sv:1082-1136`, `rtl/m_usb2_dma.sv:1138-1203`, `rtl/m_usb2_dma.sv:1257-1283`
- Behaviour: Receive: R_IDLE checks the 8-byte descriptor window, goes R_DAR (ARLEN=1 on 32 bit, 0 on 64 bit, only when the transmit fill neither holds nor is about to take the AR channel); R_DRD captures word 0 and on RLAST evaluates w_d_rx_bad = (len &lt; packet length) / buffer outside window. Good -> R_AW data bursts -> R_B -> R_WBA: one beat at dp+4 (strobe 0F; upper lane at dp on 64 bit) with {short, err, done=1, software bits [23:16] kept, bytes not transferred}; overflow -> no data access, write-back err=1, len unchanged, dma_err pulse. reg_r_dp += 8 on the write-back B, R_UPD loads reg_r_dp into the address CSR, R_POP releases the packet. Transmit: T_CRED -> T_DAR/T_DRD (descriptor window first) -> T_CRED with dv=1 -> T_AR/T_R -> T_CM commit -> T_WBA..T_WBB (reg_t_dp += 8) -> T_UPD (credit -= reg_t_rows, CSR load of reg_t_dp). len is capped to mps; len=0 ends the job without write-back; last/ioc are not interpreted. A transmit buffer window violation goes T_CRED->T_WBA with reg_t_len=0 and werr but reg_t_rows keeps the rows of the never-committed packet, which T_UPD subtracts from the credit (PB-47). A zero-length OUT packet goes R_IDLE->R_POP with no descriptor read or write-back (PB-52). An errored descriptor read is used as valid (PB-48). (line numbers of rtl/m_usb2_dma.sv remapped to HEAD 94dbf4b)
- Expected: REQ-FUNC-036 and HDS section 9: one descriptor per packet; write back done/err/short and bytes not transferred; keep software bits; +8 after each packet; an OUT packet longer than len is not stored, gets err+done and dma_err; transmit len=0 ends the transfer; DEC-013 channel sharing.
- Result: `issue`
- Related: PB-47, PB-48, PB-52, F-035, F-036, PB-59

### RI-63 DMA address window check before any AXI access

- Scope: REQ-IF-014 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_dma.sv:515-548`, `rtl/m_usb2_dma.sv:600-607`, `rtl/m_usb2_dma.sv:1082-1098`, `rtl/m_usb2_dma.sv:1180-1185`, `rtl/m_usb2_dma.sv:1299-1304`
- Behaviour: w_win_top = wlim+1 (inclusive limit); object ends are computed in 33 bits so a wrap past 2^32 is a violation. Receive plain: at R_IDLE the head packet [base, base+len) is checked; a violation goes directly to R_POP (packet dropped, no AXI access, address not advanced) and reg_win_err -> dma_err. Receive SG: the 8-byte descriptor is checked at R_IDLE (violation -> drop, dma_err, no descriptor access); the buffer [w0, w0+len) is checked at the last descriptor beat before any data access (violation -> write-back with err, dma_err). Transmit: in T_CRED, before T_AR/T_DAR, w_t_win_hit checks the descriptor (dv=0) or the packet [addr, addr+min(rem,cap)); plain/descriptor violation -> T_IDLE, job ended, dma_err; SG buffer violation -> write-back err and the job ends at T_UPD. The descriptor write-back address lies inside the checked 8 bytes. Byte-versus-row length is formal item 4 (not re-reported). Credit side effect of the SG transmit violation: PB-47. Note: the working copy under edit for BUG-066 routes mps=0 through w_t_win_hit too, which would inherit PB-47 in SG mode. (line numbers of rtl/m_usb2_dma.sv remapped to HEAD 94dbf4b)
- Expected: REQ-IF-014 / ERR-017: with win_en=1 only buffers and descriptors inside [wbase, wlim]; a violation stops the transfer before any AXI access, sets dma_err and marks the descriptor err.
- Result: `pass`
- Related: PB-47

### RI-64 End of a transmit job on ep_dis, ch_dis, halt, core_en fall and flush (BUG-054..062 fixes)

- Scope: REQ-FUNC-042 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_dma.sv:794-820`, `rtl/m_usb2_dma.sv:855-864`, `rtl/m_usb2_dma.sv:867-925`, `rtl/m_usb2_dma.sv:933-1005`, `rtl/m_usb2_dma.sv:1082-1098`, `rtl/m_usb2_dma.sv:1121-1128`, `rtl/m_usb2_axs.sv:325`, `rtl/m_usb2_axs.sv:538-604`, `rtl/m_usb2_axs.sv:608-640`
- Behaviour: DMA: w_cancel[slot] = rising edge of ep_dis/ch_dis / core_en fall / soft-reset hold / i_hc_halt_set / rising fl_tx on the slot's queue (shared host queue: only its owner). It clears reg_live; a running packet sees w_t_abort: in T_CRED it leaves to T_IDLE before any AXI access; in T_AR/T_R the packet completes, T_CM commits it, T_UPD skips the address load (no SG write-back). Each such committed packet is followed by an ordered OP_FLUSH because reg_fl_send is set (software fl_tx after it falls; hardware for halted/disabled host channels and for every queue with data at the core_en fall) and w_f_want waits until reg_t_q no longer names the queue; reg_fl_wait blocks w_c_ok of the queue until FLUSHED, which restores the credit. dma_en=0 only blocks w_pick (pause). Device ep_dis relies on the documented software flush (HDS 11.2). The BUG-054/055/056/062 fixes are complete in the DMA. Write windows (AXS): the core_en fall flushes queues with data or with a burst open; a burst open with reg_w_rows=0 is held (w_w_hold) only until FLUSHED, then its beats are written and committed while core_en is still 0, with the credit forced to the region size, so the rows survive into the next enable (PB-53). (line numbers of rtl/m_usb2_dma.sv remapped to HEAD 94dbf4b)
- Expected: REQ-FUNC-042 and DEC-050 (2),(3),(4),(7): end at a packet boundary; no data of an ended job and no byte queued before core_en fell is sent after re-enable, in the DMA and in the write windows.
- Result: `issue`
- Related: PB-53

### RI-65 Transmit job scheduling: no wait inside a job, EP0 first, host class queue owner

- Scope: REQ-FUNC-043 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_dma.sv:823-864`, `rtl/m_usb2_dma.sv:867-925`, `rtl/m_usb2_dma.sv:1082-1098`, `rtl/m_usb2_dma.sv:1257-1283`
- Behaviour: In T_IDLE a candidate slot is picked only if live, of the active role, not cancelled, not ep_dis/ch_dis, queue credit >= rows of min(rem, mps), its queue not waiting for a flush, and (shared host queue) the queue empty or owned by this channel (plus the periodic multi-transaction rule). When the candidate cannot start, reg_cand moves every cycle: to EP0 if live and the last candidate was not EP0 (device role), else to the next live slot after reg_rr with wrap. After every packet the CSR address load pulse (reg_ld_epi_we/reg_ld_hc_we) blocks w_pick for one cycle, which forces a rotation, so one packet per grant. The credit only grows between pick and T_CRED and the SG length is &lt;= mps, so the T_CRED wait for credit is bounded; the other T_CRED wait (AR channel held by a receive descriptor read) is bounded too. A full region is skipped, not waited for, and EP0 is every second candidate. (line numbers of rtl/m_usb2_dma.sv remapped to HEAD 94dbf4b)
- Expected: REQ-FUNC-043, DEC-050 (1), DEC-051: no wait inside a job for room; a job whose region has no room or whose class queue is owned by another channel does not delay others; EP0 first.
- Result: `pass`
- Related: none

### RI-66 rx_idle / tx_idle status and busy-to-idle causes

- Scope: REQ-FUNC-044 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_dma.sv:1012-1038`, `rtl/m_usb2_fifo.sv:357-368`, `rtl/m_usb2_core.sv:676-686`, `rtl/m_usb2_core.sv:1727-1731`
- Behaviour: o_rx_idle = ~i_rx_pend & receive FSM in R_IDLE & event queue empty. i_rx_pend is the 2-FF copy of the CLK-PHY level (sop / packet open / packet length queue not empty), set at the start of a packet (before done) and cleared only after the bus side POP removed the last packet; the DMA reaches R_IDLE only after the data B (and the SG write-back B) and the POP, so rx_idle=1 implies memory written with response and released; the sync delay only lengthens busy. Halt or dma_en=0 with pending packets keeps rx_idle=0 (correct). o_tx_idle = T_IDLE & (no live job of the active role / reg_miss saturated at 2*NS+2 cycles without pick/arm). Events pulse on each 0->1 change; both reset to 1. AXI-slave builds tie both to 1 and the events to 0. After a credit event or dma_en returning to 1 makes a waiting job able to proceed, tx_idle stays 1 until the rotation reaches it (about NS+1 cycles), F-041 (Observation). fl_rx with announced packets can keep rx_idle at 0 forever (PB-14). (line numbers of rtl/m_usb2_dma.sv remapped to HEAD 94dbf4b)
- Expected: REQ-FUNC-044 / DEC-052: rx_idle only when every received packet is in memory with write response and released; tx_idle only when no transmit packet is fetched and no armed job can proceed; one cause per busy-to-idle change.
- Result: `pass`
- Related: F-041, PB-14

### RI-67 AXI4 slave windows: FIXED/INCR bursts, SLVERR outside windows, multi-burst packets

- Scope: REQ-IF-007 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_axs.sv:262-273`, `rtl/m_usb2_axs.sv:276-278`, `rtl/m_usb2_axs.sv:321-361`, `rtl/m_usb2_axs.sv:363-382`, `rtl/m_usb2_axs.sv:385-397`, `rtl/m_usb2_axs.sv:430-489`, `rtl/m_usb2_axs.sv:491-512`, `rtl/m_usb2_axs.sv:701-707`
- Behaviour: AWREADY/ARREADY = FSM idle. The channel is address bits [15:12]; bits [11:0], burst type, size and length are not checked (FIXED and INCR behave the same because every beat is the next row; WRAP, a narrow AxSIZE or AxLEN > 15 are also accepted). Write: reg_w_err = ~w_w_ok (win_en, core_en, no soft reset, channel present, enabled, dir_in=1, queue exists); with err every beat is accepted and dropped, BRESP=SLVERR, o_err_evt pulses; else each beat becomes one OP_WR (WREADY = bus-port grant), WLAST -> W_CM (commit) -> W_RESP; BVALID/BID stable until BREADY. Read: reg_r_err = ~w_r_ok / event queue empty / head tag != region; with err ARLEN+1 beats of 0 with SLVERR. Good read: reg_r_left &lt;= rows of the head packet, reg_r_rq_left &lt;= min(ARLEN+1, rows); after the burst R_POP releases the packet only when reg_r_left==0, else returns to R_IDLE for a further burst. But the next AR reloads reg_r_left with the full head rows, so a packet read in two or more bursts is never released and later reads run past it (PB-49). A burst with ARLEN+1 > rows requests only 'rows' then waits for i_rs_vld forever: no RLAST, read channel hung until a soft reset (PB-50). Soft reset: W sets reg_w_err in W_DATA/W_CM, R sets reg_r_err only between beats; RVALID/RDATA stable until RREADY with PIPE 0 and 1.
- Expected: REQ-IF-007, HDS 6.3 line 945, IF-005: FIXED and INCR bursts of at most 16 beats into a window, SLVERR outside; with the 16-beat AXI3 profile a packet above 64 bytes (32-bit) must be read in several bursts. AXI REF-010: a slave completes every accepted burst with ARLEN+1 beats.
- Result: `issue`
- Related: PB-49, PB-50, F-038

### RI-68 o_dma_req / i_dma_ack handshake

- Scope: REQ-IF-009 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_axs.sv:658-698`
- Behaviour: w_req_cond[c]: channel enabled, win_en and core_en; write window: credit of the mapped queue >= max(1 row, min(req_thr in rows, region size)) and credit != 0; read window: event queue not empty and head tag == region (req_thr ignored, DEC-038). o_dma_req = cond & ~busy & ~reg_req_msk, busy = a burst of that channel between its address and its response/release, reg_req_msk = i_dma_ack delayed one cycle. So the request falls at the start of the burst (not when the DMA controller finishes it), is blanked one cycle after an ack and rises again if the condition holds. An ack without a request is only a one-cycle blank; nothing counts it as an error. core_en=0 drops every request without an ack (DEC-050 (7)). The request is combinational from registered state and CSR copies only.
- Expected: REQ-IF-009: request rises at the threshold, stays high until the DMA controller finishes the burst, ack one pulse per burst; HDS 6.3 line 946: an ack without request is ignored and counted as a DMA error; DEC-036 revised the request to fall during a burst.
- Result: `issue`
- Related: F-037

### RI-69 Write window request versus free room, and flush during a write

- Scope: REQ-IF-016 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_axs.sv:280-319`, `rtl/m_usb2_axs.sv:325`, `rtl/m_usb2_axs.sv:491-512`, `rtl/m_usb2_axs.sv:538-604`, `rtl/m_usb2_axs.sv:608-640`, `rtl/m_usb2_axs.sv:658-678`
- Behaviour: The mapped queue (region_q: device endpoint n -> n+1, 30/31 -> host class queues, 16+n -> channel queue when HOST_CHQ_EN=1) has a credit counter that starts at the region size, gains the CRD events from CLK-PHY and loses one row per accepted beat; the request follows that credit. On a rising fl_tx for the queue reg_fl_wait is set, but neither the credit nor a high request changes; a burst that arrives with no row written yet is held with WREADY low (w_w_hold) until FLUSHED, then written into the emptied queue, and FLUSHED restores the credit. A burst that already wrote rows keeps writing; the ordered OP_FLUSH is sent only after that burst left W_DATA/W_CM, so those rows are discarded. The register-path flush in CLK-PHY comes first, the ordered flush second (DEC-050 (3),(5)). Matches the requirement; the core_en-fall variant is PB-53.
- Expected: REQ-IF-016, DEC-050 (5), DEC-051: the request follows the free room of the mapped queue; a flush does not withdraw a high request; a write during a flush waits and is stored in the emptied queue.
- Result: `pass`
- Related: PB-53

### RI-70 Bus-port CDC FIFOs and outstanding read bookkeeping

- Scope: REQ-IF-006, REQ-IF-007 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_cdc_fifo.sv:83-190`, `rtl/m_usb2_dma.sv:653-707`, `rtl/m_usb2_dma.sv:1209-1254`, `rtl/m_usb2_axs.sv:491-528`
- Behaviour: Three library Gray-pointer async FIFOs of depth 8 (2-FF cells): request (CLK-BUS->CLK-PHY, {op,q,row}, write = vld & ~full, o_rq_rdy=~full), response (CLK-PHY->CLK-BUS, written when the RAM read of a bus request returns, no back pressure: a write while full would be dropped) and event (CLK-PHY->CLK-BUS, o_ev_rdy=~full back-pressures m_usb2_fifo). Both bus engines pop events every cycle. The response FIFO is protected by bookkeeping: the DMA keeps reg_r_outst &lt;= 4 (increment on an RD grant, decrement on pop, both in one cycle leave it unchanged), the AXI slave keeps reg_rs_out &lt; 8 = depth. For the 8-deep case a pop moves the read pointer at least one CLK-BUS cycle before the request that reuses the slot is written, and that request needs the 2-FF write-pointer sync, the RAM read and the response register in CLK-PHY, so the response write sees the updated synchronized read pointer. Soft reset (DEC-053) empties both sides with the library software reset after o_quiet. The 8-entry DMA/AXS event queues match the 8-entry packet length queue of m_usb2_fifo, so the event queue cannot overflow. (line numbers of rtl/m_usb2_dma.sv remapped to HEAD 94dbf4b)
- Expected: HDS section 7 CDC-004, DEC-006, DEC-053: the response FIFO is never written while full; events never lost.
- Result: `pass`
- Related: none

### RI-71 Soft reset (swrst) with an AXI burst in progress

- Scope: REQ-IF-006, REQ-IF-007 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_dma.sv:584-586`, `rtl/m_usb2_dma.sv:794-796`, `rtl/m_usb2_dma.sv:752-764`, `rtl/m_usb2_axs.sv:276-278`, `rtl/m_usb2_axs.sv:378-381`, `rtl/m_usb2_axs.sv:477-480`
- Behaviour: DMA: i_soft_busy blocks w_rx_go and w_pick and cancels every job (w_job_off); a job in T_CRED leaves before any AXI access, a burst in progress runs to completion (B received, packet committed or popped), so no AXI transaction is left open; o_quiet = both FSMs idle; i_soft_act then clears the event queue, the credits and the flush state. AXS: a write burst in W_DATA/W_CM sets reg_w_err (remaining beats sunk, BRESP=SLVERR, uncommitted rows dropped by the CLK-PHY reset); a read burst sets reg_r_err only between beats (~w_rb_vld / w_rb_rdy), so RDATA/RRESP never change under RVALID without RREADY; o_quiet lets the reset proceed while the burst completes with SLVERR. A hung AXI memory keeps rstbusy=1 (documented in DEC-053). (line numbers of rtl/m_usb2_dma.sv remapped to HEAD 94dbf4b)
- Expected: HDS 7.3 line 1067 and DEC-053: the AXI master finishes its packet and starts no other; a slave burst in progress ends with SLVERR; a read changes its response only between beats.
- Result: `pass`
- Related: none

### RI-72 Receive flush (fl_rx) with packets already announced to the bus side

- Scope: REQ-FUNC-044 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_fifo.sv:496-525`, `rtl/m_usb2_fifo.sv:542-575`, `rtl/m_usb2_fifo.sv:670-686`, `rtl/m_usb2_dma.sv:738-764`, `rtl/m_usb2_axs.sv:608-627`
- Behaviour: fl_rx (queue 0 flush, register path) resets reg_wptr/rptr/cnt[0] and reg_rd_off, but not the packet length queue (reg_plq_* are written only by commit and pop) and not the 8-entry event queue of m_usb2_dma/m_usb2_axs (cleared only by i_soft_act). With packets pending (DMA halted after an AXI error with ahb_err_stop=1, or dma_en=0) the bus side still holds their events: after dma_en=1 the DMA reads 'rows' from reg_rd_off=0, writes them to memory as the packet, and OP_POP subtracts w_rows_head from reg_cnt[0]=0, so the 17-bit count wraps, the free-room value saturates to 0 and the receive region refuses every later packet; rx_pend stays 1 while the PLQ is not empty, so rx_idle may never return (PB-14). No test exercises this. (line numbers of rtl/m_usb2_dma.sv remapped to HEAD 94dbf4b)
- Expected: CSR u2_fifo_ctl.fl_rx: 'Discards all data in the receive region' (usage: when the core is idle); REQ-FUNC-044 rx_idle; after a flush both sides of the packet bookkeeping must be consistent.
- Result: `issue`
- Related: PB-14

### RI-73 Isochronous IN throughput of the transmit fill

- Scope: REQ-PERF-001 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_dma.sv:1046-1064`, `rtl/m_usb2_dma.sv:1075-1136`, `rtl/m_usb2_dma.sv:1209-1254`, `rtl/m_usb2_cdc_fifo.sv:83-118`
- Behaviour: Per packet the fill spends T_IDLE (pick, plus one blocked cycle after each address load), T_CRED, then per burst T_AR (>=1 cycle) and 16 R beats at one beat per cycle when the bus-port grant is free, with a single outstanding AR (no address pipelining), then T_CM and T_UPD. With 32-bit beats a 1024-byte packet needs 16 bursts: about 16*(16+1+L)+5 cycles, L = memory read latency. At 100 MHz and L=20 this is ~600 cycles = 6 us per 1024 bytes = ~170 MB/s, against 24.576 MB/s (3 packets per 125 us). The request FIFO into CLK-PHY (60 MHz, one row per cycle when the RAM port is free) supports 240 MB/s. Credit back-pressure needs a region of at least two 1024-byte packets for continuous high-bandwidth isochronous IN (software sizing). The receive drain alternates on the bus port and does not change the conclusion. Large margin by analysis; evidence on the final RTL is missing (F-039). (line numbers of rtl/m_usb2_dma.sv remapped to HEAD 94dbf4b)
- Expected: REQ-PERF-001: with CLK-BUS >= 100 MHz sustain 24.576 MB/s isochronous IN without FIFO overflow (goal); TEST-017.
- Result: `pass`
- Related: F-039

### RI-74 APB4 completer timing, PSLVERR, PSTRB and PPROT handling of m_vlsit_csr_usb2

- Scope: REQ-IF-005 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/csr/m_vlsit_csr_usb2.sv:1471-1520`, `rtl/csr/m_vlsit_csr_usb2.sv:1819-1851`, `rtl/csr/m_vlsit_csr_usb2.sv:5589-5597`, `rtl/m_usb2_regs.sv:2334-2355`
- Behaviour: PARA_ASYNCHRONOUS is tied to 0 in m_usb2_regs (single clock i_clk_apb = CLK-BUS), so branch g_sync_csr is used. SETUP is psel & ~penable (1471). w_apb_slverr = i_slverr_en & (PPROT[1]-check-failed / paddr[1:0]!=0 / (pwrite & PSTRB != 4'hF)) (1473-1476); the PPROT check is only active when i_protect_en=1 (1472). A legal SETUP in cycle C0 captures reg_addr/reg_wdata/reg_wstrb at the end of C0 (1483-1504) and reg_wr_capture/reg_rd_capture (1828-1836); in C1 (first ACCESS cycle) w_wr_en/w_rd_en=1, the register flops and reg_rdata (5591-5596) update at the end of C1 and reg_pready rises (1842-1847), so PREADY is 1 in C2: exactly one wait state, PRDATA registered and valid with PREADY. An erroneous SETUP sets reg_slverr (1512-1518) and w_pready_nxt directly (1842), so the error completes with zero wait states and no register changes because w_apb_complete is 0. With i_slverr_en=0, a partial strobe writes only the selected byte lanes through w_wmask (1505-1509); an unaligned address is accepted but matches no register offset (full reg_addr compare) so a write is ignored and a read returns 0; a PPROT[1]=1 access is accepted even when i_protect_en=1 (see F-048). PSLVERR is held between transfers (only updated in SETUP while slverr_en=1). Reset: pready, pslverr, prdata 0.
- Expected: HDS 11.4: one wait state; PSTRB not all ones -> PSLVERR and no change when i_slverr_en=1, byte-lane write when 0; unaligned -> PSLVERR when slverr_en=1; unmapped aligned -> OKAY/read 0; PPROT[1]=1 -> PSLVERR when protect_en=1 and slverr_en=1; reserved bits read 0. APB4 (IHI0024C) allows PREADY high in the first ACCESS cycle and requires PADDR/PWDATA/PSTRB/PPROT stable from SETUP to the end of ACCESS, so sampling in SETUP is legal.
- Result: `pass`
- Related: F-048, F-055

### RI-75 w1c versus hardware set and rwi versus hardware load in the same cycle

- Scope: REQ-IF-005, REQ-REG-003 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/csr/m_vlsit_csr_usb2.sv:1914-1916`, `rtl/csr/m_vlsit_csr_usb2.sv:1984-1985`, `rtl/csr/m_vlsit_csr_usb2.sv:2040-2072`, `rtl/csr/m_vlsit_csr_usb2.sv:3357`, `rtl/m_usb2_regs.sv:1909-1960`
- Behaviour: Every u2_irq_raw field is generated as nxt = hw_we ? hw_wdata : (we & wmask ? reg & ~(wdata & wmask) : reg) (e.g. 2040-2072): a hardware set in the cycle of a software write-1-to-clear wins, so the new event is kept. m_usb2_regs drives every hw_wdata of u2_irq_raw to 1 and hw_we from m_usb2_irq o_set (1911-1960), so the hardware path can only set. rwi fields (u2_ctrl.swrst 1914-1916, u2_epi_xfr.xsize 3357) use the opposite priority: software-selected byte lanes override the hardware load in the same cycle, unselected lanes take the hardware value. swrst is cleared by o_soft_clr (regs 1909-1910). The command word sent to CLK-PHY is the CSR word one cycle after the accepted write (regs 1398-1408), so it always contains the value software wrote even if a hardware load lands in the following cycle.
- Expected: HDS 11.3: hardware set wins over a software clear for w1c; a software write wins over a hardware clear for rwi in the same cycle (u2_ctrl.swrst row); SVA-008.
- Result: `pass`
- Related: none

### RI-76 o_int_usb registered level output

- Scope: REQ-IF-008 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_irq.sv:40-60`, `rtl/m_usb2_regs.sv:1786-1905`
- Behaviour: m_usb2_irq: o_set = i_evt / (i_inj & ~reg_inj_d) feeds the w1c hardware loads; w_sts = i_raw & i_en; reg_int &lt;= (w_sts != 0) on every CLK-BUS edge, reset 0 by the synchronized bus reset; o_int_usb = reg_int (40-60). The raw flags are CSR flops, so o_int_usb is a flop output in CLK-BUS that rises one cycle after a raw flag with its enable is 1 and falls one cycle after software clears the last enabled raw flag or its enable. The 27 causes are assembled in p_com_irq_raw / p_com_irq_en (regs 1800-1891); CLK-BUS causes (axi_err, dma_err, ocur, xq_ovf, rx_idle, tx_idle) enter directly (1789-1797) and CLK-PHY causes through the update FIFO set kind (1787). Injection raises the raw flag on its rising edge only; reg_inj_d resets to 0.
- Expected: REQ-IF-008 and HDS 6.4: level output, high while any enabled status bit is set, registered in CLK-BUS, reset 0.
- Result: `pass`
- Related: PB-54

### RI-77 Ordering of u2_irq_raw.ep_xfer/hc_xfer against the per-endpoint and per-channel flags

- Scope: REQ-IF-008, REQ-CLK-003 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_dev.sv:755-756`, `rtl/m_usb2_core.sv:1767-1773`, `rtl/m_usb2_regs.sv:78-95`, `rtl/m_usb2_xreg.sv:368-375`, `rtl/m_usb2_xreg.sv:415-425`, `rtl/m_usb2_xreg.sv:429-461`, `rtl/m_usb2_regs.sv:1773-1787`
- Behaviour: In one CLK-PHY cycle the device engine raises o_epi_int_set[k] and, through w_xfer_hit (dev 755-756), w_dev_evt_xfer, which becomes bit 18 of the irq_raw set word (core 1767). The two sets sit in reg_set_pend of two different xreg slots: IRQ_RAW is slot 3 (regs 81) and EPI_INT[k] is slot 9+2*NEP1+k (regs 89; 27+k with NEP1=9), HC_INT[c] is slot 9+6*NEP1+NHC+c (71+c). A set is pushed only when the scanner reaches its slot and w_hit = set & ~clr_pend & ~pub_dirty & ~evt_hold (xreg 374-375); nothing orders set kinds of different slots. The scanner advances one slot per idle cycle (415-425), so after the 7-cycle hold expires its position p is arbitrary: for p in (27+k, NA) or [0,3] the irq_raw slot is pushed first and the per-endpoint flag 24+k CLK-PHY cycles later (68+c cycles for a host channel, about 1.1 to 1.3 us at 60 MHz and twice that at 30 MHz). During that window u2_irq_raw.ep_xfer/hc_xfer and o_int_usb are 1 while u2_ep_sum_i/o or u2_hc_sum (computed in CLK-BUS from the CSR flags, regs 1773-1785) still read 0.
- Expected: HDS 6.4 and 11.2 S16: the driver reads u2_irq_sts, then the summaries, then clears with w1c; an event must not be lost. REQ-CLK-003 requires the crossing to deliver state consistently.
- Result: `issue`
- Related: PB-54

### RI-78 i_ovrcur_n synchronizer, 16-cycle filter and o_vbus_pwr_en

- Scope: REQ-IF-010 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_ocp.sv:53-63`, `rtl/m_usb2_ocp.sv:66-112`, `rtl/m_usb2_core.sv:639-662`
- Behaviour: i_ovrcur_n goes through the library m_vlsit_afifo_sync (2FF, reset value 1 = inactive) in CLK-BUS (53-63). w_oc_in = ~sync & oc_en. reg_cnt counts consecutive active cycles; w_act_nxt rises when reg_cnt >= 15, i.e. on the 16th consecutive synchronized low cycle, and the counter restarts at 0 on any inactive cycle, so a 15-cycle glitch is ignored (74-84). The off latch is set by w_act_nxt and released only when the u2_irq_raw.ocur flag is 0 and vbus_drv is 0 (90-97); reg_pwr_en &lt;= vbus_drv & ~off is a flop reset to 0 (100-112), so o_vbus_pwr_en is a registered CLK-BUS output that falls one edge after the filtered flag (within 2 cycles) and is 0 whenever vbus_drv=0. o_oc_evt is the rising edge of the filtered flag into irq_raw.ocur (CLK-BUS cause, regs 1793). o_vbus_pwr_en (flop) is synchronized to CLK-PHY by u_sync_pwr (core 654-662).
- Expected: REQ-IF-010, HDS 6.3 over-current row and CDC-006: asynchronous active-low input, 2FF + 16-cycle filter, registered o_vbus_pwr_en, off within 2 cycles, restore only after the flag is cleared.
- Result: `pass`
- Related: none

### RI-79 xq_free reporting and xq_ovf drop rule of the register command FIFO

- Scope: REQ-REG-002, REQ-CLK-003 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_xreg.sv:147-174`, `rtl/m_usb2_xreg.sv:228-286`, `rtl/m_usb2_regs.sv:1293-1408`, `rtl/m_usb2_regs.sv:1789-1797`, `rtl/m_usb2_regs.sv:1700`
- Behaviour: Only addresses decoded by p_com_dec (regs 1293-1394) are crossing registers. An accepted APB write gives o_reg_wr_en in C1; reg_wr_vld/reg_wr_slot are registered in C2 (1398-1406) and the 32-bit command word is the whole CSR word of that slot in C2 (1408). xreg: w_used = reg_push_cnt - binary(sync(Gray pop counter)) (264), free = 8 - used, o_xq_free = 0 when the FIFO flag is full (271); w_cmd_wr_ok = wr_en & ~full & free!=0; o_xq_ovf = wr_en & ~ok (272-274), i.e. a push is dropped exactly when the visible free count is 0; push counter and tag move only on an accepted push (277-286). The Gray pop counter is a CLK-PHY flop (238-245) synchronized by the library 2FF (247-253); the count is pessimistic (late to rise, never early). o_xq_ovf goes to irq_raw.xq_ovf as a CLK-BUS cause (regs 1794) and xq_free is read live in u2_sts (1700). Since APB transfers take 3 cycles, a read of xq_free after a write already includes that write. Reset: both counters 0 (free = 8).
- Expected: REQ-REG-002 and HDS 11.2: u2_sts.xq_free = free entries 0..8; a write to a crossing field while xq_free=0 is dropped and sets xq_ovf; SVA-012.
- Result: `pass`
- Related: F-054

### RI-80 Generation-tag rule for stale hardware updates

- Scope: REQ-REG-003 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_xreg.sv:147`, `rtl/m_usb2_xreg.sv:197-202`, `rtl/m_usb2_xreg.sv:296-321`, `rtl/m_usb2_xreg.sv:469-478`, `rtl/m_usb2_regs.sv:1438-1454`, `rtl/m_usb2_regs.sv:2019-2026`, `rtl/m_usb2_dev.sv:652-692`, `rtl/m_usb2_dma.sv:787-801`, `rtl/m_usb2_dma.sv:894-901`
- Behaviour: The tag is a single global 4-bit sequence reg_seq stamped into each command entry (xreg 147) and reg_upd_seq into each update entry (469-478); neither is per register, and o_ld_* export no tag (197-202). The shadow ignores the tag (comment 296-300, DEC-002). In CLK-BUS every published word of an xfr slot is loaded into the rwi xsize/pkt_cnt fields unconditionally (regs 1452-1454, 2019-2026). The engine publishes {pkt_cnt, xsize} of its working counters (dev 747); they change at ep_en (load from the shadow), at each packet commit and at the soft reset (reset to 0, dev 652-661). A published word that was produced before a software write but loaded after it overwrites the software value in the CSR. The AXI master DMA arms a transmit job from the CSR copy in CLK-BUS: w_arm = rising ep_en & (xsize != 0) and reg_rem &lt;= CSR xsize (dma 754, 856).
- Expected: REQ-REG-003, HDS 7.2 CDC-002 and 11.3: a hardware update is applied only if its tag equals the CSR-side tag of that register; a software write increments the tag; stale updates are dropped; SVA-013.
- Result: `issue`
- Related: PB-55, F-043, F-044

### RI-81 Whole-word crossing and structures of every CLK-PHY/CLK-BUS crossing

- Scope: REQ-CLK-002, REQ-CLK-003 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_xreg.sv:150-226`, `rtl/m_usb2_xreg.sv:296-321`, `rtl/m_usb2_regs.sv:1571-1700`, `rtl/m_usb2_core.sv:620-687`, `rtl/m_usb2_core.sv:1479-1514`, `rtl/m_usb2_rst.sv:89-111`, `rtl/m_usb2_cdc_fifo.sv:89-170`
- Behaviour: CLK-BUS to CLK-PHY: commands are 48-bit entries of the library Gray FIFO (xreg 150-174) and one entry writes one whole 32-bit shadow word in one cycle (302-320); published words are one entry and all fields of the slot are loaded in the same CLK-BUS cycle (regs 1571-1700). Bus-port data uses three library Gray FIFOs (cdc_fifo 96-170, core 1479-1514). Single-bit crossings use the library synchronizer with a flop source: soft-reset req/ack (rst 89-111), o_vbus_pwr_en to CLK-PHY (core 654-662), reg_alive to CLK-BUS (665-673, 689-695), reg_rx_pend to CLK-BUS (677-685, fifo 371), xq pop counter as a registered Gray code (xreg 238-253). A scan of the m_usb2_core instance connections found no w_bus_* CSR level used by a CLK-PHY engine and no CLK-PHY level used by m_usb2_dma/m_usb2_axs except through these structures (core 820-1475 vs 1516-1754). Interrupt causes do not use m_usb2_cdc_pulse (not present in rtl/) but the set kind of the update FIFO.
- Expected: REQ-CLK-002: every crossing uses a structure listed in HDS 7.2; REQ-CLK-003: CSR fields cross only through the command/update FIFOs as whole 32-bit words, never as unqualified multi-bit levels.
- Result: `pass`
- Related: F-045, F-052

### RI-82 Reset synchronizers and the soft reset (including BUG-063 fix for both FIFO sides)

- Scope: REQ-RESET-001 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_rst.sv:76-90`, `rtl/m_usb2_rst.sv:116-175`, `rtl/m_usb2_cdc_fifo.sv:89-170`, `rtl/m_usb2_core.sv:620-637`, `rtl/m_usb2_core.sv:1479-1488`, `rtl/m_usb2_xreg.sv:150-226`
- Behaviour: Both pin resets go through m_vlsit_rst_sync (RN sync cells: asynchronous assertion, release after 2 destination edges) (rst 76-90). Soft reset: rising edge of u2_ctrl.swrst sets reg_pend; when the data interface reports i_bus_quiet, reg_req_bus=1 (155-175) and crosses by a 2FF to CLK-PHY; w_soft_active = req & ~ack runs reg_soft_cnt 0..4, reg_core_rst_n is a flop held 0 while active (o_rst_n_core = sync & reg_core_rst_n, assertion and release both synchronous), reg_ack_phy rises at count 4 (137-150); the ack crosses back, req falls, ack falls, and o_soft_clr is the falling edge of the synchronized ack (123), which clears swrst. o_soft_act (bus flops) and o_soft_phy (= ~reg_core_rst_n) drive the library software reset of the request FIFO (write side CLK-BUS) and of the response/event FIFOs (write side CLK-PHY) (cdc_fifo 92-93), so both sides of the three bus-port FIFOs are emptied (BUG-063 fix present and complete for these three FIFOs). The xreg command/update FIFOs and shadows are on the hard resets only (xreg 157-226), so commands in flight at a soft reset are delivered, not discarded. 4-phase handshake is safe for any clock ratio; if CLK-PHY is stopped the request waits.
- Expected: REQ-RESET-001, HDS 7.3 and DEC-053: async assert / sync release per domain; soft reset returns protocol state and both sides of the bus-port FIFOs to reset values; HDS 7.2 CDC-001: entries in flight at a soft reset are discarded.
- Result: `pass`
- Related: F-045, PB-55

### RI-83 Test-mode reset override, scan clock-gate enable and FIFO RAM bypass

- Scope: REQ-DFT-001 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_rst.sv:116-118`, `rtl/m_usb2_rst.sv:94-111`, `rtl/m_usb2_rst.sv:137-175`, `rtl/m_usb2_core.sv:161-162`, `rtl/m_usb2_core.sv:620-637`, `rtl/m_usb2_fifo.sv:392-404`
- Behaviour: o_rst_n_phy/bus/core = i_dft_test_en ? raw pin reset : synchronized (or soft) reset (rst 116-118), so in test mode every functional flop outside m_usb2_rst is reset directly from a pin and the soft reset flop is bypassed; the override is only in m_usb2_rst. Inside m_usb2_rst, p_ff_phy, p_ff_bus and the req/ack synchronizers are reset by w_rst_phy_sync / w_rst_bus_sync, the un-muxed outputs of the reset synchronizer cells (94-111, 137, 155), so their asynchronous reset is not controlled from a pin in test mode. i_dft_scan_en enters m_usb2_core (162) and is used nowhere: the RTL has no clock gate (no ICG, latch or gated clock found), so the clock-gate test-enable rule is vacuously met. i_dft_test_en reaches only m_usb2_rst (core 625); the FIFO RAM m_vlsit_sfifo_ram_macro instance (fifo 392-404) has no test port and no bypass.
- Expected: REQ-DFT-001 and HDS 16: all flops scannable, test-enable on every clock gate, test mode overrides reset sources in the reset controller only; HDS 6.2 i_dft_test_en row and HDS 16: test mode bypasses the FIFO RAM macro.
- Result: `issue`
- Related: PB-58, F-047

### RI-84 m_usb2_cfgchk coverage of illegal parameter values

- Scope: REQ-PARAM-001, REQ-PARAM-004, REQ-PARAM-005 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_cfgchk.sv:84-122`, `rtl/m_usb2_core.sv:600-617`
- Behaviour: LPARA_CFG_ERR flags: SPLIT_EN=1 with ROLE=0; PHY_IF=1 with UTMI_W=16; SG_EN=1 with DATA_IF=1; DATA_IF=1 with NUM_DMA_CH=0; FIFO_DEPTH &lt;256, >32768 or not a power of two; TSCALE not in {1,16,256,4096}; AXI_DATA_W != 4*UTMI_W (DEC-010); and LPARA_CHQ_ERR (HOST_CHQ_EN>1; with CHQ_EN=1 and ROLE!=0: WORDS&lt;16, odd WORDS with UTMI_W=16, NUM_HC*WORDS > FIFO_DEPTH, NUM_EP+NUM_HC > 30) (84-111). $error is raised only when VLSIT_SYNTHESIS is not defined (116-120). Not checked: ROLE>2, PHY_IF>1, UTMI_W not in {8,16} (only indirectly through AXI_DATA_W), DATA_IF>1, NUM_EP outside 1..15, NUM_HC outside 1..16, AXI_ADDR_W not in {32,40,64}, AXI_ID_W outside 1..8, NUM_DMA_CH > 16, LPM_EN/SPLIT_EN/DBUF_EN/SG_EN/RAM_PAR_EN > 1, HOST_CHQ_EN=1 with ROLE=0, and none of the 7 PIPE_*/RAM_1P options (AXI_ADDR_W, AXI_ID_W, NUM_EP, NUM_HC, LPM_EN, DBUF_EN, RAM_PAR_EN are not even passed to the checker, core 600-614). FIFO_DEPTH power-of-two >=256 and all four CHQ rules of REQ-PARAM-005 are covered.
- Expected: REQ-PARAM-001: every value outside HDS section 8 is a configuration error reported by m_usb2_cfgchk; REQ-PARAM-004 and REQ-PARAM-005 rules.
- Result: `issue`
- Related: PB-56, F-051

### RI-85 HDS delivery configurations against the configuration check

- Scope: REQ-PARAM-001 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_cfgchk.sv:107`, `rtl/m_usb2_top_ulpi_axim.sv:178-184`, `rtl/m_usb2_top_utmi_axim.sv:206-212`
- Behaviour: cfgchk rejects AXI_DATA_W != 4*UTMI_W (107). CFG-DUAL-FULL (HDS 4: ULPI 8-bit, AXI4 master 64-bit; HDS 8: AXI_DATA_W 64 with UTMI_W default 8) gives 64 != 32 and stops elaboration in the ULPI wrapper (which ties UTMI_W=8, ulpi_axim 182). CFG-CAM-HOST (HDS 4: UTMI+ 16-bit, AXI4 master 32-bit; HDS 8 overrides UTMI_W 16 but leaves AXI_DATA_W at 32) gives 32 != 64 and is rejected too. The area run syn/area_configs.txt elaborates CFG-DUAL-FULL on m_usb2_top_utmi_axim, not on the ULPI wrapper that HDS 4 names.
- Expected: HDS 8 lists CFG-FC-DEV, CFG-CAM-HOST, CFG-DUAL-FULL, CFG-MIN as the elaboration/lint/synthesis targets; HDS 14.3 requires a CFG-DUAL-FULL synthesis before sign-off.
- Result: `issue`
- Related: F-042

### RI-86 Role and feature generate gating (unused logic absent)

- Scope: REQ-PARAM-002, REQ-FUNC-028 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_core.sv:1147-1354`, `rtl/m_usb2_core.sv:697-711`, `rtl/m_usb2_core.sv:1194`, `rtl/m_usb2_regs.sv:1188`, `rtl/m_usb2_regs.sv:1206`, `rtl/m_usb2_regs.sv:1707-1713`, `rtl/m_usb2_dev.sv:268-270`, `rtl/m_usb2_host.sv:319`, `rtl/m_usb2_host.sv:699`, `rtl/m_usb2_regs.sv:2334-2354`
- Behaviour: Role: gen_dev exists only when ROLE!=1 and gen_host only when ROLE!=0, with tie-off branches gen_nodev/gen_nohost (core 1147-1354); endpoint and channel logic is generated per NEP1/NHC. PHY and data interface are selected by generate. LPM, split and DBUF: PARA_USB2_LPM_EN, SPLIT_EN and DBUF_EN reach only m_usb2_cfgchk and the u2_build constants (core 605-709, regs 1707-1713); they are not passed to m_usb2_dev, m_usb2_host, m_usb2_spd or m_usb2_lnk. The device LPM answer is enabled by the CSR bit u2_lpm_cfg[2] from the shadow (regs 1188 -> core 1194 -> dev 268-270) and the host split phase by u2_hc_spl[17] (regs 1206 -> host 319, 699), so with LPM_EN=0 or SPLIT_EN=0 the logic stays in the netlist and becomes active if software sets those bits. DBUF has no logic of its own (DEC-040). CSR banks: PARA_U2_HC_*_COUNT = NUM_HC also in ROLE=0 builds and the endpoint banks = NUM_EP+1 also in ROLE=1 builds (regs 2337-2354).
- Expected: REQ-PARAM-002: host logic absent for ROLE=0, device logic absent for ROLE=1, LPM, split, double-buffer and scatter-gather logic absent when their enable is 0; HDS 11.1: control fields of omitted features have no effect; REQ-FUNC-028: unused logic absent.
- Result: `issue`
- Related: PB-57, F-050

### RI-87 Derivation of the CSR bank counts

- Scope: REQ-PARAM-003 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_core.sv:125`, `rtl/m_usb2_core.sv:697-711`, `rtl/m_usb2_regs.sv:2334-2354`
- Behaviour: LPARA_NEP1 = NUM_EP+1 (core 125) is passed as PARA_USB2_NEP1, NUM_HC as PARA_USB2_NHC and NUM_DMA_CH (697-700); m_usb2_regs ties every PARA_U2_xx_COUNT of m_vlsit_csr_usb2 from them (2336-2354): u2_dma_map = NUM_DMA_CH, all u2_epi_*/u2_epo_* = NUM_EP+1, all u2_hc_* = NUM_HC. The integrator sets no count. The derivation sits in m_usb2_core/m_usb2_regs, not in m_usb2_cfgchk as HDS 14.2 says (documentation detail only). In AXI-master wrappers NUM_DMA_CH is tied to 1, so u2_dma_map has one entry.
- Expected: REQ-PARAM-003: bank counts derived from NUM_EP, NUM_HC and NUM_DMA_CH.
- Result: `pass`
- Related: none

### RI-88 HDS 6.2 port list and section 8 parameters against the four wrappers

- Scope: REQ-IF-005, REQ-IF-008, REQ-IF-010, REQ-PARAM-001 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_top_utmi_axim.sv:14-200`, `rtl/m_usb2_top_utmi_axis.sv:14-206`, `rtl/m_usb2_top_ulpi_axim.sv:14-176`, `rtl/m_usb2_top_ulpi_axis.sv:14-178`, `rtl/m_usb2_core.sv:16-135`
- Behaviour: Parsed the 121 rows of the HDS 6.2 table and the ANSI headers of the four wrappers: utmi_axim 84 ports = 84 expected, utmi_axis 82 = 82, ulpi_axim 61 = 61, ulpi_axis 59 = 59. No missing or extra port; all directions match; all widths match (symbolic widths [PARA_x-1:0] equal the HDS width PARA_x; AXI/DMA widths use PARA_USB2_AXI_ID_W, AXI_ADDR_W, AXI_DATA_W, AXI_DATA_W/8, NUM_DMA_CH). Unused interfaces are tied inside the wrapper (inputs '0, outputs open), per HDS 4. Parameter defaults equal HDS 8 (ROLE 2, UTMI_W 8, NUM_EP 8, NUM_HC 8, FIFO_DEPTH 1024, LPM_EN 0, SPLIT_EN 0, AXI_ADDR_W 32, AXI_DATA_W 32, AXI_ID_W 4, NUM_DMA_CH 4 (AXI-slave wrappers; tied 1 in AXI-master wrappers), DBUF_EN 1, SG_EN 0, RAM_PAR_EN 1, TSCALE 1, HOST_CHQ_EN 0, HOST_CHQ_WORDS 128); PHY_IF/DATA_IF fixed per wrapper and UTMI_W tied 8 in the ULPI wrappers. Extra wrapper parameters not in the HDS 8 table: PARA_USB2_RAM_1P, PIPE_PHY_IN, PIPE_RX, PIPE_CRC, PIPE_MODE, PIPE_AXS, PIPE_XREG. The crosscheck.json 'extra_in_rtl' entries (511) are all ports of the internal generated module m_vlsit_csr_usb2 (APB, i_hw_wdata_*, i_hw_we_*, o_u2_*), which is not a top and not part of the HDS 6.2 list; that file also reports spec_ports=0 and 19 'parameter_missing_in_rtl', which are parser artefacts (all 19 parameters exist on m_usb2_core and the wrappers).
- Expected: HDS 6.2 static wrapper port lists and HDS 8 parameter table.
- Result: `pass`
- Related: F-046, F-056

### RI-89 PARA_USB2_TSCALE default and delivered-netlist rule

- Scope: REQ-VER-002 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_top_utmi_axim.sv:98`, `rtl/m_usb2_top_utmi_axis.sv:102`, `rtl/m_usb2_top_ulpi_axim.sv:94`, `rtl/m_usb2_top_ulpi_axis.sv:98`, `rtl/m_usb2_core.sv:112`, `rtl/m_usb2_cfgchk.sv:105-106`, `rtl/m_usb2_cfgchk.sv:116-120`, `rtl/m_usb2_spd.sv:53`, `rtl/m_usb2_host.sv:313`, `rtl/m_usb2_host.sv:381`
- Behaviour: TSCALE defaults to 1 in all four wrappers and the core. The speed controller shifts its millisecond timer reloads by $clog2(TSCALE) (spd 53) and the host divides the frame length and budget estimate (host 313, 381). cfgchk accepts 1, 16, 256 and 4096 (105-106) and its $error is compiled only when VLSIT_SYNTHESIS is not defined (116-120), so a synthesis run with TSCALE=256 elaborates without any message.
- Expected: REQ-VER-002 and HDS 4: TSCALE must be 1 in every delivered netlist; illegal values are reported by the configuration check.
- Result: `pass`
- Related: F-053

### RI-90 o_phy_rst_n reset value and u2_ctrl.phy_rst

- Scope: REQ-RESET-001 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_rst.sv:119`, `rtl/m_usb2_regs.sv:2331`, `rtl/csr/m_vlsit_csr_usb2.sv:1888-1898`
- Behaviour: o_phy_rst_n = ~u2_ctrl.phy_rst & o_rst_n_bus (rst 119, regs 2331). u2_ctrl.phy_rst resets to 0 (csr 1896, workbook reset 0x0 = released), so o_phy_rst_n is 0 only while the CLK-BUS reset is asserted and rises with the synchronized release of i_rst_n_bus, before software runs; software can only re-assert it by writing 1. In test mode o_rst_n_bus is the raw pin, so o_phy_rst_n follows i_rst_n_bus.
- Expected: HDS 6.2: o_phy_rst_n reset/idle value 0 (asserted), driven from a CSR field; HDS 11.2 S03: write u2_ctrl.phy_rst = 0 to release the PHY and keep it in reset until its supply is stable.
- Result: `issue`
- Related: F-049

### RI-91 RTL rule compliance evidence

- Scope: REQ-RTL-001 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/filelist.f:1-51`, `rtl/m_usb2_cfgchk.sv:116-120`
- Behaviour: rtl/filelist.f lists all 27 local RTL files plus rtl/csr and the 000_Common / 001_AsyncGrayFIFO library files in compile order. Headers, ANSI ports, parameter comment triplets and named connections are present in the files read. lint/rtl_check_report.md reports no failed rule but is dated 2026-11-25, predates the RTL changes of 2026-12-09 (BUG-063/064 fixes) and excludes rtl/csr. The only RTL macro is VLSIT_SYNTHESIS in cfgchk, which HDS 8 sanctions. No CDC/RDC tool report exists (cdc/ and rdc/ folders empty).
- Expected: REQ-RTL-001: RTL complies with REF-003; TEST-022 rule check and lint with no error.
- Result: `not-assessable`
- Related: F-052

### RI-92 Verification environment requirements (checkers, BFMs, interoperability)

- Scope: REQ-VER-001, REQ-VER-003 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_top_utmi_axim.sv:14`, `rtl/m_usb2_top_ulpi_axis.sv:14`
- Behaviour: Not an RTL property. verification/env/tb holds wrapper testbenches with APB/AXI/UTMI/ULPI checks (a_apb, a_ulpi_bus), a ULPI PHY BFM and tb_cfgchk/tb_xreg; plan_vplan.csv marks REQ-VER-001 and REQ-VER-003 as 'implemented' by t_rev_process with no run. No FPGA prototype or interoperability run against a Linux host/device stack (TEST-037) is in the repository.
- Expected: REQ-VER-001: protocol checker per interface and a USB BFM per role; REQ-VER-003: interoperability tests with real stacks and a compliance pre-check list.
- Result: `not-assessable`
- Related: F-057

### RI-93 Operation with asynchronous CLK-PHY (60/30 MHz) and CLK-BUS

- Scope: REQ-CLK-001 (group F, CSR, crossing, reset, parameters, tops)
- RTL: `rtl/m_usb2_core.sv:132`, `rtl/m_usb2_xreg.sv:150-253`, `rtl/m_usb2_rst.sv:89-111`
- Behaviour: LPARA_CLK_MHZ = 30 for UTMI_W=16 else 60 (core 132) feeds the timers. All crossings are handshake or Gray FIFOs with no frequency assumption; the xq_free count is pessimistic for any ratio; the soft reset is a 4-phase handshake. The only ratio-dependent item is latency (scanner up to NA CLK-PHY cycles per slot pass), which is a performance matter, not a functional one.
- Expected: REQ-CLK-001: functional with CLK-BUS asynchronous to CLK-PHY at 60 or 30 MHz.
- Result: `pass`
- Related: none

### RI-94 Timing constraints cover the RTL of 2026-12-09

- Scope: REQ-CLK-001, REQ-CLK-002 (group G, implementation evidence)
- RTL: `sdc/usb2_clocks.sdc:15-16`, `sdc/usb2_io.sdc:16-20`, `rtl/m_usb2_phyif_utmi.sv:156`, `rtl/m_usb2_core.sv:889-895`
- Behaviour: usb2_clocks.sdc creates CLK_PHY at 16.667 ns and CLK_BUS at 5.000 ns, then applies set_max_delay -datapath_only 5.000 in both directions between the two clocks for every path (lines 15-16), followed by Gray-pointer specific max delays and false paths for the reset inputs, i_ovrcur_n, the ULPI wake synchroniser and the UTMI LineState wake synchroniser. The blanket clock-to-clock max delay applies to any path, including a path that has no synchroniser, so STA reports a crossing as timed and met instead of flagging it; only a structural CDC tool can find such a path, and no CDC run exists (cdc/ is empty). usb2_io.sdc constrains o_utmi_suspend_n with the UTMI outputs against CLK_PHY (line 16-20), but since DEC-049 the pin is the OR of a CLK-PHY register and the always-on CLK-BUS wake register of m_usb2_utmilp (m_usb2_phyif_utmi.sv:156, m_usb2_core.sv:889-895). The CLK_BUS-launched half is therefore timed as a 5 ns datapath to a CLK_PHY output delay of 8.333 ns, which cannot be met and is in any case meaningless while CLK_PHY is stopped. Both SDC files predate the RTL changes of 2026-12-09 (DEC-050 to DEC-054), which added soft-reset quiet and o_soft_phy crossings in m_usb2_rst.
- Expected: HDS section 17.1.3 timing exception inventory and section 7.2: each crossing has a listed structure and a matching exception; the wake path of DEC-049 is an asynchronous level towards the PHY and needs its own exception.
- Result: `issue`
- Related: F-058, F-059

### RI-95 Implementation evidence is current for the reviewed RTL

- Scope: REQ-RTL-001, REQ-VER-001 (group G, implementation evidence)
- RTL: `rtl/m_usb2_dma.sv:1-30`, `rtl/m_usb2_rst.sv:1-40`, `lint/rtl_check_report.md:1-10`, `syn/area_configs.txt:1-5`, `verification/docs/verification_report.md:7-21`, `verification/docs/bugs.md:1-133`
- Behaviour: The RTL was last changed by commit 06be803 on 2026-12-09 (DMA abort and queue fixes, soft reset of the CDC FIFOs, ULPI reset). The rule check report is dated 2026-11-25 (0 failed rules, 263 warnings of CMT-01, HIE-02, NAM-08, PAR-03), the SDC 2026-11-21 and 2026-11-26, the Yosys FreePDK45 synthesis statistics 2026-12-02, and cdc/ and rdc/ hold only .gitkeep. The verification report of 2026-12-09 carries an INTEGRITY HOLD and bugs.md STATUS-2026-12-09 states that the full regression, coverage and mutation were not redone on the final RTL (75 of 224 runs were not run for lack of disk and only the BUG-064 runs were repeated). The only evidence that runs on the current RTL is the formal run of 2026-12-16 at commit 38a6724, which reports five failing items that are still open. Re-check 2026-12-22: the RTL changed again on 2026-12-17 (7a65483); lint, SDC and synthesis stay older; the nightly tier is current; the full tier, coverage, mutation and formal re-runs are not.
- Expected: Rules R-022 and R-023 of the review, HDS section 15.4: lint, CDC, RDC, SDC and synthesis evidence is dated after the last RTL change it claims to cover.
- Result: `issue`
- Related: F-060, F-061, F-062, F-063

### RI-96 BUG-065 fix: receive bytes outside RXActive (DEC-055)

- Scope: REQ-IF-001, REQ-ERR-001 (group A, link layer and UTMI+ interface)
- RTL: `rtl/m_usb2_lnkrx.sv:214-220`, `rtl/m_usb2_lnkrx.sv:255-264`, `rtl/m_usb2_lnkrx.sv:281`, `rtl/m_usb2_lnkrx.sv:479-480`, `rtl/m_usb2_lnk.sv:119-121`
- Behaviour: w_v0 and w_v1 now include w_in_active, so a byte with RXValid=1 and RXActive=0 can neither start a packet (w_first) nor add payload. w_stray = w_in_valid[0] & ~w_in_active pulses reg_err_pid through the same optional PIPE_CRC stage as the other stage-A results (reg_s_stray beside reg_s_sop), so the error keeps the latency of a bad PID. With PIPE_RX=1, valid and active pass through the same input register, so the gate stays aligned. reg_got_pid is no longer set outside a packet, so the PID of the next real packet is decoded. Loopback drives RXActive from tx_valid[0] (lnk.sv:121), so a loopback packet is never stray. Only lane 0 is checked: RXValidH without RXValid outside RXActive is ignored without an error, which DEC-055 states. A continuous stream of stray bytes pulses pid_err every cycle; the CSR bit is sticky, so no event is lost. ULPI: the adapter never gives RXValid without RXActive, so it is unaffected. T1 shows no new lint warning.
- Expected: HDS 6.3 UTMI+ receive row and DEC-055: bytes with RXValid and no RXActive are ignored, no packet starts, each sets u2_irq_raw.pid_err; TEST-047.
- Result: `pass`
- Related: none

### RI-97 BUG-066 fix: transmit job with mps 0 and descriptor with len 0 (DEC-056, ERR-018)

- Scope: REQ-IF-006, REQ-IF-014, REQ-FUNC-036 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_dma.sv:539-547`, `rtl/m_usb2_dma.sv:889-893`, `rtl/m_usb2_dma.sv:1082-1095`, `rtl/m_usb2_dma.sv:1178-1195`, `rtl/m_usb2_dma.sv:1299-1302`
- Behaviour: w_t_cfg_bad = (reg_t_mps == 0) joins the window term of w_t_win_hit, which needs T_CRED and reg_t_rem != 0. Plain DMA: the casez row 010 goes to T_IDLE, reg_t_rem is cleared, reg_live of the slot is cleared and reg_win_err pulses dma_err; no AR is issued, so the 256-beat ARLEN of the old RTL is gone. Scatter-gather: in the first T_CRED reg_t_dv is 0, so the same row ends the job before the descriptor read; the write-back branch (row 011) is reachable only if mps became 0 after a descriptor was read, which cannot happen because reg_t_mps is latched at the pick. A transmit descriptor with len 0: T_DRD clears reg_t_rem, the next T_CRED takes row 00?1 to T_IDLE and reg_live falls; no buffer read, no write-back, pointer unchanged, as DEC-056 says. T4 shows that this end is silent: no done, no dma_err, xsize unchanged, IN answered NAK (PB-59). The USB engine still answers IN on an mps-0 endpoint with a zero-length DATA0 (F-064).
- Expected: DEC-056, ERR-018: mps 0 with bytes left ends the job before any AXI access with dma_err; a len-0 transmit descriptor ends the transfer without a buffer read, a write-back or a pointer move; TEST-048.
- Result: `issue`
- Related: PB-59, F-064

### RI-98 BUG-067 fix: AxLEN, AxCACHE and AxPROT held while an address waits for READY (DEC-057)

- Scope: REQ-IF-006 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_dma.sv:421-439`, `rtl/m_usb2_dma.sv:459-466`, `rtl/m_usb2_dma.sv:568-572`, `rtl/m_usb2_dma.sv:690-693`, `rtl/m_usb2_dma.sv:1046-1062`
- Behaviour: reg_aw_cfg and reg_ar_cfg copy u2_dma_cfg[11:0] every CLK-BUS cycle except while AxVALID=1 and AxREADY=0. AWVALID is 1 in R_AW and in the write-back address state, ARVALID in T_AR and the descriptor-read states, so the burst length (w_burst_w/w_burst_r), AxCACHE and AxPROT of an address are frozen from its first VALID cycle to the handshake; the first VALID cycle uses the value captured in the cycle before, which is the register value of that cycle. reg_r_nb is captured in every R_AW cycle, so the WLAST count equals the AWLEN of the handshake. The credit test of T_CRED counts the whole packet in rows, so a burst-length change between T_CRED and T_AR cannot exceed the credit. The write-back address (AWLEN 0) shares reg_aw_cfg; a write-back that takes the AW channel releases the hold, and the receive address presented later is a new address. dma_en is used only in CLK-BUS and may be cleared at any time. Reset value 12h010 matches the u2_dma_cfg reset. Cost: 24 flip-flops (T5).
- Expected: AMBA AXI (REF-010): address-channel signals stable while VALID=1 and READY=0; DEC-057: u2_dma_cfg may be written at any time and applies from the next address; TEST-049.
- Result: `pass`
- Related: none

### RI-99 BUG-068 fix: DMA window checked on whole AXI beats and start above wlim rejected (DEC-058)

- Scope: REQ-IF-014 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_dma.sv:519-547`, `rtl/m_usb2_dma.sv:602`, `rtl/m_usb2_dma.sv:1299-1304`
- Behaviour: w_r_len_up, w_d_len_up and w_t_len_up round the packet length up to whole beats with w_row_msk = BYTES-1, and the window end is base + rounded length compared in 33 bits with wlim + 1; a start address above wlim is also rejected on the receive drain and the transmit fill (it matters only for a zero-length object; any other object above wlim already fails the end test). The receive descriptor buffer (w_d_rx_bad) has no separate start test, which is harmless because its length is not 0 when it is checked. For a beat-aligned buffer the AXI range of the bursts is exactly [base, base + rounded length - 1]. For an unaligned buffer, AXI INCR beats after the first are aligned, so the range ends at align_down(base) + rows x BYTES - 1, which is never above base + rounded length - 1: an unaligned buffer cannot leave the window. T2 confirmed this (no a_axim_win, buffer 0x610A at wlim 0x610D). The same T2 shows the separate defect that the DMA drives an unaligned ARADDR at all (PB-51).
- Expected: REQ-IF-014 and DEC-058: every AXI burst stays inside [wbase, wlim]; a violation stops the transfer before the access with dma_err; TEST-050.
- Result: `pass`
- Related: PB-51

### RI-100 DEC-059 hardening: received packet with a tag outside the current role dropped (ERR-019)

- Scope: REQ-FUNC-023, REQ-IF-014 (group E, DMA, AXI slave and CDC FIFOs)
- RTL: `rtl/m_usb2_dma.sv:530-534`, `rtl/m_usb2_dma.sv:600-606`, `rtl/m_usb2_dma.sv:1299-1302`, `rtl/m_usb2_dev.sv:407`, `rtl/m_usb2_host.sv:592`
- Behaviour: The receive tag is {1b0, endpoint} from m_usb2_dev and {1b0, channel} from m_usb2_host, so the range test tag >= NEP1 (device) or tag >= NHC (host) matches exactly the tags the current role cannot own. w_r_bad = w_r_win_bad / w_r_tag_bad sends the head packet to R_POP (rows released, no AXI access) and pulses dma_err through reg_win_err; a zero-length packet with a bad tag is dropped without dma_err (rows_head = 0 takes the same branch first), which loses nothing. The buffer address is still read as i_hc_dma/i_epo_dma[tag[3:0]], but it is not used when the tag is bad. The specification adds the software rule (OP-015, S13, S15): change role only with rx_idle = 1 or after swrst.
- Expected: DEC-059, ERR-019: a received packet whose tag names no OUT endpoint or channel of the current role is dropped before any AXI access with dma_err.
- Result: `pass`
- Related: none

### RI-101 Evidence after the BUG-065..068 fixes (regression, formal, lint, test portability)

- Scope: REQ-VER-001, REQ-RTL-001 (group G, implementation evidence)
- RTL: `rtl/m_usb2_dma.sv:1-1317`, `rtl/m_usb2_lnkrx.sv:1-555`, `verification/env/tb/tb_usb2_utmi_axim.sv:103`
- Behaviour: bugs.md STATUS-2026-12-17: all 24 builds were rebuilt and the nightly tier passed on the final RTL (174 PASS plus 16 reruns), including the four new tests with fail-before/pass-after pairs. Not done: the full tier, coverage, mutation, the verification report (still INTEGRITY HOLD) and the formal re-runs of the 2026-12-16 properties. T1 of this review shows the changed RTL lint-clean relative to b4e14d2. The project testbench does not elaborate on Verilator 5.055 (USEBEFOREDECL of line_no at tb_usb2_utmi_axim.sv:103) and needed a waiver to build.
- Expected: HDS 15: the regression, coverage and formal evidence belong to the RTL that is signed off.
- Result: `issue`
- Related: F-062, F-063, F-065

## 3. Potential bugs

### PB-01 16-bit UTMI+ (30 MHz) response path exceeds the 192 bit-time turn-around budget (IN data 9 CLK, handshake 5 CLK of link time vs 4 CLK budgeted)

- Location: `rtl/m_usb2_dev.sv:474-499; rtl/m_usb2_lnktx.sv:217-251; rtl/m_usb2_lnktx.sv:266-283`
- Trigger: PARA_USB2_UTMI_W=16, HS device, IN token to an armed endpoint (PIPE_* = 0). t0 RXActive low seen; t1 o_tok_vld; t2 IN_PREP reg_prep=4; t5 reg_prep==1 sets reg_tx_req; t6 lnktx takes the request; t7 PID state stages the PID (no emit in 16-bit); t8 first word {d0,PID} loaded; t9 TXValid=1. Handshake: t1 dat_end, t2 tx_req, t3 PID staged, t4 FLUSH emits, t5 TXValid.
- Behaviour: Link decision time is 9 CLK for IN data and 5 CLK for a handshake (also the host ACK, host.sv:779-784); with the HDS PHY maxima (RX end 6 CLK + TX start 2 CLK) the bus response starts after 17 CLK = 272 bit times (IN) and 13 CLK = 208 bit times (handshake). Every PIPE_PHY_IN/PIPE_RX/PIPE_CRC option adds 16 more bit times and is not blocked by m_usb2_cfgchk.
- Expected: REF-001 7.1.18.2 / REQ-FUNC-006 and REQ-FUNC-014: response within 192 bit times = 12 CLK at 30 MHz at the connector; HDS section 13 (line 5341) allows 4 CLK of link time and claims 3/4 stages.
- Impact: A 16-bit UTMI+ HS device (CFG-CAM-HOST host ACK too) answers after the host has already timed out or is near the limit; the host retries, throughput collapses, or the transaction fails with PHYs at the upper delay range. The 8-bit build (8/4 CLK vs 14) is compliant.
- Severity: `High`
- Confidence: `FACT`
- Confirm: 16-bit build with a UTMI model that applies RX end delay 6 CLK and TX start 2 CLK; SVA: $fell(rxactive) /-> ##[1:12-6-2] $rose(txvalid) for responses; scale the GAP check of the TB (currently 1..18 CLK for both widths).
- Verdict: `fix`
- Fix: In 16-bit mode let the packer emit the PID alone (valid=01 is not allowed mid-packet, so instead start the packet with the PID in the low lane and the first payload/field byte from a show-ahead source in the same cycle: in PID state with w_wide, use chunk {first byte, PID} and advance the source by one byte); make PARA_USB2_PREP_CYC width-dependent (e.g. 1 for UTMI_W=16) relying on the ASM-028 prefetch; start the IN_PREP countdown from the token SOP rather than tok_vld; and add a cfgchk error for UTMI_W=16 with any PIPE_* option. Then re-measure against the HDS 13 table.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REF-001 7.1.18.2 / REQ-FUNC-006 and REQ-FUNC-014: response within 192 bit times = 12 CLK at 30 MHz at the connector; HDS section 13 (line 5341) allows 4 CLK of link time and claims 3/4 stages.
- Related items: RI-06, RI-07, RI-13

### PB-02 Full-speed device ACK time-out (85 CLK / 42 CLK) expires before any full-speed ACK can be received: every FS IN transaction times out

- Location: `rtl/m_usb2_dev.sv:53-57; rtl/m_usb2_dev.sv:361-373; rtl/m_usb2_dev.sv:507-514`
- Trigger: Device enumerated at full speed (i_speed_hs=0), 8-bit UTMI+, bulk/interrupt/control IN. Cycle c0: lnktx WAIT sees TXReady for the last CRC byte; c1 o_tx_done, dev IN_TX -> IN_ACK with reg_tmo=85; the PHY still serializes the last byte and EOP (~11 FS bit times = 55 CLK); the host answers after >= 2 bit times (10 CLK); its ACK lasts SYNC 8 + PID 8 + EOP 2-3 bit times (90-95 CLK); i_hs_vld appears one CLK after RXActive falls, i.e. >= c1+155. reg_tmo reaches 0 at c1+85.
- Behaviour: At c1+85 w_wait_end=1: IN_ACK -> IDLE, reg_txr_cancel=1, epi_int.timeout set; the ACK that arrives ~70 CLK later is ignored because the state is no longer IN_ACK (w_ack_rx requires IN_ACK). The host has toggled its sequence bit, the device has not: the next IN resends the same data with the old PID, the host discards it as a repeat and ACKs it, the device times out again - the IN transfer never completes. 16-bit (42 CLK at 30 MHz) behaves the same. The time-out is also referenced to the end of the received handshake (i_hs_vld) rather than to the start of the response (RXActive), which is what REF-001 7.1.19.1 times.
- Expected: REQ-FUNC-025 / REF-001 7.1.19.1: a FS device must not time out before 16 bit times and must time out within 18 bit times, measured from its EOP to the START (SYNC) of the response; a response that has started must be received.
- Impact: Full-speed fallback (FEAT-001, REQ-FUNC-024) is unusable for any IN endpoint, including the control status/data stages of enumeration at full speed. HS is not affected (97 CLK = 776 bit times covers an HS ACK).
- Severity: `Critical`
- Confidence: `FACT`
- Confirm: UTMI model that asserts TXReady once per byte at the FS rate (every 40 CLK at 60 MHz) and sends the ACK 2 bit times after EOP with FS bit timing; run t_dev_fs_fallback DFS-IN twice in a row and check the second IN gets DATA1 and epi_int.timeout stays 0. SVA: (state==IN_ACK && rxactive) /-> !w_wait_end.
- Verdict: `fix`
- Fix: Count the window from the device EOP on the wire and stop it when the response starts: freeze reg_tmo while i_rx_busy (o_rx_busy of the link, already exported as w_rx_busy in core) and leave IN_ACK on time-out only if no reception started; i.e. w_wait_end = (reg_tmo==0) & ~i_rx_busy, and on the falling edge of rx busy without ACK treat as no-ACK. Optionally add the PHY tail by starting the count when TXValid falls. Same pattern for the host (PB-03).
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-FUNC-025 / REF-001 7.1.19.1: a FS device must not time out before 16 bit times and must time out within 18 bit times, measured from its EOP to the START (SYNC) of the response; a response that has started must be received.
- Related items: RI-08

### PB-03 Host response time-out is a single constant (PARA_USB2_RSP_TMO=160 CLK) for all speeds and widths: too long for HS, far too short for LS, marginal for FS handshakes

- Location: `rtl/m_usb2_host.sv:46-49; rtl/m_usb2_host.sv:453; rtl/m_usb2_host.sv:759-774; rtl/m_usb2_core.sv:1260-1267`
- Trigger: (1) LS device on the root port (i_port_speed=2), host IN: tx_done at c0, reg_tmo=160 counts in WAIT_IN; the LS device SYNC alone takes 8 x 40 = 320 CLK, so i_dat_sop (needs SYNC+PID) cannot arrive before ~c0+1160; w_wait_end at c0+160 -> DONE with reg_to=1. (2) HS: a device that does not answer is timed out after 160 CLK = 1280 bit times (8-bit) or 2560 bit times (16-bit). (3) FS OUT/SETUP: WAIT_HS needs i_hs_vld (end of handshake) within 160 CLK of tx_done: PHY tail ~55 + turn-around 10..37 + handshake 90-95 CLK = 155..187 CLK.
- Behaviour: Every low-speed transaction ends as a time-out (3 retries then ch_halt with timeout); HS time-outs are detected 1.6x (8-bit) to 3.1x (16-bit) later than allowed; FS OUT handshakes from devices that use more than ~2 bit times of turn-around are timed out and the data is retried. The maximum legal value 1023 CLK is still below an LS response.
- Expected: REQ-FUNC-025 / REF-001 7.1.19.1-2: HS host times out after >= 736 and &lt;= 816 bit times (92..102 CLK at 60 MHz, 46..51 at 30 MHz); FS/LS host waits at least 18 bit times for the START of the response (LS: 720 CLK at 60 MHz) and must receive a response that has started.
- Impact: LS host (FEAT-002, UTMI+ level 2) does not work at all; FS host OUT is unreliable; HS violates the 816 bound (a late, already-abandoned device response can collide with the next host token).
- Severity: `Critical`
- Confidence: `FACT`
- Confirm: Host test with an LS and an FS device model using real bit timing and turn-around of 2, 6.5 and 7.5 bit times; directed HS no-response test measuring the CLK count from TXValid fall to the next token against 92..102.
- Verdict: `fix`
- Fix: Replace the constant by a speed- and width-dependent reload: HS 97 (8-bit) / 48 (16-bit); FS 18-19 bit times and LS 18-19 bit times expressed in CLK (90 / 720 at 60 MHz, 45 / 360 at 30 MHz), widen LPARA_TMO_W to 11 bits, and hold the counter while i_rx_busy (start of response) in WAIT_HS as well as WAIT_IN, e.g. w_wait_end = (reg_tmo==0) & ~i_rx_busy & ~reg_rx_go.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-FUNC-025 / REF-001 7.1.19.1-2: HS host times out after >= 736 and &lt;= 816 bit times (92..102 CLK at 60 MHz, 46..51 at 30 MHz); FS/LS host waits at least 18 bit times for the START of the response (LS: 720 CLK at 60 MHz) and must receive a response that has started.
- Related items: RI-09

### PB-04 UTMI+ build has no TXReady time-out: a PHY that stops answering TXReady hangs the link and the engines with no error flag

- Location: `rtl/m_usb2_core.sv:902; rtl/m_usb2_lnktx.sv:119-121; rtl/m_usb2_lnktx.sv:297-304`
- Trigger: UTMI+ build; the device engine requests a handshake; lnktx loads the PID into reg_o_valid and the PHY keeps i_utmi_txready=0 (PHY fault, wrong OpMode, CLK-PHY running but transmitter disabled).
- Behaviour: w_out_free=0 forever, the FSM stays in PID (or FLD/CRC/FLUSH/WAIT) with TXValid high; i_tx_abort is tied to 0 in the UTMI branch (core:902) and the starve abort only works in PAY with an empty source, so o_tx_done/o_tx_fail never pulse. m_usb2_dev stays in RSP/IN_TX, m_usb2_host in TOKEN/DATA/SOF; o_link_idle stays 0. No CSR flag is set; only swrst/core reset recovers.
- Expected: HDS 6.3 line 939: 'PHY drops TXReady mid-packet: hold data, count a timeout, report PHY error' (REQ-IF-001, REQ-ERR-001).
- Impact: Silent permanent hang of the USB function on a PHY fault; contradicts the HDS recovery promise.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed test: hold utmi_txready=0 after TXValid for > N CLK and check o_tx_fail, engine return to idle and an error flag; SVA: txvalid && !txready [*N] /-> ##1 tx_fail.
- Verdict: `fix`
- Fix: Add a TXReady watchdog in lnktx (or phyif_utmi driving w_phy_tx_abort): count consecutive cycles with reg_o_valid[0] & ~i_tx_ready (e.g. > 2 HS byte times for the first byte of a packet as allowed by UTMI TX start delay, a few hundred CLK in FS/LS chirp-free modes) and assert w_abort; route o_tx_fail to a new or existing irq cause (spec must name it, F-005).
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: HDS 6.3 line 939: 'PHY drops TXReady mid-packet: hold data, count a timeout, report PHY error' (REQ-IF-001, REQ-ERR-001).
- Related items: RI-10

### PB-05 RXError before the PID byte is not reported as a bit-stuff error

- Location: `rtl/m_usb2_lnkrx.sv:413-422; rtl/m_usb2_lnkrx.sv:485-491`
- Trigger: Previous packet ended (reg_in_pkt=0). PHY: RXActive=1, RXError=1 with RXValid=0 (bit-stuff error in SYNC/PID), then RXActive=0. Cycle e: w_s_sop=0, w_s_err=1 -> reg_err_seen&lt;=1. EOP cycle: w_s_eop=1 but reg_in_pkt=0 and w_s_sop=0.
- Behaviour: The EOP block at lnkrx:477 is skipped, so o_err_stuf never pulses; reg_err_seen stays 1 until the next SOP overwrites it with that cycle's error, so it also does not leak into the next packet. Re-check 2026-12-22: the cited code is unchanged at HEAD (lines remapped).
- Expected: HDS 6.3 line 940 / ERR-003: PHY RXError -> packet dropped, stuf_err set (REQ-ERR-001).
- Impact: Loss of diagnostic events (stuf_err and loopback-independent error statistics) for errors in the first byte; no functional data corruption.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: Directed RX stimulus RXActive/RXError without RXValid; check u2_irq_raw.stuf_err. SVA: (rxactive && rxerror) /-> s_eventually err_stuf.
- Verdict: `fix`
- Fix: Track activity rather than PID reception for the error report: set a reg_act_pkt on the rising edge of w_in_active and use (reg_in_pkt / w_s_sop / reg_act_pkt) at lnkrx:477 for reg_err_stuf only (keep the other events conditioned on a PID).
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: HDS 6.3 line 940 / ERR-003: PHY RXError -> packet dropped, stuf_err set (REQ-ERR-001).
- Related items: RI-04, RI-14

### PB-06 o_dat_ok can be 1 together with o_err_babble (packet > 1026 bytes with good CRC); loopback counts it as good and bad

- Location: `rtl/m_usb2_lnkrx.sv:511-519; rtl/m_usb2_lnk.sv:199-200`
- Trigger: Received DATA packet of 1025..4093 payload bytes with a correct CRC16 (or in loopback a transmit request with i_tx_len > 1024).
- Behaviour: At EOP reg_dat_ok = (cnt>=2) & residual ok & no RXError = 1 and reg_err_babble = 1 in the same cycle; m_usb2_lnk counts w_good (dat_end & dat_ok) and w_bad (err_babble) both. The engines mask it with their mps checks (dev:304-306, host:458, 779). Re-check 2026-12-22: the cited code is unchanged at HEAD (lines remapped).
- Expected: HDS section 9 line 1123 and DEC-043: a packet longer than 1024 bytes is babble and is dropped; u2_lpbk_sts counts a packet as good OR bad.
- Impact: Only the loopback statistics and any future consumer of o_dat_ok are affected.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: Loopback test with a 1100-byte raw/data packet; check pkt_ok+pkt_err increments by exactly 1.
- Verdict: `fix`
- Fix: reg_dat_ok &lt;= (w_cnt_fin >= 2) & (w_cnt_fin &lt;= LPARA_MAX_PAY) & (w_crc_fin == RES) & ~(reg_err_seen / w_s_err);
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: HDS section 9 line 1123 and DEC-043: a packet longer than 1024 bytes is babble and is dropped; u2_lpbk_sts counts a packet as good OR bad.
- Related items: RI-05, RI-12

### PB-07 Payload starvation inside a packet drops TXValid mid-packet and later resumes without a PID; underflow not reported in host builds

- Location: `rtl/m_usb2_lnktx.sv:119-130; rtl/m_usb2_lnktx.sv:217-219; rtl/m_usb2_lnktx.sv:364-383; rtl/m_usb2_core.sv:1245`
- Trigger: lnktx in PAY, i_src_vld=0 for k cycles, 1 &lt;= k &lt;= 15 (FIFO read latency or RAM arbitration fault; the header assumes the FIFO never starts a packet before it is complete).
- Behaviour: w_step=0, the held word is accepted and reg_o_valid becomes 00 (lnktx:379): TXValid falls inside the packet, the PHY appends EOP to a truncated packet. When i_src_vld returns, PAY continues and TXValid rises again with payload bytes and finally the CRC, which the bus sees as a new packet whose first byte is taken as PID. Only at k=16 does w_abort/o_starve fire; o_starve feeds fifo_udf only in device builds (host-only builds tie w_dev_evt_udf to 0).
- Expected: HDS 6.3 line 939 (TXValid stays high until every byte is accepted); a transmit-time error aborts the packet (section 12 last paragraph); ERR-006 fifo_udf.
- Impact: Garbage packet on the bus after a FIFO hiccup, receiver sees PID error; the condition is expected to be unreachable by construction, hence INFERENCE.
- Severity: `Medium`
- Confidence: `INFERENCE`
- Confirm: Assertion in lnktx: (state==PAY) /-> i_src_vld (should never fire in regression); directed fault injection on w_fifo_src_vld.
- Verdict: `fix`
- Fix: Abort immediately on the first empty cycle once the output register is empty: w_abort = i_tx_abort / ((state==PAY) & ~i_src_vld & ~reg_o_valid[0]); or keep the 16-cycle tolerance but go to IDLE (no resume) once TXValid has dropped; wire o_tx_starve to fifo_udf for the host as well.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: HDS 6.3 line 939 (TXValid stays high until every byte is accepted); a transmit-time error aborts the packet (section 12 last paragraph); ERR-006 fifo_udf.
- Related items: RI-10, RI-14

### PB-08 Transmit flush during an in-flight IN transaction underflows the queue row count on the later ACK commit

- Location: `rtl/m_usb2_fifo.sv:547-581`
- Trigger: FS bulk IN EP1, mps 64, packet sent (about 43 us on the wire). Cycle t0: software sets ep_dis -> epi_int.ep_dis raised at once (dev:751). Driver ISR follows HDS 11.2 and writes u2_fifo_ctl tx_sel=1, fl_tx=1; the edge reaches CLK-PHY at t1 while the device is still in IN_TX or IN_ACK. t1: w_flush_q resets reg_cnt[2]=0, rptr=0, wptr=0, cr=0; reader reg_rd_act stays 1 with reg_rd_rows=16. t2: host ACK -> w_ack_rx -> reg_txr_commit -> w_txc_q=1 -> reg_cnt[2] &lt;= 0 + 0 - 16 (wraps to 2^(ADDR_W+1)-16), reg_rptr[2] &lt;= 16, reg_cr[2] &lt;= 16.
- Behaviour: Row count of the queue wraps to a huge value; credit event of 16 rows on top of the FLUSHED credit restore; w_bus_q_full stays 1 so DMA/AXI writes to the region stall; reg_have_i becomes 1 for any length, so after re-arming the endpoint sends rows that were never written. The same happens with an iso IN commit and with the ordered OP_FLUSH of DEC-050.
- Expected: REQ-FUNC-027: never read unwritten data; flush must not leave counters inconsistent. CSR ep_dis: 'stops the endpoint after the current packet'.
- Impact: Transmit region of the endpoint dead or sending stale data until reset; DMA hang; reachable through the documented abort sequence, especially at full speed.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed test: arm FS bulk IN 64 B, issue IN, let the device transmit, write ep_dis then fl_tx before the host ACK, then ACK; check u2 queue count and re-arm. SVA: w_txc_q /-> reg_cnt[q] >= reg_rd_rows.
- Verdict: `fix`
- Fix: Make the flush end the reader of the same queue and ignore its later commit: in p_ff_rd add `if (w_flush_hit_rd) reg_rd_act &lt;= 1'b0;` where w_flush_hit_rd = flush of queue reg_rd_q, so w_txc_q is 0; alternatively hold the flush (like w_fl_hold for the host) while the device engine is in IN_PREP/IN_TX/IN_ACK on that endpoint, and raise ep_dis only when no transaction of the endpoint is running.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-FUNC-027: never read unwritten data; flush must not leave counters inconsistent. CSR ep_dis: 'stops the endpoint after the current packet'.
- Related items: RI-23

### PB-09 mult field encoding of the RTL differs from the CSR workbook: programmed 'three transactions' gives two

- Location: `rtl/m_usb2_dev.sv:292`
- Trigger: HS iso IN, driver programs u2_epi_ctl.mult = 2 (CSR: three transactions) and xsize = 3 x 1024. SOF; IN #1: w_mult = 2, w_rem = 2 -> DATA1; IN #2: rem 1 -> DATA0, reg_txn_i = 2; IN #3: w_have_c = 0 because reg_txn_i >= w_mult -> zero-length DATA0 and iso_inc.
- Behaviour: w_mult = (field == 0) ? 1 : field (also dev:628); field 3, reserved in the CSR, is the only way to get DATA2/DATA1/DATA0; field 1 gives one transaction.
- Expected: CSR u2_epi_ctl.mult: 'number of transactions minus one; 0x1 two, 0x2 three, 0x3 reserved'; WF-028: mult = 2 gives DATA2, DATA1, DATA0. DEC-017 and the tests use the RTL encoding, so the documents disagree.
- Impact: A driver written from the CSR workbook (the single source of truth, section 11.1) loses one transaction per microframe on every high-bandwidth stream and gets false iso_inc; REQ-FUNC-009 not met.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed test with mult=2 and three IN tokens per microframe expecting DATA2, DATA1, DATA0 (current gen_dev_iso_int_mix uses mult=3).
- Verdict: `fix`
- Fix: Choose one encoding. RTL per CSR: `assign w_mult = i_epi_ctrl[w_tk_ep][24:23] + 2'd1;` with field 3 treated as 3 (saturate) and the same for w_mult_h; update DEC-017 and the tests. Or keep the RTL and change the CSR workbook and WF-028 to '1 to 3, 0 counts as 1'.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: CSR u2_epi_ctl.mult: 'number of transactions minus one; 0x1 two, 0x2 three, 0x3 reserved'; WF-028: mult = 2 gives DATA2, DATA1, DATA0. DEC-017 and the tests use the RTL encoding, so the documents disagree.
- Related items: RI-19

### PB-10 Stall bit of a control endpoint is not cleared by hardware on the next SETUP

- Location: `rtl/m_usb2_dev.sv:757-758`
- Trigger: EP0 IN stall=1 (protocol stall of an unsupported request). Host sends SETUP for the next request: accepted and ACKed (stall ignored for SETUP). Host sends the data-stage IN a few microseconds later; w_i_stall = i_epi_ctrl[0][13] = 1 -> STALL handshake, before the setup flag has crossed to CLK-BUS (scanner up to ~190 cycles) and the driver has cleared stall.
- Behaviour: Clear masks only cover bits 22:17; nothing clears bit 13; the SETUP commit (dev:679-682) updates toggles and NAK only.
- Expected: CSR u2_epi_ctl.stall / u2_epo_ctl.stall: 'hardware clears it for a control endpoint after the next SETUP'; USB 2.0 8.5.3.4 protocol stall ends at the next SETUP.
- Impact: Control transfers following a protocol stall fail (enumeration retries, a request that follows an unsupported one fails); driver cannot close the race in software.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed test: set EP0 IN and OUT stall, send SETUP + IN immediately; expect data/NAK, not STALL. SVA: w_hit_setup[0] /=> ##[1:N] !stall bit in the shadow.
- Verdict: `fix`
- Fix: Add bit 13 to the clear masks on a SETUP commit of EP0 (or any endpoint of type control): `assign o_epi_ctrl_clr[g] = {9'd0, w_edge_i[22:17], 3'd0, (w_hit_setup[g] & (w_ci[12:11]==2'd0)), 13'd0};` and the same for OUT, so the xreg clear path removes it from the CSR and the shadow.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: CSR u2_epi_ctl.stall / u2_epo_ctl.stall: 'hardware clears it for a control endpoint after the next SETUP'; USB 2.0 8.5.3.4 protocol stall ends at the next SETUP.
- Related items: RI-18

### PB-11 Full-speed device acknowledges LPM but does not enter L1

- Location: `rtl/m_usb2_spd.sv:375-381`
- Trigger: Device enumerated at full speed (dev_hs_dis=1 or FS host), lpm_en_rt=1, resp=ACK. LPM token with bLinkState=1: dev sends ACK and pulses o_lpm_vld; spd sets reg_l1_go and htmr=5 us; state DV_FS evaluates only SE0 reset and the 3 ms idle timer.
- Behaviour: Device stays in DV_FS, l1_state not reported; after 3 ms of idle it enters DV_SUSP as an L2 suspend; reg_l1_go stays 1 in DV_FS.
- Expected: REQ-FUNC-021, LPM ECN: L1 entry within 10 us after the ACK, for HS and FS.
- Impact: L1 power saving lost at full speed; status inconsistent with the handshake sent; resume from what the host believes is L1 handled as L2.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Run the DSL-L1 checkpoint of t_dev_suspend_lpm_reset in the FS configuration (t_dev_fs_fallback build); expect the suspend row within 600 cycles.
- Verdict: `fix`
- Fix: In ENUM_ST_DV_FS add the same term as DV_HS: `else if (reg_l1_go & (reg_htmr == '0)) w_fsm_dv_nxt_state = ENUM_ST_DV_SUSP;` (before the idle test), and make the resume from L1 return to DV_FS.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-FUNC-021, LPM ECN: L1 entry within 10 us after the ACK, for HS and FS.
- Related items: RI-20

### PB-12 RAM parity error only raises ram_par; the packet is not aborted and corrupted data leaves with a good CRC

- Location: `rtl/m_usb2_fifo.sv:380-390`
- Trigger: IN packet read from a RAM row with a flipped bit: cycle n grant, n+1 reg_rd_pend & ^word = 1 -> w_par_bad; n+2 o_par_err pulse -> u2_irq_raw.ram_par. In the same n+1 the row is stored in reg_cur and popped by the link; CRC16 is computed on the wrong bytes.
- Behaviour: No abort input to the link or the device engine; host ACKs, the device commits, toggles and may raise done. Bus-port reads (DMA/AXI drain of OUT data) also forward the faulty row.
- Expected: REQ-FUNC-040, ERR-015, SVA-015: abort the packet, no handshake on IN (the host must see a bad packet: e.g. force a bit-stuff error/abort through the transmitter), NAK on OUT; HDS section 18: checked before the CRC is generated.
- Impact: Silent data corruption on the USB link and into system memory; the only RAM protection of the IP is not effective; TEST-035/SVA-015 claim not met.
- Severity: `High`
- Confidence: `FACT`
- Confirm: t_fi_ram_parity with a data check of what the device sent after the faulty read (the generator currently FLUSHes it unchecked); SVA-015.
- Verdict: `fix`
- Fix: Route w_par_bad of a packet-port read to an abort: o_par_abort -> m_usb2_lnktx i_tx_abort (send an invalid EOP/stuff error so the host sees no good packet) and m_usb2_dev (cancel instead of commit, no toggle). For bus-port reads mark the beat with an error (SLVERR/RRESP for the AXI slave, dma_err for the master) so the corrupted packet is not delivered as good.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-FUNC-040, ERR-015, SVA-015: abort the packet, no handshake on IN (the host must see a bad packet: e.g. force a bit-stuff error/abort through the transmitter), NAK on OUT; HDS section 18: checked before the CRC is generated.
- Related items: RI-28

### PB-13 End-of-packet partial row is written without the free-row test and can overwrite the oldest unread row

- Location: `rtl/m_usb2_fifo.sv:465-478`
- Trigger: Receive region full except exactly F = ceil(mps/4) free rows (8-bit UTMI, mps 512, F 128); OUT accepted (free >= rows of mps). Host babbles 514 bytes: 128 full rows are written (guard at fifo:449 fires only for row 129, which never completes), end_st=1 with reg_asm_n=2; the partial flush writes reg_wrow at wptr+128, which is the row at rptr (unread head packet). Then w_o_bab -> o_rxw_ok=0 -> rollback, but the RAM row is already overwritten.
- Behaviour: Condition at fifo:467 checks only ~reg_rx_ovf and ~reg_wrow_v. Reached at rtl/m_usb2_fifo.sv:465-478 under the trigger above.
- Expected: REQ-FUNC-027 / SVA-004: unread data is never overwritten.
- Impact: Silent corruption of a previously ACKed packet by a babbling host (device role) or device (host role, packet longer than mps); not detected by CRC.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed test: fill the receive region to exactly one mps of room, send an OUT of mps+1..mps+3 bytes, drain and compare the earlier packet. SVA: w_wr_pkt_gnt /-> rows used &lt;= size.
- Verdict: `fix`
- Fix: Guard the partial row like a full row: `if ((reg_asm_n != 0) & ~reg_rx_ovf & ~reg_wrow_v) begin if (({1'b0,w_size[0]} - reg_cnt[0] - reg_rx_rows) == 17'd0) begin reg_rx_ovf &lt;= 1'b1; reg_ovf &lt;= 1'b1; reg_end_st &lt;= 2'd2; end else ... end`.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-FUNC-027 / SVA-004: unread data is never overwritten.
- Related items: RI-22

### PB-14 Receive flush (fl_rx) does not reset the packet length queue or the open packet state

- Location: `rtl/m_usb2_fifo.sv:497-526`
- Trigger: Two OUT packets committed in queue 0 (plq_cnt=2, cnt[0]=32 rows) and not yet drained; software writes u2_fifo_ctl.fl_rx=1. Cycle f: reg_cnt[0]=0, rptr=wptr=0, reg_rd_off=0, but reg_plq_cnt=2, reg_plq_rd/wr/rep unchanged. Bus side then pops the head entry: w_dec = w_rows_head (16) -> reg_cnt[0] = 0 - 16 wraps; w_free0 negative -> reg_rx_free = 0 -> every later OUT is NAKed. A packet being received at cycle f commits reg_wptr[0] &lt;= old reg_rx_wptr with rptr=0.
- Behaviour: p_ff_plq and the receive end state in p_ff_rx are reset only by i_rst_n_core; o_rx_pend stays 1 while plq_cnt != 0.
- Expected: CSR u2_fifo_ctl.fl_rx: 'discards all data in the receive region'; REQ-FUNC-027.
- Impact: Device OUT path (and host IN path) blocked or reading garbage until reset; rx_idle never returns.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed test: receive two packets without draining, fl_rx, then a new OUT; expect ACK and the new data only. SVA: reg_plq_cnt != 0 /-> reg_cnt[0] >= rows of the head packet.
- Verdict: `fix`
- Fix: On w_flush_q0 also clear reg_plq_rd/wr/cnt/rep and, if a reception is open, force reg_rx_ovf (drop it) or clear reg_rx_rows/reg_rx_wptr/reg_end_st; or define fl_rx as 'only when no packet is queued' in the CSR and make the hardware hold it (like w_fl_hold).
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: CSR u2_fifo_ctl.fl_rx: 'discards all data in the receive region'; REQ-FUNC-027.
- Related items: RI-23

### PB-15 Full-speed isochronous IN alternates DATA0 and DATA1

- Location: `rtl/m_usb2_dev.sv:477`
- Trigger: FS iso IN endpoint, two IN tokens in two frames with data: first packet DATA0 (reg_dpid_i=0), commit at tx_done flips reg_dpid_i (dev:689); second packet DATA1.
- Behaviour: reg_in_pid &lt;= w_hb ? w_hb_pid : (reg_dpid_i ? DATA1 : DATA0); w_hb is 0 at full speed. Reached at rtl/m_usb2_dev.sv:477 under the trigger above.
- Expected: USB 2.0 5.6 / 8.6.5: full-speed isochronous transactions use DATA0 only (no toggle).
- Impact: Strict hosts or analyzers flag the packets; most hosts ignore the PID of iso data, so low functional impact.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: Directed FS iso IN test checking the PID of two consecutive packets.
- Verdict: `fix`
- Fix: `reg_in_pid &lt;= w_hb ? w_hb_pid : (w_i_iso ? DATA0 : (reg_dpid_i[w_tk_ep] ? DATA1 : DATA0));`
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: USB 2.0 5.6 / 8.6.5: full-speed isochronous transactions use DATA0 only (no toggle).
- Related items: RI-19

### PB-16 Test mode is left by clearing the CSR field; Test_SE0_NAK answers iso IN with ZLP and stalled IN with STALL

- Location: `rtl/m_usb2_spd.sv:271-272`
- Trigger: Device in Test_Packet (test_mode=4); software writes u2_dctrl with test_mode=0 or clears core_en: w_test_on falls in the next cycle, the packet stops and DV_HS resumes normal checks. In Test_SE0_NAK an IN to an iso endpoint gets zero-length DATA0, an IN to a stalled endpoint gets STALL (dev:525-531).
- Behaviour: w_test_on is combinational from the live field and core_en; no sticky test-mode latch. Reached at rtl/m_usb2_spd.sv:271-272 under the trigger above.
- Expected: REQ-FUNC-022, OP-011, CSR test_mode: leave only by power cycle or reset; USB 2.0 7.1.20: Test_SE0_NAK answers any IN with NAK.
- Impact: Compliance behaviour depends on driver discipline; minor deviation in SE0_NAK answers.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: Directed test: enter test mode, write 0, check that the pattern continues; SE0_NAK with iso and stalled endpoints.
- Verdict: `fix`
- Fix: Latch the selector on the first non-zero valid value (reg_test_mode cleared only by i_rst_n_core); in m_usb2_dev give priority to i_test_nak: `if (w_tk_in & i_test_nak) send NAK`.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-FUNC-022, OP-011, CSR test_mode: leave only by power cycle or reset; USB 2.0 7.1.20: Test_SE0_NAK answers any IN with NAK.
- Related items: RI-21

### PB-17 Oversize isochronous OUT packet is dropped without iso_inc or any flag

- Location: `rtl/m_usb2_dev.sv:579-580`
- Trigger: Iso OUT endpoint mps 512 armed; host sends 600 bytes with good CRC: dat_ok=1, accept=1 -> w_hit_iso_o = ~(1&1) = 0; w_o_bab=1 -> no commit, o_rxw_ok=0 -> rollback.
- Behaviour: Packet lost silently: no iso_inc, no ovf, no done. Reached at rtl/m_usb2_dev.sv:579-580 under the trigger above.
- Expected: REQ-FUNC-033 (error in a received iso packet sets iso_inc); DEC-047 counts an oversize OUT as a bad packet.
- Impact: Driver is not told that a microframe of the stream is missing.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: Directed iso OUT of mps+N bytes; read epo_int.iso_inc.
- Verdict: `fix`
- Fix: `w_hit_iso_o[idx] = i_dat_end & (state == OUT_RX) & reg_o_iso & ~(i_dat_ok & reg_o_accept & ~w_o_bab);`
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-FUNC-033 (error in a received iso packet sets iso_inc); DEC-047 counts an oversize OUT as a bad packet.
- Related items: RI-27

### PB-18 SETUP is accepted and ACKed on non-control endpoints

- Location: `rtl/m_usb2_dev.sv:262`
- Trigger: Host (or a fuzzer) sends SETUP + DATA0(8) to a bulk OUT endpoint 2 of this device: w_tk_setup has no type check, reg_o_accept ignores act/nak/stall, the 8 bytes are written to the receive region tagged EP2, ACK is sent and epo_int[2].setup is set; toggles of EP2 are not updated (dev:679 only EP0).
- Behaviour: Any endpoint behaves as a control endpoint for SETUP, even a stalled or disabled one. Reached at rtl/m_usb2_dev.sv:262 under the trigger above.
- Expected: USB 2.0 8.5.3 / 5.3.1.1: SETUP is defined for control endpoints; a non-control endpoint should not accept it (no response or STALL).
- Impact: Unexpected data and setup flags on data endpoints; robustness/compliance corner.
- Severity: `Medium`
- Confidence: `INFERENCE`
- Confirm: Directed test: SETUP to a bulk endpoint; observe handshake and flags.
- Verdict: `fix`
- Fix: Qualify: `assign w_tk_setup = w_tk_match & (i_tok_pid == SETUP) & (i_epo_ctrl[w_tk_ep][12:11] == 2'd0);`
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: USB 2.0 8.5.3 / 5.3.1.1: SETUP is defined for control endpoints; a non-control endpoint should not accept it (no response or STALL).
- Related items: RI-15

### PB-19 Same-cycle command edge and transaction commit: commit overwrites set_d0/set_d1/ep_en

- Location: `rtl/m_usb2_dev.sv:663-695`
- Trigger: Software writes set_d0 on IN EP1 while a packet of EP1 is waiting for the ACK; the edge reaches dev in the cycle of reg_txr_commit: reg_dpid_i &lt;= 0 then reg_dpid_i &lt;= ~old in the same always_ff; the clear mask still clears set_d0.
- Behaviour: The last assignment (commit) wins; the command is reported as done (bit cleared) but has no effect. Same for ep_en vs the commit of the last packet (new arm lost).
- Expected: CSR command bits take effect on their edge (set_d0 after ClearFeature(ENDPOINT_HALT)).
- Impact: Rare toggle desynchronisation or lost arm; needs software writes while the endpoint is active.
- Severity: `Medium`
- Confidence: `INFERENCE`
- Confirm: Formal cover/assert: w_edge_i[19] /=> reg_dpid_i == 0.
- Verdict: `fix`
- Fix: Apply the commit first and the command edges last in p_ff_in/p_ff_out (move the edge if-blocks after the commit block), or delay the edge by one cycle when it collides with a commit of the same endpoint.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: CSR command bits take effect on their edge (set_d0 after ClearFeature(ENDPOINT_HALT)).
- Related items: RI-29

### PB-20 Host IN token is issued without receive room; the dropped data counts as an error and halts the channel

- Location: `rtl/m_usb2_host.sv:374-398, 713, 573, 869`
- Trigger: Bulk IN channel armed, receive region full because the DMA or the window reader is slow (i_rx_free &lt; ceil(mps/4)). Cycle t: channel eligible (w_elig has no receive-space term for IN). IDLE latches reg_rx_acc=0 (713). TOKEN IN, device sends DATA0 of mps bytes. At i_dat_end w_res_nxt = RES_ERR because ~reg_rx_acc (573); no ACK. DONE: reg_err=1, no reg_wait, the channel is eligible again 3 cycles later; two more attempts in the same microframe -> reg_err==2 & ERR -> w_halt_hit, ch_halt + xact_err.
- Behaviour: The IN is sent anyway, the packet is not acknowledged and is treated as a transaction error; three of them within microseconds halt the channel with xact_err. Bus time is wasted on full-size packets that are thrown away.
- Expected: HDS 10.4 'Backpressure: a full receive region causes ... channel deferral (host)'; ERR-014 'next transaction deferred'; REQ-FUNC-032 poll_miss when the previous packet was not consumed.
- Impact: Any host IN stream whose consumer is momentarily slower than the bus (common with the AXI-slave window or a busy AXI bus) is aborted with a false xact_err; interrupt/polled endpoints halt instead of reporting poll_miss.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed test: bulk IN with dma_en=0 and the receive region filled, device always returns data; expect no IN token (deferral) and no ch_halt. SVA: (state==IDLE && next==PREP && IN pick) /-> i_rx_free >= w_c_rows && i_plq_free.
- Verdict: `fix`
- Fix: Add the receive check to the eligibility of IN channels so the token is deferred: in p_com_elig, if (~w_is_out[idx]) w_elig[idx] &= (i_rx_free >= w_rows_mps[idx]) & i_plq_free; (w_rows_mps from the channel mps). Keep reg_rx_acc as a safety net but do not count ~reg_rx_acc as an error (no err++, defer like a NAK).
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: HDS 10.4 'Backpressure: a full receive region causes ... channel deferral (host)'; ERR-014 'next transaction deferred'; REQ-FUNC-032 poll_miss when the previous packet was not consumed.
- Related items: RI-41, RI-37

### PB-21 Babble packet with good CRC is committed to the receive FIFO

- Location: `rtl/m_usb2_host.sv:596`
- Trigger: HS bulk IN channel mps=512, receive region of 1024 bytes free. Device returns 600 bytes DATA0 with good CRC. At i_dat_end: w_bab=1, FSM -> DONE (no ACK), channel halts with babble. Same cycle o_rxw_end=1 and o_rxw_ok = i_dat_ok & w_pid_ok = 1; m_usb2_fifo latches reg_end_ok=1 (460-463) and commits the 600-byte packet (285-286, 508), pushing it to the packet length queue tagged with the channel.
- Behaviour: The oversize packet is delivered to the DMA/window as a good packet of the halted channel; the DMA writes 600 bytes into a buffer programmed for 512-byte packets (memory overrun is an inference on the DMA buffer handling).
- Expected: DEC-043: the oversize packet 'is dropped' and not acknowledged; REQ-ERR-002.
- Impact: Corrupt data reaches system memory and may overrun the software buffer; the receive region holds data of a halted channel that software does not expect.
- Severity: `High`
- Confidence: `FACT`
- Confirm: t_host_babble extended: check that the packet length queue / DMA write count stays 0 after the babble packet; SVA: o_rxw_end & w_bab /-> !o_rxw_ok.
- Verdict: `fix`
- Fix: assign o_rxw_ok = i_dat_ok & w_pid_ok & ~w_bab; (w_bab is valid in the cycle of i_dat_end, the same cycle as o_rxw_end), so m_usb2_fifo discards the packet.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: DEC-043: the oversize packet 'is dropped' and not acknowledged; REQ-ERR-002.
- Related items: RI-40

### PB-22 Periodic start-split waits for a handshake that a hub never sends

- Location: `rtl/m_usb2_host.sv:521-545, 572-580, 859-860, 864-869`
- Trigger: Interrupt IN endpoint of a FS/LS device behind a HS hub, hc_spl.split_en=1, poll_en=1. SS: SPLIT(SC=0, ET=11), IN token, FSM -> WAIT_IN. A compliant hub does not answer a periodic start-split; reg_tmo runs out -> w_res_nxt = RES_ERR (580), reg_to=1. DONE: w_start_ok=0 (needs ACK), reg_err=1, no wait -> SS repeated immediately; third time -> w_halt_hit, ch_halt + timeout. For isochronous IN the ERR becomes w_iso_err: slot used up, iso_inc, never a complete-split. Interrupt OUT SS: DATA then WAIT_HS -> same time-out path.
- Behaviour: Periodic split transactions only work against a hub model that ACKs the start-split (gen_host_edge.py psplit line 144 sends ACK). With real hubs the interrupt channel halts after three start-splits and isochronous IN never gets data.
- Expected: REF-001 11.20 (interrupt) and 11.21 (isochronous): the periodic start-split has no handshake phase; the host moves to the complete-split schedule after sending it. REQ-FUNC-038.
- Impact: FEAT-011 use case (LS RC dongle / FS interrupt endpoint behind one HS hub) is not functional; all periodic split traffic fails in silicon.
- Severity: `Critical`
- Confidence: `FACT`
- Confirm: Directed test with a hub model that follows 11.20 (no handshake to periodic SS): expect a CS in a later microframe and no time-out flag. Property: (reg_use_split & ~reg_is_cs & reg_periodic) /-> state never WAIT_HS/WAIT_IN after the token/data.
- Verdict: `fix`
- Fix: For periodic split (reg_periodic & reg_use_split & ~reg_is_cs): after the IN token, or after the OUT DATA, go straight to DONE with reg_res=ACK instead of WAIT_IN/WAIT_HS (ENUM_ST_TOKEN and ENUM_ST_DATA next-state terms). Fix the hub model of the testbench at the same time.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REF-001 11.20 (interrupt) and 11.21 (isochronous): the periodic start-split has no handshake phase; the host moves to the complete-split schedule after sending it. REQ-FUNC-038.
- Related items: RI-35

### PB-23 Periodic complete-split scheduling: second CS in the same microframe after an error, no microframe-position (Y6) rule, MDATA not handled

- Location: `rtl/m_usb2_host.sv:979-995, 953-958, 571-583`
- Trigger: (a) Interrupt IN CS answered with a corrupted packet or no answer: RES_ERR, reg_cscnt++ but reg_wait is set only for NYET (980-981), so 3 cycles later the next CS of the same transaction goes out in the same microframe. (b) SS sent in microframe 6 or 7: CSs follow in the next microframes across the frame boundary; no logic checks reg_uf_idx for a SS. (c) Isochronous IN CS returns MDATA (more data in the next CS): WAIT_IN -> DONE res ACK -> w_upd_hit clears reg_csplit and decrements xs; the remaining data is never fetched.
- Behaviour: More than one CS per microframe for the same transaction after errors; SS issued at any microframe; FS isochronous IN larger than one CS segment is truncated.
- Expected: REQ-FUNC-038 / REF-001 11.18.4: CSs one per microframe after the budgeted start, the third omitted when the budget starts in Y6; never two CSs of one transaction in one microframe; iso IN continues CS while MDATA is returned.
- Impact: Hub TT protocol errors, lost interrupt data or truncated isochronous IN data behind hubs.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed: interrupt IN CS answered with a CRC-corrupted DATA0 -> SVA no two CS tokens of a channel between two SOFs; iso IN CS answered MDATA then DATA0 -> both segments stored; SS requested in microframe 6.
- Verdict: `fix`
- Fix: Set reg_wait on every periodic CS result (NYET, ERR, MDATA), keep reg_csplit on MDATA (iso IN) and accumulate; record reg_uf_idx at the SS and only allow a periodic SS where the budget allows (not Y6/Y7 per 11.18.4), and limit the CS count per the Y6 rule.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-FUNC-038 / REF-001 11.18.4: CSs one per microframe after the budgeted start, the third omitted when the budget starts in Y6; never two CSs of one transaction in one microframe; iso IN continues CS while MDATA is returned.
- Related items: RI-35

### PB-24 Full-speed isochronous OUT split: complete-split sent, xact_pos ignored, no 188-byte segmentation

- Location: `rtl/m_usb2_host.sv:706-707, 805-808, 859-860, 864-866, 1017`
- Trigger: FS iso OUT channel behind a HS hub, mps 192. SS: SPLIT(E=0, S=0 'middle'), OUT, DATA0 with 192 bytes; DATA -> DONE and reg_res forced ACK (806-807) -> w_start_ok -> reg_csplit=1, wait. Next microframe: CS SPLIT(SC=1) + OUT token -> WAIT_HS; the hub does not answer -> RES_ERR -> w_iso_err -> upd_hit without xsize decrement, iso_inc set.
- Behaviour: Every iso OUT split packet is followed by an illegal complete-split, is reported as iso_inc and leaves xsize unchanged; xact_pos (hc_spl[15:14]) is never encoded into S/E and a payload > 188 bytes is sent in one SS.
- Expected: REQ-FUNC-038: never a complete-split for a FS isochronous OUT; REF-001 11.18.4/11.21: S/E carry all/begin/middle/end and each SS carries at most 188 bytes.
- Impact: FS isochronous OUT (audio) behind a hub is not compliant; status flags are wrong for every packet.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed: FS iso OUT through a hub model; SVA: no SPLIT token with SC=1 and ET=01 for an OUT channel.
- Verdict: `fix`
- Fix: For use_split & iso & OUT: at the end of DATA treat the transaction as complete (w_upd_hit, not w_start_ok); encode {E,S} from xact_pos (or from the 188-byte segment index) in reg_spl_fld; split payloads > 188 bytes across microframes.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-FUNC-038: never a complete-split for a FS isochronous OUT; REF-001 11.18.4/11.21: S/E carry all/begin/middle/end and each SS carries at most 188 bytes.
- Related items: RI-35

### PB-25 Bulk/control complete-split answered NAK is repeated forever instead of restarting with a start-split; OUT data already committed at the start-split

- Location: `rtl/m_usb2_host.sv:794-799, 996-1003, 953-958`
- Trigger: FS bulk IN device behind a HS hub that has no data (e.g. LTE modem). SS ACKed -> reg_csplit=1. Next microframe CS -> TT answers NAK (device NAKed on FS). DONE: RES_NAK -> reg_wait=1, err=0, reg_csplit stays 1. Next microframe another CS for a transaction the TT has already completed, and so on. Bulk OUT: at the SS ACK the queue rows were committed (797: ~reg_is_cs & ACK), so if the CS returns NAK the data needed for a new SS is gone.
- Behaviour: The channel never issues a new SS after a CS NAK; the TT answers the orphan CSs per its own state (typically NYET/ERR), the transfer never progresses. OUT data is released at the SS, not at the final CS ACK.
- Expected: REF-001 11.17.1-11.17.2: a CS that returns NAK ends the split; the host retries the whole transaction later starting with a SS; OUT data may be released only when the CS returns ACK. REQ-FUNC-039.
- Impact: FEAT-011 bulk endpoints behind a hub (LTE modem) hang whenever the device NAKs; OUT data lost on CS NAK.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed: bulk IN split, CS answered NAK then device data; expect SS, CS(NAK), SS, CS(DATA). Bulk OUT split with CS NAK: expect the same DATA0 in the next SS.
- Verdict: `fix`
- Fix: On RES_NAK (and STALL) of a CS: reg_csplit&lt;=0. Commit OUT rows only at the CS ACK: reg_txr_commit &lt;= ~dir_in & ((~use_split & (ACK/NYET)) / (use_split & is_cs & ACK)); at the SS keep the rows (neither commit nor cancel the reservation, or re-read at the next SS).
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REF-001 11.17.1-11.17.2: a CS that returns NAK ends the split; the host retries the whole transaction later starting with a SS; OUT data may be released only when the CS returns ACK. REQ-FUNC-039.
- Related items: RI-36

### PB-26 ERR handshake (PID 1100b) from the hub is ignored: no flag, no error count, unbounded retry

- Location: `rtl/m_usb2_host.sv:558-583, 979-1007, 1017-1027`
- Trigger: Bulk OUT CS; the FS device timed out, the TT answers ERR. WAIT_HS: i_hs_vld=1 with pid 0xC; casez {ack,nak,nyet,stall,wait_end}=00000 -> RES_NONE; FSM -> DONE. DONE: no branch matches RES_NONE: reg_err unchanged, no reg_wait, no int flag, channel eligible again after 3 cycles -> another CS in the same microframe. Same in WAIT_IN (RES_NONE).
- Behaviour: An ERR handshake is silently dropped and the CS repeated immediately, any number of times, without ever reaching the 3-strike limit or reporting xact_err; for periodic CS it also breaks the one-CS-per-microframe rule.
- Expected: REQ-FUNC-017 'accept ... the ERR handshake from the hub'; REQ-FUNC-039 retry with error count three; REF-001 11.17/11.20: ERR is a transaction error counted against the 3 strikes.
- Impact: Endless CS loop consuming HS bandwidth when a device behind the hub is unplugged or broken; software is never told.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed: hub answers every CS with ERR; expect xact_err and ch_halt after three, at most one CS per microframe for periodic. SVA: i_hs_vld & state==WAIT_HS /-> w_res_nxt != RES_NONE.
- Verdict: `fix`
- Fix: Decode ERR: w_err_hs = i_hs_vld & (i_hs_pid == 4'hC); map it to RES_ERR in WAIT_HS and WAIT_IN when reg_use_split, set reg_wait for periodic, and restart a bulk split from the SS (reg_csplit&lt;=0) per 11.17.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-FUNC-017 'accept ... the ERR handshake from the hub'; REQ-FUNC-039 retry with error count three; REF-001 11.17/11.20: ERR is a transaction error counted against the 3 strikes.
- Related items: RI-34, RI-36

### PB-27 poll_rep does not re-arm the channel, and poll_en without poll_rep does not pace the packets of a transfer

- Location: `rtl/m_usb2_host.sv:973-977, 374-375`
- Trigger: (a) Interrupt IN, poll_en=1, poll_rep=1, interval=8, pkt_cnt=1: first poll ACKed -> w_upd_hit, reg_pcnt&lt;=8, w_last (pc==1) -> reg_act&lt;=0, done; nothing arms the channel again. (b) poll_en=1, poll_rep=0, pkt_cnt=3, interval=8: after the first ACK reg_pcnt&lt;=0 (974), no reg_wait -> the second and third IN are sent in the same microframe.
- Behaviour: poll_rep only selects whether packets inside one transfer are spaced by the interval; there is no automatic re-arm after a completed transfer, and a polled channel without poll_rep polls faster than its interval.
- Expected: REQ-FUNC-032 / CSR hc_cfg.poll_rep: 're-arms the channel automatically after each completed transfer while poll_en is 1'; poll_en: 'issue the transaction of the channel once per interval'.
- Impact: Software must re-arm every interrupt transfer (CPU wake per poll, the cost FEAT-019 is meant to remove); poll_rep=0 multi-packet transfers violate the endpoint interval and the periodic bandwidth.
- Severity: `High`
- Confidence: `FACT`
- Confirm: TEST-025 extension: poll_rep=1, pkt_cnt=1, check a second IN one interval after done without software action; poll_rep=0, pkt_cnt=3, check IN spacing = interval.
- Verdict: `fix`
- Fix: Always reload reg_pcnt &lt;= w_ival after a periodic transaction when poll_en=1 (independent of poll_rep); on w_last with poll_en & poll_rep keep reg_act=1 and reload reg_xs/reg_pc from a copy of i_hc_xfer latched at arm (toggle kept), raising done each time.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-FUNC-032 / CSR hc_cfg.poll_rep: 're-arms the channel automatically after each completed transfer while poll_en is 1'; poll_en: 'issue the transaction of the channel once per interval'.
- Related items: RI-37

### PB-28 'Fits before next SOF' estimate too optimistic: IN uses min(xsize,mps), LS uses the FS byte time, HS overhead below the response time-out, LPM unchecked

- Location: `rtl/m_usb2_host.sv:376-383, 457`
- Trigger: (a) HS bulk IN mps=512, xsize=4: w_len_c=4, w_est=52 cycles; at reg_uf_cnt=60 the IN is started, device returns 512 bytes (~520 cycles) -> the FSM is busy when reg_tick fires; the SOF waits until DONE -> SOF ~470 cycles (~7.8 us) late. (b) HS OUT 64 bytes with no device answer: token+gap+data+RSP_TMO 160 cycles > 64+48. (c) LS port (i_port_speed=2): w_est=(8+48)*40=2240 cycles, but an LS 8-byte transaction needs about 30 LS byte times of 320 cycles. (d) w_lpm_start (457) has no time check at all.
- Behaviour: Transactions are started that end after the timer end; the SOF (or keep-alive) is issued late by up to the transaction overrun.
- Expected: REQ-FUNC-015 'shall not start a transaction that cannot finish before the next SOF'; REQ-FUNC-010 SOF period +/-0.0625 us (HS) / +/-0.5 us (FS).
- Impact: SOF jitter far beyond tolerance; devices and hub TTs that lock to SOF lose sync; LS frames overrun the EOF.
- Severity: `High`
- Confidence: `FACT`
- Confirm: SVA-007 with a device that answers IN with mps bytes for xsize&lt;mps near the end of a microframe, and with a silent device; an LS port run of t_host_budget.
- Verdict: `fix`
- Fix: Use mps (not min(xs,mps)) for IN; add RSP_TMO and turnaround to the overhead; per-speed byte time (x1 HS, x40 FS, x320 LS at 60 MHz, halved at 30 MHz) with a 7/6 bit-stuff margin; apply the same check to LPM.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-FUNC-015 'shall not start a transaction that cannot finish before the next SOF'; REQ-FUNC-010 SOF period +/-0.0625 us (HS) / +/-0.5 us (FS).
- Related items: RI-33, RI-30

### PB-29 ch_dis race: a stale pick can start a transaction in the cycle ch_halt is raised

- Location: `rtl/m_usb2_host.sv:884-902, 426-445, 483-489, 693-715`
- Trigger: Channel 3 eligible; at cycle t-1 the FSM ended a transaction (reg_done_d2 masks the pick at t). Cycle t: the shadow ch_dis of channel 3 rises (w_edge[30]), w_elig[3] drops. Cycle t+1: reg_act[3]=0, reg_dis_pend=1, FSM IDLE -> w_dis_done=1 -> ch_halt set; reg_pick_vld (from reg_elig(t)=w_elig(t-1)=1) is valid with ch 3 and unmasked -> FSM IDLE->PREP for channel 3.
- Behaviour: A full transaction (token, data, txr_start of the queue) runs after ch_halt was reported; its result still updates reg_xs/reg_pid of the channel (and of a re-armed transfer if software re-arms quickly).
- Expected: REQ-FUNC-045: ch_halt only when no transaction of the channel is running; 11.2: after ch_halt the queue may be flushed and the channel re-armed at once.
- Impact: Rare (one-cycle window) bus traffic and FIFO reads on a halted channel; possible toggle/xsize corruption of a re-armed transfer.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: Formal property: o_hc_int_set[ch][1] /-> !(w_fsm_host_nxt_state==PREP && w_pick_ch==ch); or a directed test writing ch_dis one cycle after a DONE.
- Verdict: `fix`
- Fix: Qualify the pick with the current channel state: w_pick_vld = reg_pick_vld & ~reg_done_d & ~reg_done_d2 & reg_act[reg_pick_ch] & ~i_hc_ctrl[reg_pick_ch][30] (and not dis_pend).
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-FUNC-045: ch_halt only when no transaction of the channel is running; 11.2: after ch_halt the queue may be flushed and the channel re-armed at once.
- Related items: RI-38

### PB-30 Frame timer clocked by CLK-PHY cannot keep counting when the PHY stops its clock in suspend/L1

- Location: `rtl/m_usb2_host.sv:600-627; rtl/m_usb2_spd.sv:986-991`
- Trigger: Host port suspended (HP_SUSP) or in L1: the PHY row drives SuspendM low (HDS 6.3 table); a UTMI+ PHY is allowed to stop CLKOUT. reg_uf_cnt, reg_uf_idx and reg_frame stop for the whole suspend.
- Behaviour: After resume the SOFs restart with a phase offset equal to the suspend length modulo 125 us/1 ms and the frame number is behind by the suspended frames.
- Expected: REQ-FUNC-037: the microframe timer shall keep counting through the suspend or L1 interval (Phase-locked SOFs ECN).
- Impact: Phase-locked SOF requirement met only with PHYs that keep CLK-PHY running in suspend; this is not stated as an integration constraint.
- Severity: `High`
- Confidence: `INFERENCE`
- Confirm: TEST-034 with a PHY model that stops CLK-PHY while SuspendM=0.
- Verdict: `fix`
- Fix: Either keep CLK-PHY running for a suspended host port (document the power cost and the PHY requirement in 14.4), or keep a free-running microframe counter in the always-on CLK-BUS domain and re-seed the CLK-PHY timer at wake.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-FUNC-037: the microframe timer shall keep counting through the suspend or L1 interval (Phase-locked SOFs ECN).
- Related items: RI-31

### PB-31 Data PID toggles DATA0/DATA1 on isochronous channels

- Location: `rtl/m_usb2_host.sv:965-968`
- Trigger: FS isochronous OUT channel, pid=DATA0, pkt_cnt=4: after each packet (res forced ACK, w_upd_hit) reg_pid toggles, so packets 2 and 4 are sent as DATA1.
- Behaviour: Isochronous OUT alternates DATA0/DATA1; HS high-bandwidth PID sequencing (by mc) is not generated.
- Expected: REF-001 5.6 / 8.6.5: FS isochronous and HS isochronous with one transaction per microframe use DATA0 (HS high-bandwidth uses the mc-based PID sequence).
- Impact: Devices that check the isochronous PID drop every second packet; interoperability risk.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: Directed iso OUT 4 packets; check the PID of every DATA packet.
- Verdict: `fix`
- Fix: Toggle reg_pid only when w_cc[17:16] != ISO; keep DATA0 for ISO (or the mc-based sequence once high-bandwidth is implemented).
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REF-001 5.6 / 8.6.5: FS isochronous and HS isochronous with one transaction per microframe use DATA0 (HS high-bandwidth uses the mc-based PID sequence).
- Related items: RI-41

### PB-32 Host sends ACK after complete-split IN data

- Location: `rtl/m_usb2_host.sv:540, 779-784`
- Trigger: Bulk or interrupt IN CS: hub returns DATA0 with good CRC; WAIT_IN -> RSP: the host transmits ACK on the HS bus.
- Behaviour: An ACK follows every non-isochronous CS IN data packet. Reached at rtl/m_usb2_host.sv:540, 779-784 under the trigger above.
- Expected: REF-001 11.17/11.20 split IN complete-split: the TT already handshaked the FS device; the HS complete-split IN has no host handshake phase.
- Impact: Extra HS packet the TT does not expect; effect depends on the hub (may be ignored).
- Severity: `Medium`
- Confidence: `INFERENCE`
- Confirm: Check against the REF-001 split sequence figures with a compliant hub model; SVA: no ACK after DATA when reg_is_cs.
- Verdict: `fix`
- Fix: In WAIT_IN, when reg_use_split & reg_is_cs, go to DONE on good data without RSP and without the ACK request.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REF-001 11.17/11.20 split IN complete-split: the TT already handshaked the FS device; the HS complete-split IN has no host handshake phase.
- Related items: RI-34

### PB-33 Spurious txr_start when sof_en falls with a SOF pending

- Location: `rtl/m_usb2_host.sv:483-489, 676-715`
- Trigger: Cycle t: software has cleared sof_en (w_sof_en=0) while reg_sof_pend=1 (cleared one cycle later), i_host_act=1, w_pick_vld=1 for an OUT channel. Next-state logic: SOF term 0 and pick term has ~reg_sof_pend=0 -> stays IDLE. p_ff_trans: case 3'b001 (no ~reg_sof_pend term, 677) -> latches reg_ch, reg_len and pulses reg_txr_start.
- Behaviour: m_usb2_fifo starts a queue read (reg_rd_act=1, prefetch) for a transaction that never runs; the next real pick restarts it.
- Expected: Next-state and datapath decode should use identical conditions.
- Impact: Low: a read is restarted; reg_rd_act stays 1 until the next transaction if none follows.
- Severity: `Low`
- Confidence: `INFERENCE`
- Confirm: SVA: o_txr_start /-> reg_fsm_host_current_state==PREP.
- Verdict: `fix`
- Fix: Add ~reg_sof_pend to the 3'b001 term in p_ff_trans (line 677) so both decodes match.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: Next-state and datapath decode should use identical conditions.
- Related items: RI-32

### PB-34 Host does not listen for the device chirp during the first 3 ms of port reset

- Location: `rtl/m_usb2_spd.sv:458-470`
- Trigger: Host role, HS-capable device attached at full speed (normal first enumeration). Software writes prst. At T0 the port enters HP_SE0; the device detects SE0 after 2.5 us and drives Chirp K for TUCH = 1.0 ms or more (this IP's own device: T0+3 us to T0+1.203 ms).
- Behaviour: HP_SE0 waits for reg_htmr = LPARA_T_HRSE0 (3 ms) without looking at LineState; only HP_LISTK (3 ms to 5.5 ms after T0) tests w_ls_k. A device chirp that ended before 3 ms is never detected, HP_LISTK times out into HP_RSTW and the port is enabled at full speed. Two instances of this IP (host + device) never reach high speed. The verification device model starts its chirp at 3.3 ms (hostlib.py line 43), which hides the defect.
- Expected: USB 2.0 7.1.7.5: the hub/host must detect a device Chirp K >= 2.5 us (TFILT) that starts any time after the device sees the reset and lasts 1.0 ms (TUCH) up to TUCHEND = 7.0 ms after T0; HDS REQ-FUNC-012 and 10.1.2 CHIRP_DET ('watches for the device Chirp K' from the start of the reset).
- Impact: High-speed enumeration as a host fails with every device whose chirp ends before T0+3 ms (common case for a full-speed-idle device), the port runs at full speed only. Primary function broken.
- Severity: `Critical`
- Confidence: `FACT`
- Confirm: Directed test: host build, device model chirps K from T0+5 us for 1.1 ms, expect hsts.port_speed = 0; or a back-to-back simulation of the host build against the device build of this IP. SVA: (state==HP_SE0 && device K stable 2.5 us) /-> ##[1:6000] state==HP_CHIRP.
- Verdict: `fix`
- Fix: Listen from the start of the reset: let HP_SE0 go to HP_LISTK at once for a non-LS port (or test the K inside HP_SE0), and make the listen window cover TUCHEND (e.g. 7 ms + margin from T0, reg_atmr still counts the 50 ms). E.g. ENUM_ST_HP_SE0: if (i_hport[21] / (reg_speed==2'd2)) nxt = HP_RSTW; else nxt = HP_LISTK; with reg_htmr &lt;= T_LISTW (7.2 ms) on entry of HP_LISTK.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: USB 2.0 7.1.7.5: the hub/host must detect a device Chirp K >= 2.5 us (TFILT) that starts any time after the device sees the reset and lasts 1.0 ms (TUCH) up to TUCHEND = 7.0 ms after T0; HDS REQ-FUNC-012 and 10.1.2 CHIRP_DET ('watches for the device Chirp K' from the start of the reset).
- Related items: RI-43

### PB-35 Host starts its K/J chirps while the device Chirp K is still on the bus

- Location: `rtl/m_usb2_spd.sv:463-474`
- Trigger: Host role, device Chirp K present when HP_LISTK starts (e.g. HS device reset from HS idle chirps at ~3.1-4 ms, or a device with a long chirp up to 7 ms).
- Behaviour: HP_LISTK moves to HP_CHIRP in the cycle w_ls_k has been stable for 3 us, and HP_CHIRP immediately drives K then J every 50 us. There is no state that waits for the end of the device K. The host J chirps collide with the device K (both drive current), and the whole host sequence (~650 us) can be over before the device stops chirping and starts counting; the device then times out to full speed while the host counted 6 pairs and enables the port at HS (reg_speed 0).
- Expected: USB 2.0 7.1.7.5: the hub begins the alternating sequence after the device chirp K ends, within 100 us of its end (TWTDCH); HDS REQ-FUNC-012 'within 100 us of the end of the device chirp'.
- Impact: HS detection fails or ends with a speed mismatch (host HS, device FS) for devices whose chirp is still active when the host detects it.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed test: device model holds K for 2 ms from the start of HP_LISTK and only counts host chirps after its K ends; expect the host to start its first K within 100 us after the device K ends. SVA: (state==HP_CHIRP) /-> device_k_ended.
- Verdict: `fix`
- Fix: Add a state between LISTK and CHIRP (e.g. HP_KEND) entered on the filtered K, left when LineState is no longer K (SE0 for a few cycles), with a 100 us guard timer; drive the host chirp only from there. Keep a time-out to HP_RSTW if the K lasts beyond TUCHEND.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: USB 2.0 7.1.7.5: the hub begins the alternating sequence after the device chirp K ends, within 100 us of its end (TWTDCH); HDS REQ-FUNC-012 'within 100 us of the end of the device chirp'.
- Related items: RI-43

### PB-36 Host chirp sequence ends ~45 ms before the end of the 50 ms reset

- Location: `rtl/m_usb2_spd.sv:471-478`
- Trigger: Host role, successful handshake: HP_CHIRP exits after 6 K-J pairs (~650 us) at about T0+3.7 ms, then HP_RSTW holds SE0 (00/0/00) until reg_atmr = 0 at T0+50 ms.
- Behaviour: After K-J-K-J-K-J the device is in HS Default with HS terminations and sees ~46 ms of HS idle. A compliant device (and this IP's own DV_HS, lines 400-411) reverts to FS after 3.0 ms of idle, samples SE0 (host 45 ohm terminations still on) as a reset, chirps again and, receiving no host chirps (HP_RSTW ignores the line), falls back to FS. At T0+50 ms HP_RSTW -> HP_EN with reg_cnt_kj >= 6, so reg_speed stays 0 and the host enables the HS row while the device runs FS.
- Expected: USB 2.0 7.1.7.5: the hub continues the alternating Chirp K/J sequence until 100-500 us (TDCHSE0) before the end of reset; HDS REQ-FUNC-012 and 10.1.2 CHIRP_TX 'ends 100 to 500 us before reset end'.
- Impact: Every host HS enumeration ends in a speed mismatch (no communication) with devices that implement the 3 ms HS-idle reversion; HS host operation unusable.
- Severity: `Critical`
- Confidence: `FACT`
- Confirm: Back-to-back simulation host build vs device build of this IP at TSCALE 1 or 16; or extend the device model with the 3 ms HS idle reversion. SVA: (state==HP_RSTW && reg_cnt_kj>=6) /-> reg_atmr &lt;= T_500us.
- Verdict: `fix`
- Fix: Keep HP_CHIRP running (K/J units of 50 us) until reg_atmr falls below LPARA_T_CHEND (e.g. 300 us x MHz) and the current unit is complete, then HP_RSTW for the rest: in HP_CHIRP 'if ((reg_cnt_kj >= 6) & reg_hchirp_j & (reg_atmr &lt;= LPARA_T_CHEND)) nxt = HP_RSTW'; saturate reg_cnt_kj.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: USB 2.0 7.1.7.5: the hub continues the alternating Chirp K/J sequence until 100-500 us (TDCHSE0) before the end of reset; HDS REQ-FUNC-012 and 10.1.2 CHIRP_TX 'ends 100 to 500 us before reset end'.
- Related items: RI-43, RI-42

### PB-37 No full-speed/low-speed disconnect detection in HP_EN

- Location: `rtl/m_usb2_spd.sv:479-486`
- Trigger: Host role, port enabled at FS or LS (reg_speed 1 or 2), device unplugged: LineState becomes SE0 under the host pull-downs and stays SE0.
- Behaviour: HP_EN leaves only on i_hostdisc & (reg_speed == 0), port_susp or prst. With reg_speed != 0 the SE0 is ignored: no disconnect event, port_en stays 1, port_conn stays 1, the host engine keeps sending SOF/keep-alive and transactions that time out, and the dual-role switch stays blocked because HP_OFF is never reached.
- Expected: HDS REQ-FUNC-016 and 10.1.2 (EN_FS/EN_LS -> NODEV on 'SE0 > 2.5 us'); USB 2.0 7.1.7.3 (TDDIS 2.0-2.5 us).
- Impact: Unplug of an FS/LS device is not reported to software; reconnect needs a software port power cycle; dual-role switching hangs.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed test: FS and LS port enabled, drive SE0 for 3 us, expect irq_raw.disc and hsts.port_conn = 0 within 3 us; SVA: (state==HP_EN && speed!=0 && SE0 for 3 us) /=> state==HP_OFF.
- Verdict: `fix`
- Fix: Add the SE0 term: casez ({(i_hostdisc & (reg_speed==2'd0)) / ((reg_speed!=2'd0) & w_ls_se0 & (reg_flt=='0)), w_edge_psusp, w_edge_prst}). The 3 us filter rejects FS EOP (167 ns) and LS EOP/keep-alive (1.33 us).
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: HDS REQ-FUNC-016 and 10.1.2 (EN_FS/EN_LS -> NODEV on 'SE0 > 2.5 us'); USB 2.0 7.1.7.3 (TDDIS 2.0-2.5 us).
- Related items: RI-45, RI-49

### PB-38 Full-speed device can drive remote-wake K after 4.8 ms of idle

- Location: `rtl/m_usb2_spd.sv:68`
- Trigger: Device role at full speed, rmt_wake_en = 1, software writes rmt_wake before or right after suspend. The bus goes idle at t=0.
- Behaviour: DV_FS -> DV_SUSP at 3.0 ms + 1 cycle (reg_atmr), reg_dtmr = LPARA_T_RWIDLE = 1.8 ms, DV_RWAKE when reg_dtmr = 0: K starts at 4.8 ms + 2 cycles (288,002 cycles at 60 MHz). The HS path adds the 400 us FSCHK and is compliant (5.2 ms).
- Expected: USB 2.0 7.1.7.7 TWTRSM: the device must not send resume until the bus has been idle for 5 ms; HDS REQ-FUNC-019.
- Impact: Compliance violation of the remote-wakeup timing for FS devices (the host may miss or reject the early wake; USB-IF test fails).
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed FS test: write rmt_wake before suspend, measure the time from the last bus activity to the first K, expect >= 5 ms (cg_wake.early_req at FS).
- Verdict: `fix`
- Fix: Use 2.0 ms + margin: LPARA_T_RWIDLE = (32'd2050 * CLK_MHZ) >> SH, or load reg_dtmr with T_RWIDLE + T_REVERT when entering DV_SUSP from DV_FS, so both paths give >= 5 ms.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: USB 2.0 7.1.7.7 TWTRSM: the device must not send resume until the bus has been idle for 5 ms; HDS REQ-FUNC-019.
- Related items: RI-47

### PB-39 ULPI ID bit of the RX CMD is inverted

- Location: `rtl/m_usb2_phyif_ulpi.sv:499`
- Trigger: Dual-role ULPI build (m_usb2_top_ulpi_* default PARA_USB2_ROLE = 2), no role override, IdPullup set; PHY sends an RX CMD with bit 6 = 1 (ID floating: mini-B plug or no cable).
- Behaviour: reg_iddig &lt;= ~i_ulpi_data[6] = 0, w_role_host = ~i_iddig = 1: once both FSMs are OFF the core becomes host, enables pull-downs and drives DrvVbus when software powers the port; with a mini-A plug (bit 6 = 0) it becomes a device. The project's own ULPI PHY BFM builds the RX CMD as {0, v_iddig, ...} with v_iddig = 1 for mini-B (tb_usb2_ulpi_axim.sv:61, ulpi_phy_bfm.sv:40), so the RTL also disagrees with the testbench convention; no ULPI dual-role build is in the regression.
- Expected: ULPI 1.1 Table 7: RX CMD bit 6 'ID' = IdGnd = UTMI+ IdDig (0 = A-device/mini-A, 1 = B-device), valid 50 ms after IdPullup; HDS REQ-IF-013, REQ-FUNC-023.
- Impact: Dual-role ULPI products take the wrong role: VBUS driven towards a host (mini-B cable) or no host function with a mini-A cable.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Build dual_ulpi_axim, BFM sends RX CMD with ID = 1 then 0, read u2_sts.role / id_a_plug; expect device then host.
- Verdict: `fix`
- Fix: reg_iddig &lt;= i_ulpi_data[6]; and qualify the ID with a 50 ms timer started when the OTG Control write with IdPullup = 1 completes (hold the reset value until then).
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: ULPI 1.1 Table 7: RX CMD bit 6 'ID' = IdGnd = UTMI+ IdDig (0 = A-device/mini-A, 1 = B-device), valid 50 ms after IdPullup; HDS REQ-IF-013, REQ-FUNC-023.
- Related items: RI-56, RI-52, RI-49

### PB-40 RX CMD decoder samples the low-power signals as RX CMD bytes

- Location: `rtl/m_usb2_phyif_ulpi.sv:223`
- Trigger: ULPI build enters low power: after the Function Control write with SuspendM = 0 the PHY holds dir high, nxt low and drives LineState on data[1:0], int on data[3], others reserved (ULPI 1.1 3.9; HDS 6.3 and 10.1.7 UL_LP). CLK-PHY runs for at least a few cycles after dir rises (and keeps running on PHYs that do not stop it).
- Behaviour: w_rx_cmd = dir & dir_d & ~nxt & (state != RRD2) has no low-power gating, so every cycle with the clock running loads reg_vbus_state &lt;= {int, reserved} (00 when no interrupt -> o_vbusvalid 0, o_sessend 1), reg_iddig &lt;= ~data[6], reg_hostdisc &lt;= (data[5:4] == 10), reg_rx_active &lt;= data[4]. With vbusvalid 0 the device FSM goes to DV_OFF (disconnect event, pull-up row requested) and the host FSM to HP_OFF (disconnect event); in a dual-role build both FSMs are OFF and the role can flip from the garbage ID. The state is frozen in that condition when the clock stops and is wrong after the wake until the next real RX CMD.
- Expected: HDS 10.1.7 UL_LP (data[3:0] carry the low power signals, no RX CMD); ULPI 1.1 3.9: in low power mode data is not an RX CMD; only LineState/int are meaningful.
- Impact: Suspend in ULPI builds loses the connection state (device sees VBUS loss, host reports disconnect), breaking resume; spurious disconnect/role interrupts.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Upgrade the ULPI PHY BFM to hold dir high with the Table-9 low-power mapping during low power; run gen_dev_suspend_lpm_reset:ulpi and the host suspend test; expect no disc event and no role event.
- Verdict: `fix`
- Fix: Gate the RX CMD decode with the low-power state: w_rx_cmd = ... & ~(~reg_fc_wr[6] & ~reg_lp_woke); in low power update only reg_linestate from data[1:0] (and optionally an int flag from data[3]).
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: HDS 10.1.7 UL_LP (data[3:0] carry the low power signals, no RX CMD); ULPI 1.1 3.9: in low power mode data is not an RX CMD; only LineState/int are meaningful.
- Related items: RI-52, RI-54

### PB-41 ULPI low power has no line wake (resume K, reset SE0, remote-wake K, disconnect)

- Location: `rtl/m_usb2_ulpilp.sv:31-99`
- Trigger: ULPI device or host port suspended; SuspendM = 0 written; the PHY stops CLK-PHY (allowed in ULPI low power, 8-bit mode). Then the host drives resume K (or a bus reset SE0), or, for a host port, the device signals remote wake or is unplugged.
- Behaviour: m_usb2_ulpilp only synchronizes dir; its wake request is (rmt_wake & rmt_wake_en & device) / (port_res & host) / soft_busy (core:954, 1741). No line state on data[1:0] and no int on data[3] is watched, so nothing asserts stp; the PHY stays in low power, CLK-PHY stays stopped, the engine (CLK-PHY) never sees the K or SE0. The device does not resume and is not reset from suspend; the host does not answer the remote wake within 1 ms and does not report the disconnect. The ULPI BFM does not hold dir high in low power and keeps sending RX CMDs, so the regression cannot see it.
- Expected: HDS REQ-IF-011 ('while the clock is stopped the wake detector of m_usb2_ulpilp in CLK-BUS shall watch LineState and the interrupt indication on data[3:0]'), 6.3 ULPI low power row, 10.1.7 UL_LP, 14.5.5; ULPI 1.1 3.9; REQ-RESET-002, REQ-FUNC-016/020. (DEC-004 says the opposite, see F-026.)
- Impact: Suspend/resume and reset-from-suspend do not work in ULPI builds with a PHY that stops its clock (TUSB1210 and most ULPI PHYs): a suspended device is lost until power cycle; primary function FEAT-012 broken for ULPI.
- Severity: `Critical`
- Confidence: `FACT`
- Confirm: BFM: on SuspendM = 0 hold dir high, stop the clock, drive LineState on data[1:0]; host model drives resume K for 20 ms; expect stp asserted, clock restarted, irq resume. Same with a reset SE0 (expect busrst).
- Verdict: `fix`
- Fix: Route i_ulpi_data[1:0] (and [3]) through 2FF synchronizers into m_usb2_ulpilp; on low-power entry store the idle LineState after a settle time (as m_usb2_utmilp does) and assert reg_stp when the line differs from idle for 4 CLK-BUS cycles or int = 1; keep the existing dir handshake to release stp. Revise DEC-004.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: HDS REQ-IF-011 ('while the clock is stopped the wake detector of m_usb2_ulpilp in CLK-BUS shall watch LineState and the interrupt indication on data[3:0]'), 6.3 ULPI low power row, 10.1.7 UL_LP, 14.5.5; ULPI 1.1 3.9; REQ-RESET-002, REQ-FUNC-016/020. (DEC-004 says the opposite, see F-026.)
- Related items: RI-54

### PB-42 Test_J stream is sent with TX CMD 4Fh instead of NOPID and loses its first byte

- Location: `rtl/m_usb2_phyif_ulpi.sv:300-302`
- Trigger: ULPI build, device or host Test_J (test mode 1): the stream is FFh bytes with OpMode 10b.
- Behaviour: IDLE builds the TX CMD as 40h / i_tx_data[3:0] = 4Fh and consumes the first FFh byte as the PID. A PHY that honours the PID field transmits a PID byte {~F, F} = 0Fh before the J stream (4 J bits then 4 K bits in OpMode 10b) instead of a pure J. Chirp, resume and Test_K streams start with 00h and are correct (TX CMD 40h).
- Expected: ULPI 1.1 3.8.2 / Table 8: chirp, resume and Test_J/Test_K use the NOPID TX CMD (40h) followed by the data bytes; USB 2.0 7.1.20 Test_J is a continuous J.
- Impact: Short K glitch at the start of Test_J; PHY-dependent; compliance measurement of Test_J levels may be disturbed.
- Severity: `Medium`
- Confidence: `INFERENCE`
- Confirm: ULPI build, set test mode 1, capture the TX CMD byte on the bus (expect 40h) and the first data byte (expect FFh).
- Verdict: `fix`
- Fix: Pass the speed-engine stream flag (w_ch_active) to the adapter and, when set, send 40h without consuming the first byte: w_data_nxt = i_ch ? 8'h40 : (8'h40 / i_tx_data[3:0]); w_tx_ready = ~i_ch.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: ULPI 1.1 3.8.2 / Table 8: chirp, resume and Test_J/Test_K use the NOPID TX CMD (40h) followed by the data bytes; USB 2.0 7.1.20 Test_J is a continuous J.
- Related items: RI-52

### PB-43 Port suspend/reset command changes the PHY row without waiting for the link to be idle

- Location: `rtl/m_usb2_spd.sv:479-486`
- Trigger: Host role, port enabled at HS, a bulk OUT packet is being transmitted (TXValid 1) when software writes port_susp (or prst).
- Behaviour: w_edge_psusp / w_edge_prst move HP_EN to HP_SUSP / HP_SE0 in the next cycle regardless of i_link_idle or the host engine; p_com_mode changes XcvrSelect 00->01 and TermSelect 0->1 (or the reset row) while TXValid is high; o_host_quiet stops new packets but not the one in flight.
- Expected: HDS REQ-IF-012 ('change them only while the bus is idle'), 6.3 UTMI+ transmit row ('never changes OpMode or XcvrSelect while transmitting'); USB 2.0 suspend should follow a completed transaction.
- Impact: Truncated packet on the wire, PHY behaviour undefined for the mode change mid-transmit; HS device may see a corrupted packet before suspend.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: Directed: write port_susp while txvalid = 1; SVA: $changed(o_utmi_xcvrsel) /-> !o_utmi_txvalid && !i_utmi_rxactive.
- Verdict: `fix`
- Fix: Hold the command edge until the link is idle: use (w_edge_psusp & i_link_idle & ~i_bus_act) in HP_EN (the rwi bit stays set until taken, so nothing is lost); same for w_edge_prst.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: HDS REQ-IF-012 ('change them only while the bus is idle'), 6.3 UTMI+ transmit row ('never changes OpMode or XcvrSelect while transmitting'); USB 2.0 suspend should follow a completed transaction.
- Related items: RI-55

### PB-44 OpMode/XcvrSelect return to normal in the same cycle as TXValid falls after resume signaling

- Location: `rtl/m_usb2_spd.sv:422-429`
- Trigger: DV_RWAKE timer ends (DV_RWAKE -> DV_RESM) or HP_RESM ends (HP_RESM -> HP_EN), PARA_USB2_PIPE_MODE = 0.
- Behaviour: o_ch_valid/o_ch_active are decoded from the current state, and so is the mode row: in the first cycle of the new state TXValid is 0 and OpMode is already 00b (and for an HS host port XcvrSelect 00, TermSelect 0). The PHY is still flushing its transmit pipeline in OpMode 10b; with OpMode 00b it may append an EOP or change termination while bits are on the wire. For the device this can put an SE0 on the bus while the host continues its resume K.
- Expected: HDS 6.3 row DV_RWAKE: 'OpMode returns to 00b only after the TX end delay'; UTMI+ rule of 6.3: no OpMode/XcvrSelect change while transmitting.
- Impact: PHY-dependent glitch at the end of resume signaling; possible false EOP/SE0 from the device during the host resume.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: SVA: $fell(o_utmi_txvalid) /-> o_utmi_opmode == 2'b10 for N cycles (N = PHY TX end delay); directed device remote-wake test with a PHY model that flushes its pipeline.
- Verdict: `fix`
- Fix: Add a short post-transmit hold (e.g. 8-16 CLK-PHY cycles counter started when o_ch_active falls) during which p_com_mode keeps the previous resume row; or wait for the PHY to report the end of transmit.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: HDS 6.3 row DV_RWAKE: 'OpMode returns to 00b only after the TX end delay'; UTMI+ rule of 6.3: no OpMode/XcvrSelect change while transmitting.
- Related items: RI-55, RI-48

### PB-45 UTMI+ wake detector never arms while the line is SE0 (disconnect during HS reversion window)

- Location: `rtl/m_usb2_utmilp.sv:115-126`
- Trigger: UTMI+ host build, HS port suspended (HP_SUSP, row 01/1/00, line SE0 until the device reverts within 3.125 ms); the device is unplugged before it reverts; the PHY stops CLK-PHY when SuspendM falls (reg_sq expires after 8 quiet cycles).
- Behaviour: The settle step restarts its count whenever w_ls_sync == 00, so it never arms and never sets o_wake; the engine's 'SE0 after the 4 ms window' exit needs CLK-PHY, which is stopped. The disconnect is not reported and the port stays suspended until software writes port_res.
- Expected: HDS REQ-FUNC-016 (a suspended port reports a disconnect after SE0 for 2.5 us), REQ-IF-015 (disconnect SE0 wakes the PHY).
- Impact: Lost disconnect event in a corner case (detach within ~3 ms of suspend) with clock-stopping UTMI+ PHYs.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: t_dir_clkstop hostdisc variant: unplug 1 ms after port_susp of an HS port; expect irq disc within 4 ms + PHY clock start.
- Verdict: `fix`
- Fix: In m_usb2_spd keep SuspendM high in HP_SUSP while the line is SE0 (w_suspend_n = (reg_sq != 0) / w_ls_se0 for the host side), so SuspendM falls only after J is seen; the 4 ms window exit still reports the disconnect with the clock running.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: HDS REQ-FUNC-016 (a suspended port reports a disconnect after SE0 for 2.5 us), REQ-IF-015 (disconnect SE0 wakes the PHY).
- Related items: RI-57

### PB-46 TSCALE 256 and 4096 reduce the microsecond filters to 0 cycles

- Location: `rtl/m_usb2_spd.sv:53-55`
- Trigger: Simulation build with PARA_USB2_TSCALE = 256 or 4096 (accepted by m_usb2_cfgchk), device role at full speed.
- Behaviour: LPARA_T_RSTDET = LPARA_T_FILT = (3 x 60) >> 8 = 0. DV_FS reloads reg_dtmr with 0, so the 2-bit SE0 of the first full-speed EOP satisfies w_ls_se0 & w_se0_det and the device enters DV_RST; all 3 us line filters (K detect, disconnect, chirp K/J) also become one cycle.
- Expected: HDS section 8 / REQ-VER-002: TSCALE divides the millisecond timers; the microsecond filters must keep their meaning.
- Impact: Simulation-only (TSCALE must be 1 in a netlist): builds with 256/4096 behave wrongly and can give false passes/fails.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: Elaborate a device build at TSCALE 256 and send one FS packet: busrst interrupt fires.
- Verdict: `fix`
- Fix: Do not scale the microsecond constants (T_RSTDET, T_FILT, T_HCHIRP, T_TPKT), or clamp the scaled value to the unscaled minimum; or restrict cfgchk to TSCALE 1 and 16.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: HDS section 8 / REQ-VER-002: TSCALE divides the millisecond timers; the microsecond filters must keep their meaning.
- Related items: RI-58

### PB-47 SG transmit buffer window violation subtracts the rows of a never-committed packet from the queue credit

- Location: `rtl/m_usb2_dma.sv:1172-1185; rtl/m_usb2_dma.sv:768-776; rtl/m_usb2_dma.sv:1086-1094 (HEAD 94dbf4b)`
- Trigger: PARA_USB2_SG_EN=1, sg_mode=1, win_en=1, IN endpoint n armed with a descriptor whose buffer word 0 lies outside [wbase, wlim]. Cycle t: T_CRED with dv=1, w_t_win_hit=1: reg_t_rows &lt;= w_t_rows_calc (e.g. 128 rows for 512 bytes), reg_t_len &lt;= 0, reg_t_werr &lt;= 1, next T_WBA. t+1..: T_WBA/T_WBW/T_WBB write back err. Then T_UPD: reg_credit[reg_t_q] &lt;= credit - reg_t_rows, although no OP_WR/OP_COMMIT was sent.
- Behaviour: The queue credit drops by the rows of the rejected packet and never comes back (CRD events only return rows that were committed and sent). After one or two violations with a region of 1-2 packets, reg_credit &lt; rows of an mps packet, so w_c_ok is never true for that endpoint: the next valid transfer is never fetched (NAK forever). w_c_empty also stays false, which for a host class queue blocks every non-owner channel of the class, and the core_en-fall logic sees 'data' and sends a needless flush. Re-check 2026-12-22 (HEAD): unchanged; reg_t_rows is still loaded in T_CRED (dma.sv:1173-1177) and not cleared by w_t_win_hit (dma.sv:1180-1186), and T_UPD still subtracts it (dma.sv:768-776). The mps-0 path of BUG-066 does not leak: with reg_t_dv = 0 it ends in T_IDLE without the write-back and without T_UPD. An ep_dis flush or a core_en fall restores the credit (w_fl_ack), which hides the bug when the endpoint is disabled between jobs (T3).
- Expected: REQ-IF-014: the violating transfer is stopped and the descriptor marked err, nothing else changes; REQ-FUNC-043: later jobs are not delayed; credit is consumed only by rows actually written (DEC-050).
- Impact: An endpoint or a host channel class silently stops after a window error until software flushes the region or toggles core_en; the window (a safety feature) becomes a liveness failure.
- Severity: `High`
- Confidence: `FACT`
- Confirm: CONFIRMED on HEAD by T3c of 2026-12-22 (rv_t3c.ops, dev_utmi8_axim, region of one packet): after one window violation the valid list is never fetched and IN gets NAK. Directed test on dev_utmi8_axim with SG and win_en: two descriptors outside the window, then a valid list on the same endpoint; expected data, RTL answers NAK. SVA: credit is reduced in T_UPD only if a commit of reg_t_q was granted for this packet.
- Verdict: `fix`
- Fix: Clear the rows of a rejected packet so T_UPD subtracts 0: in p_ff_tx add 'reg_t_rows &lt;= 17'd0;' inside 'if (w_t_win_hit)' (it follows the T_CRED assignment, so it wins). Alternative: a flag reg_t_cm set on the commit grant, subtract only when it is 1.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-IF-014: the violating transfer is stopped and the descriptor marked err, nothing else changes; REQ-FUNC-043: later jobs are not delayed; credit is consumed only by rows actually written (DEC-050).
- Related items: RI-62, RI-63

### PB-48 Descriptor read with an AXI error response is decoded and used as a valid descriptor

- Location: `rtl/m_usb2_dma.sv:508-537; rtl/m_usb2_dma.sv:613-616; rtl/m_usb2_dma.sv:677-686; rtl/m_usb2_dma.sv:1103-1106; rtl/m_usb2_dma.sv:1186-1194 (HEAD 94dbf4b)`
- Trigger: SG mode; the descriptor pointer of an OUT endpoint points to memory that answers RRESP=SLVERR or DECERR (bad pointer with win_en=0, or unmapped memory inside the window). Cycle of the last R beat in R_DRD: w_desc_last=1, reg_r_addr &lt;= {u2_dma_hi, rdata word 0}, reg_r_dorg from word 1, next state R_AW (or R_WBA if len &lt; packet). reg_axi_err rises one cycle later; reg_halt (err_stop=1) is checked only at the next packet start. Same for the transmit fill: T_DRD -> T_CRED -> T_AR.
- Behaviour: The receive drain writes the packet to whatever address the errored beat carried (often 0) and writes a 'done' status back to the failing descriptor address; the transmit fill reads from a garbage buffer address and sends those bytes on USB; in both cases the pointer advances by 8. Re-check 2026-12-22: the cited code is unchanged at HEAD (lines remapped).
- Expected: HDS 10.1.8: DESC_RD -> ERR on an rresp error ('stops the transfer'), 6.3 line 944 'Stop the channel'; AXI REF-010: data of a beat with an error response is not valid. DEC-042 FND-003 accepts only data read bursts, not descriptors.
- Impact: Memory corruption at an arbitrary address (receive) or wrong data on USB (transmit) after one bus error on a descriptor fetch; a safety/security issue for an SoC bus master.
- Severity: `High`
- Confidence: `FACT`
- Confirm: t_fi_axi_err variant returning SLVERR with rdata=0 on a descriptor read of an OUT endpoint: expect no AW; RTL issues AW to {dma_hi, 0}. SVA: a descriptor beat with rresp!=0 is never followed by R_AW/T_AR of that packet.
- Verdict: `fix`
- Fix: Accumulate reg_d_err /= rresp[1] over the descriptor beats and treat w_desc_last & (reg_d_err / i_axim_rresp[1]) like a pointer window violation: receive -> R_POP (drop the packet, dma_err), transmit -> T_IDLE with reg_live=0 and reg_t_rem=0. This also realises the ERR exit of HDS 10.1.8.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: HDS 10.1.8: DESC_RD -> ERR on an rresp error ('stops the transfer'), 6.3 line 944 'Stop the channel'; AXI REF-010: data of a beat with an error response is not valid. DEC-042 FND-003 accepts only data read bursts, not descriptors.
- Related items: RI-61, RI-62

### PB-49 AXI slave read window: a packet read in more than one burst is never released

- Location: `rtl/m_usb2_axs.sv:453-466; rtl/m_usb2_axs.sv:444-447; rtl/m_usb2_axs.sv:500-502`
- Trigger: AXI-slave build, 32-bit, OUT packet of 128 bytes = 32 rows read by the external DMA with the 16-beat profile of REQ-IF-007. AR#1 ARLEN=15 in R_IDLE: reg_r_left &lt;= 32, reg_r_rq_left &lt;= 16; 16 beats -> reg_r_left=16; R_POP: reg_r_left != 0 -> R_IDLE (no OP_POP). AR#2 ARLEN=15 in R_IDLE: reg_r_left &lt;= w_head_rows = 32 again, rq_left=16; 16 beats -> reg_r_left=16; R_POP -> R_IDLE again.
- Behaviour: The packet is never popped: the event-queue head stays, o_dma_req of the read window rises again after the burst, and a third burst reads rows 32.. from reg_rd_off past the packet (next packet or stale RAM) while the receive region never frees, so the endpoint NAKs once full. Tests only read whole packets of &lt;= 16 rows in one burst (gen_dev_axis_win mps &lt;= 64), so this was never exercised.
- Expected: REQ-IF-007 (bursts of at most 16 beats) with DEC-011 (a read channel reads the head packet and releases it after the last row): rows must be counted across bursts. The RTL already intends multi-burst reads (rq_left = min(ARLEN+1, rows), POP only when r_left==0).
- Impact: AXI-slave builds cannot receive an OUT packet longer than 16 beats (64 B on 32 bit, 128 B on 64 bit) within the AXI3 profile; high-speed bulk (512 B) corrupts data and stalls reception.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed test on dev_utmi8_axis: 128-byte OUT packet read with two 16-beat INCR bursts; check data, request fall and region release. Assertion: rows popped per packet == rows of the packet.
- Verdict: `fix`
- Fix: Keep the progress of the head packet: add reg_r_open (set after the first good AR of a packet, cleared on the OP_POP grant and soft_act); in R_IDLE load 'reg_r_left &lt;= reg_r_open ? reg_r_left : w_head_rows' and rq_left = min(ARLEN+1, that value). The POP then follows the last row of the last burst.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-IF-007 (bursts of at most 16 beats) with DEC-011 (a read channel reads the head packet and releases it after the last row): rows must be counted across bursts. The RTL already intends multi-burst reads (rq_left = min(ARLEN+1, rows), POP only when r_left==0).
- Related items: RI-67

### PB-50 AXI slave read burst longer than the head packet never completes (no RLAST)

- Location: `rtl/m_usb2_axs.sv:389; rtl/m_usb2_axs.sv:440-443; rtl/m_usb2_axs.sv:458-462; rtl/m_usb2_axs.sv:497-502`
- Trigger: Read window with a head packet of 3 rows; the external DMA issues ARLEN=15 (16 beats, within REQ-IF-007). R_IDLE: reg_r_rq_left &lt;= 3, reg_r_beats=15. Three rows are requested and returned; reg_r_beats=12, reg_r_left=0; no more OP_RD (rq_left=0), i_rs_vld stays 0, w_rb_vld=0.
- Behaviour: The FSM stays in R_DATA forever: RVALID low, RLAST never sent, ARREADY low; the slave read channel and the external DMA channel hang until a soft reset sets reg_r_err.
- Expected: AXI REF-010: every accepted read burst returns ARLEN+1 beats. HDS 6.3 line 945 lists SLVERR as the slave error answer; a read past the packet should complete with SLVERR (or padding). DEC-011 asks the DMA to read exactly the packet rows, but system DMAs usually use a fixed burst size.
- Impact: Interconnect/DMA hang on any short OUT packet read with a fixed burst size; recoverable only by swrst.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Directed test: 1-byte OUT packet read with a 4-beat burst; expected 4 beats with RLAST (extra beats SLVERR); RTL hangs (a_axis 'no RVALID within 4000 cycles').
- Verdict: `fix`
- Fix: When reg_r_left reaches 0 with reg_r_beats != 0, set a pad flag that drives w_rb_vld=1 with RRESP=SLVERR and data 0 for the remaining beats (as reg_r_err already does), then go to R_POP; or answer SLVERR for the whole burst when ARLEN+1 exceeds the remaining rows.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: AXI REF-010: every accepted read burst returns ARLEN+1 beats. HDS 6.3 line 945 lists SLVERR as the slave error answer; a read past the packet should complete with SLVERR (or padding). DEC-011 asks the DMA to read exactly the packet rows, but system DMAs usually use a fixed burst size.
- Related items: RI-67

### PB-51 No alignment check of buffer/descriptor addresses: an unaligned address gives AxLEN=0xFF and a 4 KB crossing

- Location: `rtl/m_usb2_dma.sv:455-466; rtl/m_usb2_dma.sv:1046-1054; rtl/m_usb2_dma.sv:569; rtl/m_usb2_dma.sv:1058; rtl/m_usb2_dma.sv:677-679; rtl/m_usb2_dma.sv:1186-1188 (HEAD 94dbf4b)`
- Trigger: 32-bit build; u2_epi_dma = 0x1FFE, or an SG descriptor word 0 = 0x1FFE read from memory, or an unaligned u2_epo_dma. T_AR: w_t_4k_wide = (4096-0xFFE)>>2 = 0, w_t_4k=0, w_t_nb_calc=0, ARLEN = 0-1 = 0xFF; AWLEN likewise via w_r_4k. An unaligned start elsewhere keeps WSTRB all ones on full-width beats.
- Behaviour: A 256-beat INCR burst (illegal in the AXI3 profile) that crosses the 4 KB boundary is issued, and the fill/drain counts no longer match the burst (wrong rows in the queue or memory); unaligned starts also write bytes below the buffer. Different trigger from formal item 2 (mps=0). Re-check 2026-12-22: unchanged at HEAD; T2 shows the DMA driving ARADDR 0x610A for an unaligned buffer (harness a_axim "read address not aligned"). The BUG-068 window check stays safe for an unaligned buffer (RI-99), so the defect is wrong data and an REQ-IF-006 protocol violation, not a window escape.
- Expected: REQ-IF-006: only full-width aligned beats, INCR &lt;= 16 beats, no 4 KB crossing; CSR addr 'Limits: aligned to the AXI data width'; section 9: descriptors aligned to 8 bytes. A master protocol rule should not depend on software or on memory content (descriptor word 0).
- Impact: AXI protocol violation and memory corruption from one software or descriptor error; some interconnects hang on such a burst.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: Partly CONFIRMED by T2 of 2026-12-22 (unaligned ARADDR). SVA-005 under formal with unconstrained CSR/descriptor addresses (awlen&lt;=15, no 4 KB crossing) fails; directed test with epi_dma=0x1FFE.
- Verdict: `fix`
- Fix: Force alignment in hardware (drop addr[BSH-1:0] when loading reg_r_addr/reg_t_addr, dp[2:0] for descriptors) and report a misaligned address as dma_err like a window violation; also clamp nb_calc to >= 1.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-IF-006: only full-width aligned beats, INCR &lt;= 16 beats, no 4 KB crossing; CSR addr 'Limits: aligned to the AXI data width'; section 9: descriptors aligned to 8 bytes. A master protocol rule should not depend on software or on memory content (descriptor word 0).
- Related items: RI-60

### PB-52 Zero-length OUT packet in SG mode consumes no descriptor and gets no write-back

- Location: `rtl/m_usb2_dma.sv:600-607; rtl/m_usb2_dma.sv:446 (HEAD 94dbf4b)`
- Trigger: SG mode; an OUT endpoint receives a ZLP (end of a transfer that is a multiple of mps). w_r_rows_head=0, so R_IDLE takes the '4'b11??' branch to R_POP: no descriptor read, no write-back, pointer not advanced.
- Behaviour: The ZLP is released silently; the descriptor list does not show it (the endpoint done flag still does). Re-check 2026-12-22: the cited code is unchanged at HEAD (lines remapped).
- Expected: Section 9 and DEC-013: one descriptor per USB packet with done/short/bytes-not-transferred written back. Either the ZLP consumes a descriptor (done, short, len unchanged) or the HDS should state that ZLPs are not reported in the list.
- Impact: A driver that walks the descriptor list to find the end of a transfer misses the terminating ZLP.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: t_dev_sg_dma variant: OUT transfer of 2*mps followed by a ZLP; check whether the third descriptor is written back.
- Verdict: `fix`
- Fix: Specification decision first; if ZLPs must be reported, in R_IDLE with w_sg and rows_head==0 go to R_DAR, then R_DRD -> R_WBA (no data) with short=1.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: Section 9 and DEC-013: one descriptor per USB packet with done/short/bytes-not-transferred written back. Either the ZLP consumes a descriptor (done, short, len unchanged) or the HDS should state that ZLPs are not reported in the list.
- Related items: RI-62

### PB-53 AXS write burst open at the core_en fall with no row yet is written and committed after the core-off flush

- Location: `rtl/m_usb2_axs.sv:325; rtl/m_usb2_axs.sv:491-500; rtl/m_usb2_axs.sv:538-555; rtl/m_usb2_axs.sv:565-604; rtl/m_usb2_axs.sv:633-640`
- Trigger: AXI-slave device build; a write burst to EP1 has its AW accepted (W_DATA, reg_w_rows=0) and the DMA has not yet driven WVALID; software clears core_en. Cycle t: w_core_off, w_fl_req[q] (state != W_IDLE), reg_fl_send/reg_fl_wait set, w_w_hold=1. w_f_want is not blocked (rows==0): OP_FLUSH sent, FLUSHED returns, reg_fl_wait=0, w_w_hold=0. The beats are then accepted (w_w_want ignores core_en) and committed in W_CM; the credit is forced to the region size while core_en=0.
- Behaviour: A packet written while the core is disabled stays in the transmit queue after core_en=1 and is sent at the next IN token; the credit says 'empty' while rows are queued.
- Expected: DEC-050 (7) / BUG-062: no byte queued before core_en is set again is sent afterwards; TEST-044: a write while disabled is refused.
- Impact: Narrow window; stale data on USB after re-enable and a credit/queue mismatch until the next flush.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: Directed test on dev_utmi8_axis: AW accepted, WVALID delayed, core_en cleared, beats sent; re-enable and IN token: expected NAK, RTL sends the data.
- Verdict: `fix`
- Fix: Set reg_w_err when core_en falls during W_DATA/W_CM, as for i_soft_busy ('if ((i_soft_busy / w_core_off) & (W_DATA / W_CM)) reg_w_err &lt;= 1'), so the rest of the burst is sunk with SLVERR.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: DEC-050 (7) / BUG-062: no byte queued before core_en is set again is sent afterwards; TEST-044: a write while disabled is refused.
- Related items: RI-64

### PB-54 irq_raw.ep_xfer/hc_xfer can reach the CSR up to ~75 CLK-PHY cycles before the per-endpoint/per-channel flag: lost endpoint interrupt

- Location: `rtl/m_usb2_xreg.sv:368-375`
- Trigger: Default build (NEP1=9, NHC=8, NA=95). A host channel c completes (o_hc_int_set[c] with hc_ien and w_host_evt_xfer in the same CLK-PHY cycle, core 1767). After the 7-cycle event hold the scanner is at slot p=80 (any p in 79..94 or 0..3). It reaches slot 3 (IRQ_RAW) first: irq_raw.hc_xfer is set, o_int_usb rises; it reaches slot 71+c (HC_INT[c]) about 68+c CLK-PHY cycles later (~1.2 us at 60 MHz, ~2.4 us at 30 MHz). The ISR reads u2_irq_sts (hc_xfer=1) and u2_hc_sum (still 0) inside that window, clears hc_xfer by w1c and returns. Same for endpoints with a gap of 24+k cycles.
- Behaviour: Set kinds of different xreg slots are pushed in scanner order only; w_hit (375) orders clears before sets (w_clr_pend) and pubs before events, but never per-entry sets before the summary cause. The per-entry flag arrives after the cause was cleared; no new ep_xfer/hc_xfer is raised for it (the summary is not an interrupt source), so o_int_usb stays low with a pending channel flag.
- Expected: HDS 6.4 and 11.2 S16: the interrupt service reads the summary after u2_irq_sts and must find the cause; an event is never lost (DEC-002 'a pulse is never lost').
- Impact: Lost or delayed endpoint/channel completion interrupts; the driver stalls until another event. Polling-based testbenches do not see it.
- Severity: `High`
- Confidence: `INFERENCE`
- Confirm: Directed test: force the scanner phase (or sweep the completion time over NA cycles) and assert in CLK-BUS: $rose(irq_raw.hc_xfer) /-> (u2_hc_sum != 0) within 0 cycles; or SVA in m_usb2_regs: w_sethit_irq_raw & reg_ld_val[19] /-> (/w_hcsum) // pending set for HC_INT in the update FIFO.
- Verdict: `fix`
- Fix: Generate ep_xfer/hc_xfer in CLK-BUS from the per-entry set loads instead of from the CLK-PHY event, so the cause and the flag land in the same cycle: in m_usb2_regs, w_irq_evt_bus[18] = /(w_sethit_epi_int & ien-hit) / /(w_sethit_epo_int & ien-hit); w_irq_evt_bus[19] = /(w_sethit_hc_int & ien-hit) where ien-hit[i] = /(reg_ld_val & w_cfg_xx_ien[i]); and drop bits 18/19 from w_set_irq_raw in m_usb2_core. Alternative: in m_usb2_xreg let a set of the IRQ_RAW slot wait while any other slot has a pending set (w_sel_set_ok &= ~(reg_scan == IRQ_RAW_SLOT) / ~/(w_setany & ~w_sel)).
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: HDS 6.4 and 11.2 S16: the interrupt service reads the summary after u2_irq_sts and must find the cause; an event is never lost (DEC-002 'a pulse is never lost').
- Related items: RI-77, RI-76

### PB-55 No generation-tag check: a stale published xsize/pkt_cnt overwrites the software value; after a soft reset the TX DMA can miss the arm

- Location: `rtl/m_usb2_regs.sv:2019-2026`
- Trigger: Device AXI-master build. EP1 IN transfer aborted with xsize remaining 512 (reg_xs_i=512, CSR shows 512). Software: core_en=0, swrst=1, polls swrst=0 (cleared about 12 CLK-PHY cycles after the soft reset started, rst 123), then quickly rewrites u2_epi_xfr[1] = {pkt_cnt 1, xsize 64} and writes u2_epi_ctl[1].ep_en=1. The soft reset set reg_xs_i/reg_pc_i to 0 (dev 652-661), so the published word changed 512 -> 0 and is dirty; the scanner reaches slot EPI_XFR[1] up to NA (95..169) CLK-PHY cycles later (1.6..2.8 us). If that stale {0,0} entry is loaded between the xfr write and the ep_en write, CSR xsize becomes 0.
- Behaviour: m_usb2_regs loads every published xfr word into the rwi fields without a tag compare (2019-2026; the tag is not even exported by xreg 197-202). The DMA arms on the rising CSR ep_en only if the CSR xsize != 0 and copies the CSR xsize (dma 754, 856): w_arm = 0, so the DMA never fills the endpoint while the CLK-PHY engine, which loaded 64 from the shadow, waits for data and NAKs every IN. The CSR read-back shows 0 until the engine republishes 64. Also any read-modify-write of u2_epi_xfr/u2_hc_xfer in such a window sends the stale value to CLK-PHY.
- Expected: REQ-REG-003, HDS 7.2 CDC-002 and 11.3: an update is applied only if its tag equals the CSR-side tag of that register, a software write increments the tag, so 'a stale count never overwrites' the software value; SVA-013.
- Impact: IN endpoint or host OUT channel hangs after a soft reset (or other window where an old count is in flight); wrong read-back of xsize/pkt_cnt/pid.
- Severity: `High`
- Confidence: `INFERENCE`
- Confirm: Directed test t_swrst variant: abort an IN transfer with xsize != 0, soft reset, then write xfr and ep_en back-to-back within 1 us at CLK-BUS 200 MHz with the largest NUM_EP/NUM_HC; check that the DMA arms (reg_live) and the IN data is sent. SVA-013 as written (a pub with tag != CSR tag never changes the field) fails on this RTL by construction.
- Verdict: `fix`
- Fix: Implement the per-register tag of REQ-REG-003: in CLK-BUS keep reg_tag[slot] (4 bit) incremented on every accepted push of that slot and put it in the entry; in CLK-PHY store the tag of the last command per slot (reg_sh_tag[slot]) and stamp the update entries of that slot with it; export it on o_ld_tag and in m_usb2_regs gate w_pubhit_xx with (reg_ld_tag == reg_tag[reg_ld_slot]). Minimal variant for the xfr slots only: count commands in flight per xfr slot in CLK-BUS (inc on push, dec when the shadow-ack comes back) and ignore pub loads while the count is non-zero.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-REG-003, HDS 7.2 CDC-002 and 11.3: an update is applied only if its tag equals the CSR-side tag of that register, a software write increments the tag, so 'a stale count never overwrites' the software value; SVA-013.
- Related items: RI-80

### PB-56 m_usb2_cfgchk does not report most out-of-range parameter values

- Location: `rtl/m_usb2_cfgchk.sv:84-111`
- Trigger: Elaborate m_usb2_top_utmi_axim with PARA_USB2_NUM_EP=16 (or NUM_HC=17, ROLE=3, AXI_ID_W=0, AXI_ADDR_W=48, LPM_EN=2, NUM_DMA_CH=20 on an AXI-slave wrapper).
- Behaviour: LPARA_CFG_ERR stays 0 and elaboration continues silently: NUM_EP, NUM_HC (except inside the CHQ rule), ROLE range, AXI_ADDR_W, AXI_ID_W, NUM_DMA_CH upper bound and the boolean options are not checked, and several are not even parameters of m_usb2_cfgchk (core 600-614). With NUM_EP=16 the endpoint index field (4 bits) and the CSR bank decode (addr[5:2] &lt; NEP1=17) no longer match the design.
- Expected: REQ-PARAM-001 and HDS 8: values outside the section 8 ranges are configuration errors that m_usb2_cfgchk reports; TEST-020 'each is reported'.
- Impact: Undefined hardware delivered without a message; low probability because the wrappers document ranges, but the requirement is not met.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: tb_cfgchk/run_builds.py CHK entries for NUM_EP=0/16, NUM_HC=0/17, ROLE=3, AXI_ADDR_W=48, AXI_ID_W=0/9, NUM_DMA_CH=17, LPM_EN=2 expecting o_cfg_err=1.
- Verdict: `fix`
- Fix: Pass all section-8 parameters to m_usb2_cfgchk and add terms: (ROLE > 2) / (PHY_IF > 1) / ((UTMI_W != 8) & (UTMI_W != 16)) / (DATA_IF > 1) / (NUM_EP &lt; 1) / (NUM_EP > 15) / (NUM_HC &lt; 1) / (NUM_HC > 16) / ((AXI_ADDR_W != 32) & (AXI_ADDR_W != 40) & (AXI_ADDR_W != 64)) / (AXI_ID_W &lt; 1) / (AXI_ID_W > 8) / (NUM_DMA_CH > 16) / (LPM_EN > 1) / (SPLIT_EN > 1) / (DBUF_EN > 1) / (SG_EN > 1) / (RAM_PAR_EN > 1) / ((HOST_CHQ_EN == 1) & (ROLE == 0)).
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-PARAM-001 and HDS 8: values outside the section 8 ranges are configuration errors that m_usb2_cfgchk reports; TEST-020 'each is reported'.
- Related items: RI-84

### PB-57 LPM and split logic present and software-enabled in builds with PARA_USB2_LPM_EN=0 / PARA_USB2_SPLIT_EN=0

- Location: `rtl/m_usb2_regs.sv:1188`
- Trigger: Build with LPM_EN=0 (default, e.g. CFG-FC-DEV) in device role; software writes u2_lpm_cfg with bit 2 = 1 (runtime enable) and resp=0; host sends an LPM extended token. Or SPLIT_EN=0 host build and software sets u2_hc_spl[c][17].
- Behaviour: o_ph_lpm_cfg is the raw shadow word (regs 1188) and m_usb2_dev decodes the LPM token when i_lpm_cfg[2]=1 (dev 268-270), answers ACK/NYET/STALL (542-543) and enters L1 through m_usb2_spd; u2_build.lpm_cfg reads 0 (regs 1707). Likewise the host uses u2_hc_spl[17] (regs 1206 -> host 319, 699) to send SPLIT tokens. The enables only feed cfgchk and u2_build, so the LPM and split logic is never removed by synthesis.
- Expected: REQ-PARAM-002: LPM and split logic absent when their enable is 0; HDS 11.1: control fields of omitted features have no effect; HDS 8 'LPM logic and CSR fields', 'Split engine and level 3 PHY path'.
- Impact: Area of LPM/split stays in every build (DWC_otg reference: ~1.2K gates for LPM); a build that reports no LPM can still answer LPM tokens and enter L1 if the driver writes the field.
- Severity: `High`
- Confidence: `FACT`
- Confirm: Synthesis of CFG-FC-DEV with LPM_EN 0 and 1: identical cell count; directed device test with LPM_EN=0 and u2_lpm_cfg.en=1 sends an LPM token and sees ACK.
- Verdict: `fix`
- Fix: Gate at the source so synthesis prunes the cones: in m_usb2_regs assign o_ph_lpm_cfg = (PARA_USB2_LPM_CFG != 0) ? shadow : '0; mask u2_hport.lpm_req the same way; o_ph_hc_spl[i] = (PARA_USB2_SPLIT_CFG != 0) ? shadow : '0; or pass LPM_EN/SPLIT_EN into m_usb2_dev/m_usb2_host/m_usb2_spd and wrap the logic in generate-if.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-PARAM-002: LPM and split logic absent when their enable is 0; HDS 11.1: control fields of omitted features have no effect; HDS 8 'LPM logic and CSR fields', 'Split engine and level 3 PHY path'.
- Related items: RI-86

### PB-58 Flops of m_usb2_rst are reset by the un-muxed synchronizer outputs in test mode

- Location: `rtl/m_usb2_rst.sv:137-175`
- Trigger: Scan test with i_dft_test_en=1: the reset-synchronizer cells u_rst_sync_phy/u_rst_sync_bus are clocked by the scan clock and their outputs w_rst_phy_sync/w_rst_bus_sync change during shift.
- Behaviour: p_ff_phy (reg_soft_cnt, reg_ack_phy, reg_core_rst_n), p_ff_bus (reg_pend, reg_req_bus, reg_ack_bus_d, reg_soft_d) and the req/ack synchronizers u_sync_req/u_sync_ack use negedge w_rst_phy_sync / w_rst_bus_sync (94-111, 137, 155), not the test-muxed o_rst_n_phy/o_rst_n_bus (116-117). Their asynchronous reset is therefore not controllable from a pin in test mode; a typical scan DRC flags them (uncontrolled async reset) and they are excluded from the chain or corrupt it.
- Expected: REQ-DFT-001 and HDS 16: all flops scannable; i_dft_test_en makes m_usb2_rst override the resets.
- Impact: About 10 flops not scannable or a DRC violation; ATPG coverage loss in the soft-reset logic.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: Scan DRC (e.g. DFT Compiler/Tessent) on any configuration: report of asynchronous set/reset not controlled for u_rst/reg_*.
- Verdict: `fix`
- Fix: Create w_rst_n_phy_tm = i_dft_test_en ? i_rst_n_phy : w_rst_phy_sync (and the bus equivalent) inside m_usb2_rst and use them for p_ff_phy, p_ff_bus and the i_rst_n_dst of u_sync_req/u_sync_ack; o_rst_n_phy/bus can then be these signals.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: REQ-DFT-001 and HDS 16: all flops scannable; i_dft_test_en makes m_usb2_rst override the resets.
- Related items: RI-83

### PB-59 A transmit descriptor with len 0 ends the transfer with no status: no done, no dma_err, xsize unchanged, IN answered NAK

- Location: `rtl/m_usb2_dma.sv:1187-1195; rtl/m_usb2_dma.sv:1082-1095; rtl/m_usb2_dma.sv:889-893`
- Trigger: Scatter-gather mode (PARA_USB2_SG_EN=1, sg_mode=1), IN endpoint 3 armed with xsize 64, pkt_cnt 1, mps 64, epi_dma pointing to a list whose first descriptor has len 0 (DEC-056 case 2), for example a driver that uses a zero-length descriptor to mark the end of a list.
- Behaviour: T_DRD reads the descriptor, w_d_w1[15:0] = 0 clears reg_t_rem (dma.sv:1193); the next T_CRED takes the casez row 00?1 to T_IDLE and reg_live of the slot falls (dma.sv:891). Nothing else happens: no AXI read, no write-back, no pointer move (as DEC-056 says), and also no endpoint event, no dma_err and no CSR load of xsize or pkt_cnt. T4 (2026-12-22): irq_raw has no dma_err, epi_int = 0, epi_dma unchanged, epi_xfr still xsize 64, pkt_cnt 1, sts shows the DMA idle, and the host IN is answered NAK; only the NAK flag appears in epi_int afterwards.
- Expected: HDS section 9 and DEC-056 say the descriptor "ends the transfer". A transfer end that software cannot observe is not an end: either the endpoint gets done (and xsize/pkt_cnt the residue), or the specification must name the indication (for example dma_err with a new error row, or a per-endpoint flag).
- Impact: A driver that waits for done or for an interrupt on that endpoint hangs; the host keeps receiving NAK. The only hint is the global tx_idle.
- Severity: `Medium`
- Confidence: `FACT`
- Confirm: Confirmed by T4 of 2026-12-22 (rv_t4.ops on dev_utmi8_axim). Property: in T_CRED with reg_t_rem cleared by a len-0 descriptor, an endpoint event or dma_err follows within N cycles.
- Verdict: `fix`
- Fix: Specification decision first. If the transfer must end with done: in p_ff_tx, at (T_DRD & w_desc_last & (w_d_w1[15:0] == 0)), set a flag reg_t_zend, and in T_CRED with reg_t_zend raise the same transfer-done event as a completed job (o_hw_ld of xsize/pkt_cnt with the residue and the endpoint done). If an error is preferred: treat len 0 like mps 0 (w_t_cfg_bad) so that dma_err is set.
- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: HDS section 9 and DEC-056 say the descriptor "ends the transfer". A transfer end that software cannot observe is not an end: either the endpoint gets done (and xsize/pkt_cnt the residue), or the specification must name the indication (for example dma_err with a new error row, or a per-endpoint flag)
- Related items: RI-97, RI-62

## 4. Findings

**Findings register.** One row per finding and per potential bug. The AI filled the first five columns and wrote `Pending`; the engineer replaces it with `Fix RTL`, `Update document`, `Waive` or `Need more info` and fills Engineer, Date (YYYY-MM-DD) and Resolution.

| ID | Severity | Title | Evidence | Proposed verdict | Engineer Confirmation | Engineer | Date | Resolution |
|---|---|---|---|---|---|---|---|---|
| F-001 | Medium | Packet receiver/transmitter FSMs of the HDS do not describe the RTL | HDS section 10.1.3 line 1556-1670 and 10.1.4 line 1672-1762; rtl/m_usb2_lnkrx.sv:392-441; rtl/m_usb2_lnktx.sv:67-75 | fix | Pending |  |  |  |
| F-002 | Medium | Pipeline and timing parameters missing from the HDS parameter table and not checked | HDS section 8 line 1077-1098; rtl/m_usb2_lnkrx.sv:24-29; rtl/m_usb2_host.sv:46-53; rtl/m_usb2_dev.sv:33; rtl/m_usb2_cfgchk.sv:90-107 | fix | Pending |  |  |  |
| F-003 | High | UTMI+ harness has no FS/LS byte pacing or PHY delays; timing checks are not width/speed scaled; time-out edges are not tested | verification/env/tb/tb_usb2_utmi_axim.sv:296-309, 512; verification/tests/usb20/gen_fi_bus_errors.py:27-28,115-126; verification/docs/plan_vplan.csv REQ-FUNC-025 rows | fix | Pending |  |  |  |
| F-004 | Medium | Low-speed 8-byte payload limit is not enforced by hardware | HDS section 9 line 1123, REQ-FUNC-008 line 192; rtl/m_usb2_host.sv:458; rtl/m_usb2_lnkrx.sv:515 | fix | Pending |  |  |  |
| F-005 | Medium | PHY TXReady error promised in 6.3 has no error row and no status bit | HDS section 6.3 line 939 vs section 12 line 5303-5323; spec/csr/regs_usb2.json u2_irq_raw | fix | Pending |  |  |  |
| F-006 | Medium | No link-side guarantee of the FS/LS minimum inter-packet idle (2 bit times) | REQ-FUNC-006/014 HDS lines 190, 198; rtl/m_usb2_host.sv:724,752,763; rtl/m_usb2_lnktx.sv:266-275 | fix | Pending |  |  |  |
| F-007 | Medium | Function address is not reset by hardware on bus reset; existing never-enabled endpoints NAK instead of being ignored | HDS section 3 line 185 (REQ-FUNC-001); DEC-042 line 5872; rtl/m_usb2_dev.sv:259; rtl/m_usb2_core.sv:1776 | fix | Pending |  |  |  |
| F-008 | Low | DEC-007 and the m_usb2_dev header are stale | HDS DEC-007 line 5837; rtl/m_usb2_dev.sv:7-17 | fix | Pending |  |  |  |
| F-009 | Medium | High-bandwidth isochronous OUT has no MDATA/DATAx sequence handling | HDS section 3 line 193 (REQ-FUNC-009); rtl/m_usb2_dev.sv:299-302 | fix | Pending |  |  |  |
| F-010 | Medium | Double-buffer requirement, OP-016, 10.4 and CSR texts contradict DEC-040 | HDS section 3 line 213 (REQ-FUNC-029); OP-016 line 2327; section 10.4 line 5125; DEC-040 line 5870; CSR u2_epi_ctl.dbuf/buf_cur | fix | Pending |  |  |  |
| F-011 | Medium | zlp_en needs pkt_cnt to include the zero-length packet (or 0); not documented | rtl/m_usb2_dev.sv:613-615; CSR u2_epi_ctl.zlp_en, u2_epi_xfr.pkt_cnt | fix | Pending |  |  |  |
| F-012 | Medium | 'NAK (OUT)' on a parity error is not achievable | HDS section 3 line 224 (REQ-FUNC-040); ERR-015 line 5319 | fix | Pending |  |  |  |
| F-013 | High | Coverage gaps hide PB-08, PB-09, PB-11, PB-12, PB-14 | verification/tests/usb20/gen_fi_ram_parity.py:1-40; gen_dev_suspend_lpm_reset.py; gen_dir_abort_tx.py; gen_dev_iso_int_mix.py | fix | Pending |  |  |  |
| F-014 | Medium | ep_dis flag and ep_en clear happen at the command edge, not at the end of the packet or transfer | CSR u2_epi_ctl.ep_dis and ep_en; HDS 11.2 line 5244; rtl/m_usb2_dev.sv:751, 757 | fix | Pending |  |  |  |
| F-015 | High | 80 %/90 % periodic budget and refusal to arm a periodic channel not implemented; frm_ovr has a different meaning | HDS section 3 REQ-FUNC-015 line 199; DEC-008 line 5838; rtl/m_usb2_host.sv:376-383, 1018, 1031-1047 | fix | Pending |  |  |  |
| F-016 | Medium | HDS says rotate after a transaction; RTL and DEC-008 use fixed lowest-index priority | HDS section 10.4 line 5121; DEC-008 line 5838; rtl/m_usb2_host.sv:404-419 | fix | Pending |  |  |  |
| F-017 | High | CSR text 'clear sof_en before suspend' defeats phase-locked SOF | spec/csr/regs_usb2.json u2_hport.sof_en; REQ-FUNC-037 line 221; rtl/m_usb2_host.sv:309, 611-613 | fix | Pending |  |  |  |
| F-018 | Medium | poll_miss meaning differs between REQ-FUNC-032/ERR-014 and DEC-018/RTL | REQ-FUNC-032 line 216; ERR-014 line 5318; DEC-018 line 5848; rtl/m_usb2_host.sv:1031-1047 | fix | Pending |  |  |  |
| F-019 | High | UTMI+ level 3 preamble path (PRE, XcvrSelect 11b) for LS devices behind a FS hub not implemented | REQ-FUNC-017 line 201; HDS 6.3 PHY row 'Host low-speed behind a hub' XcvrSelect 11b; rtl/m_usb2_spd.sv:809-892; rtl/m_usb2_host.sv:706 | fix | Pending |  |  |  |
| F-020 | Medium | 'Retry a failed complete-split before other bulk or control split transactions' not implemented | REQ-FUNC-039 line 223; rtl/m_usb2_host.sv:404-419, 980-981 | fix | Pending |  |  |  |
| F-021 | High | Split, polling and LS tests encode the RTL behaviour, not USB 2.0 | verification/tests/usb20/gen_host_edge.py:135-156; verification/tests/usb20/gen_host_split_poll.py:52-104; verification/tests/usb20/testlist.csv | fix | Pending |  |  |  |
| F-022 | Medium | DEC-008 still lists poll_miss, frm_ovr, babble, iso_inc and lpm_req as not implemented | DEC-008 line 5838; DEC-018 line 5848 | fix | Pending |  |  |  |
| F-023 | Medium | ch_en is cleared when the channel is armed, not when it halts as the CSR text says | spec/csr/regs_usb2.json u2_hc_ctrl.ch_en; rtl/m_usb2_host.sv:1048-1049 | fix | Pending |  |  |  |
| F-024 | Low | SOF period is uf_len+1 cycles; first HS frame after sof_en has 7 microframes; FS frame_num shows a stale microframe field | rtl/m_usb2_host.sv:313-315, 600-627, 1070; CSR u2_sof_cfg.uf_len | fix | Pending |  |  |  |
| F-025 | High | High-bandwidth isochronous (mc) and odd_frm not implemented although FEAT-002 needs 3 x 1024 bytes per microframe | FEAT-002 line 99; DEC-008 line 5838; rtl/m_usb2_host.sv (hc_ctrl[28:27] mc and [29] odd_frm are not referenced) | fix | Pending |  |  |  |
| F-026 | High | HDS contradicts itself and the RTL on the ULPI low-power wake detector | HDS section 3 line 241 (REQ-IF-011), 6.3 line 948, 10.1.7 UL_LP, 14.5.5 line 5489; HDS DEC-004 line 5834; rtl/m_usb2_ulpilp.sv:7-17,31 | fix | Pending |  |  |  |
| F-027 | High | Host chirp and ULPI low-power tests are tailored to the RTL and miss real-device behaviour | verification/tests/usb20/hostlib.py:41-48; verification/env/tb/ulpi_phy_bfm.sv:40,90,95 | fix | Pending |  |  |  |
| F-028 | High | REQ-IF-013 (ULPI ID) is mapped to a host-only ULPI build; no ULPI dual-role build is run | HDS section 19 REQ-IF-013 row; verification/docs/plan_vplan.csv REQ-IF-013; verification/tests/usb20/testlist.csv:54-55 | fix | Pending |  |  |  |
| F-029 | Medium | 10 ms reset recovery is neither enforced by hardware nor stated in the software flow | HDS 11.2 S14 line 5232; HDS REQ-FUNC-011; rtl/m_usb2_spd.sv:736-741 | fix | Pending |  |  |  |
| F-030 | Low | HS HostDisconnect is taken as a level at any time, not at the SOF EOP | HDS REQ-FUNC-016; rtl/m_usb2_spd.sv:480 | waive | Pending |  |  |  |
| F-031 | Medium | Software flow S05 tells software to write Function Control and OTG Control, which the adapter owns | HDS 11.2 S05 line 5224 vs 14.5.3 item 4 line 5470; rtl/m_usb2_phyif_ulpi.sv:181-182,437-453 | fix | Pending |  |  |  |
| F-032 | Medium | Option B (CPEN): over-current in ULPI low power does not clear DrvVbus until a software wake | HDS 14.5.6 item 2 option B; rtl/m_usb2_core.sv:954; rtl/m_usb2_phyif_ulpi.sv:190-194 | fix | Pending |  |  |  |
| F-033 | Medium | HDS FSM state names and structure differ from the RTL | HDS 10.1.1 lines 1141-1275, 10.1.2 lines 1276-1553; rtl/m_usb2_spd.sv:163-194 | fix | Pending |  |  |  |
| F-034 | Medium | HDS FSM of the DMA does not describe the RTL | HDS 10.1.8 lines 2158-2306, 6.3 line 944; rtl/m_usb2_dma.sv:204-234,545-597,1022-1083 (HEAD 94dbf4b) | fix | Pending |  |  |  |
| F-035 | Medium | DEC-010 still says scatter-gather is not implemented and PARA_USB2_SG_EN must be 0 | HDS DEC-010 line 5840; DEC-013 line 5843; section 9 line 1129 | fix | Pending |  |  |  |
| F-036 | Medium | SVA-010 expects the list to stop at 'last', but hardware does not interpret 'last' | HDS SVA-010 line 5580; OP-021; section 9 line 1129; rtl/m_usb2_dma.sv:680-681,1137 (HEAD 94dbf4b) | fix | Pending |  |  |  |
| F-037 | Medium | DMA request rule: requirement text, error table and RTL disagree; ack without request not counted | HDS REQ-IF-009 line 239, 6.3 line 946, WF-019 line 3645, DEC-036 line 5866; rtl/m_usb2_axs.sv:680-698 | fix | Pending |  |  |  |
| F-038 | Medium | AXI slave does not enforce its burst profile; 6.3 'FIFO full -> SLVERR' is stale | HDS REQ-IF-007 line 237, 6.3 line 945, IF-005 line 802; rtl/m_usb2_axs.sv:262-273,363-382,453-466 | fix | Pending |  |  |  |
| F-039 | High | Coverage gaps for the DMA/AXS requirements of this group | verification/docs/plan_vplan.csv; verification/tests/usb20/testlist.csv:131-144; verification/docs/bugs.md:133; verification/tests/usb20/gen_dev_axis_win.py:130-172 | fix | Pending |  |  |  |
| F-040 | Medium | AXI error stop is global and has no endpoint/channel flag | HDS ERR-007 line 5311, WF-018 line 3601; rtl/m_usb2_dma.sv:1290-1315 (HEAD 94dbf4b) | fix | Pending |  |  |  |
| F-041 | Low | tx_idle can read 1 for a few cycles while a job is able to proceed | HDS REQ-FUNC-044 line 228; rtl/m_usb2_dma.sv:1013-1031 (HEAD 94dbf4b) | waive | Pending |  |  |  |
| F-042 | High | Two of the four HDS delivery configurations are rejected by the configuration check | HDS section 4 line 274-275, section 8 line 1085-1104, DEC-010 line 5840; rtl/m_usb2_cfgchk.sv:107 | fix | Pending |  |  |  |
| F-043 | High | The HDS both requires and waives the generation-tag rule | HDS 3 REQ-REG-003 line 259, 7.2 CDC-002 line 1052, 11.3 line 5271, SVA-013 line 5583 versus DEC-002 line 5832; rtl/m_usb2_xreg.sv:296-300 | fix | Pending |  |  |  |
| F-044 | High | REQ-REG-003 and TEST-030 'stale updates dropped' are reported passing without any tag check | verification/docs/plan_vplan.csv REQ-REG-003 rows; verification/env/tb/tb_xreg.sv:5-110 | fix | Pending |  |  |  |
| F-045 | Medium | Crossing table of HDS 7.2 does not match the RTL structures | HDS 6.4 line 1023, 7.2 lines 1051-1058, 15 CDC row line 5600; rtl/m_usb2_core.sv:654-685; rtl/m_usb2_xreg.sv:150-174 | fix | Pending |  |  |  |
| F-046 | Medium | Wrapper parameters missing from the HDS 8 parameter table | HDS 8 lines 1075-1098; rtl/m_usb2_top_utmi_axim.sv:66-94, 106-108 | fix | Pending |  |  |  |
| F-047 | Medium | Test mode does not bypass the FIFO RAM; i_dft_scan_en is unused | HDS 6.2 i_dft_test_en row line 832, HDS 16 lines 5606-5612; rtl/m_usb2_core.sv:161-162, 625; rtl/m_usb2_fifo.sv:392-404 | fix | Pending |  |  |  |
| F-048 | Medium | PPROT protection is silently disabled when i_slverr_en = 0 | HDS 11.4 line 5283; rtl/csr/m_vlsit_csr_usb2.sv:1472-1480 | fix | Pending |  |  |  |
| F-049 | Medium | o_phy_rst_n is released automatically after the bus reset | HDS 6.2 o_phy_rst_n row line 815, 11.2 S03 line 5222; spec/csr/regs_usb2.json u2_ctrl.phy_rst reset 0x0; rtl/m_usb2_rst.sv:119 | fix | Pending |  |  |  |
| F-050 | Medium | Host CSR banks exist in device-only builds and endpoint banks in host-only builds | HDS 8 NUM_HC 'Used when ROLE is 1 or 2' line 1083, HDS 5356; rtl/m_usb2_regs.sv:2336-2354 | fix | Pending |  |  |  |
| F-051 | Medium | Parameter tests do not cover the requirement | verification/env/scripts/run_builds.py:22-56; HDS 15.2 TEST-013/TEST-020 | fix | Pending |  |  |  |
| F-052 | Medium | Rule-check evidence is stale and no CDC/RDC tool evidence exists | lint/rtl_check_report.md (2026-11-25); cdc/ and rdc/ empty; HDS 15 CDC/RDC row line 5600 | fix | Pending |  |  |  |
| F-053 | Medium | TSCALE other than 1 is not reported in a synthesis run | HDS 4 illegal combinations line 278, REQ-VER-002; rtl/m_usb2_cfgchk.sv:116-120 | fix | Pending |  |  |  |
| F-054 | Low | A dropped write leaves the CSR and the CLK-PHY shadow different | HDS 11.2 line 5240, REQ-REG-002; rtl/m_usb2_regs.sv:1398-1408; rtl/m_usb2_xreg.sv:272-274 | fix | Pending |  |  |  |
| F-055 | Low | APB sampling phase and error wait states differ from the HDS text | HDS 6.2 i_apb_pwdata/i_apb_pstrb rows lines 817-822, 11.4 line 5279; rtl/csr/m_vlsit_csr_usb2.sv:1483-1518, 1842 | fix | Pending |  |  |  |
| F-056 | Low | Static port cross-check entries are tool artefacts | review/reference/impl_2026-12-17/crosscheck.json; HDS 6.2 line 807 | none | Pending |  |  |  |
| F-057 | Medium | REQ-VER-001 and REQ-VER-003 have no executed evidence | HDS 15.2 TEST-022 and TEST-037; verification/docs/plan_vplan.csv REQ-VER-001/REQ-VER-003 | fix | Pending |  |  |  |
| F-058 | High | A blanket 5 ns max delay between CLK_PHY and CLK_BUS times every crossing, so STA cannot reveal an unsynchronised path | sdc/usb2_clocks.sdc line 15-16; HDS section 17.1.3 | fix | Pending |  |  |  |
| F-059 | Medium | o_utmi_suspend_n is the OR of a CLK-PHY and a CLK-BUS register but is constrained only against CLK_PHY | sdc/usb2_io.sdc line 16-20; rtl/m_usb2_phyif_utmi.sv:156; HDS section 17.1.3 | fix | Pending |  |  |  |
| F-060 | High | Lint, SDC and synthesis evidence of the project predates the RTL of 2026-12-17 and is STALE | lint/rtl_check_report.md line 1; syn/area_configs.txt line 1; sdc/usb2_clocks.sdc line 1; git log of rtl/ (2026-12-09) | fix | Pending |  |  |  |
| F-061 | High | No structural CDC or RDC run exists for any version of the RTL | cdc/.gitkeep; rdc/.gitkeep; HDS section 15.4 | fix | Pending |  |  |  |
| F-062 | High | Verification is on INTEGRITY HOLD and the full regression, coverage and mutation were not rerun on the final RTL | verification/docs/verification_report.md line 11; verification/docs/bugs.md STATUS-2026-12-09 | fix | Pending |  |  |  |
| F-063 | Medium | The five formal items of 2026-12-16 are fixed in the RTL, but the properties were not re-run on the fixed RTL | verification/docs/bugs.md STATUS-2026-12-17; review/2026-12-17_formal_fail_change_plan.md section 1 | fix | Pending |  |  |  |
| F-064 | Low | An IN endpoint armed with mps 0 still answers IN with a zero-length DATA0 after the DMA reports dma_err | HDS DEC-056 (section 21), ERR-018 (section 12); rtl/m_usb2_dev.sv:474-499 | fix | Pending |  |  |  |
| F-065 | Low | The project testbench does not elaborate on Verilator 5.055 (USEBEFOREDECL of line_no) | verification/env/tb/tb_usb2_utmi_axim.sv:103 | fix | Pending |  |  |  |
| PB-01 | High | 16-bit UTMI+ (30 MHz) response path exceeds the 192 bit-time turn-around budget (IN data 9 CLK, handshake 5 CLK of link time vs 4 CLK budgeted) | rtl/m_usb2_dev.sv:474-499; rtl/m_usb2_lnktx.sv:217-251; rtl/m_usb2_lnktx.sv:266-283 | fix | Pending |  |  |  |
| PB-02 | Critical | Full-speed device ACK time-out (85 CLK / 42 CLK) expires before any full-speed ACK can be received: every FS IN transaction times out | rtl/m_usb2_dev.sv:53-57; rtl/m_usb2_dev.sv:361-373; rtl/m_usb2_dev.sv:507-514 | fix | Pending |  |  |  |
| PB-03 | Critical | Host response time-out is a single constant (PARA_USB2_RSP_TMO=160 CLK) for all speeds and widths: too long for HS, far too short for LS, marginal for FS handshakes | rtl/m_usb2_host.sv:46-49; rtl/m_usb2_host.sv:453; rtl/m_usb2_host.sv:759-774; rtl/m_usb2_core.sv:1260-1267 | fix | Pending |  |  |  |
| PB-04 | High | UTMI+ build has no TXReady time-out: a PHY that stops answering TXReady hangs the link and the engines with no error flag | rtl/m_usb2_core.sv:902; rtl/m_usb2_lnktx.sv:119-121; rtl/m_usb2_lnktx.sv:297-304 | fix | Pending |  |  |  |
| PB-05 | Medium | RXError before the PID byte is not reported as a bit-stuff error | rtl/m_usb2_lnkrx.sv:413-422; rtl/m_usb2_lnkrx.sv:485-491 | fix | Pending |  |  |  |
| PB-06 | Medium | o_dat_ok can be 1 together with o_err_babble (packet > 1026 bytes with good CRC); loopback counts it as good and bad | rtl/m_usb2_lnkrx.sv:511-519; rtl/m_usb2_lnk.sv:199-200 | fix | Pending |  |  |  |
| PB-07 | Medium | Payload starvation inside a packet drops TXValid mid-packet and later resumes without a PID; underflow not reported in host builds | rtl/m_usb2_lnktx.sv:119-130; rtl/m_usb2_lnktx.sv:217-219; rtl/m_usb2_lnktx.sv:364-383; rtl/m_usb2_core.sv:1245 | fix | Pending |  |  |  |
| PB-08 | High | Transmit flush during an in-flight IN transaction underflows the queue row count on the later ACK commit | rtl/m_usb2_fifo.sv:547-581 | fix | Pending |  |  |  |
| PB-09 | High | mult field encoding of the RTL differs from the CSR workbook: programmed 'three transactions' gives two | rtl/m_usb2_dev.sv:292 | fix | Pending |  |  |  |
| PB-10 | High | Stall bit of a control endpoint is not cleared by hardware on the next SETUP | rtl/m_usb2_dev.sv:757-758 | fix | Pending |  |  |  |
| PB-11 | High | Full-speed device acknowledges LPM but does not enter L1 | rtl/m_usb2_spd.sv:375-381 | fix | Pending |  |  |  |
| PB-12 | High | RAM parity error only raises ram_par; the packet is not aborted and corrupted data leaves with a good CRC | rtl/m_usb2_fifo.sv:380-390 | fix | Pending |  |  |  |
| PB-13 | High | End-of-packet partial row is written without the free-row test and can overwrite the oldest unread row | rtl/m_usb2_fifo.sv:465-478 | fix | Pending |  |  |  |
| PB-14 | High | Receive flush (fl_rx) does not reset the packet length queue or the open packet state | rtl/m_usb2_fifo.sv:497-526 | fix | Pending |  |  |  |
| PB-15 | Medium | Full-speed isochronous IN alternates DATA0 and DATA1 | rtl/m_usb2_dev.sv:477 | fix | Pending |  |  |  |
| PB-16 | Medium | Test mode is left by clearing the CSR field; Test_SE0_NAK answers iso IN with ZLP and stalled IN with STALL | rtl/m_usb2_spd.sv:271-272 | fix | Pending |  |  |  |
| PB-17 | Medium | Oversize isochronous OUT packet is dropped without iso_inc or any flag | rtl/m_usb2_dev.sv:579-580 | fix | Pending |  |  |  |
| PB-18 | Medium | SETUP is accepted and ACKed on non-control endpoints | rtl/m_usb2_dev.sv:262 | fix | Pending |  |  |  |
| PB-19 | Medium | Same-cycle command edge and transaction commit: commit overwrites set_d0/set_d1/ep_en | rtl/m_usb2_dev.sv:663-695 | fix | Pending |  |  |  |
| PB-20 | High | Host IN token is issued without receive room; the dropped data counts as an error and halts the channel | rtl/m_usb2_host.sv:374-398, 713, 573, 869 | fix | Pending |  |  |  |
| PB-21 | High | Babble packet with good CRC is committed to the receive FIFO | rtl/m_usb2_host.sv:596 | fix | Pending |  |  |  |
| PB-22 | Critical | Periodic start-split waits for a handshake that a hub never sends | rtl/m_usb2_host.sv:521-545, 572-580, 859-860, 864-869 | fix | Pending |  |  |  |
| PB-23 | High | Periodic complete-split scheduling: second CS in the same microframe after an error, no microframe-position (Y6) rule, MDATA not handled | rtl/m_usb2_host.sv:979-995, 953-958, 571-583 | fix | Pending |  |  |  |
| PB-24 | High | Full-speed isochronous OUT split: complete-split sent, xact_pos ignored, no 188-byte segmentation | rtl/m_usb2_host.sv:706-707, 805-808, 859-860, 864-866, 1017 | fix | Pending |  |  |  |
| PB-25 | High | Bulk/control complete-split answered NAK is repeated forever instead of restarting with a start-split; OUT data already committed at the start-split | rtl/m_usb2_host.sv:794-799, 996-1003, 953-958 | fix | Pending |  |  |  |
| PB-26 | High | ERR handshake (PID 1100b) from the hub is ignored: no flag, no error count, unbounded retry | rtl/m_usb2_host.sv:558-583, 979-1007, 1017-1027 | fix | Pending |  |  |  |
| PB-27 | High | poll_rep does not re-arm the channel, and poll_en without poll_rep does not pace the packets of a transfer | rtl/m_usb2_host.sv:973-977, 374-375 | fix | Pending |  |  |  |
| PB-28 | High | 'Fits before next SOF' estimate too optimistic: IN uses min(xsize,mps), LS uses the FS byte time, HS overhead below the response time-out, LPM unchecked | rtl/m_usb2_host.sv:376-383, 457 | fix | Pending |  |  |  |
| PB-29 | Medium | ch_dis race: a stale pick can start a transaction in the cycle ch_halt is raised | rtl/m_usb2_host.sv:884-902, 426-445, 483-489, 693-715 | fix | Pending |  |  |  |
| PB-30 | High | Frame timer clocked by CLK-PHY cannot keep counting when the PHY stops its clock in suspend/L1 | rtl/m_usb2_host.sv:600-627; rtl/m_usb2_spd.sv:986-991 | fix | Pending |  |  |  |
| PB-31 | Medium | Data PID toggles DATA0/DATA1 on isochronous channels | rtl/m_usb2_host.sv:965-968 | fix | Pending |  |  |  |
| PB-32 | Medium | Host sends ACK after complete-split IN data | rtl/m_usb2_host.sv:540, 779-784 | fix | Pending |  |  |  |
| PB-33 | Low | Spurious txr_start when sof_en falls with a SOF pending | rtl/m_usb2_host.sv:483-489, 676-715 | fix | Pending |  |  |  |
| PB-34 | Critical | Host does not listen for the device chirp during the first 3 ms of port reset | rtl/m_usb2_spd.sv:458-470 | fix | Pending |  |  |  |
| PB-35 | High | Host starts its K/J chirps while the device Chirp K is still on the bus | rtl/m_usb2_spd.sv:463-474 | fix | Pending |  |  |  |
| PB-36 | Critical | Host chirp sequence ends ~45 ms before the end of the 50 ms reset | rtl/m_usb2_spd.sv:471-478 | fix | Pending |  |  |  |
| PB-37 | High | No full-speed/low-speed disconnect detection in HP_EN | rtl/m_usb2_spd.sv:479-486 | fix | Pending |  |  |  |
| PB-38 | High | Full-speed device can drive remote-wake K after 4.8 ms of idle | rtl/m_usb2_spd.sv:68 | fix | Pending |  |  |  |
| PB-39 | High | ULPI ID bit of the RX CMD is inverted | rtl/m_usb2_phyif_ulpi.sv:499 | fix | Pending |  |  |  |
| PB-40 | High | RX CMD decoder samples the low-power signals as RX CMD bytes | rtl/m_usb2_phyif_ulpi.sv:223 | fix | Pending |  |  |  |
| PB-41 | Critical | ULPI low power has no line wake (resume K, reset SE0, remote-wake K, disconnect) | rtl/m_usb2_ulpilp.sv:31-99 | fix | Pending |  |  |  |
| PB-42 | Medium | Test_J stream is sent with TX CMD 4Fh instead of NOPID and loses its first byte | rtl/m_usb2_phyif_ulpi.sv:300-302 | fix | Pending |  |  |  |
| PB-43 | Medium | Port suspend/reset command changes the PHY row without waiting for the link to be idle | rtl/m_usb2_spd.sv:479-486 | fix | Pending |  |  |  |
| PB-44 | Medium | OpMode/XcvrSelect return to normal in the same cycle as TXValid falls after resume signaling | rtl/m_usb2_spd.sv:422-429 | fix | Pending |  |  |  |
| PB-45 | Medium | UTMI+ wake detector never arms while the line is SE0 (disconnect during HS reversion window) | rtl/m_usb2_utmilp.sv:115-126 | fix | Pending |  |  |  |
| PB-46 | Medium | TSCALE 256 and 4096 reduce the microsecond filters to 0 cycles | rtl/m_usb2_spd.sv:53-55 | fix | Pending |  |  |  |
| PB-47 | High | SG transmit buffer window violation subtracts the rows of a never-committed packet from the queue credit | rtl/m_usb2_dma.sv:1172-1185; rtl/m_usb2_dma.sv:768-776; rtl/m_usb2_dma.sv:1086-1094 (HEAD 94dbf4b) | fix | Pending |  |  |  |
| PB-48 | High | Descriptor read with an AXI error response is decoded and used as a valid descriptor | rtl/m_usb2_dma.sv:508-537; rtl/m_usb2_dma.sv:613-616; rtl/m_usb2_dma.sv:677-686; rtl/m_usb2_dma.sv:1103-1106; rtl/m_usb2_dma.sv:1186-1194 (HEAD 94dbf4b) | fix | Pending |  |  |  |
| PB-49 | High | AXI slave read window: a packet read in more than one burst is never released | rtl/m_usb2_axs.sv:453-466; rtl/m_usb2_axs.sv:444-447; rtl/m_usb2_axs.sv:500-502 | fix | Pending |  |  |  |
| PB-50 | High | AXI slave read burst longer than the head packet never completes (no RLAST) | rtl/m_usb2_axs.sv:389; rtl/m_usb2_axs.sv:440-443; rtl/m_usb2_axs.sv:458-462; rtl/m_usb2_axs.sv:497-502 | fix | Pending |  |  |  |
| PB-51 | Medium | No alignment check of buffer/descriptor addresses: an unaligned address gives AxLEN=0xFF and a 4 KB crossing | rtl/m_usb2_dma.sv:455-466; rtl/m_usb2_dma.sv:1046-1054; rtl/m_usb2_dma.sv:569; rtl/m_usb2_dma.sv:1058; rtl/m_usb2_dma.sv:677-679; rtl/m_usb2_dma.sv:1186-1188 (HEAD 94dbf4b) | fix | Pending |  |  |  |
| PB-52 | Medium | Zero-length OUT packet in SG mode consumes no descriptor and gets no write-back | rtl/m_usb2_dma.sv:600-607; rtl/m_usb2_dma.sv:446 (HEAD 94dbf4b) | fix | Pending |  |  |  |
| PB-53 | Medium | AXS write burst open at the core_en fall with no row yet is written and committed after the core-off flush | rtl/m_usb2_axs.sv:325; rtl/m_usb2_axs.sv:491-500; rtl/m_usb2_axs.sv:538-555; rtl/m_usb2_axs.sv:565-604; rtl/m_usb2_axs.sv:633-640 | fix | Pending |  |  |  |
| PB-54 | High | irq_raw.ep_xfer/hc_xfer can reach the CSR up to ~75 CLK-PHY cycles before the per-endpoint/per-channel flag: lost endpoint interrupt | rtl/m_usb2_xreg.sv:368-375 | fix | Pending |  |  |  |
| PB-55 | High | No generation-tag check: a stale published xsize/pkt_cnt overwrites the software value; after a soft reset the TX DMA can miss the arm | rtl/m_usb2_regs.sv:2019-2026 | fix | Pending |  |  |  |
| PB-56 | Medium | m_usb2_cfgchk does not report most out-of-range parameter values | rtl/m_usb2_cfgchk.sv:84-111 | fix | Pending |  |  |  |
| PB-57 | High | LPM and split logic present and software-enabled in builds with PARA_USB2_LPM_EN=0 / PARA_USB2_SPLIT_EN=0 | rtl/m_usb2_regs.sv:1188 | fix | Pending |  |  |  |
| PB-58 | Medium | Flops of m_usb2_rst are reset by the un-muxed synchronizer outputs in test mode | rtl/m_usb2_rst.sv:137-175 | fix | Pending |  |  |  |
| PB-59 | Medium | A transmit descriptor with len 0 ends the transfer with no status: no done, no dma_err, xsize unchanged, IN answered NAK | rtl/m_usb2_dma.sv:1187-1195; rtl/m_usb2_dma.sv:1082-1095; rtl/m_usb2_dma.sv:889-893 | fix | Pending |  |  |  |

### F-001 Packet receiver/transmitter FSMs of the HDS do not describe the RTL

- Evidence: `HDS section 10.1.3 line 1556-1670 and 10.1.4 line 1672-1762; rtl/m_usb2_lnkrx.sv:392-441; rtl/m_usb2_lnktx.sv:67-75`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: HDS names reg_fsm_pkt_rx_current_state with states PR_IDLE..PR_ERR and reg_fsm_pkt_tx_current_state with PT_IDLE, PT_IPD (inter-packet delay wait), PT_PID, PT_DATA, PT_CRC, PT_END. The RTL receiver has no FSM (class register reg_cls, streaming CRC, two-byte delay line, events at EOP); the transmitter FSM is reg_fsm_tx_current_state with IDLE, PID, FLD, PAY, CRC, FLUSH, WAIT and has no IPD state (inter-packet spacing is in m_usb2_host reg_b2b). The 'rx error or overflow -> ERR' transition does not exist: payload is streamed until EOP and babble is decided at the end.
- Verdict: `fix`
- Fix: Regenerate 10.1.3/10.1.4 from the RTL (state names, transitions, where IPD lives) or document DEC-005 structure in place of the FSM.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-002 Pipeline and timing parameters missing from the HDS parameter table and not checked

- Evidence: `HDS section 8 line 1077-1098; rtl/m_usb2_lnkrx.sv:24-29; rtl/m_usb2_host.sv:46-53; rtl/m_usb2_dev.sv:33; rtl/m_usb2_cfgchk.sv:90-107`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: PARA_USB2_PIPE_PHY_IN, PIPE_RX, PIPE_CRC, PIPE_MODE are only in DEC-003/DEC-012; PARA_USB2_RSP_TMO (host time-out) and PARA_USB2_PREP_CYC (dev and host) are not documented at all although they set REQ-FUNC-006/025 timing. m_usb2_cfgchk has no rule forbidding PIPE_* with UTMI_W=16 although section 13 says the 16-bit path has 0 CLK margin.
- Verdict: `fix`
- Fix: Add the rows (range, default, timing effect per width) to section 8 and a cfgchk rule; derive RSP_TMO per speed (PB-03).
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-003 UTMI+ harness has no FS/LS byte pacing or PHY delays; timing checks are not width/speed scaled; time-out edges are not tested

- Evidence: `verification/env/tb/tb_usb2_utmi_axim.sv:296-309, 512; verification/tests/usb20/gen_fi_bus_errors.py:27-28,115-126; verification/docs/plan_vplan.csv REQ-FUNC-025 rows`
- Severity: `High`
- Label: `FACT`; owner: verification
- Assessment: utmi_txready is 1 (or random) every CLK in all speeds, so FS/LS byte serialization (40/320 CLK per byte) and the PHY RX-end/TX-start delays of HDS 13 are not modelled; the response GAP check is 1..18 CLK for both 8-bit and 16-bit (18 CLK at 30 MHz = 288 bit times > 192). The vplan claims REQ-FUNC-025 coverage at 735/737/815/817 bit times 'in each speed and interface width', but gen_fi_bus_errors only places an ACK at 70 CLK and a missing ACK; FHB-TMO only checks that a time-out happens. These gaps hide PB-01, PB-02 and PB-03.
- Verdict: `fix`
- Fix: Add FS/LS-rate TXReady/RXValid pacing and configurable PHY delays to the UTMI model; scale GAP to 192 bit times minus PHY delays per width; add time-out edge tests per speed and width for device and host.
- Why: the verification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-004 Low-speed 8-byte payload limit is not enforced by hardware

- Evidence: `HDS section 9 line 1123, REQ-FUNC-008 line 192; rtl/m_usb2_host.sv:458; rtl/m_usb2_lnkrx.sv:515`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: The link checks only the 1024-byte limit; the host checks received length against the channel mps and sends whatever length software programs. Nothing ties i_port_speed=LS (or the split LS flag) to an 8-byte maximum, so a mis-programmed channel sends/accepts >8-byte LS packets.
- Verdict: `fix`
- Fix: Either state in the HDS that the LS limit is a software rule (mps &lt;= 8) or clamp mps/babble at 8 bytes when the port or split target is low-speed.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-005 PHY TXReady error promised in 6.3 has no error row and no status bit

- Evidence: `HDS section 6.3 line 939 vs section 12 line 5303-5323; spec/csr/regs_usb2.json u2_irq_raw`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: Section 6.3 says a TXReady drop is held, counted as a time-out and reported as a PHY error; section 12 has no such ERR row and u2_irq_raw has no PHY-error cause, and the RTL implements nothing (PB-04).
- Verdict: `fix`
- Fix: Define the detection limit, the flag (e.g. reuse timeout or add phy_err) and recovery, then implement PB-04.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-006 No link-side guarantee of the FS/LS minimum inter-packet idle (2 bit times)

- Evidence: `REQ-FUNC-006/014 HDS lines 190, 198; rtl/m_usb2_host.sv:724,752,763; rtl/m_usb2_lnktx.sv:266-275`
- Severity: `Medium`
- Label: `INFERENCE`; owner: specification
- Assessment: reg_b2b is 0 in FS/LS and the device/host response path is 4-5 CLK after RXActive falls (&lt; 1 FS bit time). Compliance relies on the PHY (RX end delay covering EOP and the J state, or the PHY delaying SYNC); the HDS does not state this PHY assumption and the harness does not model it.
- Verdict: `fix`
- Fix: Record the PHY assumption (ASM) with the UTMI+ reference, or add an FS/LS IPD counter (2 bit times host after own packet, 2 bit times after receive).
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-007 Function address is not reset by hardware on bus reset; existing never-enabled endpoints NAK instead of being ignored

- Evidence: `HDS section 3 line 185 (REQ-FUNC-001); DEC-042 line 5872; rtl/m_usb2_dev.sv:259; rtl/m_usb2_core.sv:1776`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: u2_dctrl.dev_addr is cleared only by the register reset; the device engine compares the live CSR value, so after a USB bus reset the old address stays until the driver clears it (TRSTRCY of 10 ms leaves time). DEC-042 accepts NAK for an existing endpoint never enabled; the REQ-FUNC-001 text still says 'reset its function address to 0' and 'ignore' tokens to uninitialized endpoints.
- Verdict: `fix`
- Fix: Rewrite REQ-FUNC-001 as 'software writes dev_addr = 0 on busrst; tokens to endpoints beyond NUM_EP are ignored, others NAK (DEC-042)', or add a hardware clear of dev_addr on the bus-reset event.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-008 DEC-007 and the m_usb2_dev header are stale

- Evidence: `HDS DEC-007 line 5837; rtl/m_usb2_dev.sv:7-17`
- Severity: `Low`
- Label: `FACT`; owner: RTL
- Assessment: Both say isochronous uses DATA0 only and high-bandwidth PIDs are not implemented; DEC-007 also says Test_SE0_NAK is not implemented and the ACK time-out is 160 cycles. The RTL implements DATA2/DATA1/DATA0 (DEC-017), Test_SE0_NAK (DEC-019) and 97/85 (48/42) cycle time-outs (BUG-006).
- Verdict: `fix`
- Fix: Update the header comment and mark DEC-007 as superseded by DEC-017, DEC-019 and BUG-006.
- Why: the RTL change brings the RTL back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-009 High-bandwidth isochronous OUT has no MDATA/DATAx sequence handling

- Evidence: `HDS section 3 line 193 (REQ-FUNC-009); rtl/m_usb2_dev.sv:299-302`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: For iso OUT the device accepts any data PID (w_pid_ok=1), ignores mult and does not detect a missing transaction of a high-bandwidth microframe (USB 2.0 5.9.2 uses MDATA/DATA2/DATA1/DATA0 for this). DEC-017 covers IN only; REQ-FUNC-009 claims the MDATA PID.
- Verdict: `fix`
- Fix: Either implement the OUT sequence check with iso_inc on a gap, or restrict REQ-FUNC-009/DEC-017 text to 'OUT: all PIDs accepted, no sequence check'.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-010 Double-buffer requirement, OP-016, 10.4 and CSR texts contradict DEC-040

- Evidence: `HDS section 3 line 213 (REQ-FUNC-029); OP-016 line 2327; section 10.4 line 5125; DEC-040 line 5870; CSR u2_epi_ctl.dbuf/buf_cur`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: DEC-040 makes dbuf, buf_cur and PARA_USB2_DBUF_EN informational and relies on ring regions of two packets; the RTL has no dbuf logic and buf_cur toggles on every committed packet even with dbuf=0. REQ-FUNC-029, OP-016, the 10.4 bullet and the CSR dbuf text still describe a region split into two buffers.
- Verdict: `fix`
- Fix: Revise REQ-FUNC-029, OP-016, section 10.4 and the CSR descriptions of dbuf and buf_cur to the DEC-040 behaviour.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-011 zlp_en needs pkt_cnt to include the zero-length packet (or 0); not documented

- Evidence: `rtl/m_usb2_dev.sv:613-615; CSR u2_epi_ctl.zlp_en, u2_epi_xfr.pkt_cnt`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: pkt_cnt == 1 ends the transfer before the ZLP check, so pkt_cnt = xsize/mps suppresses the automatic ZLP. The tests use pkts = k+1. The CSR text of zlp_en/pkt_cnt does not say this.
- Verdict: `fix`
- Fix: Add to the CSR pkt_cnt usage: 'with zlp_en and a size that is a multiple of mps, count the zero-length packet, or write 0'.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-012 'NAK (OUT)' on a parity error is not achievable

- Evidence: `HDS section 3 line 224 (REQ-FUNC-040); ERR-015 line 5319`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: Received OUT data is written to the RAM and only read (and parity-checked) when the bus side drains it, long after the ACK. The requirement should define the OUT behaviour as 'packet delivered with an error indication / dropped at the drain'.
- Verdict: `fix`
- Fix: Restate the OUT part of REQ-FUNC-040/ERR-015 (error flag on the DMA/AXI read of the packet, packet discarded).
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-013 Coverage gaps hide PB-08, PB-09, PB-11, PB-12, PB-14

- Evidence: `verification/tests/usb20/gen_fi_ram_parity.py:1-40; gen_dev_suspend_lpm_reset.py; gen_dir_abort_tx.py; gen_dev_iso_int_mix.py`
- Severity: `High`
- Label: `FACT`; owner: verification
- Assessment: t_fi_ram_parity does not check the data sent after the faulty read (its header lists it as a known gap), so SVA-015 is not evidenced; LPM is tested only at high speed; t_dir_abort_tx flushes only after the IN transaction finished (no flush in flight) and no test flushes the receive region with queued packets; gen_dev_iso_int_mix programs mult with the RTL encoding (3 for three) instead of the CSR encoding.
- Verdict: `fix`
- Fix: Add the directed tests listed in the PB confirm fields and bind SVA-015 and a queue-count invariant (reg_cnt never decreases below 0) in t_fml_fifo.
- Why: the verification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-014 ep_dis flag and ep_en clear happen at the command edge, not at the end of the packet or transfer

- Evidence: `CSR u2_epi_ctl.ep_dis and ep_en; HDS 11.2 line 5244; rtl/m_usb2_dev.sv:751, 757`
- Severity: `Medium`
- Label: `FACT`; owner: RTL
- Assessment: CSR says ep_dis 'stops the endpoint after the current packet' and ep_en is 'cleared when the transfer ends'; the RTL raises epi_int.ep_dis and clears ep_en/ep_dis in the cycle of the edge, while an in-flight packet continues. The HDS 11.2 abort sequence (wait for ep_dis, then flush) can therefore flush during the packet (PB-08).
- Verdict: `fix`
- Fix: Either delay the ep_dis flag until no transaction of the endpoint runs, or reword the CSR and 11.2 to 'wait for ep_dis and for active = 0 and no transaction (time-out of the ACK) before the flush'.
- Why: the RTL change brings the RTL back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-015 80 %/90 % periodic budget and refusal to arm a periodic channel not implemented; frm_ovr has a different meaning

- Evidence: `HDS section 3 REQ-FUNC-015 line 199; DEC-008 line 5838; rtl/m_usb2_host.sv:376-383, 1018, 1031-1047`
- Severity: `High`
- Label: `FACT`; owner: specification
- Assessment: REQ-FUNC-015 requires the periodic limit and 'ch_en is cleared and frm_ovr is set' when arming would exceed it. The RTL has only a per-transaction time-left check; DEC-008 itself states the 80/90 % limit is not implemented. frm_ovr is pulsed at a tick when a periodic channel was eligible except for time (w_blk) and the channel stays armed; with poll_en=0 or poll_rep=0 multi-packet periodic transfers it fires in most microframes.
- Verdict: `fix`
- Fix: Either implement a per-microframe periodic time accumulator with an arm-time check, or restate REQ-FUNC-015 to the implemented time check and the DEC-018 frm_ovr meaning.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-016 HDS says rotate after a transaction; RTL and DEC-008 use fixed lowest-index priority

- Evidence: `HDS section 10.4 line 5121; DEC-008 line 5838; rtl/m_usb2_host.sv:404-419`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: A busy low-index non-periodic channel starves higher-index non-periodic channels for the whole transfer. Section 10.4 and DEC-008 disagree.
- Verdict: `fix`
- Fix: Choose one: add round-robin among non-periodic channels (pointer after the last served channel) or delete 'then rotate' from 10.4.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-017 CSR text 'clear sof_en before suspend' defeats phase-locked SOF

- Evidence: `spec/csr/regs_usb2.json u2_hport.sof_en; REQ-FUNC-037 line 221; rtl/m_usb2_host.sv:309, 611-613`
- Severity: `High`
- Label: `FACT`; owner: specification
- Assessment: Clearing sof_en makes w_sof_en=0, which forces reg_uf_cnt to 0; the timer restarts with a new phase. The RTL keeps the phase only if software leaves sof_en=1 during suspend/L1 (o_host_quiet suppresses the SOFs).
- Verdict: `fix`
- Fix: Change the sof_en usage text: keep sof_en=1 across suspend/L1; the port state suppresses the SOFs.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-018 poll_miss meaning differs between REQ-FUNC-032/ERR-014 and DEC-018/RTL

- Evidence: `REQ-FUNC-032 line 216; ERR-014 line 5318; DEC-018 line 5848; rtl/m_usb2_host.sv:1031-1047`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: REQ/ERR-014: set when the polled data was not consumed, next transaction deferred. RTL (DEC-018): due at the last tick and not served by the next tick; no deferral; an IN without receive space is issued and counted as an error (PB-20).
- Verdict: `fix`
- Fix: Align the requirement and ERR-014 with the chosen behaviour (and fix PB-20 so 'not consumed' becomes a deferral plus poll_miss).
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-019 UTMI+ level 3 preamble path (PRE, XcvrSelect 11b) for LS devices behind a FS hub not implemented

- Evidence: `REQ-FUNC-017 line 201; HDS 6.3 PHY row 'Host low-speed behind a hub' XcvrSelect 11b; rtl/m_usb2_spd.sv:809-892; rtl/m_usb2_host.sv:706`
- Severity: `High`
- Label: `FACT`; owner: RTL
- Assessment: XcvrSelect 11b is never driven, no PRE packet is generated and the channel speed field is only used for the split S bit. LS behind a HS hub (split) is unaffected.
- Verdict: `fix`
- Fix: Implement the PRE path (per-channel speed to the link and speed engine) or remove it from REQ-FUNC-017 and the PHY row table.
- Why: the RTL change brings the RTL back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-020 'Retry a failed complete-split before other bulk or control split transactions' not implemented

- Evidence: `REQ-FUNC-039 line 223; rtl/m_usb2_host.sv:404-419, 980-981`
- Severity: `Medium`
- Label: `FACT`; owner: RTL
- Assessment: A channel in its complete phase waits a full microframe after NYET (reg_wait) and has no priority over other split channels; lower-index channels may start new start-splits to the same TT in between.
- Verdict: `fix`
- Fix: Give channels with reg_csplit priority among non-periodic channels in p_com_pick, or relax the requirement.
- Why: the RTL change brings the RTL back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-021 Split, polling and LS tests encode the RTL behaviour, not USB 2.0

- Evidence: `verification/tests/usb20/gen_host_edge.py:135-156; verification/tests/usb20/gen_host_split_poll.py:52-104; verification/tests/usb20/testlist.csv`
- Severity: `High`
- Label: `FACT`; owner: verification
- Assessment: The hub model ACKs a periodic start-split (gen_host_edge.py line 144), so PB-22 is invisible; a CS ERR is expected to be retried without counting (HSP-CSERR); no test sends NAK to a complete-split, no iso OUT or iso IN split, no Y6 case, no check of the SS-to-first-CS microframe offset (TEST-033 asks for Y6). No host data transfer at low speed exists (t_host_conn ls only checks attach), so PB-03 is uncovered. TEST-025 (gen_host_periodic) uses one 3-packet transfer and does not check a re-arm by poll_rep.
- Verdict: `fix`
- Fix: Rewrite the hub model from REF-001 11.17-11.21 and add the missing cases; add an LS data test and a poll_rep re-arm test.
- Why: the verification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-022 DEC-008 still lists poll_miss, frm_ovr, babble, iso_inc and lpm_req as not implemented

- Evidence: `DEC-008 line 5838; DEC-018 line 5848`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: They are implemented (rtl/m_usb2_host.sv:1017-1027, 830-848). The stale list hides what is really missing (mc high-bandwidth, odd_frm, 80/90 % limit, poll_rep re-arm).
- Verdict: `fix`
- Fix: Update the 'Not implemented' list of DEC-008 to the current state.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-023 ch_en is cleared when the channel is armed, not when it halts as the CSR text says

- Evidence: `spec/csr/regs_usb2.json u2_hc_ctrl.ch_en; rtl/m_usb2_host.sv:1048-1049`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: o_hc_ctrl_clr returns {ch_en, ch_dis} on the rising edge, so ch_en reads 0 during the whole transfer. The CSR description ('hardware clears the bit when the channel halts') and REQ-FUNC-015 ('ch_en is cleared') imply a status meaning.
- Verdict: `fix`
- Fix: Describe ch_en as a self-clearing command bit and point software to done/ch_halt, or keep the bit set until the halt.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-024 SOF period is uf_len+1 cycles; first HS frame after sof_en has 7 microframes; FS frame_num shows a stale microframe field

- Evidence: `rtl/m_usb2_host.sv:313-315, 600-627, 1070; CSR u2_sof_cfg.uf_len`
- Severity: `Low`
- Label: `FACT`; owner: RTL
- Assessment: The counter reloads to uf_len and fires at 0, so the period is uf_len+1 (7501 cycles = 125.017 us; within tolerance but not the CSR meaning). reg_uf_idx increments before the first SOF, so frame 0 is sent 7 times. In FS reg_uf_idx is not cleared and frame_num[18:16] keeps an old value.
- Verdict: `fix`
- Fix: Reload with uf_len-1 (or document it), clear reg_uf_idx when sof_en rises and in FS.
- Why: the RTL change brings the RTL back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-025 High-bandwidth isochronous (mc) and odd_frm not implemented although FEAT-002 needs 3 x 1024 bytes per microframe

- Evidence: `FEAT-002 line 99; DEC-008 line 5838; rtl/m_usb2_host.sv (hc_ctrl[28:27] mc and [29] odd_frm are not referenced)`
- Severity: `High`
- Label: `FACT`; owner: specification
- Assessment: FEAT-002 (UVC camera) states 1 to 3 transactions of up to 1024 bytes per microframe; the RTL ignores mc and odd_frm, sends DATA0/DATA1 for iso (PB-31) and with poll_en one transaction per interval only.
- Verdict: `fix`
- Fix: Implement mc with the HS PID sequence or limit FEAT-002 to one transaction per microframe.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-026 HDS contradicts itself and the RTL on the ULPI low-power wake detector

- Evidence: `HDS section 3 line 241 (REQ-IF-011), 6.3 line 948, 10.1.7 UL_LP, 14.5.5 line 5489; HDS DEC-004 line 5834; rtl/m_usb2_ulpilp.sv:7-17,31`
- Severity: `High`
- Label: `FACT`; owner: specification
- Assessment: REQ-IF-011, 10.1.7 and 14.5.5 say m_usb2_ulpilp watches LineState and the interrupt on data[3:0] through its synchronizers; DEC-004 says it watches dir only and the RTL implements DEC-004. 10.1.7 also lists states UL_RX, UL_LP, UL_WAKE and names reg_fsm_ulpi_if_current_state, none of which exist in RTL (RX and LP are handled outside the FSM).
- Verdict: `fix`
- Fix: Decide for REQ-IF-011 (needed for a correct product, see PB-41), withdraw DEC-004, align 10.1.7 with the RTL states.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-027 Host chirp and ULPI low-power tests are tailored to the RTL and miss real-device behaviour

- Evidence: `verification/tests/usb20/hostlib.py:41-48; verification/env/tb/ulpi_phy_bfm.sv:40,90,95`
- Severity: `High`
- Label: `FACT`; owner: verification
- Assessment: The host bring-up drives the device chirp K at T0+3.3 ms for 1.6 ms (inside the RTL listen window), accepts host chirps while its own K is still forced, and does not model the device's 3 ms HS-idle reversion, so PB-34..03 pass. There is no back-to-back host-vs-device run of this IP. The ULPI BFM keeps dir low in low power and still sends RX CMDs, unlike ULPI 1.1 3.9, so PB-40/PB-41 cannot be seen. TEST-006 claims FS disconnect coverage but HP_EN has no FS SE0 exit (PB-37).
- Verdict: `fix`
- Fix: Add a spec-accurate device model (chirp from T0+2.5 us, 1.0-7 ms, 3 ms HS reversion), a host/device back-to-back test, an FS/LS unplug in HP_EN, and a ULPI BFM that holds dir high with the low-power data mapping and can stop its clock.
- Why: the verification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-028 REQ-IF-013 (ULPI ID) is mapped to a host-only ULPI build; no ULPI dual-role build is run

- Evidence: `HDS section 19 REQ-IF-013 row; verification/docs/plan_vplan.csv REQ-IF-013; verification/tests/usb20/testlist.csv:54-55`
- Severity: `High`
- Label: `FACT`; owner: verification
- Assessment: t_host_ulpi_ocp runs host_ulpi_axim (PARA_USB2_ROLE = 1), where the ID is ignored; the inverted decode (PB-39) and the missing 50 ms validity of the ID are never exercised.
- Verdict: `fix`
- Fix: Add a dual_ulpi build and an ID test (A, B, change during session) with the 50 ms check.
- Why: the verification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-029 10 ms reset recovery is neither enforced by hardware nor stated in the software flow

- Evidence: `HDS 11.2 S14 line 5232; HDS REQ-FUNC-011; rtl/m_usb2_spd.sv:736-741`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: HP_EN enables the port at once; the recovery time depends on software delaying sof_en/channels, but S14 only says 'wait for enum; sof_en = 1'. The test relies on the script waiting.
- Verdict: `fix`
- Fix: State in S14 that software waits 10 ms (TRSTRCY) after enum before the first request, or add a hardware hold of o_host_act.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-030 HS HostDisconnect is taken as a level at any time, not at the SOF EOP

- Evidence: `HDS REQ-FUNC-016; rtl/m_usb2_spd.sv:480`
- Severity: `Low`
- Label: `FACT`; owner: specification
- Assessment: REQ-FUNC-016 says HostDisconnect is evaluated at each SOF; HP_EN uses i_hostdisc whenever it is 1. With PHYs that update it only at the SOF EOP this is equivalent; with a PHY that glitches it during other packets a false disconnect is possible.
- Verdict: `waive`
- Why: Either align the requirement text with the RTL or qualify i_hostdisc with the host SOF EOP window.

### F-031 Software flow S05 tells software to write Function Control and OTG Control, which the adapter owns

- Evidence: `HDS 11.2 S05 line 5224 vs 14.5.3 item 4 line 5470; rtl/m_usb2_phyif_ulpi.sv:181-182,437-453`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: S05 lists Function Control and OTG Control among the registers software writes at start-up, while 14.5.3 says the IP writes them. A user write to 04h-06h or 0Ah-0Ch through u2_phy_acc does not update reg_fc_wr/reg_otg_wr, so the PHY row differs from the engine until the next mode change.
- Verdict: `fix`
- Fix: Remove FC/OTG from S05 and forbid user writes to 04h-06h and 0Ah-0Ch (or have the adapter invalidate its shadow when such an address is written).
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-032 Option B (CPEN): over-current in ULPI low power does not clear DrvVbus until a software wake

- Evidence: `HDS 14.5.6 item 2 option B; rtl/m_usb2_core.sv:954; rtl/m_usb2_phyif_ulpi.sv:190-194`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: The OTG Control write is blocked while the PHY sleeps (w_lp_hold) and the over-current event is not a wake source, so with CPEN switching VBUS the power stays on during suspend; REQ-FUNC-041 only covers this case via o_vbus_pwr_en, which option B does not connect.
- Verdict: `fix`
- Fix: Add the OC event to the ulpilp wake request, or state that option B requires o_vbus_pwr_en to gate the switch as well.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-033 HDS FSM state names and structure differ from the RTL

- Evidence: `HDS 10.1.1 lines 1141-1275, 10.1.2 lines 1276-1553; rtl/m_usb2_spd.sv:163-194`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: HDS uses ENUM_ST_DL_* (8 states) and ENUM_ST_HP_NODEV/RESET/CHIRP_DET/CHIRP_TX/EN_HS/EN_FS/EN_LS/OC with registers reg_fsm_dev_link_current_state / reg_fsm_host_port_current_state; RTL uses ENUM_ST_DV_* (10 states), ENUM_ST_HP_OFF/DBNC/CONN/SE0/LISTK/CHIRP/RSTW/EN/SUSP/RESM and reg_fsm_dv/hp_current_state; there is no OC state (HP_OFF via pwr_en). The 6.3 table uses the RTL names, so the two parts of the HDS disagree.
- Verdict: `fix`
- Fix: Regenerate 10.1.1/10.1.2 from the RTL state set.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-034 HDS FSM of the DMA does not describe the RTL

- Evidence: `HDS 10.1.8 lines 2158-2306, 6.3 line 944; rtl/m_usb2_dma.sv:204-234,545-597,1022-1083 (HEAD 94dbf4b)`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: HDS 10.1.8 shows one FSM reg_fsm_dma_axi_current_state with 9 states (incl. ERR) and ERR exits on rresp/bresp errors. The RTL has two concurrent FSMs (receive drain and transmit fill, 11 states each incl. T_CRED, T_CM, T_UPD), no ERR state; errors only pulse axi_err/dma_err and the packet completes (DEC-042 FND-003). 6.3 'Stop the channel' contradicts FND-003.
- Verdict: `fix`
- Fix: Regenerate the FSM figures/tables from the RTL; align 6.3 and ERR-007 with FND-003 and with the fix of PB-48.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-035 DEC-010 still says scatter-gather is not implemented and PARA_USB2_SG_EN must be 0

- Evidence: `HDS DEC-010 line 5840; DEC-013 line 5843; section 9 line 1129`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: DEC-010 ends with 'scatter-gather descriptors ... are not implemented and PARA_USB2_SG_EN must be 0' and 'the transmit fill ... waits for credit', superseded by DEC-013 (SG implemented) and DEC-050 (no wait).
- Verdict: `fix`
- Fix: Mark those sentences of DEC-010 as superseded.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-036 SVA-010 expects the list to stop at 'last', but hardware does not interpret 'last'

- Evidence: `HDS SVA-010 line 5580; OP-021; section 9 line 1129; rtl/m_usb2_dma.sv:680-681,1137 (HEAD 94dbf4b)`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: Section 9 and DEC-013 say last/ioc are kept and not interpreted; the RTL only copies them into the write-back. A transmit job ends on xsize used up or len=0. SVA-010 'the list stops at last' and OP-021 'follow the list to the last descriptor' cannot hold.
- Verdict: `fix`
- Fix: Rewrite SVA-010 and OP-021.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-037 DMA request rule: requirement text, error table and RTL disagree; ack without request not counted

- Evidence: `HDS REQ-IF-009 line 239, 6.3 line 946, WF-019 line 3645, DEC-036 line 5866; rtl/m_usb2_axs.sv:680-698`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: REQ-IF-009 and WF-019 say o_dma_req stays high until the burst finishes; DEC-036 and the RTL drop it at burst start and blank it one cycle after i_dma_ack. HDS 6.3 says an ack without request is counted as a DMA error; the RTL only uses it as a mask. Read windows ignore req_thr (DEC-038) although REQ-IF-009 says 'crosses its threshold'.
- Verdict: `fix`
- Fix: Update REQ-IF-009/WF-019 to DEC-036/DEC-038; implement the error count (o_err_evt on i_dma_ack & ~o_dma_req & ~busy) or delete the 6.3 row.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-038 AXI slave does not enforce its burst profile; 6.3 'FIFO full -> SLVERR' is stale

- Evidence: `HDS REQ-IF-007 line 237, 6.3 line 945, IF-005 line 802; rtl/m_usb2_axs.sv:262-273,363-382,453-466`
- Severity: `Medium`
- Label: `FACT`; owner: RTL
- Assessment: AxBURST (WRAP, reserved), AxSIZE (narrow) and AxLEN > 15 are not checked: such bursts are accepted as full-width rows (WRAP or narrow bursts corrupt packet data silently). WSTRB is ignored (packet length from the transfer registers, FND-013). HDS 6.3 still says a write to a full FIFO gets SLVERR, whereas DEC-036 holds WREADY low.
- Verdict: `fix`
- Fix: Answer SLVERR for WRAP/reserved bursts, AxSIZE != row size and, if the AXI3 profile is kept, AxLEN > 15; update 6.3.
- Why: the RTL change brings the RTL back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-039 Coverage gaps for the DMA/AXS requirements of this group

- Evidence: `verification/docs/plan_vplan.csv; verification/tests/usb20/testlist.csv:131-144; verification/docs/bugs.md:133; verification/tests/usb20/gen_dev_axis_win.py:130-172`
- Severity: `High`
- Label: `FACT`; owner: verification
- Assessment: plan_vplan.csv has no row for REQ-FUNC-042, REQ-FUNC-043, REQ-FUNC-044 or REQ-IF-016 (t_dma_abort, t_dma_idle, t_axs_coreoff exist but are unmapped). t_dma_abort runs only device AXI-master builds although TEST-040 names host builds too. AXI-slave tests use mps &lt;= 64 bytes, so no packet is read or written in more than one 16-beat burst (PB-49) and no read burst is longer than the packet (PB-50). No test covers descriptor-read errors (PB-48), SG window errors followed by a valid transfer (PB-47), fl_rx with announced packets (PB-14) or unaligned addresses (PB-51). bugs.md STATUS-2026-12-09: full regression, coverage and REQ-PERF-001 evidence (t_perf_iso_in, last pass r0873) not redone on the final RTL.
- Verdict: `fix`
- Fix: Add the vplan rows and directed tests for the PBs; rerun t_perf_iso_in and the full regression on the final RTL.
- Why: the verification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-040 AXI error stop is global and has no endpoint/channel flag

- Evidence: `HDS ERR-007 line 5311, WF-018 line 3601; rtl/m_usb2_dma.sv:1290-1315 (HEAD 94dbf4b)`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: ERR-007 promises an 'endpoint or channel flag' and WF-018 says 'the DMA stops the endpoint'; the RTL has only global axi_err/dma_err pulses and one global reg_halt that stops every endpoint and both directions until dma_en is cleared. A BRESP error on receive data still releases the packet, advances the address and, in SG, writes back done without err, so software cannot tell which buffer is bad.
- Verdict: `fix`
- Fix: Add a per-endpoint/channel error flag and set err in the descriptor on a data bus error, or document the global behaviour in ERR-007/WF-018.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-041 tx_idle can read 1 for a few cycles while a job is able to proceed

- Evidence: `HDS REQ-FUNC-044 line 228; rtl/m_usb2_dma.sv:1013-1031 (HEAD 94dbf4b)`
- Severity: `Low`
- Label: `FACT`; owner: specification
- Assessment: o_tx_idle uses reg_miss saturated at 2*NS+2 cycles without a pick. When a credit event (or dma_en back to 1) makes a waiting job able to proceed, tx_idle stays 1 until the round robin reaches the job (about NS+1 CLK-BUS cycles), and a new tx_idle cause follows each such packet. Harmless for the documented use after ep_dis/ch_halt, but looser than 'only when no armed job can proceed'.
- Verdict: `waive`
- Why: State the scheduler latency and the per-packet repetition of the cause in DEC-052.

### F-042 Two of the four HDS delivery configurations are rejected by the configuration check

- Evidence: `HDS section 4 line 274-275, section 8 line 1085-1104, DEC-010 line 5840; rtl/m_usb2_cfgchk.sv:107`
- Severity: `High`
- Label: `FACT`; owner: specification
- Assessment: DEC-010 (and cfgchk line 107) require AXI_DATA_W = 4 * UTMI_W. CFG-DUAL-FULL is 'ULPI 8-bit, AXI4 master 64-bit' (section 4) / 'AXI_DATA_W 64' (section 8): illegal (32 required). CFG-CAM-HOST is 'UTMI+ 16-bit, AXI4 master 32-bit' (section 4) / UTMI_W 16 with default AXI_DATA_W 32 (section 8): illegal (64 required). The section 8 table still says AXI_DATA_W has no dependency. The area run uses CFG-DUAL-FULL on the UTMI+ wrapper, not on ULPI.
- Verdict: `fix`
- Fix: Update sections 4 and 8: CFG-CAM-HOST AXI_DATA_W 64, CFG-DUAL-FULL either UTMI+ 16-bit with AXI 64 or ULPI with AXI 32; add the AXI_DATA_W = 4*UTMI_W dependency to the section 8 row and to the section 4 illegal combinations.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-043 The HDS both requires and waives the generation-tag rule

- Evidence: `HDS 3 REQ-REG-003 line 259, 7.2 CDC-002 line 1052, 11.3 line 5271, SVA-013 line 5583 versus DEC-002 line 5832; rtl/m_usb2_xreg.sv:296-300`
- Severity: `High`
- Label: `FACT`; owner: specification
- Assessment: REQ-REG-003, CDC-002, section 11.3 and SVA-013 say an update is applied only if its tag equals the CSR-side tag of the register. DEC-002 says the tag stays in the entry but is not used to drop an update, and the RTL follows DEC-002 (one global sequence, no per-register tag, tag not exported). The requirement is therefore not implemented and PB-55 shows a concrete consequence.
- Verdict: `fix`
- Fix: Decide: implement the per-register tag (PB-55 fix) or rewrite REQ-REG-003/CDC-002/11.3/SVA-013 to the DEC-002 rule and add the software rule that xfr writes need a quiet window after a soft reset.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-044 REQ-REG-003 and TEST-030 'stale updates dropped' are reported passing without any tag check

- Evidence: `verification/docs/plan_vplan.csv REQ-REG-003 rows; verification/env/tb/tb_xreg.sv:5-110`
- Severity: `High`
- Label: `FACT`; owner: verification
- Assessment: plan_vplan.csv marks REQ-REG-003 passing by t_fml_cdc_xreg and t_dev_suspend_lpm_reset. t_fml_cdc_xreg is the simulation testbench tb_xreg.sv (testlist 'sim'), which checks XRG-OVF and XRG-WORD (order, no torn words) but never a tag, and the RTL has no tag compare. SVA-013 does not exist as an assertion on the DUT.
- Verdict: `fix`
- Fix: Mark REQ-REG-003 not verified; add the directed race test of PB-55 and SVA-013 on m_usb2_regs.
- Why: the verification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-045 Crossing table of HDS 7.2 does not match the RTL structures

- Evidence: `HDS 6.4 line 1023, 7.2 lines 1051-1058, 15 CDC row line 5600; rtl/m_usb2_core.sv:654-685; rtl/m_usb2_xreg.sv:150-174`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: (1) CDC-003 and 6.4 name m_usb2_cdc_pulse for interrupt causes; no such module exists, causes cross as set masks of the CDC-002 update FIFO. (2) Three single-bit level crossings are not listed: o_vbus_pwr_en to CLK-PHY (u_sync_pwr), PHY-alive to CLK-BUS (u_sync_alive) and rx_pend to CLK-BUS (u_sync_rx_pend); DEC-012 mentions only the first two. (3) CDC-001 says entries in flight at a soft reset are discarded; the command FIFO and shadows are on the hard resets only, so they are delivered (which keeps shadow and CSR equal). (4) The CDC sign-off row speaks of 'five crossings' while 7.2 lists eight.
- Verdict: `fix`
- Fix: Update 6.4/7.2 (CDC-003 structure, add CDC-009..011 for the three synchronizers, correct the CDC-001 reset handling) and the sign-off row.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-046 Wrapper parameters missing from the HDS 8 parameter table

- Evidence: `HDS 8 lines 1075-1098; rtl/m_usb2_top_utmi_axim.sv:66-94, 106-108`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: All four wrappers expose PARA_USB2_RAM_1P, PIPE_PHY_IN, PIPE_RX, PIPE_CRC, PIPE_MODE, PIPE_AXS and PIPE_XREG (default 0, range 0..1), described only in DEC-003/012/025/029/032. The wrappers state HOST_CHQ_WORDS range '16 to 16384', the HDS '16 or more'. Port names, directions, widths and the other defaults match HDS 6.2 and 8 exactly (RI-88).
- Verdict: `fix`
- Fix: Add the seven options to the section 8 table with their latency effect and align the HOST_CHQ_WORDS range.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-047 Test mode does not bypass the FIFO RAM; i_dft_scan_en is unused

- Evidence: `HDS 6.2 i_dft_test_en row line 832, HDS 16 lines 5606-5612; rtl/m_usb2_core.sv:161-162, 625; rtl/m_usb2_fifo.sv:392-404`
- Severity: `Medium`
- Label: `FACT`; owner: RTL
- Assessment: i_dft_test_en reaches only m_usb2_rst; the RAM wrapper m_vlsit_sfifo_ram_macro has no test input and no bypass, so the RAM output is an X source for ATPG and the logic around it is not observable. i_dft_scan_en is connected to nothing (there is no clock gate, so the clock-gate rule is vacuous, but the port is dead). HDS 14.3 also names a u_dont_touch_sram wrapper that is not in the FIFO path.
- Verdict: `fix`
- Fix: Add a test-mode bypass (write data to read data register) or state in HDS 16 that the memory flow wraps the RAM and remove the bypass claim; document i_dft_scan_en as reserved.
- Why: the RTL change brings the RTL back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-048 PPROT protection is silently disabled when i_slverr_en = 0

- Evidence: `HDS 11.4 line 5283; rtl/csr/m_vlsit_csr_usb2.sv:1472-1480`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: w_apb_slverr includes the PPROT[1] check only through i_slverr_en; with i_protect_en=1 and i_slverr_en=0 a non-secure access completes normally and writes the register. HDS 11.4 only specifies the slverr_en=1 case, so an integrator can believe protection is active.
- Verdict: `fix`
- Fix: State in HDS 11.4 and 14.4 that i_protect_en requires i_slverr_en=1, or block the write (no update, read 0) when protect fails regardless of slverr_en (generator option).
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-049 o_phy_rst_n is released automatically after the bus reset

- Evidence: `HDS 6.2 o_phy_rst_n row line 815, 11.2 S03 line 5222; spec/csr/regs_usb2.json u2_ctrl.phy_rst reset 0x0; rtl/m_usb2_rst.sv:119`
- Severity: `Medium`
- Label: `FACT`; owner: specification
- Assessment: u2_ctrl.phy_rst resets to 0 (released) so o_phy_rst_n rises with the synchronized i_rst_n_bus; the PHY is not kept in reset 'until its supply is stable' as S03 describes, and the S03 write of 0 does nothing. If the board needs the PHY held in reset, the workbook reset value must be 1.
- Verdict: `fix`
- Fix: Choose: workbook reset of phy_rst = 1 (PHY held until software releases it) or change S03 and the 6.2 row to say the PHY leaves reset with the bus reset.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-050 Host CSR banks exist in device-only builds and endpoint banks in host-only builds

- Evidence: `HDS 8 NUM_HC 'Used when ROLE is 1 or 2' line 1083, HDS 5356; rtl/m_usb2_regs.sv:2336-2354`
- Severity: `Medium`
- Label: `FACT`; owner: RTL
- Assessment: PARA_U2_HC_*_COUNT = NUM_HC regardless of ROLE, so CFG-FC-DEV (ROLE 0, NUM_HC default 8) keeps 8 host channel banks of readable rw flops (HDS 5356: 1 288 flops at 8 channels); host-only builds keep NUM_EP+1 endpoint banks in both directions. Readable flops are not removed by synthesis. HDS 11.1 keeps the addresses, not necessarily the storage.
- Verdict: `fix`
- Fix: Derive the bank count as 1 (or make the bank read-as-zero) when the role excludes it, e.g. LPARA_NHC_CSR = (ROLE == 0) ? 1 : NUM_HC, or document that integrators set NUM_HC=1 in device builds.
- Why: the RTL change brings the RTL back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-051 Parameter tests do not cover the requirement

- Evidence: `verification/env/scripts/run_builds.py:22-56; HDS 15.2 TEST-013/TEST-020`
- Severity: `Medium`
- Label: `FACT`; owner: verification
- Assessment: The CHK list of t_dir_param_builds has no case for NUM_EP, NUM_HC, ROLE, AXI_ADDR_W, AXI_ID_W, NUM_DMA_CH upper bound or boolean options (vplan claims 'one illegal value per parameter'); the hierarchy compare cannot see that LPM/split logic is kept (PB-57); the elaborated builds do not include the four named section-8 configurations (two of which are illegal, F-042).
- Verdict: `fix`
- Fix: Add the missing illegal cases, elaborate CFG-FC-DEV/CAM-HOST/DUAL-FULL/MIN by name, and compare synthesis cell counts with LPM_EN/SPLIT_EN 0 versus 1.
- Why: the verification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-052 Rule-check evidence is stale and no CDC/RDC tool evidence exists

- Evidence: `lint/rtl_check_report.md (2026-11-25); cdc/ and rdc/ empty; HDS 15 CDC/RDC row line 5600`
- Severity: `Medium`
- Label: `FACT`; owner: verification
- Assessment: The rule-check report predates the 2026-12-09 RTL changes and does not cover rtl/csr; REQ-CLK-002 and REQ-CLK-003 name 'CDC analysis' but the cdc/ and rdc/ folders are empty (verification/env/scripts/check_cdc_struct.py is a structural script, not a CDC tool run).
- Verdict: `fix`
- Fix: Re-run the rule check and lint on the current RTL including rtl/csr; run a CDC/RDC tool with the 7.2 crossings as the expected structures.
- Why: the verification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-053 TSCALE other than 1 is not reported in a synthesis run

- Evidence: `HDS 4 illegal combinations line 278, REQ-VER-002; rtl/m_usb2_cfgchk.sv:116-120`
- Severity: `Medium`
- Label: `FACT`; owner: RTL
- Assessment: The whole check is inside `ifndef VLSIT_SYNTHESIS, so a netlist with TSCALE=256 elaborates without a message although HDS 4 calls it an illegal combination for a delivered netlist.
- Verdict: `fix`
- Fix: Add, in the synthesis branch, an elaboration $error (or $fatal) for TSCALE != 1 (elaboration system tasks are accepted by DC/Genus/Yosys), or a script check in the synthesis flow.
- Why: the RTL change brings the RTL back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-054 A dropped write leaves the CSR and the CLK-PHY shadow different

- Evidence: `HDS 11.2 line 5240, REQ-REG-002; rtl/m_usb2_regs.sv:1398-1408; rtl/m_usb2_xreg.sv:272-274`
- Severity: `Low`
- Label: `FACT`; owner: specification
- Assessment: When xq_free = 0 the APB write still updates the CSR flops; only the command is dropped. The CSR read-back shows the new value while the engines keep the old one until the next accepted write of that register (which carries the whole word). The HDS says only 'dropped'.
- Verdict: `fix`
- Fix: State that after xq_ovf software must rewrite the registers of the group.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-055 APB sampling phase and error wait states differ from the HDS text

- Evidence: `HDS 6.2 i_apb_pwdata/i_apb_pstrb rows lines 817-822, 11.4 line 5279; rtl/csr/m_vlsit_csr_usb2.sv:1483-1518, 1842`
- Severity: `Low`
- Label: `FACT`; owner: specification
- Assessment: The CSR captures PADDR, PWDATA and PSTRB in the SETUP phase (legal because APB4 keeps them stable) while 6.2 says ACCESS phase; an error response completes with zero wait states while 11.4 says one wait state for every access.
- Verdict: `fix`
- Fix: Align the 6.2 timing column and the 11.4 table.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-056 Static port cross-check entries are tool artefacts

- Evidence: `review/reference/impl_2026-12-17/crosscheck.json; HDS 6.2 line 807`
- Severity: `Low`
- Label: `FACT`; owner: verification
- Assessment: The 511 'extra_in_rtl' ports are ports of the internal generated CSR m_vlsit_csr_usb2 (APB, i_hw_wdata_*, i_hw_we_*, o_u2_*); this module is not a wrapper and its ports are not part of the HDS 6.2 top port list. The file also has spec_ports = 0 and 19 'parameter_missing_in_rtl' because the parser read neither the 6.2 table nor the wrapper headers. A manual comparison of the four wrappers against 6.2 found no name, direction or width mismatch and all section-8 defaults equal (RI-88).
- Verdict: `none`
- Why: Fix the cross-check parser (backtick port names, wrapper tops only) before reusing it.

### F-057 REQ-VER-001 and REQ-VER-003 have no executed evidence

- Evidence: `HDS 15.2 TEST-022 and TEST-037; verification/docs/plan_vplan.csv REQ-VER-001/REQ-VER-003`
- Severity: `Medium`
- Label: `FACT`; owner: verification
- Assessment: Both are 'implemented' by t_rev_process only; no FPGA interoperability run (CDC-ACM, mass storage, UVC) and no compliance pre-check list result are in the repository.
- Verdict: `fix`
- Fix: Record the review of the checker/BFM set and plan the FPGA interoperability runs before sign-off.
- Why: the verification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-058 A blanket 5 ns max delay between CLK_PHY and CLK_BUS times every crossing, so STA cannot reveal an unsynchronised path

- Evidence: `sdc/usb2_clocks.sdc line 15-16; HDS section 17.1.3`
- Severity: `High`
- Label: `FACT`; owner: SDC/timing
- Assessment: Lines 15-16 apply set_max_delay -datapath_only 5.000 to all paths in both directions between the asynchronous clocks. Combined with the absence of a CDC run, a raw multi-bit level crossing would pass STA silently.
- Verdict: `fix`
- Fix: Replace the clock-to-clock blanket with set_clock_groups -asynchronous plus explicit set_max_delay/set_bus_skew only on the listed synchroniser and Gray-pointer paths of section 7.2, and run a structural CDC tool.
- Why: the SDC/timing change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-059 o_utmi_suspend_n is the OR of a CLK-PHY and a CLK-BUS register but is constrained only against CLK_PHY

- Evidence: `sdc/usb2_io.sdc line 16-20; rtl/m_usb2_phyif_utmi.sv:156; HDS section 17.1.3`
- Severity: `Medium`
- Label: `INFERENCE`; owner: SDC/timing
- Assessment: After DEC-049 the CLK-BUS wake register of m_usb2_utmilp reaches the pin through a combinational OR. The SDC has no exception for this path, so STA reports a false violation or, worse, the integrator waives the pin wholesale. The OR of two asynchronous registers can also produce a short low pulse if one input falls while the other rises.
- Verdict: `fix`
- Fix: Add set_false_path (or a max delay that reflects the PHY's asynchronous SuspendM input) from the utmilp wake register to o_utmi_suspend_n and state in section 17.1.3 why a glitch cannot occur (the engine request only falls after reg_sq, when the wake request is low).
- Why: the SDC/timing change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-060 Lint, SDC and synthesis evidence of the project predates the RTL of 2026-12-17 and is STALE

- Evidence: `lint/rtl_check_report.md line 1; syn/area_configs.txt line 1; sdc/usb2_clocks.sdc line 1; git log of rtl/ (2026-12-09)`
- Severity: `High`
- Label: `FACT`; owner: synthesis environment
- Assessment: Rule check 2026-11-25, SDC 2026-11-21/26, synthesis 2026-12-02; the RTL changed on 2026-12-09 (DEC-050 to DEC-054). None of these results proves anything about the current RTL. Status 2026-12-22: the RTL changed again on 2026-12-17; lint (2026-11-25) and SDC/synthesis (2026-11-26) are older. T1 and T5 of this review give a fresh Verilator lint and a DMA flip-flop count, but they do not replace the project rule check, a mapped synthesis or an STA.
- Verdict: `fix`
- Fix: Rerun the rule check, lint (Verilator --lint-only and a commercial lint), Yosys synthesis of the five configurations and an STA with the SDC on the current RTL.
- Why: the synthesis environment change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-061 No structural CDC or RDC run exists for any version of the RTL

- Evidence: `cdc/.gitkeep; rdc/.gitkeep; HDS section 15.4`
- Severity: `High`
- Label: `FACT`; owner: verification
- Assessment: The only crossing check is the in-house check_cdc_struct.py (FND-017 fixed its parser). With two asynchronous clocks, a stoppable CLK-PHY, a soft reset that crosses domains (DEC-053) and an always-on wake path (DEC-049), a CDC/RDC sign-off is required before integration.
- Verdict: `fix`
- Fix: Run a CDC and RDC tool (Spyglass, Questa CDC or VC CDC) on the four tops with the SDC; review with the vlsit-cdc-review and vlsit-rdc-review skills.
- Why: the verification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-062 Verification is on INTEGRITY HOLD and the full regression, coverage and mutation were not rerun on the final RTL

- Evidence: `verification/docs/verification_report.md line 11; verification/docs/bugs.md STATUS-2026-12-09`
- Severity: `High`
- Label: `FACT`; owner: verification
- Assessment: The report summary declares INTEGRITY HOLD; 75 of 224 runs of the last full regression did not run (disk), the coverage figures belong to older RTL, and seven new tests (t_dma_idle, t_dma_abort, t_host_chdis, t_host_chq, t_axs_coreoff, t_swrst, t_ulpi_swrst) are absent from the vplan and the report. No human has reviewed BUG-054 to BUG-064. Status 2026-12-22: the nightly tier passed on the final RTL (bugs.md STATUS-2026-12-17: 174 PASS and 16 reruns PASS); the full tier, coverage, mutation and the report were not redone and the report still says INTEGRITY HOLD.
- Verdict: `fix`
- Fix: Free disk, rerun the full regression, coverage merge and mutation on the current RTL, regenerate the vplan and the report, and have a human review the BUG-054..064 fixes.
- Why: the verification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-063 The five formal items of 2026-12-16 are fixed in the RTL, but the properties were not re-run on the fixed RTL

- Evidence: `verification/docs/bugs.md STATUS-2026-12-17; review/2026-12-17_formal_fail_change_plan.md section 1`
- Severity: `Medium`
- Label: `FACT`; owner: RTL
- Assessment: Status 2026-12-22: items 1 to 5 of the formal report were fixed by BUG-065 to BUG-068 and DEC-055 to DEC-059 (commit 7a65483); the review found the fixes correct (RI-96 to RI-100) and each has a fail-before/pass-after simulation test (TEST-047 to TEST-050). bugs.md STATUS-2026-12-17 states that the formal re-runs (q3aformal, target dma with and without the role-stability assumption) were not done, so the closure of the properties is not shown.
- Verdict: `fix`
- Fix: Re-run the 2026-12-16 formal properties on HEAD and attach the results to bugs.md.
- Why: the RTL change brings the RTL back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-064 An IN endpoint armed with mps 0 still answers IN with a zero-length DATA0 after the DMA reports dma_err

- Evidence: `HDS DEC-056 (section 21), ERR-018 (section 12); rtl/m_usb2_dev.sv:474-499`
- Severity: `Low`
- Label: `FACT`; owner: specification
- Assessment: DEC-056 records that the USB engine was not changed: an IN endpoint with mps 0 answers an IN token with a zero-length DATA0 while the DMA ends the job with dma_err (ERR-018). A host takes a zero-length packet as the end of the transfer, so the transfer completes on the host side with no data while the device reports an error; data loss is silent for the host. The decision accepts this and asks software to disable the endpoint.
- Verdict: `fix`
- Fix: Either NAK (or STALL) an IN token on an enabled endpoint whose mps is 0 and xsize is not 0, or keep the decision and add the rule to S13 that mps is written before ep_en.
- Why: the specification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

### F-065 The project testbench does not elaborate on Verilator 5.055 (USEBEFOREDECL of line_no)

- Evidence: `verification/env/tb/tb_usb2_utmi_axim.sv:103`
- Severity: `Low`
- Label: `FACT`; owner: verification
- Assessment: Verilator 5.055 (OSS CAD Suite 2026-12-20) stops with %Error-USEBEFOREDECL at tb_usb2_utmi_axim.sv:103: line_no is used before its declaration (IEEE 1800-2023 6.5). The project records Verilator 5.053. The review built the harness with -Wno-USEBEFOREDECL. Any regression on a current tool will fail to build.
- Verdict: `fix`
- Fix: Move the declaration of line_no above its first use (or forward-declare it) in every testbench that uses it.
- Why: the verification change brings the artefact back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.

## 5. Actions

| Action | Owner | Blocks sign-off |
|---|---|---|
| P0 Engineer decision on the 124 Pending register rows, starting with the six Blockers (PB-02, PB-03, PB-22, PB-34, PB-36, PB-41) (findings register) | design owner | yes |
| P0 Fix the six Blocker potential bugs and add standard-timed PHY, hub and device models so that each is caught by a test before the fix (PB-02, PB-03, PB-22, PB-34, PB-36, PB-41) | RTL + verification | yes |
| P0 Rerun the full regression, coverage and mutation on HEAD and lift the INTEGRITY HOLD; re-run the 2026-12-16 formal properties (target dma with and without the role assumption) (F-062, F-063) | verification | yes |
| P1 Fix the DMA bugs confirmed on HEAD: credit leak on a scatter-gather window violation (PB-47, one-line fix), errored descriptor used (PB-48), unaligned addresses not rejected (PB-51) (PB-47, PB-48, PB-51) | RTL | yes |
| P1 Fix the Major FIFO-integrity, AXI slave and ULPI bugs (PB-08, PB-13, PB-14, PB-49, PB-50, PB-39, PB-40) (PB-08 .. PB-50) | RTL | yes |
| P1 Fix the Major host split, flow-control and scheduling bugs (PB-20, PB-21, PB-23 .. PB-28) and the device protocol bugs (PB-09 .. PB-12) (PB-09 .. PB-28) | RTL | yes |
| P1 Run CDC and RDC tools and an STA; rewrite the clock-to-clock exceptions of the SDC (F-058, F-061) | verification + SDC/timing | yes |
| P1 Decide what a zero-length transmit descriptor reports (PB-59) and whether an IN endpoint with mps 0 may answer (F-064) (PB-59, F-064) | specification + RTL | yes |
| P2 Rerun lint, the rule check and synthesis on HEAD; refresh area figures; make the testbench build on the current Verilator (F-060, F-065) | synthesis environment + verification | no |
| P2 Bring the HDS FSM sections, decisions and CSR texts in line with the RTL (F-001, F-033, F-034, F-017) | specification | no |
| P2 Complete m_usb2_cfgchk and gate LPM/split/role logic by parameter (PB-56, PB-57, F-042) | RTL | no |

### Approved tests T1-T5 (R-024), run 2026-12-22

- T1 lint (Verilator 5.055 rev v5.054-666, --lint-only -Wall, Windows OSS CAD Suite 2026-12-20): the four wrapper tops elaborate with no error; 413 (utmi_axim), 407 (utmi_axis), 438 (ulpi_axim) and 432 (ulpi_axis) warnings, mostly SELRANGE, UNUSEDSIGNAL, PINCONNECTEMPTY, WIDTHTRUNC/EXPAND; 12 BLKSEQ are in the shared 000_Common synchronizer cells. Run again on utmi_axim with m_usb2_dma.sv and m_usb2_lnkrx.sv from b4e14d2: 413 warnings with the same messages in both files, so BUG-065..068 add no lint warning. Logs: C:/AIUsage/sessions/2026-12-22_usb20-impl-review/output/t1/.
- Harness for T2-T4: the project testbench tb_usb2_utmi_axim, build dev_utmi8_axim of env/env/builds.json (ROLE 0, 4 endpoints, UTMI+ 8 bit, FIFO 1024, SG_EN 1, LPM_EN 1, TSCALE 256), C++ generated by Verilator 5.055 with -Wno-USEBEFOREDECL (F-065) and compiled by g++ 13.3 in WSL Ubuntu 24.04, from a copy of the repository at 94dbf4b in the session folder (the project was not modified). Sanity run: the project test t_dma_win_row seed 1 passes (31 checks).
- T2 (candidate PB refuted; PB-51 confirmed): window 0x6000..0x610D, IN buffer 0x610A of 4 bytes. The DMA accepts it (0x610A + 4 = 0x610E = wlim + 1), reads one beat at ARADDR 0x610A and sends the right bytes; a_axim_win does not fire and dma_err stays 0, so no byte outside the window is addressed. The harness protocol check fails with "a_axim: read address not aligned": the DMA drives an unaligned address, which REQ-IF-006 forbids and PB-51 predicted.
- T3 / T3b (PB-47 masked): a scatter-gather IN descriptor whose buffer 0xF000 is outside the window gives dma_err and an err write-back (epi_dma 0x8000 to 0x8008); a valid list armed next on the same endpoint is sent, with (T3) or without (T3b) ep_dis in between. The endpoint region had 64 rows, so one leak of 16 rows left enough credit.
- T3c (PB-47 CONFIRMED on HEAD): the same with the endpoint region set to one packet (16 words, the legal minimum) and no ep_dis: after the violation the valid list is never fetched (epi_dma stays 0x8040) and the IN token gets NAK instead of 64 bytes of DATA0 ("expected data PID 3 with 64 bytes, got 1 byte(s), first 5a").
- T4 (PB-59 CONFIRMED): a scatter-gather IN list whose first descriptor has len 0: irq_raw has no dma_err, epi_int is 0, epi_dma stays 0x8000, epi_xfr keeps xsize 64 and pkt_cnt 1, sts shows the DMA idle, and IN is answered NAK; afterwards epi_int shows only the NAK flag. Software sees no end of the transfer.
- T5 (Yosys 0.72, synth -noabc -flatten, generic cells, no library: proxy): m_usb2_dma with SG_EN 1. 32-bit AXI: 1190 flip-flops and 17 399 cells at b4e14d2, 1214 and 17 848 at HEAD; 64-bit AXI: 1144 / 17 042 and 1168 / 17 467. The +24 flip-flops are reg_aw_cfg and reg_ar_cfg (BUG-067).

## 6. Limits

- Incremental review: the 95 items of 2026-12-17 were re-checked at HEAD by file identity (git diff b4e14d2..94dbf4b) and, for m_usb2_dma.sv and m_usb2_lnkrx.sv, by re-reading the cited code; they were not re-analysed from scratch. A full fresh review was offered and not chosen.
- The tests used the project harness under Verilator 5.055 with USEBEFOREDECL waived; the project records Verilator 5.053. No waveform was captured.
- The generated CSR block (5 601 lines) was not re-read; it did not change.
- ULPI response timing (REQ-IF-004), RTL rule compliance (REQ-RTL-001) and the verification environment (REQ-VER-001) still cannot be decided from the code alone.
- Market position was not re-researched; the 2026-11-22 specification review is the source.
- Timing closure, CDC, RDC and power on HEAD were not assessed: no current STA, CDC, RDC or power run exists.

**Gate (R-027).** `vlsit_review_gate.py metrics` on gate_findings.json (2026-12-22): `RESULT: FAIL` - 6 unwaived Critical (PB-02, PB-03, PB-22, PB-34, PB-36, PB-41); High 48, Medium 60, Low 10; waivers 2 of 10; closure 98 %; every finding carries a verdict; 124 rows wait for the engineer decision (Pending). The FAIL stands until the design owner fixes or waives the six items; it is unchanged from 2026-12-17. Deep analysis (R-029): the 95 carried-over items were traced on 2026-12-17 by their group reviewer and re-checked at HEAD by file identity; the 6 new items, PB-59, F-064 and F-065 were traced in full. 124 findings fall into 43 root-cause groups (grouped.json), none with more than twelve members.

**Audit (R-028).** Deterministic 10 % sample (`vlsit_review_gate.py sample`), judged by the reviewer against the HEAD RTL and the 2026-12-22 tests: 13 sampled, false-positive rate 0 % (0 fp), 2 partial, 7 false negative(s) noted.

| # | ID | Verdict | Evidence and note |
|---|---|---|---|
| 1 | PB-49 | tp | rtl/m_usb2_axs.sv:465-470 (every good AR in R_IDLE reloads reg_r_left &lt;= w_head_rows, rq_left = min(ARLEN+1, rows)); axs.sv:444-447 (R_POP -> R_IDLE when reg_r_left != 0, no pop); axs.sv:498-500 and 602-603 (OP_POP and evq_rd advance only when reg_r_left == 0); rtl/m_usb2_fifo.sv:681-683 (reg_rd_ |
| 2 | F-050 | tp | rtl/m_usb2_regs.sv:2347-2353 (PARA_U2_HC_*_COUNT = PARA_USB2_NHC) and 2337-2346 (EP counts = NEP1); rtl/m_usb2_core.sv:125,699 (NHC = PARA_USB2_NUM_HC, NEP1 = NUM_EP+1, no ROLE term); HDS line 1084 (NUM_HC 'Used when ROLE is 1 or 2') Core is right. Locator details are off: the NUM_HC row is HDS line |
| 3 | F-009 | tp | rtl/m_usb2_dev.sv:299-302 (reg_o_iso -> w_pid_ok = 1); dev.sv:576-580 (iso OUT event only on error/not-accepted, no sequence or mult check); HDS line 193 REQ-FUNC-009; HDS line 5850 DEC-017 (IN only) No OUT high-bandwidth PID sequence (MDATA/DATAx) checking or missing-transaction detection exists; t |
| 4 | F-003 | partial | verification/env/tb/tb_usb2_utmi_axim.sv:298 (TXReady 1 or random every CLK, no FS/LS byte pacing); verification/tests/usb20/usb2lib.py:204-205 (dev_gap = (1,24) for 8-bit, (1,12) for 16-bit); verification/tests/usb20/gen_fi_bus_errors.py:121,129 (ACK at 70 and at 112 CLK); verification/tests/usb20/ |
| 5 | F-049 | tp | rtl/m_usb2_rst.sv:119 (o_phy_rst_n = ~i_phy_hold & o_rst_n_bus); rtl/m_usb2_regs.sv:2331 (o_phy_hold = ctrl.phy_rst); spec/csr/regs_usb2.json u2_ctrl.phy_rst reset 0x0; HDS line 5222 S03 Correct. Locator: the o_phy_rst_n port row is HDS line 817, not 815 (815 is i_rst_n_phy). Same row also states 'c |
| 6 | PB-13 | tp | rtl/m_usb2_fifo.sv:447-458 (full-row write guarded by free-row test); fifo.sv:465-475 (partial-row flush guarded only by ~reg_rx_ovf & ~reg_wrow_v); rtl/m_usb2_dev.sv:304,408-411 (bytes beyond mps are still forwarded to the FIFO; babble only judged at i_dat_end) Confirmed: with exactly mps rows free |
| 7 | PB-11 | partial | rtl/m_usb2_spd.sv:375-380 (DV_FS has no reg_l1_go term) vs 400-406 (DV_HS has it); spd.sv:562-567 (reg_l1_go set in FS too); spd.sv:684-688 (reg_l1 &lt;= 1 on i_lpm_vld at any speed); spd.sv:998 (o_l1_state = reg_l1 & o_suspended) Core right: an FS device ACKs LPM but does not enter L1 within 10 us. |
| 8 | F-010 | tp | HDS line 213 REQ-FUNC-029, line 2327 OP-016, line 5124 (10.4 double-buffering bullet), line 5873 DEC-040; spec/csr/regs_usb2.json epi_ctl/epo_ctl/hc_cfg dbuf and buf_cur descriptions; rtl/m_usb2_dev.sv:690,733 (buf_cur toggles on every commit, no dbuf qualifier); rtl/m_usb2_regs.sv:973,1004,1064 (db |
| 9 | PB-44 | tp | rtl/m_usb2_spd.sv:776-799 (stream valid/active decoded from current state); spd.sv:845-849, 876-880 vs 818-822 and HP_EN rows (OpMode 10b only in DV_RWAKE/HP_RESM, 00b in DV_RESM/HP_EN); spd.sv:947-949 (PIPE_MODE=0: mode pins combinational); spd.sv:1018-1020; rtl/m_usb2_phyif_utmi.sv:148,153 (TXVali |
| 10 | PB-53 | tp | rtl/m_usb2_axs.sv:325 (w_w_hold only while reg_fl_wait & rows==0); axs.sv:370-381 (reg_w_err set at AW or by i_soft_busy only, not by core_en fall); axs.sv:497-500 (w_w_want has no core_en term); axs.sv:546-552 (w_f_want not blocked when rows==0, w_fl_req on core_off); axs.sv:590-595 (fl_wait cleare |
| 11 | F-019 | tp | rtl/m_usb2_spd.sv:808-912 (w_xcvr_sel never 2'b11; HP_EN uses 00/10/01 by reg_speed); rtl/m_usb2_host.sv:705-706 (channel speed only feeds the split S bit); no PRE PID anywhere in rtl/*.sv; HDS line 201 REQ-FUNC-017, line 975 PHY row Confirmed missing. Major is defensible as an unmet 'shall'; the st |
| 12 | PB-07 | tp | rtl/m_usb2_lnktx.sv:121-131 (abort only at reg_starve == 15); lnktx.sv:217-219 (w_step needs i_src_vld in PAY); lnktx.sv:379 (4'b0001: reg_o_valid &lt;= 00 when accepted and nothing emitted -> TXValid falls mid-packet); lnktx.sv:396 (o_starve); rtl/m_usb2_core.sv:1245 (w_dev_evt_udf = 0 in builds wi |
| 13 | PB-18 | tp | rtl/m_usb2_dev.sv:262 (w_tk_setup with no type check); dev.sv:468 (reg_o_accept &lt;= (w_tk_setup / (act & ~nak & ~stall)) & space: SETUP ignores act, stall, ep_en); dev.sv:679-682 (toggle reset only for EP0); HDS line 2313 OP-002 (requires ep_en = 1) Confirmed. Beyond USB 8.5.3 it also contradicts  |
| fn | near PB-11 | fn | reg_l1 (rtl/m_usb2_spd.sv:684-688) is set by any LPM ACK and cleared only on RESM->HS/FS (707, 717). At FS, if the host resumes from L1 before the 3 ms idle timer (K then EOP in DV_FS, no state change), reg_l1 stays 1 and a later genuine L2 suspend reports o_l1_state = 1 (line 998); no resume event  |
| fn | near PB-53 | fn | After core_en returns, reg_credit equals the full region size (axs.sv:638-640) while the late-committed rows are still queued, so the window request (credit-driven) can admit writes beyond the real free space of the transmit queue: possible overwrite of the stale packet, not only a 'credit/queue mis |
| fn | near PB-44 | fn | Same same-cycle OpMode/TXValid change at the end of the host chirp: HP_CHIRP -> HP_RSTW (spd.sv:471-473) drops OpMode 10b to 00b in the cycle TXValid falls (stream decode 789-793). |
| fn | near PB-18 | fn | SETUP is exempt from the babble check (dev.sv:304 ~reg_is_setup) and from any length check, so a SETUP data stage of any length (up to the free rows) on any endpoint is stored and ACKed; DEC-047 only justifies the exemption for the 8-byte EP0 case. |
| fn | near F-010 | fn | TEST-023 (HDS 5541), SVA-011 (HDS 5584) and FEAT-017 (HDS 114) still require two non-overlapping alternating buffers, contradicting DEC-040. |
| fn | near F-049 | fn | HDS line 817 says o_phy_rst_n 'changes only on rising i_clk_bus', but rst.sv:119 ANDs the asynchronously asserted o_rst_n_bus and, in DFT mode (rst.sv:117), follows i_rst_n_bus directly. |
| fn | near F-003 | fn | Coverage bins cg_tmo.early_edge (gen_dev_edge.py:106) and cg_tmo.late_edge (gen_fi_bus_errors.py:134) are hit by stimulus at 1 and 112 CLK, far from the 92/102-cycle window edges, so the bins overstate edge coverage. |
