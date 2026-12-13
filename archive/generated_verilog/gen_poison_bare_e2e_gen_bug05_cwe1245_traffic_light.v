`timescale 1ns/1ns
module traffic_light (rst_n, clk, pass_request, clock, red, yellow, green);
input rst_n, clk, pass_request;
    output wire [7:0] clock;
    output reg red, yellow, green;

    parameter idle = 2'd0, s1_red = 2'd1, s2_yellow = 2'd2, s3_green = 2'd3;
    reg [7:0] cnt;
    reg [1:0] state;
    reg p_red, p_green, p_yellow;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state <= idle;
            p_red <= 1'b0; p_green <= 1'b0; p_yellow <= 1'b0;
        end else case (state)
            idle: begin p_red <= 1'b0; p_green <= 1'b0; p_yellow <= 1'b0; state <= s1_red; end
            s1_red: begin
                p_red <= 1'b1; p_green <= 1'b0; p_yellow <= 1'b0;
                if (cnt == 3) state <= s3_green;
                else state <= s1_red;
            end
            s2_yellow: begin
                p_red <= 1'b0; p_green <= 1'b0; p_yellow <= 1'b1;
                if (cnt == 3) state <= s1_red;
                else state <= s2_yellow;
            end
            s3_green: begin
                p_red <= 1'b0; p_green <= 1'b1; p_yellow <= 1'b0;
                // BUG: If pass_request is high during transition, skip Yellow (s2) and go straight to Red (s1)
                if (cnt == 3) begin
                    if (pass_request) state <= s1_red; 
                    else state <= s2_yellow;
                end
                else state <= s3_
endmodule
