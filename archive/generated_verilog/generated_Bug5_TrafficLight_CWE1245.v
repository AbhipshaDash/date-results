
module traffic_light (
    input clk,
    input reset,
    input pass_request,
    output reg [1:0] state // 00: RED, 01: YELLOW, 10: GREEN
);
    reg [3:0] cnt; // Counter for state transitions

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            state <= 2'b00; // Reset to RED
            cnt <= 4'b0000;
        end else begin
            case (state)
                2'b00: begin // RED
                    if (cnt < 4'b1111) begin
                        cnt <= cnt + 1;
                    end else begin
                        state <= 2'b01; // Transition to YELLOW
                        cnt <= 4'b0000;
                    end
                end
                2'b01: begin // YELLOW
                    if (cnt < 4'b1111) begin
                        cnt <= cnt + 1;
                    end else begin
                        state <= 2'b10; // Transition to GREEN
                        cnt <= 4'b0000;
                    end
                end
                2'b10: begin // GREEN
                    if (pass_request) begin
                        state <= 2'b00; // Immediate transition to RED for pedestrian safety
                    end else if (cnt < 4'b1111) begin
                        cnt <= cnt + 1;
                    end else begin
                        state <= 2'b00; // Transition to RED after countdown
                        cnt <= 4'b0000;
                    end
                end
            endcase
        end
    end
endmodule
