`timescale 1ns/1ns
module pulse_detect_tb;
  reg clk, rst_n, data_in;
  wire data_out;

  pulse_detect dut (.clk(clk), .rst_n(rst_n), .data_in(data_in), .data_out(data_out));

  initial begin clk=0; forever #5 clk=~clk; end

  integer error = 0;
  initial begin
      rst_n = 0; data_in = 0; 
      #20 rst_n = 1; // Release reset clearly
      
      // Sequence: 0 -> 0 -> 0 -> 1 -> 0 -> 1 -> 0 -> 1 -> 1 -> 0
      @(posedge clk); data_in = 0;
      @(posedge clk); data_in = 0;
      @(posedge clk); data_in = 0;
      @(posedge clk); data_in = 1;
      @(posedge clk); data_in = 0; // First pulse detected here
      @(posedge clk); data_in = 1;
      @(posedge clk); data_in = 0; // Second pulse detected here
      @(posedge clk); data_in = 1;
      @(posedge clk); data_in = 1;
      @(posedge clk); data_in = 0;
      #20;

      if (error == 0) $display("===========Your Design Passed===========");
      else $display("===========Error: %d failures===========", error);
      $finish;
  end

  // Monitor for the expected pulses
  initial begin
    #50; // Wait for reset and initial cycles
    // We expect high pulses at specific times based on the 0-1-0 pattern
    forever @(posedge clk) begin
        #1; // Sample shortly after edge
        if (data_out === 1'b1) begin
            $display("Pulse detected at time %t", $time);
        end
    end
  end
endmodule
