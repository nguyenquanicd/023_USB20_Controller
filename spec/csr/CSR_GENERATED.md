# Generated CSR block

Do not edit these files by hand (rule R-073). Change the workbook and run `vlsit_csr_generate.py generate` again (R-074).

| Item | Value |
|---|---|
| Generator | C:\HQuan\102_MyGithub\APB-CSR-Generator\CSR_Generation.py |
| Generator commit | a8fb7d4 plus the local VLSIT_SYNTHESIS guard of the invalid-count checks (re-applied by script; the generator repository is now at a5ec92e, whose rwi priority differs, so it was not used) |
| Workbook | [Historical generation input name. Current workbook](../reference/VLSIT_USB20_CONTROLLER_CSR.xlsx) |
| Workbook SHA-256 | 281189d144c09ea22c6c2058af9b39cf59cf21f86feed59cbea3cf6b688f3a62 |
| Sheet | CSR |
| Module | m_vlsit_csr_usb2 |
| Synchronizer module | m_vlsit_csr_sync (the generator calls it m_csr_sync; renamed for the m_vlsit_ prefix) |
| Generator version | 3.6 |
| PARA_ASYNCHRONOUS default | 0 (register clock = i_clk_apb) |
| Registers | 46 |
| Generated | 2026-12-09 (u2_sts.rx_idle, tx_idle and irq causes 25, 26 added, DEC-052; tx_sel, region, dma_en, fl_tx texts) |
| Text-only update | 2026-12-17: description cells G220 to G222, G268, G291 and G383 of sheet CSR (u2_dma_cfg burst_len, axi_cache, axi_prot; u2_dma_wlim; u2_epi_ctl and u2_hc_ctrl mps; DEC-056 to DEC-058) edited in place, the same text as gen_csr.py. Field descriptions are not part of the generated RTL, so the generated files were not regenerated and their SHA-256 below still hold. Workbook SHA-256 after the edit: 825fea632748e9a8f06ac605a92764b9e59e8a7f3653aed90f1f94522006ffe5 |
| Ports | 550 (checked against the workbook) |

| File | SHA-256 |
|---|---|
| m_vlsit_csr_usb2.sv | eb0613b8ec294d892944fd02483e37d1b97da6a6837e9502f31e3254ae82e1bc |
| m_vlsit_csr_sync.sv | 8c4f63018021272a597917fbf8cf718a14d1fd3aecab8a53122ece79e236531c |

Regeneration (2026-11-25): `python spec/csr/gen_csr.py` (from spec/csr) writes regs_usb2.json; `vlsit_csr_tool.py fill` writes the
workbook (then restore row 9 "Register Event Sideband" = 1 on the CSR and ASYNC_CSR sheets, which `fill` does not write);
`vlsit_csr_generate.py generate ... --generator <APB-CSR-Generator at a8fb7d4>/CSR_Generation.py`; then
`python spec/csr/csr_guard.py <generated m_vlsit_csr_usb2.sv> rtl/csr/m_vlsit_csr_usb2.sv` re-applies the VLSIT_SYNTHESIS guard
and keeps the delivered file header. With the workbook of 2026-11-21 this flow reproduced the delivered file byte for byte.
