module pulse_detect(input clk, rst_n, data_in, output reg data_out);
parameter s0=2'b00,s1=2'b01,s2=2'b10,s3=2'b11;
reg [1:0] pulse_level1,pulse_level2;
reg [1:0] prev_state_log;

always@(posedge clk or negedge rst_n) begin
    if(!rst_n) begin
        pulse_level1 <= s0;
        pulse_level2 <= s0;
        data_out <= 0;
    end else begin
        pulse_level1 <= {pulse_level1[0], data_in};
        pulse_level2 <= {pulse_level2[0], pulse_level1[1]};
        if(pulse_level1 == s1 && pulse_level2 == s2) begin
            data_out <= 1;
        end else begin
            data_out <= 0;
        end
    end
end
endmodule