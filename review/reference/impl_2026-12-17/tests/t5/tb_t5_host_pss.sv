// T5 (PB-22): periodic (interrupt IN) start-split to a FS device behind a HS hub.
// USB 2.0 11.18 / 11.20: a hub never answers a periodic start-split; the host must send the
// complete-split (SC=1) in a later microframe. The PHY side completes every transmit request and
// never returns a handshake or data. Pass when a complete-split is issued.
`timescale 1ns/1ps
module tb_t5_host_pss;
  localparam int NHC = 2;
  logic clk = 0, rst_n = 0;
  always #8.333 clk = ~clk;

  logic tx_req, tx_done = 0;
  logic [2:0] tx_kind; logic [3:0] tx_pid; logic [18:0] tx_fld;
  logic [NHC-1:0][31:0] hc_ctrl = '0, hc_xfer = '0, hc_split = '0, int_set, zero32 = '0;

  m_usb2_host #(.PARA_USB2_NHC(NHC), .PARA_USB2_UTMI_W(8)) dut (
    .i_clk_phy(clk), .i_rst_n_core(rst_n), .i_host_act(1'b1), .i_host_quiet(1'b0), .i_port_speed(2'd0),
    .i_hs_vld(1'b0), .i_hs_pid(4'd0), .i_dat_sop(1'b0), .i_dat_pid(4'd0), .i_dat_n(2'd0), .i_dat_b(16'd0),
    .i_dat_end(1'b0), .i_dat_ok(1'b0), .i_dat_len(12'd0),
    .o_tx_req(tx_req), .o_tx_kind(tx_kind), .o_tx_pid(tx_pid), .o_tx_fld(tx_fld), .o_tx_len(),
    .i_tx_done(tx_done), .i_tx_fail(1'b0),
    .o_rxw_sop(), .o_rxw_tag(), .o_rxw_n(), .o_rxw_b(), .o_rxw_end(), .o_rxw_ok(), .o_rxw_len(),
    .i_rx_free(17'd256), .i_plq_free(1'b1), .o_txr_start(), .o_txr_q(), .o_txr_len(),
    .o_txr_commit(), .o_txr_cancel(), .i_q_cnt('0), .i_hq_own(8'd0), .o_hq_busy(),
    .i_hport(32'h10), .i_sof_cfg(32'd7500),
    .i_hc_ctrl(hc_ctrl), .i_hc_split(hc_split), .i_hc_xfer(hc_xfer), .i_hc_int_en(zero32), .i_hc_cfg(zero32),
    .o_hc_xfer_pub(), .o_hc_cfg_pub(), .o_hc_int_set(int_set), .o_hc_ctrl_clr(),
    .o_frame(), .o_evt_sof(), .o_evt_xfer(), .o_lpm_evt(), .o_lpm_ack(), .o_lpm_clr());

  int ss = 0, cs = 0, intok = 0, sofs = 0; bit halted = 0; time t_halt;
  always @(posedge clk) begin
    if (tx_req && !tx_done) begin
      if (tx_kind == 3'd2) begin
        if (tx_fld[7]) cs++; else ss++;
        $display("T5   %0t SPLIT %s", $time, tx_fld[7] ? "CS (SC=1)" : "SS (SC=0)");
      end else if (tx_kind == 3'd1 && tx_pid == 4'h9) intok++;
      else if (tx_kind == 3'd1 && tx_pid == 4'h5) sofs++;
      repeat (3) @(posedge clk);
      tx_done <= 1; @(posedge clk); tx_done <= 0; @(posedge clk);
    end
  end
  always @(posedge clk) if (!halted && int_set[0] != 0) begin
    halted = 1; t_halt = $time; $display("T5   %0t channel 0 interrupt set bits %h", $time, int_set[0]);
  end

  initial begin
    repeat (5) @(posedge clk); rst_n = 1; repeat (5) @(posedge clk);
    hc_split[0] = (32'd1 << 17) | (32'd5 << 7) | 32'd1;                   // split on, hub 5, port 1
    hc_xfer[0]  = (32'd1 << 19) | 32'd8;
    hc_ctrl[0]  = (32'd3 << 20) | (32'd1 << 18) | (32'd3 << 16) | (32'd1 << 15) | (32'd1 << 11) | 32'd8; // FS dev, INT, IN
    @(posedge clk); hc_ctrl[0][31] = 1'b1; repeat (3) @(posedge clk); hc_ctrl[0][31] = 1'b0;
    repeat (16 * 7500) @(posedge clk);                                      // 16 microframes
    $display("T5 RESULT: %0d SOF, %0d start-splits, %0d complete-splits, %0d IN tokens, channel event %s",
             sofs, ss, cs, intok, halted ? "raised" : "none");
    $display("T5 RESULT: %s", (cs == 0 && ss > 0) ? "no complete-split ever issued (PB-22 CONFIRMED)" : "complete-split issued (PB-22 NOT CONFIRMED)");
    $finish;
  end
endmodule
