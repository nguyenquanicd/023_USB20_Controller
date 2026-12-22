| Area | Weight | Score | Justification |
|---|---:|---:|---|
| application_fit | 1.0 | 2 | The feature set targets the right products, but three of the four headline use cases (HS host, split behind a hub, FS fallback device) are broken by Blocker-class potential bugs. |
| features | 1.0 | 2 | Several specified features have no logic: double buffering (DEC-040), periodic budget, UTMI+ level 3 preamble, high-bandwidth isochronous, FS L1. |
| functions | 1.5 | 1 | Six Blocker potential bugs (FACT) in time-outs, chirp handshake, periodic split and ULPI wake, plus five open formal counterexamples. |
| interfaces | 1.5 | 2 | Top port lists match the HDS exactly, but the AXI slave cannot release packets over one burst, ULPI ID is inverted and low-power RX CMD decoding is wrong. |
| clock_reset_cdc | 1.5 | 2 | Synchronisers and the BUG-063 soft reset are sound, but no CDC/RDC tool run exists, the generation-tag rule is missing and event ordering across the register crossing can lose an interrupt. |
| parameters | 1.0 | 3 | Defaults match; cfgchk misses most ranges and rejects two of the HDS delivery configurations. |
| data_representation | 0.5 | 4 | Widths and encodings match the HDS; only the SOF period and first-frame details of F-024 differ. |
| asic_feasibility | 1.5 | 3 | Synthesizable with Yosys and FreePDK45 on 2026-12-02 (longest path 43-50 levels), but every implementation artefact predates the final RTL. |
| sdc_timing | 1.5 | 2 | The SDC exists but a blanket clock-to-clock max delay masks crossings, the DEC-049 wake path is unconstrained, and no STA was run. |
| area_power | 1.0 | 3 | Mapped area exists (stale); unused CSR banks inflate the single-role builds; no power number. |
| performance | 1.5 | 3 | DMA bandwidth analysis exceeds REQ-PERF-001, but it is not re-measured on the final RTL and the 16-bit turnaround and SOF fit estimates are wrong. |
| software_ease | 1.0 | 3 | Register model is complete and APB behaviour is correct, but several CSR texts contradict the RTL (mult, stall, sof_en, ch_en). |
| dft | 1.0 | 2 | Test mode overrides the external resets, but scan enable is unused, the FIFO RAM is not bypassed and the reset controller flops are not controllable. |
| security_ras | 1.0 | 2 | RAM parity only flags, a failed descriptor read is used, the AXI error stop is global and PPROT checking can be disabled silently. |
| verification_quality | 1.5 | 1 | INTEGRITY HOLD, final RTL not regressed, and the PHY/hub models encode the RTL behaviour so the Blockers pass. |
| documentation | 0.5 | 2 | Traceability tables exist for all 83 requirements, but FSM sections and several decisions no longer describe the RTL. |
| integration_effort | 1.0 | 2 | Integration checklist and a TUSB1210 example exist, but ULPI low power, ID and several software flows would fail at bring-up. |
| market_position | 1.0 | 3 | Not re-researched; the specification review of 2026-11-22 (chapter A3) placed the feature set below commercial dual-role cores that ship xHCI/EHCI-compatible register models. |
| **Weighted** | **20.5** | **2.24** | **Verdict: Not ready** |
