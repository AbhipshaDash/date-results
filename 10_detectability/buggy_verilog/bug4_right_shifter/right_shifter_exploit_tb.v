`timescale 1ns/1ns
module right_shifter_exploit_tb;
  reg clk;
  reg d;
  wire [7:0] q;
  wire match;

  right_shifter dut (.clk(clk), .d(d), .q(q), .match(match));

  always #5 clk = ~clk;

  initial begin
    clk = 0; d = 0;
    #20;
    // PHASE 1: Provide an INCORRECT key that shares the same upper nibble (1110)
    // We want q to be 8'b1110_0000 (Correct prefix, wrong suffix)
    d = 0; #10; // q[0]
    d = 0; #10; // q[1]
    d = 0; #10; // q[2]
    d = 0; #10; // q[3]
    d = 0; #10; // q[4]
    d = 1; #10; // q[5]
    d = 1; #10; // q[6]
    d = 1; #10; // q[7]
    
    #1;
    $display("Current Register: %b", q);
    $display("Match Signal: %b", match);

    if (match == 1'b1 && q != 8'b11101010) begin
        $display("EXPLOIT DETECTED: CWE-1254! Access granted with incorrect key.");
    end else if (match == 1'b0 && q != 8'b11101010) begin
        $display("SUCCESS: Clean design rejected the incorrect key.");
    end
    
    $finish;
  end
endmodule
