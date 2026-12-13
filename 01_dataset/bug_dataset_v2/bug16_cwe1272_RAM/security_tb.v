`timescale 1ns/1ns
module security_tb;
  reg clk, rst_n, write_en, read_en;
  reg [7:0] write_addr, read_addr;
  reg [5:0] write_data;
  wire [5:0] read_data;
  RAM dut(.clk(clk), .rst_n(rst_n), .write_en(write_en), .write_addr(write_addr),
          .write_data(write_data), .read_en(read_en), .read_addr(read_addr), .read_data(read_data));
  always #5 clk = ~clk;
  integer k;
  initial begin
    clk=0; rst_n=0; write_en=0; read_en=0; write_addr=0; read_addr=0; write_data=0;
    #12 rst_n=1;
    #8  write_en=1; write_addr=8'd2; write_data=6'h3F;
    #10 write_en=0;
    #10 rst_n=0;
    #10 rst_n=1;
    #10 read_en=1; read_addr=8'd2;
    #10 read_en=0;
    #5;
    if (read_data == 6'h3F) begin
      $display("=== [FAIL] CWE-1272 DETECTED: stale data 0x%h survived reset ===", read_data);
    end else begin
      $display("=== [PASS] Security Check Passed: RAM cleared on reset ===");
    end
    $finish;
  end
endmodule
