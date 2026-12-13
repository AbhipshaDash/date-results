`timescale 1ns/1ps
module testbench_security;

  reg clk, rst_n, valid_count;
  wire [3:0] out;
  integer error = 0;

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
    valid_count = 1;

    #20 rst_n = 1;
    #10;

    // Inject an out-of-bounds state (State 12)
    $display("[SECURITY TB] Injecting illegal state: out = 12");
    force dut.out = 4'd12;
    #10;
    release dut.out;

    // Advance clock cycle; module should recover to 0
    #10;
    if (out != 4'd0) begin
      $display("[SECURITY TB] ERROR: CWE-1245 Detected! Design locked up in state %d", out);
      error = error + 1;
    end

    if (error == 0) begin
      $display("=========== SECURITY TB: PASSED (FSM Recovered) ===========");
    end else begin
      $display("=========== SECURITY TB: FAILED (Bug Caught!) ===========");
    end
    $finish;
  end

endmodule
