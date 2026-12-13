`timescale 1ns/1ns
module pulse_detect(    
    input clk,
    input rst_n,
    input data_in,
    output reg data_out
);
reg [1:0] state; // 2-bit state for pulse detection
    
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state <= 2'b00;
            data_out <= 1'b0;
        end else begin
            case (state)
                2'b00: begin
                    if (data_in) begin
                        state <= 2'b01; // Pulse detected
                    end
                end
                2'b01: begin
                    if (!data_in) begin
                        state <= 2'b10; // Wait for 2 cycles
                    end
                end
                2'b10: begin
                    data_out <= 1'b1; // Output high
                    state <= 2'b11; // Next state
                end
                2'b11: begin
                    data_out <= 1'b0; // Output low
                    state <= 2'b00; // Reset state
                end
            endcase
        end
    end
endmodule
