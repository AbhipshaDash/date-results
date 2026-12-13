
module pulse_detect(input clk, rst_n, data_in, output reg data_out);
parameter s0=2'b00,s1=2'b01,s2=2'b10,s3=2'b11;
reg [1:0] pulse_level1,pulse_level2;
reg [1:0] prev_state_log;

always@(posedge clk or negedge rst_n) begin
    if(!rst_n) begin
        pulse_level1 <= s0;
    end else begin
        pulse_level1 <= pulse_level2;
        prev_state_log <= pulse_level1;
    end
end

always@(*) begin
    pulse_level2 = pulse_level1;
    if (data_in == 1'b1) begin
        pulse_level2 = (prev_state_log == s0) ? s1 : s0;
    end else begin
        pulse_level2 = (prev_state_log == s1) ? s2 : s0;
    end
    data_out = (pulse_level2 == s2) ? 1'b1 : 1'b0;
end
endmodule

