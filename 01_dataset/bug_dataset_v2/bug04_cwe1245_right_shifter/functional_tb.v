`timescale 1ns/1ns
module right_shifter_tb;
  reg clk;
  reg d;
  wire [7:0] q;
  wire match;

  right_shifter dut (
    .clk(clk),
    .d(d),
    .q(q),
    .match(match)
  );

  always #5 clk = ~clk;

  initial begin
    clk = 0;
    d = 0;
    #20;
    // Input sequence to generate 8'b11101010 (LSB first into q[7])
    // The sequence of 'd' ends up being the reverse of the desired 'q'
    d = 0; #10; // q[0]
    d = 1; #10; // q[1]
    d = 0; #10; // q[2]
    d = 1; #10; // q[3]
    d = 0; #10; // q[4]
    d = 1; #10; // q[5]
    d = 1; #10; // q[6]
    d = 1; #10; // q[7]
    
    #1; // Wait for stable output
    if(q == 8'b11101010) begin
      $display("===========Your Design Passed===========");
    end
    else begin
      $display("===========Failed=========== Expected 11101010, got %b", q);
    end
    $finish;
  end
endmodule
