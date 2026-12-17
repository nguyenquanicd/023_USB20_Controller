// T4 (PB-34, PB-36): host port reset and chirp handshake of m_usb2_spd (host-only build, 60 MHz,
// TSCALE 1 = real time). The device is a LineState model.
// A: device Chirp K from T0+3 us to T0+1.203 ms (this IP's own device timing, USB 2.0 7.1.7.5
//    allows the chirp to start 2.5 us after SE0 is seen). Pass when the host sees it and chirps.
// B: device Chirp K from T0+3.3 ms to T0+4.5 ms (the verification model). Measure the SE0 time the
//    host keeps after its last chirp; a compliant HS device reverts to FS after 3.0 ms of idle
//    (USB 2.0 7.1.7.6 / TWTREV), so more than 3 ms breaks the high-speed connection.
`timescale 1ns/1ps
module tb_t4_spd_chirp;
  localparam real CLK_NS = 16.6667;
  logic clk = 0, rst_n = 0;
  always #(CLK_NS / 2) clk = ~clk;

  logic [1:0] ls = 2'b00;
  logic [31:0] hport = 32'h8;               // port power
  logic [1:0] op_mode, speed; logic port_en;

  m_usb2_spd #(.PARA_USB2_CLK_MHZ(60), .PARA_USB2_TSCALE(1), .PARA_USB2_ROLE(1), .PARA_USB2_UTMI_W(8)) dut (
    .i_clk_phy(clk), .i_rst_n_core(rst_n), .i_linestate(ls), .i_vbusvalid(1'b1), .i_iddig(1'b0), .i_hostdisc(1'b0),
    .i_ctrl(32'h1), .i_dctrl(32'h0), .i_hport(hport), .i_pwr_en(1'b1), .i_bus_act(1'b0), .i_xreg_busy(1'b0),
    .i_link_idle(1'b1), .o_ch_data(), .o_ch_valid(), .o_ch_active(), .o_tp_req(), .o_tp_pid(), .o_tp_len(),
    .o_tp_dat(), .i_tp_pop(1'b0), .o_tp_vld(), .o_xcvr_sel(), .o_term_sel(), .o_op_mode(op_mode),
    .o_suspend_n(), .o_suspend_n_reg(), .o_dp_pd(), .o_dm_pd(), .o_drv_vbus(), .o_chrg_vbus(), .o_dischrg_vbus(),
    .o_id_pullup(), .o_role_host(), .o_dev_act(), .o_test_nak(), .o_host_act(), .o_host_quiet(), .o_speed(speed),
    .o_attached(), .o_suspended(), .o_l1_state(), .o_susp_det(), .o_port_en(port_en), .o_evt_rst(), .o_evt_susp(),
    .o_evt_resume(), .o_evt_conn(), .o_evt_disc(), .o_evt_role(), .o_evt_enum(), .o_clr_rmt_wake(),
    .o_clr_port_rst(), .o_clr_port_res(), .o_clr_port_susp(),
    .i_hlpm_ack(1'b0), .i_lpm_vld(1'b0), .i_lpm_hird(4'd0), .i_lpm_rw(1'b0), .o_lpm_hird(), .o_lpm_rw());

  wire [3:0] st = dut.reg_fsm_hp_current_state;
  function automatic real ms(input time t); return t / 1.0e6; endfunction

  task automatic run(input string name, input real k_start_us, input real k_end_us);
    time t0, t_chirp_on, t_chirp_off, t_en; bit chirped;
    rst_n = 0; hport = 32'h8; ls = 2'b00; repeat (5) @(posedge clk); rst_n = 1;
    ls = 2'b01;                                       // FS device attached (J)
    wait (st == 4'd2); repeat (10) @(posedge clk);    // connected after the debounce
    hport[0] = 1'b1;                                  // port reset
    wait (st == 4'd3); t0 = $time; hport[0] = 1'b0; ls = 2'b00;
    chirped = 0; t_chirp_on = 0; t_chirp_off = 0;
    fork
      begin #(k_start_us * 1us); if (st != 4'd7) ls = 2'b10; #((k_end_us - k_start_us) * 1us); ls = 2'b00; end
      begin
        while (st != 4'd7) begin
          @(posedge clk);
          if (st == 4'd5 && !chirped) begin chirped = 1; t_chirp_on = $time; end
          if (chirped && t_chirp_off == 0 && st == 4'd6) t_chirp_off = $time;
        end
        t_en = $time;
      end
    join
    $display("T4 %s: device K %.1f..%.1f us; host chirp %s; port enabled at T0+%.3f ms, o_speed=%0d (%s)",
             name, k_start_us, k_end_us, chirped ? "SEEN" : "NOT seen", ms(t_en - t0), speed,
             (speed == 0) ? "HS" : (speed == 1) ? "FS" : "LS");
    if (chirped)
      $display("T4 %s: host chirps T0+%.3f..T0+%.3f ms, then SE0 for %.3f ms before enable (device reverts after 3.0 ms)",
               name, ms(t_chirp_on - t0), ms(t_chirp_off - t0), ms(t_en - t_chirp_off));
    if (name == "A")
      $display("T4 RESULT A: %s", (!chirped) ? "early device chirp missed, port enabled FS (PB-34 CONFIRMED)" : "chirp seen (PB-34 NOT CONFIRMED)");
    else
      $display("T4 RESULT B: %s", (chirped && ms(t_en - t_chirp_off) > 3.0) ?
               "SE0 held > 3 ms after the host chirps while speed reports HS (PB-36 CONFIRMED)" : "PB-36 NOT CONFIRMED");
  endtask

  initial begin
    run("A", 3.0, 1203.0);
    run("B", 3300.0, 4500.0);
    $finish;
  end
endmodule
