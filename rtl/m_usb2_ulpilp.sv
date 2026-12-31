/*
 * Project      : USB 2.0 Controller
 * Author       : Nguyen Hung Quan (user)
 * AI Flow      : VLSIT RTL Generator AI Automation Flow
 * AI Flow Page : https://github.com/nguyenquanicd/VLSIT_RTL_Generator_AI_Model
 * Date         : 2026-11-20
 * Description  : ULPI low power wake detector in CLK-BUS (CDC-007, REQ-IF-006, TBD-005). It is
 *                always on, because the PHY may stop CLK-PHY in low power mode. dir is
 *                synchronized with the library synchronizer, as are LineState (data[1:0]) and the
 *                PHY interrupt (data[3]) of low power mode (DEC-071, BUG-080). When the line
 *                leaves its idle value, is SE0 before there is an idle value (BUG-081) or the
 *                interrupt is 1 for 4 CLK-BUS cycles, or when
 *                software requests a wake (i_wake_req), o_stp_lp is held at 1 until dir has been
 *                seen high and has dropped again, as in REF-007 section 3.9. i_wake_req is a level
 *                from the bus-side CSR (remote wake of a device, resume of a host port, DEC-022);
 *                one wake handshake is made for each low power period (reg_woke). o_stp_lp is ORed
 *                into o_ulpi_stp by the ULPI adapter; it is 0 while low power mode is not active.
 */
`timescale 1ns/1ps

module m_usb2_ulpilp #(
  localparam logic [31:0] LPARA_SYNC_W   = 1,
  localparam logic [31:0] LPARA_SYNC_RV  = 0,
  localparam logic [31:0] LPARA_CELL_2FF = 2,
  localparam logic [31:0] LPARA_LS_W     = 2,
  localparam logic [31:0] LPARA_CNT_W    = 2
) (
  // Clock and reset of the always-on logic
  input  wire        i_clk_bus,
  input  wire        i_rst_n_bus,

  // Asynchronous ULPI pins in low power mode
  input  wire        i_ulpi_dir,
  input  wire  [1:0] i_ulpi_ls,
  input  wire        i_ulpi_int,

  // Low power state and wake request
  input  wire        i_lp_active,
  input  wire        i_wake_req,

  // Wake outputs
  output logic       o_stp_lp,
  output logic       o_lp_sync
);

  // Internal signal declarations
  logic w_dir_sync;
  logic w_lp_sync;
  logic reg_stp;
  logic reg_seen_dir;
  logic reg_woke;
  logic w_woke_nxt;
  logic w_stp_nxt;
  logic w_seen_nxt;
  logic [LPARA_LS_W-1:0] w_ls_sync;
  logic w_int_sync;
  logic [1:0] reg_ls_prev;
  logic [1:0] reg_idle;
  logic [1:0] w_idle_nxt;
  logic [LPARA_CNT_W-1:0] reg_cnt;
  logic [LPARA_CNT_W-1:0] w_cnt_nxt;
  logic reg_armed;
  logic w_armed_nxt;
  logic reg_event;
  logic w_event;
  logic w_restart;
  logic w_line_wake;
  logic w_asleep;
  logic w_ls_stable;

  // Library synchronizers of the asynchronous direction pin, the low power flag of CLK-PHY, and
  // LineState and the interrupt of low power mode.
  m_vlsit_afifo_sync #(
    .PARA_AFIFO_SYNC_W       (LPARA_SYNC_W),
    .PARA_AFIFO_SYNC_RST_VAL (LPARA_SYNC_RV),
    .PARA_AFIFO_CELL_TYPE    (LPARA_CELL_2FF)
  ) u_sync_dir (
    .i_clk_dst   (i_clk_bus),
    .i_rst_n_dst (i_rst_n_bus),
    .i_data      (i_ulpi_dir),
    .o_data      (w_dir_sync)
  );

  m_vlsit_afifo_sync #(
    .PARA_AFIFO_SYNC_W       (LPARA_SYNC_W),
    .PARA_AFIFO_SYNC_RST_VAL (LPARA_SYNC_RV),
    .PARA_AFIFO_CELL_TYPE    (LPARA_CELL_2FF)
  ) u_sync_lp (
    .i_clk_dst   (i_clk_bus),
    .i_rst_n_dst (i_rst_n_bus),
    .i_data      (i_lp_active),
    .o_data      (w_lp_sync)
  );

  m_vlsit_afifo_sync #(
    .PARA_AFIFO_SYNC_W       (LPARA_LS_W),
    .PARA_AFIFO_SYNC_RST_VAL (LPARA_SYNC_RV),
    .PARA_AFIFO_CELL_TYPE    (LPARA_CELL_2FF)
  ) u_sync_ls (
    .i_clk_dst   (i_clk_bus),
    .i_rst_n_dst (i_rst_n_bus),
    .i_data      (i_ulpi_ls),
    .o_data      (w_ls_sync)
  );

  m_vlsit_afifo_sync #(
    .PARA_AFIFO_SYNC_W       (LPARA_SYNC_W),
    .PARA_AFIFO_SYNC_RST_VAL (LPARA_SYNC_RV),
    .PARA_AFIFO_CELL_TYPE    (LPARA_CELL_2FF)
  ) u_sync_int (
    .i_clk_dst   (i_clk_bus),
    .i_rst_n_dst (i_rst_n_bus),
    .i_data      (i_ulpi_int),
    .o_data      (w_int_sync)
  );

  // Line watch: while the PHY sleeps (dir high) a non-SE0 line that is stable for 4 cycles becomes
  // the idle value; a line away from idle, an SE0 before there is an idle value (BUG-081), or the
  // PHY interrupt on data[3], for 4 cycles is a wake.
  assign w_asleep    = w_lp_sync & w_dir_sync;
  assign w_event     = (reg_armed ? (w_ls_sync != reg_idle) : (w_ls_sync == 2'b00)) | w_int_sync;
  assign w_restart   = reg_stp | reg_woke | (w_event != reg_event);
  assign w_ls_stable = (w_ls_sync != 2'b00) & (w_ls_sync == reg_ls_prev);
  assign w_line_wake = w_event & w_asleep & ~w_restart & (reg_cnt == '1);

  // Next state of the line watch: one counter times the idle value (not armed) and the event; it
  // wraps to 0 when the idle value is taken.
  always_comb begin : p_com_line
    w_cnt_nxt   = reg_cnt;
    w_armed_nxt = reg_armed;
    w_idle_nxt  = reg_idle;
    casez ({w_asleep, w_restart, w_event, reg_armed, w_ls_stable})
      5'b0????: begin
        w_cnt_nxt   = '0;
        w_armed_nxt = 1'b0;
      end
      5'b11???: w_cnt_nxt = '0;
      5'b101??: w_cnt_nxt = reg_cnt + LPARA_CNT_W'(1);
      5'b10001: begin
        w_cnt_nxt   = reg_cnt + LPARA_CNT_W'(1);
        w_armed_nxt = (reg_cnt == '1);
        w_idle_nxt  = w_ls_sync;
      end
      5'b10000: w_cnt_nxt = '0;
      default:  w_cnt_nxt = reg_cnt;
    endcase
  end

  // Outputs: the wake pulse is the rising edge of dir while low power mode is active.
  assign o_lp_sync  = w_lp_sync;
  assign o_stp_lp   = reg_stp;

  // Wake handshake: set by the request while low power is active, cleared after dir rose and fell.
  always_comb begin : p_com_stp
    w_stp_nxt  = reg_stp;
    w_seen_nxt = reg_seen_dir;
    w_woke_nxt = reg_woke;
    if (!w_lp_sync) begin
      w_stp_nxt  = 1'b0;
      w_seen_nxt = 1'b0;
      w_woke_nxt = 1'b0;
    end else if (!reg_stp) begin
      w_stp_nxt  = (i_wake_req | w_line_wake) & ~reg_woke;
      w_seen_nxt = 1'b0;
    end else begin
      if (w_dir_sync)
        w_seen_nxt = 1'b1;
      if (reg_seen_dir & ~w_dir_sync) begin
        w_stp_nxt  = 1'b0;
        w_woke_nxt = 1'b1;
      end
    end
  end

  // State flops of the wake handshake.
  always_ff @(posedge i_clk_bus, negedge i_rst_n_bus) begin : p_ff_lp
    if (!i_rst_n_bus) begin
      reg_stp      <= 1'b0;
      reg_seen_dir <= 1'b0;
      reg_woke     <= 1'b0;
      reg_ls_prev  <= 2'b01;
      reg_idle     <= 2'b01;
      reg_cnt      <= '0;
      reg_armed    <= 1'b0;
      reg_event    <= 1'b0;
    end else begin
      reg_stp      <= w_stp_nxt;
      reg_seen_dir <= w_seen_nxt;
      reg_woke     <= w_woke_nxt;
      reg_ls_prev  <= w_ls_sync;
      reg_idle     <= w_idle_nxt;
      reg_cnt      <= w_cnt_nxt;
      reg_armed    <= w_armed_nxt;
      reg_event    <= w_event;
    end
  end

endmodule
