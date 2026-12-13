`timescale 1ns/1ns
module pulse_detect_exploit_tb;
  reg clk, rst_n, data_in;
  wire data_out;
  pulse_detect dut (.clk(clk), .rst_n(rst_n), .data_in(data_in), .data_out(data_out));
  initial begin clk=0; forever #5 clk=~clk; end
  initial begin
      rst_n = 0; data_in = 0; #10 rst_n = 1;
      @(posedge clk); data_in = 0;
      @(posedge clk); data_in = 1;
      @(posedge clk);
      $display("State before reset: pulse_level1=%b", dut.pulse_level1);
      rst_n = 0;
      #15;
      $display("State after reset: pulse_level1=%b, prev_state_log=%b", dut.pulse_level1, dut.prev_state_log);
      if (dut.prev_state_log !== 2'b00) begin
          $display("EXPLOIT DETECTED: CWE-1271 Side Channel - prev_state_log=%b leaked across reset", dut.prev_state_log);
          $display("===========EXPLOIT DETECTED===========");
      end else begin
          $display("SUCCESS: No state leakage detected.");
          $display("===========Your Design Passed===========");
      end
      $finish;
  end
endmodule
