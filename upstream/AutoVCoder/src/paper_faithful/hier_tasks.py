"""Stage B task set: hierarchical designs of increasing size, each with a reference implementation, per-module
descriptions and exact headers, a self-checking testbench, and a mutant that the testbench must reject.

Families: ripple-carry adders (4/16/64 bit), carry-lookahead adders (16 bit: 2 levels, 64 bit: 3 levels),
PWM (counter + comparator), synchronous FIFO (memory + control), asynchronous FIFO (RAM + 2 synchronizers,
two clocks), UART transmitter (baud generator + FSM), accumulator CPU (5 submodules)."""

PREFIX = "Please act as a professional verilog designer.\n\n"


def M(name, header, desc, body):
    return {"name": name, "header": header, "desc": desc, "ref": header + "\n" + body.strip("\n") + "\nendmodule"}


# ------------------------------------------------------------------------------------------------ adders
FULL_ADDER = M("full_adder", "module full_adder(input a, input b, input cin, output s, output cout);",
               "Implement a 1-bit full adder. Inputs a, b and carry-in cin. Output s = a XOR b XOR cin, and carry-out "
               "cout = 1 when at least two of a, b, cin are 1. Purely combinational.",
               """
  assign s = a ^ b ^ cin;
  assign cout = (a & b) | (a & cin) | (b & cin);
""")


def rca(n):
    return M(f"rca{n}", f"module rca{n}(input [{n-1}:0] a, input [{n-1}:0] b, input cin, output [{n-1}:0] sum, output cout);",
             f"Implement a {n}-bit ripple-carry adder: sum = a + b + cin (lower {n} bits) and cout = the carry out of "
             f"the most significant bit. Build it structurally from {n} instances of the 1-bit full_adder module, "
             f"chaining the carries: bit 0 takes cin, the carry out of bit i is the carry in of bit i+1, and the carry "
             f"out of bit {n-1} drives cout. Purely combinational.",
             f"""
  wire [{n}:0] c;
  assign c[0] = cin;
  genvar i;
  generate for (i = 0; i < {n}; i = i + 1) begin : fa
    full_adder u_fa (.a(a[i]), .b(b[i]), .cin(c[i]), .s(sum[i]), .cout(c[i+1]));
  end endgenerate
  assign cout = c[{n}];
""")


CLA4 = M("cla4", "module cla4(input [3:0] a, input [3:0] b, input cin, output [3:0] sum, output P, output G);",
         "Implement a 4-bit carry-lookahead adder block. For each bit, propagate p[i] = a[i] XOR b[i] and generate "
         "g[i] = a[i] AND b[i]. The carries are computed by lookahead, not rippled: c0 = cin, c1 = g0 | p0&c0, "
         "c2 = g1 | p1&g0 | p1&p0&c0, c3 = g2 | p2&g1 | p2&p1&g0 | p2&p1&p0&c0, and sum[i] = p[i] XOR c[i]. The block "
         "also outputs the group propagate P = p3&p2&p1&p0 and the group generate G = g3 | p3&g2 | p3&p2&g1 | "
         "p3&p2&p1&g0. It has no carry-out port. Purely combinational.",
         """
  wire [3:0] p = a ^ b;
  wire [3:0] g = a & b;
  wire [3:0] c;
  assign c[0] = cin;
  assign c[1] = g[0] | (p[0] & cin);
  assign c[2] = g[1] | (p[1] & g[0]) | (p[1] & p[0] & cin);
  assign c[3] = g[2] | (p[2] & g[1]) | (p[2] & p[1] & g[0]) | (p[2] & p[1] & p[0] & cin);
  assign sum = p ^ c;
  assign P = &p;
  assign G = g[3] | (p[3] & g[2]) | (p[3] & p[2] & g[1]) | (p[3] & p[2] & p[1] & g[0]);
""")

CLA_LCU = M("cla_lcu", "module cla_lcu(input [3:0] p, input [3:0] g, input cin, output [3:0] c, output P, output G);",
            "Implement a carry-lookahead unit for four groups. Inputs: group propagates p[3:0], group generates g[3:0] "
            "and carry-in cin. Output c[3:0] is the carry into each group: c[0] = cin, c[1] = g[0] | p[0]&cin, "
            "c[2] = g[1] | p[1]&g[0] | p[1]&p[0]&cin, c[3] = g[2] | p[2]&g[1] | p[2]&p[1]&g[0] | p[2]&p[1]&p[0]&cin. "
            "It also outputs P = p[3]&p[2]&p[1]&p[0] and G = g[3] | p[3]&g[2] | p[3]&p[2]&g[1] | p[3]&p[2]&p[1]&g[0]. "
            "Purely combinational.",
            """
  assign c[0] = cin;
  assign c[1] = g[0] | (p[0] & cin);
  assign c[2] = g[1] | (p[1] & g[0]) | (p[1] & p[0] & cin);
  assign c[3] = g[2] | (p[2] & g[1]) | (p[2] & p[1] & g[0]) | (p[2] & p[1] & p[0] & cin);
  assign P = &p;
  assign G = g[3] | (p[3] & g[2]) | (p[3] & p[2] & g[1]) | (p[3] & p[2] & p[1] & g[0]);
""")

_CLA16_BODY = """
  wire [3:0] pg, gg, c;
  cla_lcu u_lcu (.p(pg), .g(gg), .cin(cin), .c(c), .P(P), .G(G));
  genvar i;
  generate for (i = 0; i < 4; i = i + 1) begin : blk
    cla4 u_cla4 (.a(a[4*i+3:4*i]), .b(b[4*i+3:4*i]), .cin(c[i]), .sum(sum[4*i+3:4*i]), .P(pg[i]), .G(gg[i]));
  end endgenerate
"""
CLA16 = M("cla16", "module cla16(input [15:0] a, input [15:0] b, input cin, output [15:0] sum, output P, output G);",
          "Implement a 16-bit carry-lookahead block from four cla4 blocks and one cla_lcu. Block i adds bits 4i+3..4i. "
          "The cla_lcu takes the four blocks' P and G outputs (block i on bit i) and cin; its carry output c[i] is the "
          "carry-in of block i. The module outputs sum[15:0] and passes the cla_lcu's P and G out as its own group "
          "propagate and generate. It has no carry-out port. Purely combinational.", _CLA16_BODY)

CLA_ADDER16 = M("cla_adder16",
                "module cla_adder16(input [15:0] a, input [15:0] b, input cin, output [15:0] sum, output cout);",
                "Implement a 16-bit carry-lookahead adder: sum = a + b + cin (lower 16 bits) and cout = the carry out. "
                "Build it from four cla4 blocks and one cla_lcu: block i adds bits 4i+3..4i, the cla_lcu takes the "
                "blocks' P and G outputs (block i on bit i) and cin, its carry output c[i] is block i's carry-in, and "
                "cout = G | (P & cin) using the cla_lcu's P and G. Purely combinational.",
                """
  wire [3:0] pg, gg, c;
  wire P, G;
  cla_lcu u_lcu (.p(pg), .g(gg), .cin(cin), .c(c), .P(P), .G(G));
  genvar i;
  generate for (i = 0; i < 4; i = i + 1) begin : blk
    cla4 u_cla4 (.a(a[4*i+3:4*i]), .b(b[4*i+3:4*i]), .cin(c[i]), .sum(sum[4*i+3:4*i]), .P(pg[i]), .G(gg[i]));
  end endgenerate
  assign cout = G | (P & cin);
""")

CLA_ADDER64 = M("cla_adder64",
                "module cla_adder64(input [63:0] a, input [63:0] b, input cin, output [63:0] sum, output cout);",
                "Implement a 64-bit carry-lookahead adder: sum = a + b + cin (lower 64 bits) and cout = the carry out. "
                "Build it from four cla16 blocks and one cla_lcu: block i adds bits 16i+15..16i, the cla_lcu takes the "
                "blocks' P and G outputs (block i on bit i) and cin, its carry output c[i] is block i's carry-in, and "
                "cout = G | (P & cin) using the cla_lcu's P and G. Each cla16 is itself built from four cla4 blocks and "
                "one cla_lcu. Purely combinational.",
                """
  wire [3:0] pg, gg, c;
  wire P, G;
  cla_lcu u_lcu (.p(pg), .g(gg), .cin(cin), .c(c), .P(P), .G(G));
  genvar i;
  generate for (i = 0; i < 4; i = i + 1) begin : blk
    cla16 u_cla16 (.a(a[16*i+15:16*i]), .b(b[16*i+15:16*i]), .cin(c[i]), .sum(sum[16*i+15:16*i]), .P(pg[i]), .G(gg[i]));
  end endgenerate
  assign cout = G | (P & cin);
""")


def tb_adder(top, n):
    return f"""
module tb;
  reg [{n-1}:0] a, b; reg cin;
  wire [{n-1}:0] s_dut, s_ref; wire c_dut, c_ref;
  integer i, errors, seed;
  {top} dut (.a(a), .b(b), .cin(cin), .sum(s_dut), .cout(c_dut));
  ref_{top} refm (.a(a), .b(b), .cin(cin), .sum(s_ref), .cout(c_ref));
  initial begin
    errors = 0; seed = 7;
    for (i = 0; i < 3000; i = i + 1) begin
      a = {{$random(seed), $random(seed)}}; b = {{$random(seed), $random(seed)}}; cin = $random(seed);
      if (i == 0) begin a = 0; b = 0; cin = 0; end
      if (i == 1) begin a = {{{n}{{1'b1}}}}; b = 1; cin = 0; end
      if (i == 2) begin a = {{{n}{{1'b1}}}}; b = {{{n}{{1'b1}}}}; cin = 1; end
      if (i == 3) begin a = {{{n}{{1'b1}}}}; b = 0; cin = 1; end
      #1;
      if (s_dut !== s_ref || c_dut !== c_ref) begin
        errors = errors + 1;
        if (errors <= 3) $display("MISMATCH a=%h b=%h cin=%b dut=%b_%h ref=%b_%h", a, b, cin, c_dut, s_dut, c_ref, s_ref);
      end
    end
    if (errors == 0) $display("ALL_TESTS_PASSED"); else $display("FAILED errors=%0d", errors);
    $finish;
  end
endmodule
"""


# ------------------------------------------------------------------------------------------------ PWM
COUNTER8 = M("counter8", "module counter8(input clk, input rst, output reg [7:0] count);",
             "Implement an 8-bit free-running up-counter. On every rising edge of clk, count increments by 1 and wraps "
             "from 255 to 0. rst is synchronous and active-high: on a rising edge with rst = 1, count becomes 0.",
             """
  always @(posedge clk) begin
    if (rst) count <= 8'd0;
    else count <= count + 8'd1;
  end
""")
COMPARATOR8 = M("comparator8", "module comparator8(input [7:0] a, input [7:0] b, output lt);",
                "Implement an 8-bit unsigned comparator: lt = 1 when a < b, otherwise 0. Purely combinational.",
                "\n  assign lt = (a < b);\n")
PWM8 = M("pwm8", "module pwm8(input clk, input rst, input [7:0] duty, output pwm_out);",
         "Implement an 8-bit PWM generator. An internal 8-bit counter increments on every rising edge of clk and wraps "
         "from 255 to 0; rst (synchronous, active-high) clears it to 0. pwm_out = 1 while the counter value is less "
         "than duty and 0 otherwise, so duty = 0 gives a constant 0. pwm_out is combinational from the counter value "
         "and duty. Build it from one counter8 instance and one comparator8 instance (a = counter value, b = duty).",
         """
  wire [7:0] count;
  counter8 u_cnt (.clk(clk), .rst(rst), .count(count));
  comparator8 u_cmp (.a(count), .b(duty), .lt(pwm_out));
""")


def tb_pwm(top):
    return f"""
module tb;
  reg clk, rst; reg [7:0] duty;
  wire o_dut, o_ref;
  integer i, errors, seed;
  {top} dut (.clk(clk), .rst(rst), .duty(duty), .pwm_out(o_dut));
  ref_{top} refm (.clk(clk), .rst(rst), .duty(duty), .pwm_out(o_ref));
  always #5 clk = ~clk;
  initial begin
    clk = 0; rst = 1; duty = 8'd77; errors = 0; seed = 9;
    repeat (3) @(negedge clk);
    rst = 0;
    for (i = 0; i < 3000; i = i + 1) begin
      @(negedge clk);
      if (o_dut !== o_ref) begin
        errors = errors + 1;
        if (errors <= 3) $display("MISMATCH cycle %0d duty=%0d dut=%b ref=%b", i, duty, o_dut, o_ref);
      end
      if (($random(seed) & 255) == 0) duty = $random(seed);
      if (i == 1000) duty = 8'd0;
      if (i == 1300) duty = 8'd255;
      if (i == 1600) duty = 8'd1;
      rst = (i == 2000);
    end
    if (errors == 0) $display("ALL_TESTS_PASSED"); else $display("FAILED errors=%0d", errors);
    $finish;
  end
endmodule
"""


# ------------------------------------------------------------------------------------------------ sync FIFO
FIFO_MEM = M("fifo_mem",
             "module fifo_mem(input clk, input we, input [3:0] waddr, input [7:0] wdata, input re, input [3:0] raddr, output reg [7:0] rdata);",
             "Implement a 16-entry, 8-bit memory with one write port and one read port, both synchronous to clk. On a "
             "rising edge with we = 1, mem[waddr] <= wdata. On a rising edge with re = 1, rdata <= mem[raddr]; "
             "otherwise rdata keeps its value.",
             """
  reg [7:0] mem [0:15];
  always @(posedge clk) begin
    if (we) mem[waddr] <= wdata;
    if (re) rdata <= mem[raddr];
  end
""")
FIFO_CTRL = M("fifo_ctrl",
              "module fifo_ctrl(input clk, input rst, input wr_en, input rd_en, output we, output re, output [3:0] waddr, output [3:0] raddr, output full, output empty);",
              "Implement the pointer and flag logic of a 16-entry synchronous FIFO. Keep a 5-bit write pointer and a "
              "5-bit read pointer, both cleared to 0 by a synchronous active-high rst. empty = 1 when the two pointers "
              "are equal; full = 1 when their low 4 bits are equal and their top bits differ. we = wr_en & ~full and "
              "re = rd_en & ~empty (combinational). On a rising edge, the write pointer increments when we = 1 and the "
              "read pointer increments when re = 1; both can happen in the same cycle. waddr and raddr are the low 4 "
              "bits of the write and read pointers.",
              """
  reg [4:0] wptr, rptr;
  assign empty = (wptr == rptr);
  assign full = (wptr[4] != rptr[4]) && (wptr[3:0] == rptr[3:0]);
  assign we = wr_en & ~full;
  assign re = rd_en & ~empty;
  assign waddr = wptr[3:0];
  assign raddr = rptr[3:0];
  always @(posedge clk) begin
    if (rst) begin
      wptr <= 5'd0;
      rptr <= 5'd0;
    end else begin
      if (we) wptr <= wptr + 5'd1;
      if (re) rptr <= rptr + 5'd1;
    end
  end
""")
SYNC_FIFO = M("sync_fifo",
              "module sync_fifo(input clk, input rst, input wr_en, input [7:0] wr_data, input rd_en, output [7:0] rd_data, output full, output empty);",
              "Implement a synchronous FIFO, 8 bits wide and 16 entries deep, with one clock clk and a synchronous "
              "active-high reset rst. A write happens on a rising edge when wr_en = 1 and the FIFO is not full; a read "
              "happens when rd_en = 1 and the FIFO is not empty; both can happen in the same cycle (full and empty are "
              "judged before the edge). On a read, rd_data is loaded with the oldest word at that rising edge; "
              "otherwise rd_data holds its value. full = 1 when 16 words are stored and empty = 1 when none are. Build "
              "it from one fifo_mem instance (storage) and one fifo_ctrl instance (pointers, flags, and the write and "
              "read enables).",
              """
  wire we, re;
  wire [3:0] waddr, raddr;
  fifo_ctrl u_ctrl (.clk(clk), .rst(rst), .wr_en(wr_en), .rd_en(rd_en), .we(we), .re(re), .waddr(waddr), .raddr(raddr), .full(full), .empty(empty));
  fifo_mem u_mem (.clk(clk), .we(we), .waddr(waddr), .wdata(wr_data), .re(re), .raddr(raddr), .rdata(rd_data));
""")


def tb_sync_fifo(top):
    return f"""
module tb;
  reg clk, rst, wr_en, rd_en, check_rd; reg [7:0] wr_data;
  wire [7:0] rd_dut, rd_ref; wire f_dut, f_ref, e_dut, e_ref;
  integer i, ph, errors, seed;
  {top} dut (.clk(clk), .rst(rst), .wr_en(wr_en), .wr_data(wr_data), .rd_en(rd_en), .rd_data(rd_dut), .full(f_dut), .empty(e_dut));
  ref_{top} refm (.clk(clk), .rst(rst), .wr_en(wr_en), .wr_data(wr_data), .rd_en(rd_en), .rd_data(rd_ref), .full(f_ref), .empty(e_ref));
  always #5 clk = ~clk;
  initial begin
    clk = 0; rst = 1; wr_en = 0; rd_en = 0; wr_data = 0; check_rd = 0; errors = 0; seed = 13;
    repeat (3) @(negedge clk);
    rst = 0;
    for (i = 0; i < 4000; i = i + 1) begin
      @(negedge clk);
      if (f_dut !== f_ref || e_dut !== e_ref || (check_rd && rd_dut !== rd_ref)) begin
        errors = errors + 1;
        if (errors <= 3) $display("MISMATCH cycle %0d full %b/%b empty %b/%b rd %h/%h", i, f_dut, f_ref, e_dut, e_ref, rd_dut, rd_ref);
      end
      ph = (i / 250) % 4;
      wr_en = (ph == 0) ? (($random(seed) & 3) != 0) : (ph == 1) ? (($random(seed) & 3) == 0) : (ph == 2) ? $random(seed) : 1'b1;
      rd_en = (ph == 0) ? (($random(seed) & 3) == 0) : (ph == 1) ? (($random(seed) & 3) != 0) : (ph == 2) ? $random(seed) : 1'b1;
      wr_data = $random(seed);
      check_rd = rd_en && !e_ref;
    end
    if (errors == 0) $display("ALL_TESTS_PASSED"); else $display("FAILED errors=%0d", errors);
    $finish;
  end
endmodule
"""


# ------------------------------------------------------------------------------------------------ async FIFO
DP_RAM = M("dual_port_RAM",
           "module dual_port_RAM #(parameter DEPTH = 16, parameter WIDTH = 8) (input wclk, input wenc, input [$clog2(DEPTH)-1:0] waddr, input [WIDTH-1:0] wdata, input rclk, input renc, input [$clog2(DEPTH)-1:0] raddr, output reg [WIDTH-1:0] rdata);",
           "Implement a dual-port RAM with parameters DEPTH and WIDTH. Writes are synchronous to wclk: on a rising edge "
           "of wclk with wenc = 1, RAM[waddr] <= wdata. Reads are synchronous to rclk: on a rising edge of rclk with "
           "renc = 1, rdata <= RAM[raddr]; otherwise rdata holds its value.",
           """
  reg [WIDTH-1:0] mem [0:DEPTH-1];
  always @(posedge wclk) if (wenc) mem[waddr] <= wdata;
  always @(posedge rclk) if (renc) rdata <= mem[raddr];
""")
SYNC_2FF = M("sync_2ff", "module sync_2ff #(parameter W = 5) (input clk, input rstn, input [W-1:0] d, output reg [W-1:0] q);",
             "Implement a W-bit two-flip-flop synchronizer into the clk domain. On each rising edge of clk, d is "
             "captured into a first register and the first register is copied into q. rstn is an asynchronous "
             "active-low reset that clears both registers to 0.",
             """
  reg [W-1:0] q1;
  always @(posedge clk or negedge rstn) begin
    if (!rstn) begin
      q1 <= {W{1'b0}};
      q <= {W{1'b0}};
    end else begin
      q1 <= d;
      q <= q1;
    end
  end
""")
ASYN_FIFO = M("asyn_fifo",
              "module asyn_fifo #(parameter WIDTH = 8, parameter DEPTH = 16) (input wclk, input rclk, input wrstn, input rrstn, input winc, input rinc, input [WIDTH-1:0] wdata, output wfull, output rempty, output [WIDTH-1:0] rdata);",
              "Implement an asynchronous FIFO with parameters WIDTH = 8 and DEPTH = 16 and two independent clock "
              "domains. The write side is clocked by wclk with asynchronous active-low reset wrstn; the read side is "
              "clocked by rclk with asynchronous active-low reset rrstn. A write happens on a rising wclk edge when "
              "winc = 1 and wfull = 0. A read happens on a rising rclk edge when rinc = 1 and rempty = 0, and loads "
              "rdata with the oldest word. Use binary read and write pointers of log2(DEPTH)+1 bits and their Gray-code "
              "versions. Pass the read pointer's Gray code into the write domain through one sync_2ff and the write "
              "pointer's Gray code into the read domain through another sync_2ff. rempty = 1 when the read Gray pointer "
              "equals the synchronized write Gray pointer. wfull = 1 when the write Gray pointer equals the synchronized "
              "read Gray pointer with its two most significant bits inverted. Store the data in a dual_port_RAM "
              "instance addressed by the low log2(DEPTH) bits of the binary pointers.",
              """
  localparam AW = $clog2(DEPTH);
  reg [AW:0] wbin, rbin;
  wire [AW:0] wgray = wbin ^ (wbin >> 1);
  wire [AW:0] rgray = rbin ^ (rbin >> 1);
  wire [AW:0] rgray_w, wgray_r;
  wire wen = winc & ~wfull;
  wire ren = rinc & ~rempty;
  always @(posedge wclk or negedge wrstn) if (!wrstn) wbin <= 0; else if (wen) wbin <= wbin + 1'b1;
  always @(posedge rclk or negedge rrstn) if (!rrstn) rbin <= 0; else if (ren) rbin <= rbin + 1'b1;
  sync_2ff #(.W(AW+1)) u_r2w (.clk(wclk), .rstn(wrstn), .d(rgray), .q(rgray_w));
  sync_2ff #(.W(AW+1)) u_w2r (.clk(rclk), .rstn(rrstn), .d(wgray), .q(wgray_r));
  assign wfull = (wgray == {~rgray_w[AW:AW-1], rgray_w[AW-2:0]});
  assign rempty = (rgray == wgray_r);
  dual_port_RAM #(.DEPTH(DEPTH), .WIDTH(WIDTH)) u_ram (.wclk(wclk), .wenc(wen), .waddr(wbin[AW-1:0]), .wdata(wdata), .rclk(rclk), .renc(ren), .raddr(rbin[AW-1:0]), .rdata(rdata));
""")


def tb_asyn_fifo(top):
    # scoreboard: latency-tolerant; the testbench never writes when wfull=1 or reads when rempty=1, so a wrong flag
    # shows up as lost, duplicated or invented data
    return f"""
module tb;
  reg wclk, rclk, wrstn, rrstn, winc, rinc; reg [7:0] wdata, v;
  wire [7:0] rdata; wire wfull, rempty;
  reg [7:0] q [0:8191];
  integer wcount, rcount, errors, wseed, rseed, phase, saw_full, rd_pending;
  {top} #(.WIDTH(8), .DEPTH(16)) dut (.wclk(wclk), .rclk(rclk), .wrstn(wrstn), .rrstn(rrstn), .winc(winc), .rinc(rinc), .wdata(wdata), .wfull(wfull), .rempty(rempty), .rdata(rdata));
  always #5 wclk = ~wclk;
  always #8.5 rclk = ~rclk;
  initial begin
    wclk = 0; rclk = 0; wrstn = 0; rrstn = 0; winc = 0; rinc = 0; wdata = 0;
    wcount = 0; rcount = 0; errors = 0; wseed = 11; rseed = 23; phase = 0; saw_full = 0; rd_pending = 0;
    #100 wrstn = 1; rrstn = 1;
    #3000 phase = 1;
    #3000 phase = 2;
    #6000 phase = 3;
    #3000;
    if (errors == 0 && rcount == wcount && wcount > 100 && saw_full) $display("ALL_TESTS_PASSED");
    else $display("FAILED errors=%0d writes=%0d reads=%0d saw_full=%0d", errors, wcount, rcount, saw_full);
    $finish;
  end
  always @(negedge wclk) begin
    winc = 0;
    if (wrstn) begin
      if (wfull === 1'b1) saw_full = 1;
      if (phase < 3 && wfull === 1'b0 && wcount < 8000 &&
          ((phase == 0) ? (($random(wseed) & 3) != 0) : (phase == 1) ? (($random(wseed) & 3) == 0) : (($random(wseed) & 1) == 1))) begin
        v = $random(wseed); winc = 1; wdata = v; q[wcount] = v; wcount = wcount + 1;
      end
    end
  end
  always @(negedge rclk) begin
    if (rd_pending) begin
      if (rdata !== q[rcount]) begin
        errors = errors + 1;
        if (errors <= 3) $display("MISMATCH read %0d got %h expected %h", rcount, rdata, q[rcount]);
      end
      rcount = rcount + 1;
    end
    rd_pending = 0; rinc = 0;
    if (rrstn && rempty === 1'b0 &&
        ((phase == 0) ? (($random(rseed) & 3) == 0) : (phase == 1) ? (($random(rseed) & 3) != 0) : (phase == 2) ? (($random(rseed) & 1) == 1) : 1)) begin
      rinc = 1; rd_pending = 1;
    end
  end
endmodule
"""


# ------------------------------------------------------------------------------------------------ UART TX
BAUD_GEN = M("baud_gen", "module baud_gen #(parameter CLKS_PER_BIT = 8) (input clk, input rst, input en, output tick);",
             "Implement a baud-rate tick generator. A counter counts clock cycles while en = 1; when en = 0 or rst = 1 "
             "(synchronous, active-high) the counter is cleared to 0. tick = 1 for one cycle when en = 1 and the "
             "counter equals CLKS_PER_BIT - 1, and on that rising edge the counter wraps to 0. So while enabled, tick "
             "pulses once every CLKS_PER_BIT clock cycles.",
             """
  reg [15:0] cnt;
  wire last = (cnt == CLKS_PER_BIT - 1);
  always @(posedge clk) begin
    if (rst || !en) cnt <= 16'd0;
    else if (last) cnt <= 16'd0;
    else cnt <= cnt + 16'd1;
  end
  assign tick = en & last;
""")
TX_FSM = M("tx_fsm", "module tx_fsm(input clk, input rst, input start, input [7:0] data, input tick, output reg tx, output reg busy);",
           "Implement the controller of a UART transmitter (8 data bits, no parity, 1 stop bit) that advances one bit "
           "per tick. rst is synchronous and active-high and returns it to idle. In idle, tx = 1 and busy = 0. On a "
           "rising edge with start = 1 in idle, it latches data, sets busy = 1 and drives tx = 0 (the start bit). On "
           "each later rising edge where tick = 1, it moves to the next bit: data bits 0 to 7 (least significant "
           "first), then the stop bit (tx = 1). On the tick that ends the stop bit, it returns to idle and clears busy.",
           """
  localparam IDLE = 2'd0, START = 2'd1, DATA = 2'd2, STOP = 2'd3;
  reg [1:0] state;
  reg [7:0] shreg;
  reg [2:0] idx;
  always @(posedge clk) begin
    if (rst) begin
      state <= IDLE; tx <= 1'b1; busy <= 1'b0; shreg <= 8'd0; idx <= 3'd0;
    end else begin
      case (state)
        IDLE: if (start) begin shreg <= data; busy <= 1'b1; tx <= 1'b0; state <= START; end
        START: if (tick) begin tx <= shreg[0]; shreg <= {1'b0, shreg[7:1]}; idx <= 3'd0; state <= DATA; end
        DATA: if (tick) begin
          if (idx == 3'd7) begin tx <= 1'b1; state <= STOP; end
          else begin tx <= shreg[0]; shreg <= {1'b0, shreg[7:1]}; idx <= idx + 3'd1; end
        end
        STOP: if (tick) begin busy <= 1'b0; state <= IDLE; end
      endcase
    end
  end
""")
UART_TX = M("uart_tx", "module uart_tx #(parameter CLKS_PER_BIT = 8) (input clk, input rst, input start, input [7:0] data, output tx, output busy);",
            "Implement a UART transmitter: 8 data bits sent least significant bit first, no parity, one stop bit, each "
            "bit lasting CLKS_PER_BIT clock cycles (default 8). rst is synchronous and active-high. When idle, tx = 1 "
            "and busy = 0. A rising edge of clk with start = 1 and busy = 0 accepts data (it is latched, so data may "
            "change afterwards), sets busy = 1 and begins the frame: a start bit (tx = 0), the 8 data bits, then a stop "
            "bit (tx = 1). busy returns to 0 when the stop bit ends. Build it from one baud_gen instance, enabled by "
            "busy, and one tx_fsm instance that advances on the baud_gen tick.",
            """
  wire tick;
  baud_gen #(.CLKS_PER_BIT(CLKS_PER_BIT)) u_baud (.clk(clk), .rst(rst), .en(busy), .tick(tick));
  tx_fsm u_fsm (.clk(clk), .rst(rst), .start(start), .data(data), .tick(tick), .tx(tx), .busy(busy));
""")


def tb_uart(top):
    # protocol-level receiver: resynchronizes on each start bit, samples mid-bit
    return f"""
module tb;
  reg clk, rst, start; reg [7:0] data, rx;
  wire tx, busy;
  reg [7:0] expq [0:255];
  integer sent, got, errors, seed, k, k2, t;
  {top} #(.CLKS_PER_BIT(8)) dut (.clk(clk), .rst(rst), .start(start), .data(data), .tx(tx), .busy(busy));
  always #5 clk = ~clk;
  initial begin
    clk = 0; rst = 1; start = 0; data = 0; sent = 0; got = 0; errors = 0; seed = 5;
    repeat (4) @(negedge clk);
    rst = 0;
    repeat (4) @(negedge clk);
    if (tx !== 1'b1) begin errors = errors + 1; $display("idle tx is not 1"); end
    for (k = 0; k < 40; k = k + 1) begin
      t = 0;
      while (busy !== 1'b0 && t < 400) begin @(negedge clk); t = t + 1; end
      if (t >= 400) begin $display("FAILED busy stuck"); $finish; end
      repeat ($random(seed) & 3) @(negedge clk);
      data = $random(seed); expq[sent] = data; sent = sent + 1; start = 1;
      @(negedge clk);
      start = 0; data = $random(seed);
      t = 0;
      while (busy !== 1'b1 && t < 3) begin @(negedge clk); t = t + 1; end
      if (busy !== 1'b1) begin errors = errors + 1; if (errors <= 3) $display("busy not asserted"); end
    end
    t = 0;
    while (busy !== 1'b0 && t < 400) begin @(negedge clk); t = t + 1; end
    repeat (20) @(negedge clk);
    if (errors == 0 && got == sent) $display("ALL_TESTS_PASSED");
    else $display("FAILED errors=%0d sent=%0d received=%0d", errors, sent, got);
    $finish;
  end
  initial begin
    @(negedge rst);
    @(negedge clk);
    forever begin
      @(negedge tx);
      repeat (4) @(negedge clk);
      if (tx !== 1'b0) begin errors = errors + 1; if (errors <= 3) $display("bad start bit"); end
      for (k2 = 0; k2 < 8; k2 = k2 + 1) begin repeat (8) @(negedge clk); rx[k2] = tx; end
      repeat (8) @(negedge clk);
      if (tx !== 1'b1) begin errors = errors + 1; if (errors <= 3) $display("bad stop bit"); end
      if (rx !== expq[got]) begin errors = errors + 1; if (errors <= 3) $display("MISMATCH byte %0d got %h expected %h", got, rx, expq[got]); end
      got = got + 1;
    end
  end
endmodule
"""


# ------------------------------------------------------------------------------------------------ accumulator CPU
PC_REG = M("pc_reg", "module pc_reg(input clk, input rst, input load, input [4:0] target, output reg [4:0] pc);",
           "Implement a 5-bit program counter. rst is synchronous and active-high: on a rising edge with rst = 1, pc "
           "becomes 0. Otherwise, on each rising edge, pc becomes target when load = 1, or pc + 1 (wrapping from 31 to "
           "0) when load = 0.",
           """
  always @(posedge clk) begin
    if (rst) pc <= 5'd0;
    else if (load) pc <= target;
    else pc <= pc + 5'd1;
  end
""")
DECODER = M("decoder", "module decoder(input [2:0] opcode, input acc_zero, output reg acc_we, output reg [2:0] alu_op, output reg pc_load);",
            "Implement the instruction decoder of a small accumulator CPU. Inputs: opcode[2:0] and acc_zero (1 when the "
            "accumulator is 0). Opcodes: 000 NOP, 001 LDI, 010 ADD, 011 SUB, 100 AND, 101 XOR, 110 JMP, 111 JZ. "
            "acc_we = 1 for opcodes 001 to 101 and 0 otherwise. alu_op = opcode. pc_load = 1 for JMP, and for JZ when "
            "acc_zero = 1; otherwise 0. Purely combinational.",
            """
  always @(*) begin
    alu_op = opcode;
    acc_we = (opcode >= 3'b001) && (opcode <= 3'b101);
    pc_load = (opcode == 3'b110) || ((opcode == 3'b111) && acc_zero);
  end
""")
ALU = M("alu", "module alu(input [2:0] op, input [7:0] a, input [7:0] b, output reg [7:0] y);",
        "Implement an 8-bit ALU. Inputs op[2:0], a[7:0] and b[7:0]; output y[7:0]. op = 001: y = b; 010: y = a + b; "
        "011: y = a - b; 100: y = a & b; 101: y = a ^ b; any other op: y = a. Results wrap modulo 256. Purely "
        "combinational.",
        """
  always @(*) begin
    case (op)
      3'b001: y = b;
      3'b010: y = a + b;
      3'b011: y = a - b;
      3'b100: y = a & b;
      3'b101: y = a ^ b;
      default: y = a;
    endcase
  end
""")
ACC_REG = M("acc_reg", "module acc_reg(input clk, input rst, input we, input [7:0] d, output reg [7:0] q);",
            "Implement an 8-bit accumulator register. rst is synchronous and active-high and clears q to 0. Otherwise, "
            "on a rising edge with we = 1, q <= d; with we = 0, q holds its value.",
            """
  always @(posedge clk) begin
    if (rst) q <= 8'd0;
    else if (we) q <= d;
  end
""")
ACC_CPU = M("acc_cpu", "module acc_cpu(input clk, input rst, input [7:0] instr, output [4:0] pc, output [7:0] acc);",
            "Implement a single-cycle 8-bit accumulator CPU. The environment supplies the instruction at the current "
            "program counter on instr[7:0] (combinationally, instr = memory[pc]). opcode = instr[7:5] and imm = "
            "instr[4:0] zero-extended to 8 bits. Each rising edge of clk executes one instruction: 000 NOP; 001 LDI "
            "(acc = imm); 010 ADD (acc = acc + imm); 011 SUB (acc = acc - imm); 100 AND (acc = acc & imm); 101 XOR "
            "(acc = acc ^ imm); 110 JMP (pc = imm); 111 JZ (pc = imm if acc == 0, otherwise pc + 1). All other "
            "instructions set pc = pc + 1. pc is 5 bits and wraps; arithmetic wraps modulo 256. rst is synchronous and "
            "active-high and clears pc and acc to 0. The outputs are the current pc[4:0] and acc[7:0]. Build it from "
            "one pc_reg, one decoder, one alu (a = acc, b = imm) and one acc_reg instance.",
            """
  wire acc_we, pc_load;
  wire [2:0] alu_op;
  wire [7:0] alu_y;
  wire [7:0] imm = {3'b000, instr[4:0]};
  decoder u_dec (.opcode(instr[7:5]), .acc_zero(acc == 8'd0), .acc_we(acc_we), .alu_op(alu_op), .pc_load(pc_load));
  alu u_alu (.op(alu_op), .a(acc), .b(imm), .y(alu_y));
  acc_reg u_acc (.clk(clk), .rst(rst), .we(acc_we), .d(alu_y), .q(acc));
  pc_reg u_pc (.clk(clk), .rst(rst), .load(pc_load), .target(instr[4:0]), .pc(pc));
""")


def tb_cpu(top):
    return f"""
module tb;
  reg clk, rst; reg [7:0] imem [0:31];
  wire [4:0] pc_d, pc_r; wire [7:0] acc_d, acc_r;
  wire [7:0] instr_d = imem[pc_d];
  wire [7:0] instr_r = imem[pc_r];
  integer p, i, j, errors, seed;
  {top} dut (.clk(clk), .rst(rst), .instr(instr_d), .pc(pc_d), .acc(acc_d));
  ref_{top} refm (.clk(clk), .rst(rst), .instr(instr_r), .pc(pc_r), .acc(acc_r));
  always #5 clk = ~clk;
  initial begin
    clk = 0; rst = 1; errors = 0; seed = 3;
    for (p = 0; p < 12; p = p + 1) begin
      for (j = 0; j < 32; j = j + 1) begin
        imem[j] = $random(seed);
        if (p % 2 == 0 && imem[j][7:6] == 2'b11) imem[j][7] = 1'b0;
      end
      rst = 1;
      repeat (2) @(negedge clk);
      rst = 0;
      for (i = 0; i < 150; i = i + 1) begin
        @(negedge clk);
        if (pc_d !== pc_r || acc_d !== acc_r) begin
          errors = errors + 1;
          if (errors <= 3) $display("MISMATCH program %0d cycle %0d pc %h/%h acc %h/%h", p, i, pc_d, pc_r, acc_d, acc_r);
        end
      end
    end
    if (errors == 0) $display("ALL_TESTS_PASSED"); else $display("FAILED errors=%0d", errors);
    $finish;
  end
endmodule
"""


# ------------------------------------------------------------------------------------------------ task list
# modules: bottom-up, top last. children: direct submodules of each module (used for level-3 prompts).
TASKS = []


def T(name, family, kind, modules, children, tb, compare, mutant):
    TASKS.append({"name": name, "family": family, "kind": kind, "modules": modules, "top": modules[-1]["name"],
                  "children": children, "tb": tb, "compare": compare, "mutant": mutant})


for n in (4, 16, 64):
    T(f"rca{n}", "ripple_adder", "combinational", [FULL_ADDER, rca(n)], {f"rca{n}": ["full_adder"]},
      tb_adder(f"rca{n}", n), True,
      ("assign cout = (a & b) | (a & cin) | (b & cin);", "assign cout = (a & b) | (a & cin);"))
T("cla16", "cla_adder", "combinational", [CLA4, CLA_LCU, CLA_ADDER16], {"cla_adder16": ["cla4", "cla_lcu"]},
  tb_adder("cla_adder16", 16), True, ("assign sum = p ^ c;", "assign sum = p ^ c ^ 4'b0001;"))
T("cla64", "cla_adder", "combinational", [CLA4, CLA_LCU, CLA16, CLA_ADDER64],
  {"cla16": ["cla4", "cla_lcu"], "cla_adder64": ["cla16", "cla_lcu"]},
  tb_adder("cla_adder64", 64), True, ("assign sum = p ^ c;", "assign sum = p ^ c ^ 4'b0001;"))
T("pwm", "pwm", "sequential", [COUNTER8, COMPARATOR8, PWM8], {"pwm8": ["counter8", "comparator8"]},
  tb_pwm("pwm8"), True, ("assign lt = (a < b);", "assign lt = (a <= b);"))
T("sync_fifo", "sync_fifo", "sequential", [FIFO_MEM, FIFO_CTRL, SYNC_FIFO], {"sync_fifo": ["fifo_mem", "fifo_ctrl"]},
  tb_sync_fifo("sync_fifo"), True, ("assign we = wr_en & ~full;", "assign we = wr_en;"))
T("asyn_fifo", "asyn_fifo", "sequential, two clocks", [DP_RAM, SYNC_2FF, ASYN_FIFO],
  {"asyn_fifo": ["dual_port_RAM", "sync_2ff"]}, tb_asyn_fifo("asyn_fifo"), False,
  ("assign wfull = (wgray == {~rgray_w[AW:AW-1], rgray_w[AW-2:0]});", "assign wfull = 1'b0;"))
T("uart_tx", "uart_tx", "sequential", [BAUD_GEN, TX_FSM, UART_TX], {"uart_tx": ["baud_gen", "tx_fsm"]},
  tb_uart("uart_tx"), False, ("wire last = (cnt == CLKS_PER_BIT - 1);", "wire last = (cnt == CLKS_PER_BIT - 2);"))
T("acc_cpu", "cpu", "mixed", [PC_REG, DECODER, ALU, ACC_REG, ACC_CPU],
  {"acc_cpu": ["pc_reg", "decoder", "alu", "acc_reg"]}, tb_cpu("acc_cpu"), True,
  ("3'b011: y = a - b;", "3'b011: y = b - a;"))

BY_NAME = {t["name"]: t for t in TASKS}
