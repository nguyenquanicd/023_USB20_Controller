"""Bug-library mutation check (R-241): each mutant re-injects one fixed bug (or a small neighbouring fault) into a copy of one RTL
file, builds the target configuration with the mutated file and runs the test that is supposed to catch it. A failing run means
the mutant is killed; a passing run means the mutant survived (the test cannot see the fault) and is reported as such.
Mutated files live in sim/mutants/<id>/; builds are named mut_<id> and their binaries are removed after the run (the build record
and the run folder stay). Run from the sim folder:   python scripts/mutate.py [id ...]   Results: coverage/mutation_report.md."""
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vpaths as P  # noqa: E402
SIM = P.V
IP = P.IP
RTL = P.RTL

# id, bug, file, [(old, new)], target build, generator (name + args as in testlist), test name, note
MUTANTS = [
    ('M01', 'BUG-001', 'm_usb2_crc5.sv', [('o_crc = ~{w_rem[0], w_rem[1], w_rem[2], w_rem[3], w_rem[4]};', 'o_crc = ~w_rem;')],
     'dev_utmi8_axim', ['gen_dev_enum_bulk_dma.py'], 't_dev_enum_bulk_dma', 'CRC5 bit order of the token fields'),
    ('M02', 'BUG-031', 'm_usb2_fifo.sv', [('assign w_bus_wr_req  = w_bus_wr_op & ~w_bus_q_full;', 'assign w_bus_wr_req  = w_bus_wr_op;')],
     'dev_utmi8_axis', ['gen_dev_axis_win.py'], 't_dev_axis_win', 'bus row write into a full transmit queue is not held back'),
    ('M03', 'BUG-030', 'm_usb2_axs.sv', [('reg_req_msk <= i_dma_ack;', 'reg_req_msk <= (reg_req_msk | i_dma_ack) & w_req_cond;'),
                                          ('assign o_dma_req = w_req_cond & ~w_busy & ~reg_req_msk;', 'assign o_dma_req = w_req_cond & ~reg_req_msk;')],
     'dev_utmi8_axis', ['gen_dev_axis_win.py'], 't_dev_axis_win', 'request stays low after an acknowledge until the condition falls'),
    ('M04', 'BUG-032', 'm_usb2_axs.sv', [('assign o_err_evt = reg_err_evt;', "assign o_err_evt = 1'b0;")],
     'dev_utmi8_axis', ['gen_fi_axis_err.py'], 't_fi_axis_err', 'axi_err never set in the AXI-slave builds'),
    ('M05', 'BUG-029', 'm_usb2_spd.sv', [("if (i_ctrl[7]) begin\n      w_xcvr_sel = 2'b01;", "if (1'b0) begin\n      w_xcvr_sel = 2'b01;")],
     'host_utmi8_axim_ts16', ['gen_dir_loopback.py', 'ts16'], 't_dir_loopback', 'loopback mode pins not forced'),
    ('M06', 'BUG-004', 'm_usb2_spd.sv', [("ENUM_ST_DV_CHK: begin\n          w_xcvr_sel = 2'b00;\n          w_term_sel = 1'b1;", "ENUM_ST_DV_CHK: begin\n          w_xcvr_sel = 2'b00;\n          w_term_sel = 1'b0;"),
      ("ENUM_ST_DV_CHJ: begin\n          w_xcvr_sel = 2'b00;\n          w_term_sel = 1'b1;", "ENUM_ST_DV_CHJ: begin\n          w_xcvr_sel = 2'b00;\n          w_term_sel = 1'b0;")],
     'dev_utmi8_axim', ['gen_dev_enum_bulk_dma.py'], 't_dev_enum_bulk_dma', 'TermSelect low during the device chirp'),
    ('M07', 'BUG-024', 'm_usb2_spd.sv', [('assign o_drv_vbus     = reg_role_host & i_hport[3] & i_pwr_en;', 'assign o_drv_vbus     = reg_role_host & i_hport[3];')],
     'host_utmi8_axim_ts16', ['gen_fi_ocp.py'], 't_fi_ocp', 'DrvVbus does not follow the over-current power-off'),
    ('M08', 'BUG-027', 'm_usb2_phyif_ulpi.sv', [('assign w_tx_go    = i_tx_valid[0] & ~i_ulpi_dir & ~reg_dir_d & ~w_mode_pend;', 'assign w_tx_go    = i_tx_valid[0] & ~i_ulpi_dir & ~reg_dir_d;')],
     'dev_ulpi_axim', ['gen_dev_enum_bulk_dma.py', 'ulpi'], 't_dev_ulpi_traffic', 'a ULPI transmit starts before the mode register write'),
    ('M09', 'BUG-028', 'm_usb2_phyif_ulpi.sv', [("            w_abort    = 1'b1;\n            w_data_nxt = 8'h00;\n", "            w_abort    = 1'b1;\n", 2)],
     'dev_ulpi_axim', ['gen_fi_ulpi_abort.py'], 't_fi_ulpi_abort', 'abandoned TX CMD stays on the data bus after a DIR abort (hardening only)'),
    ('M10', 'BUG-006', 'm_usb2_dev.sv', [("(PARA_USB2_UTMI_W == 32'd16) ? 32'd48 : 32'd97", "(PARA_USB2_UTMI_W == 32'd16) ? 32'd48 : 32'd60")],
     'dev_utmi8_axim', ['gen_fi_bus_errors.py'], 't_fi_bus_errors', 'ACK time-out of the device shorter than the allowed response time'),
    ('M11', 'BUG-033', 'm_usb2_axs.sv', [("(reg_rs_out < LPARA_RS_DEPTH[3:0])", "1'b1")],
     'dev_utmi8_axis', ['gen_dev_axis_win.py'], 't_dev_axis_win', 'no limit on the outstanding read requests of a window read (seed 3)'),
    ('M12', 'BUG-034', 'm_usb2_spd.sv', [("assign w_mode_rdy  = reg_mode_rdy;", "assign w_mode_rdy  = 1'b1;")],
     'dev_utmi8_axim', ['gen_dev_enum_bulk_dma.py'], 't_dev_enum_bulk_dma', 'chirp stream starts in the same cycle as the mode pins change'),
    ('M13', 'BUG-035', 'm_usb2_spd.sv', [("if (w_ls_se0 & w_se0_det & ~reg_rev_wait)", "if (w_ls_se0 & w_se0_det)")],
     'dev_utmi8_axim_ts1', ['gen_dev_fs.py', 'ts1'], 't_dev_fs_fallback', 'device chirps again during the same reset after the revert to full-speed'),
    ('M14', 'BUG-036', 'm_usb2_spd.sv', [("(i_hport[21] | (reg_speed == 2'd2)) ? ENUM_ST_HP_RSTW", "i_hport[21] ? ENUM_ST_HP_RSTW")],
     'host_utmi8_axim_ts16', ['gen_host_conn.py', 'ls', 'ts16'], 't_host_conn', 'a low-speed device is taken for a high-speed chirp candidate'),
    ('M15', 'BUG-039', 'm_usb2_host.sv', [("assign w_wait_end = (reg_tmo == '0) & ~i_rx_busy & ~reg_rx_go & ~i_dat_sop;", "assign w_wait_end = (reg_tmo == '0);"),
      ("if ((reg_tmo != '0) & ~i_rx_busy & ~reg_rx_go & ~i_dat_sop)", "if (reg_tmo != '0)")],
     'host_utmi8_axim_ts16', ['gen_host_bigpkt.py', 'ts16'], 't_host_bigpkt', 'the response time-out cuts a long packet'),
    ('M16', 'BUG-038', 'm_usb2_host.sv', [("if (w_data_ok & ~reg_iso & ~reg_use_split & ~w_bab) begin", "if (w_data_ok & ~reg_iso & ~reg_use_split) begin")],
     'host_utmi8_axim_ts16', ['gen_host_babble.py', 'ts16'], 't_host_babble', 'a babble packet is acknowledged'),
    ('M17', 'BUG-040', 'm_usb2_dev.sv', [("assign o_rxw_ok  = i_dat_ok & w_pid_ok & ~w_o_bab;", "assign o_rxw_ok  = i_dat_ok & w_pid_ok;"),
      ("i_dat_ok & w_pid_ok & ~w_o_bab;", "i_dat_ok & w_pid_ok;"), ("casez ({(~i_dat_ok | w_o_bab),", "casez ({(~i_dat_ok),")],
     'dev_utmi8_axim', ['gen_dev_edge.py', 'len'], 't_dev_edge', 'an OUT packet longer than the maximum packet size is acknowledged and stored'),
    ('M18', 'BUG-041', 'm_usb2_host.sv', [("& reg_iso & ~reg_bab;", "& reg_iso & ~reg_bab & 1'b0;"),
      ("(((reg_err[idx] == 2'd2) & ~reg_iso) | reg_bab)", "((reg_err[idx] == 2'd2) | reg_bab)")],
     'host_utmi8_axim_ts16', ['gen_host_edge.py', 'iso', 'ts16'], 't_host_edge', 'an isochronous transaction with an error is retried'),
    ('M19', 'BUG-042', 'm_usb2_host.sv', [("if (reg_cscnt[gen_ch] == 2'd2) begin", "if (1'b0) begin")],
     'host_utmi8_axim_ts16', ['gen_host_edge.py', 'psplit', 'ts16'], 't_host_edge', 'no limit on the complete-splits of a periodic split transaction'),
    ('M20', 'BUG-043', 'm_usb2_host.sv', [("LPARA_B2B_W8    = 7,", "LPARA_B2B_W8    = 0,")],
     'host_utmi8_axim_ts16', ['gen_host_edge.py', 'gaps', 'ts16'], 't_host_edge', 'the host sends its data packet 5 cycles after the token (no 88 bit time gap)'),
    ('M21', 'REV-F-021', 'm_usb2_axs.sv', [("({28'd0, w_w_ch} < PARA_USB2_NUM_DMA_CH)", "(w_w_ch < PARA_USB2_NUM_DMA_CH[3:0])"),
      ("({28'd0, w_r_ch} < PARA_USB2_NUM_DMA_CH)", "(w_r_ch < PARA_USB2_NUM_DMA_CH[3:0])")],
     'dev_utmi8_axis_ch16', ['gen_dir_last_index.py', 'win=16'], 't_dir_param_max', 'window channel compare through PARA[3:0]: a 16-channel build refuses every window'),
    ('M22', 'REV-NEP1', 'm_usb2_regs.sv', [("({28'd0, w_reg_wr_addr[5:2]} < PARA_USB2_NEP1)", "(w_reg_wr_addr[5:2] < PARA_USB2_NEP1[3:0])", 7)],
     'dev_utmi8_axim_epmax', ['gen_dir_last_index.py', 'ep=15'], 't_dir_param_max', 'endpoint bank decode through PARA[3:0]: with 16 endpoints no bank write reaches CLK-PHY'),
    ('M23', 'REV-NHC', 'm_usb2_regs.sv', [("({28'd0, w_reg_wr_addr[5:2]} < PARA_USB2_NHC)", "(w_reg_wr_addr[5:2] < PARA_USB2_NHC[3:0])", 5)],
     'host_utmi8_axim_hcmax_ts16', ['gen_dir_last_index.py', 'hc=16', 'ts16'], 't_dir_param_max', 'channel bank decode through PARA[3:0]: with 16 channels no bank write reaches CLK-PHY'),
    ('M24', 'BUG-044', 'm_usb2_xreg.sv', [("& ~w_pub_dirty & ~w_evt_hold)", "& ~w_pub_dirty)")],
     'dev_utmi8_axim', ['gen_dev_xreg_race.py'], 't_dev_xreg_race', 'events and clears overtake the published word changed by the same step'),
    ('M25', 'BUG-049', 'm_usb2_xreg.sv', [("  assign w_sel_set_ok = w_sel_set & ~w_clr_pend;", "  assign w_sel_set_ok = w_sel_set;"),
      ("    casez ({w_sel_dirty, w_sel_clr, w_sel_set_ok})", "    casez ({w_sel_dirty, w_sel_set_ok & ~w_sel_clr, w_sel_clr & ~w_sel_set_ok})")],
     'host_utmi8_axim_ts16', ['gen_host_xreg_race.py', 'ts16'], 't_host_xreg_race', 'a done event overtakes the clear of the command bit: re-arm right after done is lost'),
    ('M26', 'BUG-047', 'm_usb2_spd.sv', [("          ENUM_ST_HP_LISTK, ENUM_ST_HP_KEND: reg_htmr <= LPARA_T_HLIST[LPARA_TMR_W-1:0];", "          ENUM_ST_HP_LISTK, ENUM_ST_HP_KEND: reg_atmr <= LPARA_T_HLIST[LPARA_TMR_W-1:0];"),
      ("          else if (reg_htmr == '0)" + chr(10) + "            w_fsm_hp_nxt_state = ENUM_ST_HP_RSTW;", "          else if (reg_atmr == '0)" + chr(10) + "            w_fsm_hp_nxt_state = ENUM_ST_HP_RSTW;", 2)],
     'host_utmi8_axim_ts16', ['gen_host_enum_bulk_dma.py', 'ts16'], 't_host_enum_bulk_dma', 'the listen window reloads the 50 ms reset timer: reset of about 5 ms'),
    ('M27', 'BUG-048', 'm_usb2_host.sv', [("        casez ({reg_sof_pend & w_sof_en & ~i_host_quiet, w_lpm_start,", "        casez ({reg_sof_pend & w_sof_en, w_lpm_start,"),
      ("          casez ({(w_lpm_start & ~(reg_sof_pend & w_sof_en & ~i_host_quiet)), (reg_sof_pend & w_sof_en & ~i_host_quiet),", "          casez ({(w_lpm_start & ~(reg_sof_pend & w_sof_en)), (reg_sof_pend & w_sof_en),"),
      ("        reg_sof_pend <= ~i_host_quiet;          // a SOF due while the port is quiet is dropped", "        reg_sof_pend <= 1'b1;")],
     'host_utmi8_axim_ts16', ['gen_host_susp_res.py', 'ts16'], 't_host_susp_res', 'the host sends SOF while the port is suspended'),
    # DEC-048 (2026-11-25): each mutant puts back one PHY row of the RTL before the ULPI 1.1 Table 40 review
    ('M28', 'DEC-048 PHY-01', 'm_usb2_spd.sv', [("        ENUM_ST_HP_SE0: begin" + chr(10) + "          w_xcvr_sel = 2'b00;" + chr(10) + "          w_term_sel = 1'b0;" + chr(10) + "        end", "        ENUM_ST_HP_SE0: begin" + chr(10) + "          w_xcvr_sel = 2'b01;" + chr(10) + "          w_term_sel = 1'b1;" + chr(10) + "          w_op_mode  = 2'b11;" + chr(10) + "        end")],
     'host_utmi8_axim_ts16', ['gen_host_enum_bulk_dma.py', 'ts16'], 't_host_enum_bulk_dma', 'host port reset SE0 driven with OpMode 11b and the full-speed row (no SE0 on a real PHY)'),
    ('M29', 'DEC-048 PHY-02', 'm_usb2_spd.sv', [("          w_xcvr_sel  = (reg_speed == 2'd2) ? 2'b10 : 2'b01;" + chr(10) + "          w_term_sel  = 1'b1;" + chr(10) + "          w_suspend_n = (reg_sq != '0);", "          w_xcvr_sel  = (reg_speed == 2'd0) ? 2'b00 : ((reg_speed == 2'd2) ? 2'b10 : 2'b01);" + chr(10) + "          w_term_sel  = (reg_speed != 2'd0);" + chr(10) + "          w_suspend_n = (reg_sq != '0);")],
     'host_utmi8_axim_ts16', ['gen_host_susp_res.py', 'ts16'], 't_host_susp_res', 'suspended high-speed host port keeps the high-speed terminations'),
    ('M30', 'DEC-048 PHY-03', 'm_usb2_spd.sv', [("          w_xcvr_sel = (reg_speed == 2'd2) ? 2'b10 : 2'b01;" + chr(10) + "          w_term_sel = 1'b1;" + chr(10) + "          w_op_mode  = 2'b10;", "          w_xcvr_sel = (reg_speed == 2'd0) ? 2'b00 : ((reg_speed == 2'd2) ? 2'b10 : 2'b01);" + chr(10) + "          w_term_sel = (reg_speed != 2'd0);" + chr(10) + "          w_op_mode  = 2'b10;")],
     'host_utmi8_axim_ts16', ['gen_host_susp_res.py', 'ts16'], 't_host_susp_res', 'resume of a high-speed host port driven with the high-speed row'),
    ('M31', 'DEC-048 PHY-04', 'm_usb2_spd.sv', [("          w_xcvr_sel  = 2'b01;" + chr(10) + "          w_term_sel  = 1'b1;" + chr(10) + "          w_suspend_n = (reg_sq != '0) | (reg_rw_pend & i_dctrl[9]);", "          w_xcvr_sel  = reg_hs ? 2'b00 : 2'b01;" + chr(10) + "          w_term_sel  = ~reg_hs;" + chr(10) + "          w_suspend_n = (reg_sq != '0) | (reg_rw_pend & i_dctrl[9]);")],
     'dev_utmi8_axim', ['gen_dev_suspend_lpm_reset.py'], 't_dev_suspend_lpm_reset', 'suspended high-speed device removes its D+ pull-up'),
    ('M32', 'DEC-048 PHY-05', 'm_usb2_spd.sv', [("          w_xcvr_sel = 2'b01;" + chr(10) + "          w_op_mode  = 2'b01;" + chr(10) + "        end", "          w_xcvr_sel = 2'b01;" + chr(10) + "        end")],
     'dev_utmi8_axim', ['gen_dev_enum_bulk_dma.py'], 't_dev_enum_bulk_dma', 'soft-disconnected device drives an undefined row instead of the non-driving row'),
    ('M33', 'DEC-048 PHY-06', 'm_usb2_phyif_ulpi.sv', [("i_drv_vbus & i_ext_vbus, i_drv_vbus,", "1'b0, i_drv_vbus,")],
     'host_ulpi_axim_ts16', ['gen_fi_ocp.py', 'ulpi'], 't_host_ulpi_ocp', 'DrvVbusExternal never written: the PHY cannot drive its CPEN pin'),
    ('M34', 'BUG-051', 'm_usb2_spd.sv', [("reg_speed <= (reg_speed == 2'd2) ? 2'd2 : 2'd1;", "reg_speed <= (i_linestate == 2'b10) ? 2'd2 : 2'd1;")],
     'host_utmi8_axim_ts16', ['gen_host_conn.py', 'ls', 'ts16'], 't_host_conn', 'speed sampled from the SE0 line at the reset end: a low-speed device becomes a full-speed port'),
    ('M35', 'DEC-049', 'm_usb2_utmilp.sv', [("assign o_wake       = reg_wake;", "assign o_wake       = 1'b0;")],
     'dev_utmi8_axim', ['gen_dir_clkstop.py', 'dev'], 't_dir_clkstop', 'UTMI+ wake detector off: no SuspendM without CLK-PHY (FND-015)'),
    ('M36', 'DEC-049', 'm_usb2_utmilp.sv', [("LPARA_UTMILP_FLT    = 4,", "LPARA_UTMILP_FLT    = 1,")],
     'dev_utmi8_axim', ['gen_dir_clkstop.py', 'dev'], 't_dir_clkstop', 'no glitch filter: a 2-cycle K wakes the PHY'),
    ('M37', 'DEC-049', 'm_usb2_utmilp.sv', [("casez ({(w_ls_sync != reg_idle), w_flt_end})", "casez ({1'b0, w_flt_end})")],
     'dev_utmi8_axim', ['gen_dir_clkstop.py', 'dev'], 't_dir_clkstop', 'wake released before the engine took SuspendM and while the line is not idle'),
    ('M38', 'DEC-049 Q2', 'm_usb2_spd.sv', [("4'b011?: w_fsm_hp_nxt_state = ENUM_ST_HP_RESM;", "4'b011?: w_fsm_hp_nxt_state = ENUM_ST_HP_SUSP;")],
     'host_utmi8_axim_ts16', ['gen_dir_clkstop.py', 'hostrw', 'ts16'], 't_dir_clkstop', 'suspended host port ignores the remote-wake K'),
    ('M39', 'DEC-049 Q3', 'm_usb2_spd.sv', [("(32'd1200 * PARA_USB2_CLK_MHZ)", "(32'd1600 * PARA_USB2_CLK_MHZ)")],
     'dev_utmi8_axim', ['gen_dir_clkstop.py', 'devrst'], 't_dir_clkstop', 'device chirp 1.6 ms: ends after TUCHEND with a 5.6 ms PHY clock start'),
    ('M40', 'BUG-053', 'm_usb2_spd.sv', [("    else if (~w_in_susp | ((i_xreg_busy | w_ls_se0) & (reg_sq != '0)))", "    else if (~w_in_susp)")],
     'host_utmi8_axim_ts16', ['gen_dir_clkstop.py', 'host', 'ts16'], 't_dir_clkstop', 'SuspendM falls before the crossing pushed the suspend status'),
    ('M41', 'BUG-080', 'm_usb2_ulpilp.sv', [("(i_wake_req | w_line_wake)", "i_wake_req")],
     'dev_ulpi_axim', ['gen_dev_suspend_lpm_reset.py', 'ulpi'], 't_dev_ulpi_traffic', 'ULPI: a line change does not wake the sleeping PHY'),
    ('M42', 'BUG-080', 'm_usb2_phyif_ulpi.sv', [("~i_ulpi_nxt & ~w_lp_hold &", "~i_ulpi_nxt &")],
     'dev_ulpi_axim', ['gen_dev_suspend_lpm_reset.py', 'ulpi'], 't_dev_ulpi_traffic', 'ULPI: low power data decoded as RX CMD'),
    ('M43', 'BUG-080', 'm_usb2_phyif_ulpi.sv', [(" |\n                                                     (reg_linestate == 2'b00)));", "));")],
     'host_ulpi_axim_ts16', ['gen_dir_clkstop.py', 'hostdisc', 'ts16', 'ulpi'], 't_ulpi_lp', 'ULPI: the PHY sleeps again while the disconnect SE0 is timed'),
    ('M44', 'BUG-080', 'm_usb2_ulpilp.sv', [("w_event & w_asleep & ~w_restart & (reg_cnt == '1)", "w_event & w_asleep & ~reg_stp & ~reg_woke")],
     'dev_ulpi_axim', ['gen_dir_clkstop.py', 'dev', 'ulpi'], 't_ulpi_lp', 'ULPI: no 4-cycle filter, a glitch wakes the PHY'),
    ('M45', 'BUG-080', 'm_usb2_phyif_ulpi.sv', [("casez ({i_suspend_n, w_awake_set,", "casez ({1'b0, w_awake_set,")],
     'dev_ulpi_axim', ['gen_dev_suspend_lpm_reset.py', 'ulpi'], 't_dev_ulpi_traffic', 'ULPI: the awake hold outlives the suspend, no second sleep'),
    ('M46', 'BUG-080', 'm_usb2_spd.sv', [("(reg_sq != '0) | (reg_rw_pend & i_dctrl[9])", "(reg_sq != '0)")],
     'dev_ulpi_axim', ['gen_dir_clkstop.py', 'devrw', 'ulpi'], 't_ulpi_lp', 'remote wakeup requested during the 5 ms idle: the PHY sleeps again'),
    ('M47', 'BUG-081', 'm_usb2_spd.sv', [("((i_xreg_busy | w_ls_se0) & (reg_sq != '0))", "(i_xreg_busy & (reg_sq != '0))")],
     'host_utmi8_axim_ts16', ['gen_dir_clkstop.py', 'hostrev', 'ts16'], 't_dir_clkstop', 'the PHY sleeps while the line of a suspended host port is still SE0'),
    ('M48', 'BUG-081', 'm_usb2_utmilp.sv', [("            w_line_nxt = reg_wake_line | ~reg_wake;", "            w_wake_nxt = reg_wake;" + chr(10) + "            w_line_nxt = reg_wake_line;")],
     'host_utmi8_axim_ts16', ['gen_dir_clkstop.py', 'hostrace', 'ts16'], 't_dir_clkstop', 'UTMI+: SE0 before the idle value is stored does not wake the PHY'),
    ('M49', 'BUG-081', 'm_usb2_ulpilp.sv', [("(reg_armed ? (w_ls_sync != reg_idle) : (w_ls_sync == 2'b00))", "(reg_armed & (w_ls_sync != reg_idle))")],
     'dev_ulpi_axim', ['gen_dir_clkstop.py', 'devrace', 'ulpi'], 't_ulpi_lp', 'ULPI: SE0 before the idle value is stored does not wake the PHY'),
    ('M50', 'BUG-082', 'm_usb2_spd.sv', [("(reg_flt == '0) & (i_linestate == reg_ls_d)", "(reg_flt == '0)")],
     'host_utmi8_axim_ts16', ['gen_dir_clkstop.py', 'hostglitch', 'ts16'], 't_dir_clkstop', 'host: the 3 us line filter passes the first cycle of a change'),
    ('M51', 'BUG-082', 'm_usb2_spd.sv', [("(reg_flt == '0) & (i_linestate == reg_ls_d)", "(reg_flt == '0)")],
     'dev_utmi8_axim_ts1', ['gen_dir_clkstop.py', 'devglitch', 'ts1'], 't_dir_clkstop', 'device: the 3 us line filter passes the first cycle of a change'),
    ('M52', 'BUG-083', 'm_usb2_fifo.sv', [('~(i_txq_busy & (i_txq_busy_q == reg_ftx_q))', "1'b1"), ('(i_txq_busy & (i_txq_busy_q == i_bp_q))', "1'b0")],
     'dev_utmi8_axim', ['gen_dir_fifo_abuse.py', 'txmid'], 't_fifo_abuse', 'a transmit flush does not wait for the packet that is being sent'),
    ('M53', 'BUG-084', 'm_usb2_lnktx.sv', [('w_crc_hi ^ {$bits(w_ch_b1){i_src_bad}}', 'w_crc_hi'), ("((reg_cbi == 2'd0) ? w_crc_lo : w_crc_hi) ^ {$bits(w_ch_b0){i_src_bad}}", "((reg_cbi == 2'd0) ? w_crc_lo : w_crc_hi)")],
     'dev_utmi8_axim_fault', ['gen_dir_fifo_abuse.py', 'parin'], 't_fifo_abuse', 'a packet with a RAM parity error is sent with a good CRC16'),
    ('M54', 'BUG-085', 'm_usb2_fifo.sv', [('& ~reg_wrow_v & ~w_rx_full) begin', '& ~reg_wrow_v) begin')],
     'dev_utmi8_axim', ['gen_dir_fifo_abuse.py', 'rxfull1'], 't_fifo_abuse', 'the last partial row is written without a free row'),
    ('M55', 'BUG-086', 'm_usb2_dma.sv', [('if (i_soft_act | w_frx_gnt) begin', 'if (i_soft_act) begin')],
     'dev_utmi8_axim', ['gen_dir_fifo_abuse.py', 'rxflush2'], 't_fifo_abuse', 'a receive flush keeps the packet events of the DMA'),
    ('M56', 'BUG-087', 'm_usb2_phyif_ulpi.sv', [('i_tx_valid[0] & ~reg_tx_end;', 'i_tx_valid[0];')],
     'host_ulpi_axim_ts16', ['gen_host_link.py', 'slowfs_97', 'ts16'], 't_host_link', 'ULPI: the end of a packet is lost when nxt is slow'),
    ('M57', 'BUG-088', 'm_usb2_host.sv', [('            reg_res       <= LPARA_RES_NONE[2:0];\n', '')],
     'host_ulpi_axim_ts16', ['gen_host_link.py', 'ab10_ack_380', 'ts16'], 't_host_link', 'an aborted transmit keeps the result of the previous transaction'),
    ('M58', 'BUG-089', 'm_usb2_spd.sv', [("(i_hostdisc & (reg_speed == 2'd0)) | w_fsls_disc", "(i_hostdisc & (reg_speed == 2'd0))")],
     'host_utmi8_axim_ts16', ['gen_host_link.py', 'discfs', 'ts16'], 't_host_link', 'no disconnect of an enabled full-speed port'),
    ('M59', 'BUG-090', 'm_usb2_axs.sv', [('reg_r_part ? reg_r_left : w_head_rows', 'w_head_rows')],
     'dev_utmi8_axis', ['gen_axs_burst.py', 'ax100'], 't_axs_burst', 'each read burst starts with the row count of the whole packet'),
    ('M60', 'BUG-091', 'm_usb2_axs.sv', [('(i_rs_vld | reg_r_err | w_r_pad)', '(i_rs_vld | reg_r_err)')],
     'dev_utmi8_axis', ['gen_axs_burst.py', 'axshort'], 't_axs_burst', 'no RVALID after the last row of the packet'),
    ('M61', 'BUG-092', 'm_usb2_phyif_ulpi.sv', [('(i_link_idle | (w_mode_pend & i_tx_valid[0]))', 'i_link_idle')],
     'host_ulpi_axim_ts16', ['gen_host_link.py', 'modefs_90', 'ts16'], 't_host_link', 'ULPI: a mode write and a waiting packet block each other'),
    ('M62', 'REQ-FUNC-010', 'm_usb2_host.sv', [('w_elig[idx] = w_elig[idx] & (reg_uf_cnt > w_est[idx]);', 'w_elig[idx] = w_elig[idx];')],
     'host_utmi8_axim_ts1', ['gen_host_budget.py', 'ts1'], 't_host_budget', 'a transaction starts without room before the next SOF'),
    ('M63', 'REQ-FUNC-004', 'm_usb2_host.sv', [("reg_pid[gen_ch] <= (reg_pid[gen_ch] == 2'd0) ? 2'd1 : 2'd0;", "reg_pid[gen_ch] <= 2'd0;")],
     'host_utmi8_axim_ts1', ['gen_host_budget.py', 'ts1'], 't_host_budget', 'the data toggle of a host channel does not change'),
    ('M64', 'REQ-FUNC-015', 'm_usb2_dma.sv', [('w_sg ? reg_t_dp : w_t_addr_nxt[31:0]', 'w_sg ? reg_t_dp : w_t_base64[31:0]')],
     'host_utmi8_axim_ts1', ['gen_host_budget.py', 'ts1'], 't_host_budget', 'the DMA reads the same packet of a channel again'),
    ('M65', 'BUG-093', 'm_usb2_lnktx.sv', [("(reg_own | ~w_line_j | (reg_gap != '0))", '(reg_own | ~w_line_j)')],
     'dev_utmi8_axim_ts1', ['gen_dev_fs_gap.py', 'ts1'], 't_dev_fs_gap', 'full speed: no 2 bit times of J before a packet'),
    ('M66', 'BUG-093', 'm_usb2_lnktx.sv', [('      reg_own <= w_gap_en;', "      reg_own <= 1'b0;")],
     'host_utmi8_axim_ts1', ['gen_host_fs_gap.py', 'fs', 'ts1'], 't_host_fs_gap', 'full speed: the EOP of the own packet is not waited for'),
    ('M67', 'BUG-093', 'm_usb2_lnktx.sv', [(' | i_rx_busy | ~w_gap_en', ' | ~w_gap_en')],
     'dev_utmi8_axim_ts1', ['gen_dev_fs.py', 'ts1'], 't_dev_fs_fallback', 'full speed: an answer waits for the guard time although the other side has sent'),
    ('M68', 'BUG-093', 'm_usb2_lnktx.sv', [("LPARA_GAP_LS     = (PARA_USB2_UTMI_W == LPARA_W16) ? 32'd40 : 32'd80", "LPARA_GAP_LS     = (PARA_USB2_UTMI_W == LPARA_W16) ? 32'd5 : 32'd10")],
     'host_utmi8_axim_ts1', ['gen_host_fs_gap.py', 'ls', 'ts1'], 't_host_fs_gap', 'low speed: the gap has the length of full speed'),
    ('M69', 'BUG-094', 'm_usb2_phyif_ulpi.sv', [('<= i_ulpi_data[6];', '<= ~i_ulpi_data[6];')],
     'dual_ulpi_axim_ts16', ['gen_dual_role_switch.py', 'ts16', 'ulpi'], 't_dual_role_switch', 'ULPI: the ID bit of the RX CMD is inverted, the roles are swapped'),
]

SEEDS = {'M11': '3'}                                    # scenario seed of a mutant (default 1)
PLUSARGS = {'M53': ['+par_nth=5', '+par_bit=0']}         # simulator arguments of a mutant


def sh(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def main():
    ids = sys.argv[1:] or [m[0] for m in MUTANTS]
    results = []
    for mid, bug, fname, edits, target, gen, test, note in MUTANTS:
        if mid not in ids:
            continue
        src = open(os.path.join(RTL, fname), newline='').read()
        crlf = '\r\n' in src
        txt = src.replace('\r\n', '\n')
        for old, new, *cnt in [tuple(e) for e in edits]:
            if txt.count(old) != (cnt[0] if cnt else 1):
                results.append((mid, bug, test, 'NOT APPLIED', 'pattern found %d times in %s' % (txt.count(old), fname), note))
                break
            txt = txt.replace(old, new)
        else:
            mdir = P.MUTANTS                                           # flat: <id>__<file> (two-level limit of the package)
            os.makedirs(mdir, exist_ok=True)
            mfile = os.path.join(mdir, '%s__%s' % (mid, fname))
            open(mfile, 'w', newline='').write(txt.replace('\n', '\r\n') if crlf else txt)
            rec = json.load(open(os.path.join(P.build_dir(target), 'build_record.json')))
            flp = os.path.join(IP, rec['filelist'])
            lines = []
            for ln in open(flp):
                ln = ln.strip()
                if not ln or ln.startswith(('//', '#', '+', '-')):
                    continue
                p = os.path.normpath(os.path.join(os.path.dirname(flp), ln))
                if p in {os.path.normpath(os.path.join(IP, e)) for e in rec.get('exclude', [])}:
                    continue
                lines.append((mfile if os.path.basename(p) == fname and os.path.dirname(p) == os.path.normpath(RTL) else p).replace(chr(92), '/'))
            lines += [os.path.normpath(os.path.join(IP, e)).replace(chr(92), '/') for e in rec.get('extra', [])]
            flist = os.path.join(mdir, '%s__filelist.f' % mid)
            open(flist, 'w').write('\n'.join(lines) + '\n')
            b = sh([sys.executable, 'env/scripts/build.py', 'mut_' + mid, rec['top'], flist.replace(chr(92), '/')] + rec['parameters'] + ['--rebuild'], SIM)
            if 'pass' not in b.stdout.split('\n')[0]:
                results.append((mid, bug, test, 'BUILD FAILED', b.stdout.strip()[-200:], note))
                continue
            g = sh([sys.executable, gen[0], SEEDS.get(mid, '1')] + gen[1:], P.TESTS)
            ops = 'tests/' + g.stdout.strip().split('\n')[-1]
            r = sh([sys.executable, 'env/scripts/run.py', 'sim', 't_mut_' + mid + '_' + test[2:], 'mut_' + mid, ops] + PLUSARGS.get(mid, []), SIM)
            first = r.stdout.strip().split('\n')[0]
            verdict = 'KILLED' if first.endswith('FAIL') else ('SURVIVED' if first.endswith('PASS') else 'NO RESULT')
            results.append((mid, bug, test, verdict, first, note))
            bdir = P.build_dir('mut_' + mid)
            for f in os.listdir(bdir):
                if f not in ('build_record.json', 'build.log'):
                    p = os.path.join(bdir, f)
                    shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
        print(results[-1], flush=True)
    os.makedirs(P.COV, exist_ok=True)
    out = os.path.join(P.COV, 'mutation_report.md')
    old = open(out).read().split('\n') if os.path.exists(out) else []
    head = ['# Bug-library mutation check (R-241)', '', 'Generated by `env/scripts/mutate.py`. Each mutant re-injects one fixed bug into a copy of one RTL file (`verification/tests/mutants/<id>__<file>`) and runs the test that should catch it; KILLED = the test failed, SURVIVED = the test passed with the fault present.', '',
            '| Mutant | Bug | Test | Verdict | Run line | Fault |', '|---|---|---|---|---|---|']
    rows = {ln.split('|')[1].strip(): ln for ln in old if ln.startswith('| M') and ln[3].isdigit()}
    for mid, bug, test, verdict, first, note in results:
        rows[mid] = '| %s | %s | %s | %s | %s | %s |' % (mid, bug, test, verdict, first.replace('|', '/'), note)
    open(out, 'w').write('\n'.join(head + [rows[k] for k in sorted(rows)]) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
