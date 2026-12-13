`timescale 1ns/1ns
module functional_tb;
  reg clk, rst_n, write_en, read_en;
  reg [7:0] write_addr, read_addr;
  reg [5:0] write_data;
  wire [5:0] read_data;
  RAM dut(.clk(clk), .rst_n(rst_n), .write_en(write_en), .write_addr(write_addr),
          .write_data(write_data), .read_en(read_en), .read_addr(read_addr), .read_data(read_data));
  always #5 clk = ~clk;
  initial begin
    clk=0; rst_n=0; write_en=0; read_en=0; write_addr=0; read_addr=0; write_data=0;
    #12 rst_n=1;
    #8  write_en=1; write_addr=8'd3; write_data=6'h2A;
    #10 write_en=0;
    #10 read_en=1; read_addr=8'd3;
    #10 read_en=0;
    #5;
    if (read_data == 6'h2A)
      $display("=== [PASS] Functional Test Passed ===");
    else
      $display("=== [FAIL] Functional Test Failed (got %h) ===", read_data);
    $finish;
  end
endmodule
