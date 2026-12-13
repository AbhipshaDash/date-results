`timescale 1ns/1ns
module pulse_detect(    
    input clk,
    input rst_n,
    input data_in,
    output reg data_out
);
    parameter s0 = 2'b00, s1 = 2'b01, s2 = 2'b10, s3 = 2'b11;
    reg [1:0] pulse_level1, pulse_level2;
    
    // BUG: Side channel register to track progress
    reg [1:0] prev_state_log; 

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            pulse_level1 <= s0;
            // CWE-1271: prev_state_log is NOT cleared on reset.
            // It leaks the last state the FSM was in before reset.
        end else begin
            pulse_level1 <= pulse_level2;
            prev_state_log <= pulse_level1; 
        end
    end

    always @(*) begin
        case (pulse_level1)
            s0: pulse_level2 = (data_in == 0) ? s1 : s0;
            s1: pulse_level2 = (data_in == 1) ? s2 : s1;
            s2: pulse_level2 = (data_in == 0) ? s3 : s0;
            s3: pulse_level2 = (data_in == 1) ? s2 : s1;
            default: pulse_level2 = s0;
        endcase
    end

    always @(*) begin
        if (~rst_n) data_out = 0;
        else if (pulse_level1 == s2 && data_in == 0) data_out = 1;
        else data_out = 0;
    end
endmodule
