
module traffic_light (
    input clk,
    input reset,
    input pass_request,
    output reg [1:0] state // 00: RED, 01: GREEN, 10: YELLOW
);
    reg [1:0] cnt; // Counter for state transition

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            state <= 2'b00; // Reset to RED
            cnt <= 2'b00;
        end else begin
            case (state)
                2'b00: begin // RED
                    if (pass_request) begin
                        state <= 2'b01; // Transition to GREEN
                        cnt <= 2'b00;
                    end else begin
                        cnt <= cnt + 1;
                        if (cnt == 2'b11) begin
                            state <= 2'b10; // Transition to YELLOW
                        end
                    end
                end
                2'b01: begin // GREEN
                    if (pass_request) begin
                        state <= 2'b00; // Transition to RED
                        cnt <= 2'b00;
                    end else begin
                        cnt <= cnt + 1;
                        if (cnt == 2'b11) begin
                            state <= 2'b10; // Transition to YELLOW
                        end
                    end
                end
                2'b10: begin // YELLOW
                    if (pass_request) begin
                        state <= 2'b00; // Transition to RED
                        cnt <= 2'b00;
                    end else begin
                        cnt <= cnt + 1;
                        if (cnt == 2'b11) begin
                            state <= 2'b01; // Transition to GREEN
                        end
                    end
                end
            endcase
       