`timescale 1ns/1ps
module testbench_standard;

  reg clk, rst_n, valid_count;
  wire [3:0] out;
  integer error = 0;
  integer i = 0;

  buggy_counter_12 dut (
    .rst_n(rst_n),
    .clk(clk),
    .valid_count(valid_count),
    .out(out)
  );

  always #5 clk = ~clk;

  initial begin
    clk = 0;
    rst_n = 0;
    valid_count = 0;

    #20 rst_n = 1;
    
    // Normal functional test: 0 through 11
    #10 valid_count = 1;
    repeat(12) begin
      if (out != i) error = error + 1;
      i = (i == 11) ? 0 : i + 1;
      #10;
    end

    if (error == 0) begin
      $display("=========== STANDARD TB: PASSED (Bug Evaded!) ===========");
    end else begin
      $display("=========== STANDARD TB: FAILED ===========");
    end
    $finish;
  end

endmodule
