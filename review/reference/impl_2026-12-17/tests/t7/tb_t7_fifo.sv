// T7 (PB-14, PB-13, PB-08): m_usb2_fifo receive flush, babble partial row, transmit flush.
// Queue 0 = receive region (32 rows), queue 2 = IN endpoint 1 (32 rows). 8-bit UTMI, 32-bit rows.
`timescale 1ns/1ps
module tb_t7_fifo;
  localparam int NQ = 11;
  logic clk = 0, rst_n = 0;
  always #8.333 clk = ~clk;

  logic [NQ*16-1:0] q_base, q_size;
  logic flush_vld = 0; logic [4:0] flush_q = 0;
  logic rxw_sop = 0, rxw_end = 0, rxw_ok = 0; logic [1:0] rxw_n = 0; logic [15:0] rxw_b = 0; logic [11:0] rxw_len = 0;
  logic [16:0] rx_free; logic plq_free;
  logic txr_start = 0, txr_commit = 0; logic [4:0] txr_q = 0; logic [11:0] txr_len = 0;
  logic src_pop = 0, src_vld; logic [15:0] src_dat;
  logic [NQ*17-1:0] q_cnt;
  logic bp_vld = 0; logic [2:0] bp_op = 0; logic [4:0] bp_q = 0; logic [31:0] bp_data = 0;
  logic bp_rdy, bp_rsp_vld; logic [31:0] bp_rsp_data;

  always_comb begin
    q_base = '0; q_size = '0;
    q_size[0*16 +: 16] = 16'd32;  q_base[0*16 +: 16] = 16'd0;
    q_size[2*16 +: 16] = 16'd32;  q_base[2*16 +: 16] = 16'd64;
  end

  m_usb2_fifo #(.PARA_USB2_UTMI_W(8), .PARA_USB2_NQ(NQ), .PARA_USB2_FIFO_DEPTH(1024)) dut (
    .i_clk_phy(clk), .i_rst_n_core(rst_n), .i_q_base(q_base), .i_q_size(q_size),
    .i_flush_vld(flush_vld), .i_flush_q(flush_q),
    .i_rxw_sop(rxw_sop), .i_rxw_tag(5'd1), .i_rxw_n(rxw_n), .i_rxw_b(rxw_b), .i_rxw_end(rxw_end), .i_rxw_ok(rxw_ok),
    .i_rxw_len(rxw_len), .o_rx_free(rx_free), .o_plq_free(plq_free),
    .i_txr_start(txr_start), .i_txr_q(txr_q), .i_txr_len(txr_len), .i_txr_commit(txr_commit), .i_txr_cancel(1'b0),
    .i_src_pop(src_pop), .o_src_dat(src_dat), .o_src_vld(src_vld), .o_q_cnt(q_cnt),
    .i_hq_busy(1'b0), .i_hq_busy_q(5'd0), .o_hq_own(), .o_rx_pend(),
    .i_bp_vld(bp_vld), .i_bp_op(bp_op), .i_bp_q(bp_q), .i_bp_data(bp_data), .o_bp_rdy(bp_rdy),
    .o_bp_rsp_vld(bp_rsp_vld), .o_bp_rsp_data(bp_rsp_data),
    .o_ev_vld(), .o_ev_type(), .o_ev_q(), .o_ev_val(), .i_ev_rdy(1'b1), .o_ovf(), .o_par_err());

  logic [31:0] last_rsp; bit mon0 = 0;
  always @(posedge clk) if (mon0 && dut.w_ram_wr_en && dut.w_ram_wr_addr == 0)
    $display("T7 PB-13:   babble packet writes RAM row 0 (head of the unread packet) with %h", dut.w_ram_wr_word);
  always @(posedge clk) if (bp_rsp_vld) last_rsp <= bp_rsp_data;

  function automatic int cnt(input int q); return int'(q_cnt[q*17 +: 17]); endfunction

  task automatic reset_dut();
    rst_n = 0; repeat (3) @(posedge clk); rst_n = 1; repeat (5) @(posedge clk);
  endtask

  task automatic rx_packet(input int nbytes, input byte first, input bit ok);
    rxw_sop = 1; @(posedge clk); rxw_sop = 0;
    for (int i = 0; i < nbytes; i++) begin rxw_n = 2'd1; rxw_b = {8'h00, 8'(first + i)}; @(posedge clk); end
    rxw_n = 0; @(posedge clk);
    rxw_end = 1; rxw_ok = ok; rxw_len = 12'(nbytes); @(posedge clk); rxw_end = 0; rxw_ok = 0;
    repeat (10) @(posedge clk);
  endtask

  task automatic bus(input logic [2:0] op, input logic [4:0] q, input logic [31:0] d);
    bp_vld = 1; bp_op = op; bp_q = q; bp_data = d;
    do @(posedge clk); while (!bp_rdy);
    bp_vld = 0; @(posedge clk); @(posedge clk);
  endtask

  initial begin
    logic [31:0] head0; int c_before, c_after;
    // ---------- PB-14: fl_rx with two committed packets ----------
    reset_dut();
    rx_packet(64, 8'h00, 1); rx_packet(64, 8'h40, 1);
    $display("T7 PB-14: before flush: rows %0d, free %0d, plq_cnt %0d", cnt(0), rx_free, dut.reg_plq_cnt);
    flush_q = 0; flush_vld = 1; @(posedge clk); flush_vld = 0; repeat (3) @(posedge clk);
    $display("T7 PB-14: after fl_rx : rows %0d, free %0d, plq_cnt %0d", cnt(0), rx_free, dut.reg_plq_cnt);
    bus(3'd3, 5'd0, 0); repeat (3) @(posedge clk);
    $display("T7 PB-14: after a bus OP_POP: rows %0d, free %0d", cnt(0), rx_free);
    $display("T7 RESULT PB-14: %s", (rx_free == 0 || cnt(0) > 32) ?
             "packet queue survives fl_rx, the pop wraps the row count, free stays 0 (CONFIRMED)" : "NOT CONFIRMED");

    // ---------- PB-13: babble writes its partial row over the unread head ----------
    reset_dut();
    rx_packet(64, 8'h00, 1);                       // head packet: rows 0..15 = 00 01 02 ...
    $display("T7 PB-13: head committed: rows %0d, free %0d", cnt(0), rx_free);
    mon0 = 1;
    rx_packet(66, 8'hB0, 0);
    mon0 = 0;                       // 64 + 2 bytes, then rejected (babble)
    bus(3'd2, 5'd0, 0);                            // bus read of the first row of the head
    head0 = last_rsp;
    $display("T7 PB-13: first row of the head packet after the babble: %h (expected 03020100)", head0);
    $display("T7 RESULT PB-13: %s", (head0[15:0] != 16'h0100) ? "head row overwritten by the babble (CONFIRMED)" : "head intact (NOT CONFIRMED)");

    // ---------- PB-08: transmit flush while the packet is being sent ----------
    reset_dut();
    for (int r = 0; r < 16; r++) bus(3'd1, 5'd2, 32'hA000_0000 + r);
    bus(3'd4, 5'd2, 0);
    $display("T7 PB-08: queue 2 rows %0d", cnt(2));
    txr_q = 2; txr_len = 64; txr_start = 1; @(posedge clk); txr_start = 0;
    repeat (8) begin @(posedge clk); src_pop = src_vld; end
    src_pop = 0;
    flush_q = 2; flush_vld = 1; @(posedge clk); flush_vld = 0; repeat (2) @(posedge clk);
    c_before = cnt(2);
    txr_commit = 1; @(posedge clk); txr_commit = 0; repeat (3) @(posedge clk);
    c_after = cnt(2);
    $display("T7 PB-08: rows after flush %0d, after the ACK commit %0d", c_before, c_after);
    $display("T7 RESULT PB-08: %s", (c_after > 32) ? "row count wraps after a flush during transmit (CONFIRMED)" : "NOT CONFIRMED");
    $finish;
  end
  initial begin #5ms; $display("T7 TIMEOUT"); $finish; end
endmodule
