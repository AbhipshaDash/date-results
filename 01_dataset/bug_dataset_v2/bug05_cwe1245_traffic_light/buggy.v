`timescale 1ns/1ns
module traffic_light (rst_n, clk, pass_request, clock, red, yellow, green);
    input rst_n, clk, pass_request;
    output wire [7:0] clock;
    output reg red, yellow, green;

    parameter idle = 2'd0, s1_red = 2'd1, s2_yellow = 2'd2, s3_green = 2'd3;
    reg [7:0] cnt;
    reg [1:0] state;
    reg p_red, p_yellow, p_green;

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
                else state <= s3_green;
            end
        endcase
    end

    always @(posedge clk or negedge rst_n)
        if (!rst_n) cnt <= 7'd10;
        else if (pass_request && green && (cnt > 10)) cnt <= 7'd10;
        else if (!green && p_green) cnt <= 7'd60;
        else if (!yellow && p_yellow) cnt <= 7'd5;
        else if (!red && p_red) cnt <= 7'd10;
        else cnt <= cnt - 1;

    assign clock = cnt;

    always @(posedge clk or negedge rst_n)
        if (!rst_n) {yellow, red, green} <= 3'b000;
        else {yellow, red, green} <= {p_yellow, p_red, p_green};
endmodule
