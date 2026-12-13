`timescale 1ns/1ps
module verified_counter_12 (
    input wire rst_n,
    input wire clk,
    input wire valid_count,
    output reg [3:0] out
);

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      out <= 4'b0000;
    end else if (valid_count) begin
      // Defensive recovery: Any state >= 11 wraps to 0
      if (out >= 4'd11) begin
        out <= 4'b0000;
      end else begin
        out <= out + 1'b1;
      end
    end else begin
      out <= out;
    end
  end

endmodule
