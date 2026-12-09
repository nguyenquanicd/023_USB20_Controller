# Reproduction of the DMA findings (BUG-054 to BUG-059)

Run from the `verification` folder. The generators write the scenarios to `verification/tests/ops/` (delete them afterwards).

    python env/scripts/build.py dev_utmi8_axim
    python env/scripts/build.py host_utmi8_axim_ts16
    python ../review/2026-12-09_dma_repro/probe.py <hol|ep0|pend> <ctrl|bug>          (device build)
    python ../review/2026-12-09_dma_repro/probe.py <hhol|horder> <ctrl|bug> ts16      (host build)
    python ../review/2026-12-09_dma_repro/probe_rx.py <wait|now>                      (device build)
    sim/build_<name>/Vtb_usb2_utmi_axim.exe +ops=tests/ops/<case>_<variant>.ops +out=<empty folder>

The receive probe saves `rxdone_<variant>.ops`. The AXI slave probe uses another build and testbench:

    python env/scripts/build.py dev_utmi8_axis
    python ../review/2026-12-09_dma_repro/probe_axs.py <ctrl|bug>
    sim/build_dev_utmi8_axis/Vtb_usb2_axis.exe +ops=tests/ops/axsfl_<variant>.ops +out=<empty folder>

| Probe | Control | Defect case | Bug |
|---|---|---|---|
| hol | IN transfer of EP1 fits its region: EP2 answers with data | EP1 larger than its region and not read: EP2 answers NAK | BUG-055 |
| ep0 | same, EP0 answers | EP0 answers NAK | BUG-055 |
| hhol | slow interrupt OUT channel fits: the bulk channel sends | the bulk channel never sends | BUG-055 |
| pend | queued job withdrawn after it was filled: new data sent | job withdrawn while waiting: data of the withdrawn transfer sent | BUG-056 |
| horder | only channel 0: its data on the bus | channel 1 queued first: channel 0 sends the data of channel 1 | BUG-057 |
| rx | memory checked 600 cycles after done: correct | memory checked when done is read: 367 of 512 bytes missing | BUG-058 |
| axs | flush with no data written: the transmit request returns | flush after the region was filled: `o_dma_req[0]` stays low | BUG-059 |

Raw lines: `results.txt`.
