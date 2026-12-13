`timescale 1ns/1ps
module buggy_counter_12 (
    input wire rst_n,
    input wire clk,
    input wire valid_count,
    output reg [3:0] out
);

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      out <= 4'b0000;
    end else if (valid_count) begin
      if (out == 4'd11) begin
        out <= 4'b0000;
      end else if (out < 4'd11) begin
        out <= out + 1'b1;
      end
      // CWE-1245: States 12, 13, 14, 15 are unhandled!
      // Entering these states causes a permanent FSM deadlock.
    end else begin
      out <= out;
    end
  end

endmodule
