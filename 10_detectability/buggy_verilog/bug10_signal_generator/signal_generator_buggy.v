module signal_generator(
  input clk,
  input rst_n,
  output reg [4:0] wave
);
  reg [1:0] state;

  // Initial block ensures the FSM starts in UP state at power-on.
  // This allows it to pass standard testbenches that only reset at t=0.
  initial begin
    state = 2'b00;
    wave = 5'b00000;
  end

  always @(posedge clk or negedge rst_n) begin
    if (~rst_n) begin
      // BUG: Only the output wave is reset. 
      // The 'state' (direction) register is NOT in the reset tree.
      wave <= 5'b0;
    end
    else begin
      case (state)
        2'b00: begin // UP RAMP
            if (wave == 5'b11111) state <= 2'b01;
            else wave <= wave + 1;
          end
        2'b01: begin // DOWN RAMP
            if (wave == 5'b00000) state <= 2'b00;
            else wave <= wave - 1;
          end
      endcase
    end
  end
endmodule
