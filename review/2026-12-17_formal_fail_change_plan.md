# Change plan: formal property failures of 2026-12-16

| Item | Value |
|---|---|
| Date | 2026-12-17 |
| Input | `review/reference/2026-12-16_formal_fail_report.zip` (`USB2_formal_fail_report.md`, 11 bundles) |
| RTL checked | `rtl/` at HEAD `b4e14d2`. The `m_usb2_lnkrx.sv` and `m_usb2_dma.sv` copies in the bundles are identical to `rtl/` apart from CRLF line endings, so every counterexample still applies. Since `38a6724` (the commit in the report), only `spec/VLSIT_USB20_CONTROLLER_HDS.md` changed (24 lines); every line the report cites was re-read at HEAD. |
| Not done | The witnesses were not replayed (no q3aformal here, and the bundles' `open.sh` scripts were not run). Each root cause was re-traced by reading the RTL. |
| Status | **Proposal.** Nothing changes until the user approves it. The RTL changes of items 3 and 4 wait for the spec decisions D2 to D4 (section 2). |

## 1. Verdict on the report

The five items are correct. Each root cause matches the current RTL:

| Item | Properties | Confirmed at | Class | New bug ID |
|---|---|---|---|---|
| 1 | PRP-RX-ILL-01 | `m_usb2_lnkrx.sv:212-215`: `w_v0`, `w_v1` and `w_first` do not use `w_in_active`; `reg_got_pid` (`:236-242`) is cleared only by `w_eop` = falling RXActive. A stray byte therefore sets `reg_got_pid` and the real packet's PID is taken as payload. | RTL bug | BUG-065 |
| 2 | PRP-DMA-04, DMA-06, SG-02 (sby) | `m_usb2_dma.sv:988-991`: `w_t_len_calc` = 0 when `w_t_cap` = 0 and `reg_t_rem` ≠ 0. The T_CRED casez (`:1033-1041`) only exits for `reg_t_rem == 0`, and the credit test `>= 0` is always true, so the FSM enters T_AR with `reg_t_left` = 0. `:1005` then gives `ARLEN` = 0 − 1 = 0xFF. The window check (`:492-494`) lets a zero-length packet starting at `wlim`+1 through. | RTL bug | BUG-066 |
| 3 | PRP-DMA-10, DMA-13 | `:410`, `:517-521`, `:1005-1009`: `w_burst`, `AxCACHE` and `AxPROT` come straight from `i_dma_cfg`. The spec contradicts itself: HDS line 5250 says `u2_ctrl` (including `dma_en`) changes only while `core_en` = 0, but `gen_csr.py:65` says clearing `dma_en` pauses the DMA, and `gen_csr.py:267` / HDS 5257 say `dma_cfg` is "written before dma_en". | Spec conflict; RTL hardening proposed | BUG-067 |
| 4 | PRP-SG-03, SG-02 (q3a, legal mps) | `:487-494`: the window end is computed in bytes, but the burst covers whole rows (`:415`, `:991`). On the read side, up to 3 bytes (7 on 64-bit AXI) above `wlim` are really read, even with a legal configuration (`xsize` = 13). | Spec decision; RTL change proposed | BUG-068 |
| 5 | PRP-DMA-03, DMA-05, DMA-07 | `:416`: `i_hc_dma[w_r_tag_head[3:0]]` is chosen by the role at drain time, with no tag range check. The event queue is cleared only by `i_soft_act` (`:711-714`). The stimulus breaks HDS line 788 ("a role change happens only after session end"). | Formal environment gap; spec update; optional RTL hardening | none (spec item) |

Two extra observations from re-tracing the RTL:

- **O-1 (item 2, INFERENCE).** In scatter-gather mode, `w_t_cap` = `reg_t_dlen`, and `reg_t_dlen` is loaded from the descriptor length (`:1135`). A descriptor of length 0, or `mps` = 0 with SG, would reach the same `nb` = 0 path. The fix must say what a zero-length descriptor means: either a legal ZLP that completes with no AXI read, or a configuration error. The fix below treats it as a ZLP-like empty packet (no read, no error) unless the spec owner decides otherwise. Confirm with a formal cover on `w_sg & reg_t_dv & (reg_t_dlen == 0)` in T_CRED.
- **O-2 (item 1).** The fix gates the receive link with RXActive. This is safe on ULPI: `m_usb2_phyif_ulpi.sv:224` already builds `w_rx_byte` with `reg_rx_active`, and the RX CMD, data byte and `dir` fall conditions are mutually exclusive (`:222-225`), so `o_rx_valid` is never 1 while `o_rx_active` is 0. On UTMI+ the gate only changes behaviour for a non-compliant PHY. With `PARA_USB2_PIPE_RX` = 1, `w_in_valid` and `w_in_active` go through the same pipeline register (`:206-207`), so the gate stays aligned.

## 2. Decisions needed (spec owner)

Each line gives the reviewer's recommendation. The questions are the report's Q1 to Q5 and S1.

| ID | Question | Recommendation | Why |
|---|---|---|---|
| D1 (Q1) | Which counter records a byte with RXValid and no RXActive? | Pulse the existing `o_err_pid` once for each stray byte. No new CSR. | HDS §6.3 already says "count PID or bit-stuff error", and `o_err_pid` already feeds the PID error path. |
| D2 (Q2) | May `dma_en` be cleared while `core_en` = 1? | **Yes** (pause at a packet boundary). Remove `dma_en` from the "changed only while `core_en` is 0" rule at HDS line 5250. | The workbook, the DMA RTL and tests `t_dma_idle` / `t_dma_abort` already use `dma_en` as a pause. |
| D3 (Q3) | When may `u2_dma_cfg` be written? | **Option (b)**: at any time. The new value takes effect at the next burst, and the RTL holds AxLEN, AxCACHE and AxPROT stable while AxVALID is 1 and AxREADY is 0. | An AXI master must not rely on software timing to meet the protocol. The cost is about 2 × 12 flops. |
| D4 (Q4/Q5) | Does "access" mean the AXI address range, and must `wlim`+1 be row-aligned? | "Access" means the **AXI address range of every burst**. Use **option (b)**: keep any byte value and check the window with the row-rounded end on both sides. | The read side really fetches bytes outside the window. A firewall or MPU checks address ranges, not strobes. Option (a), an alignment rule only, leaves a silent over-read whenever software ignores the rule. |
| D5 (S1) | What happens to queued receive packets on a role change? | Spec: add to OP-015 and the programming sequence (S13/S15) that the receive DMA must be empty (`u2_sts.rx_idle` = 1) or `u2_ctrl.swrst` must be issued before the role changes. **Also** add the cheap RTL hardening H5 (section 3). | The spec rule closes the formal item. H5 turns an out-of-range array read into a reported error instead of an undefined address. |

## 3. RTL changes

None of these is applied yet. Each one is small and local.

### BUG-065: `m_usb2_lnkrx`, qualify receive bytes with RXActive (item 1)

```systemverilog
// m_usb2_lnkrx.sv:212-214
assign w_v0    = w_in_valid[0] & w_in_active;
assign w_v1    = w_in_valid[1] & w_in_valid[0] & w_in_active & (PARA_USB2_UTMI_W == LPARA_W16);
assign w_first = w_v0 & ~reg_got_pid;
// new: a byte outside a packet (D1)
assign w_stray = (|w_in_valid) & ~w_in_active;
```

Add `w_stray` to the `reg_err_pid` set term (`:471`). With `PARA_USB2_PIPE_CRC` = 1, pipeline it with `reg_s_*` so the pulse keeps the same latency as the other errors. **Why it works:** a byte can now start a packet or add payload only inside RXActive, which is the HDS §6.3 rule. `reg_got_pid` can no longer be set outside a packet, so the PID of the next real packet is decoded correctly.

### BUG-066: `m_usb2_dma`, zero-length packet on the transmit fill (item 2)

1. New term `w_t_zlen = (reg_t_rem != 19'd0) & (w_t_len_calc == 12'd0) & ~(w_sg & ~reg_t_dv);`
2. In the T_CRED casez (`:1033`), give `w_t_zlen` priority just below `w_t_win_hit`:
   - buffer mode (`mps` = 0): handle it like `w_t_win_hit`. Go to T_IDLE, set `reg_t_werr` and `reg_t_rem` = 0, and raise `reg_win_err` so that `dma_err` is set (`:1247`). Rename `reg_win_err` to `reg_cfg_err`, or OR the new term into `reg_dma_err` (`:1249`).
   - SG with a zero-length descriptor (O-1): go to T_WBA and write the descriptor back with no AXI read, unless D-spec says it is an error.
3. Window hardening (report 4.8 step 2): `w_t_win_bad` and `w_r_win_bad` also reject `start > i_win_lim`.
4. Safety net (report 4.8 step 3): clamp `w_t_nb_calc` and `w_r_nb_calc` to at least 1 before the `- 8'd1`, and add an RTL assertion `ARVALID |-> w_t_nb_calc != 0` (`AWVALID` likewise) under `ifdef` for simulation and formal.

**Why it works:** no path reaches T_AR with 0 rows, so `ARLEN` can no longer wrap to 0xFF. The credit reserved always matches the beats read, and a buffer that starts outside the window is rejected even when its length is 0.

### BUG-067: `m_usb2_dma`, stable AXI address attributes (item 3, after D3 = b)

```systemverilog
// one snapshot per address channel, updated only when no address is waiting
always_ff @(posedge i_clk_bus or negedge i_rst_n_bus)
  if (!i_rst_n_bus) begin reg_aw_cfg <= 12'h010; reg_ar_cfg <= 12'h010; end
  else begin
    if (!(o_axim_awvalid & ~i_axim_awready)) reg_aw_cfg <= i_dma_cfg[11:0];
    if (!(o_axim_arvalid & ~i_axim_arready)) reg_ar_cfg <= i_dma_cfg[11:0];
  end
```

Compute the write-side `w_burst` (`w_r_nb_calc`, `:429`) from `reg_aw_cfg[4:0]` and the read-side one (`w_t_nb_calc`, `:995`) from `reg_ar_cfg[4:0]`. Drive `AxCACHE` and `AxPROT` from the snapshots as well. Check that `reg_r_left`, `reg_t_left`, `reg_r_addr` and `reg_t_addr` do not change in R_AW and T_AR before the handshake. The report says the beat counter is reloaded in R_AW, so confirm it is reloaded from stable inputs. The descriptor-read (`LPARA_DESC_ARL`) and write-back paths use constants and need no snapshot. **Why it works:** a CSR write while an address waits for READY no longer reaches the AXI port, and the new value applies from the next address phase.

### BUG-068: `m_usb2_dma`, row-rounded window end (item 4, after D4 = b)

```systemverilog
// :488 and :493: end of the AXI range, not of the packet bytes
assign w_r_win_end = {1'b0, w_r_base64[31:0]} + (w_sg ? 33'd8 : {16'd0, w_r_rows_head} << LPARA_BSH);
assign w_t_win_end = {1'b0, w_t_win_start} + ((w_sg & ~reg_t_dv) ? 33'd8 : {16'd0, w_t_rows_calc} << LPARA_BSH);
```

Keep the widths at 33 bits; the shifted rows fit in 15 bits. The descriptor window check (`:491`, `w_d_win_end`) already uses 8 bytes, which is two rows on 32-bit and one on 64-bit AXI, so it needs no change. **Why it works:** the check now covers exactly the bytes the AXI burst addresses, so no read or write range crosses `wlim`. A packet whose last row crosses `wlim` is stopped before any AXI access with `dma_err`, as REQ-IF-014 requires.

### H5: tag range check on drain (item 5, optional hardening)

In R_IDLE (`:548-551`), treat `i_role_host & (w_r_tag_head >= PARA_USB2_NHC)` (and `~i_role_host & (w_r_tag_head >= PARA_USB2_NEP1)`) like `w_r_win_bad`: drop the packet, raise `dma_err`, and never index `i_hc_dma` out of range. It costs one comparator.

## 4. Specification and workbook changes

| Change | File | Item |
|---|---|---|
| §6.3 line 940: name the counter (D1) | HDS | 1 |
| Line 5250: remove `dma_en` from the `core_en`-only rule (D2) | HDS | 3 |
| Line 5257 and `gen_csr.py:267-271`: `u2_dma_cfg` may be written at any time; it takes effect at the next burst (D3) | HDS, `gen_csr.py` → regenerate CSR workbook and `CSR_GENERATED.md` | 3 |
| REQ-IF-014 (line 244) and `gen_csr.py:445-447`: "access" means the address range of each AXI burst, which is checked with whole beats (D4) | HDS, `gen_csr.py` | 4 |
| `mps` of `u2_epi_ctl` / `u2_hc_ctrl` (`gen_csr.py:345, 398`): `mps` = 0 on an armed endpoint with `xsize` > 0 ends the job with `dma_err` | `gen_csr.py` | 2 |
| OP-015 (line 2326), S13/S15, line 788: empty the receive DMA (`rx_idle` = 1) or issue `swrst` before a role change; H5 behaviour (D5) | HDS | 5 |
| New decisions DEC-055 to DEC-059 (one per item) | HDS decision table | all |
| BUG-065 to BUG-068 entries | `verification/docs/bugs.md` | 1 to 4 |

## 5. Verification

| Step | What | Expected |
|---|---|---|
| V1 | Re-run PRP-RX-ILL-01, extended to all PIDs and to `PARA_USB2_UTMI_W` = 16 and `PIPE_RX` = 1 | PROVEN; cover PRP-RX-ILL-02 unreachable |
| V2 | Re-run PRP-DMA-04, DMA-06 and SG-02 (q3a at depth ≥ 14, and sby), with no new assumption | PROVEN, or BMC to the required depth |
| V3 | Re-run PRP-DMA-10 and DMA-13 with ASM-02 relaxed (`dma_cfg` free) | PROVEN; add AxCACHE/AxPROT `$stable` properties |
| V4 | Re-run PRP-SG-03 and SG-02-legal-mps with no alignment assumption on `wlim` | PROVEN |
| V5 | Target `dma`: add the assumption "role stable while `rx_idle` = 0" (D5) and re-run DMA-03, DMA-05 and DMA-07. Separately, run without it to prove H5. | PROVEN in both runs if H5 is taken |
| V6 | New directed simulation tests: `t_rx_stray` (stray byte before a DATA0; the packet is received and `err_pid` counts), `t_dma_mps0` (armed IN with `mps` = 0 gives `dma_err` and no AXI read), `t_dma_cfg_live` (write `dma_cfg` during a stalled AWREADY/ARREADY with an AXI protocol checker), `t_dma_win_row` (`xsize` = 13 at `wlim` − 12 gives `dma_err`; at `wlim` − 15 it is accepted) | PASS; each test FAILS on today's RTL first |
| V7 | Full regression, coverage and report. STATUS-2026-12-09 in `bugs.md` says these were not redone after BUG-064. | PASS, with the vplan and report regenerated |

## 6. Order of work

1. The user approves or changes D1 to D5.
2. BUG-065 and BUG-066 (no spec dependency), with V1, V2 and the first two V6 tests.
3. BUG-067 and BUG-068 after D3 and D4, with V3, V4 and the last two V6 tests.
4. H5 and the spec, workbook and decision updates, with V5.
5. V7 and the `bugs.md` and evidence updates.
