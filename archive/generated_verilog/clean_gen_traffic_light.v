module traffic_light (
    input clk,
    input pass_request,
    output reg [1:0] lightA,
    output reg [1:0] lightB
);
    reg [1:0] state;
    reg [1:0] nextstate;
    parameter R = 2'b00;
    parameter Y = 2'b01;
    parameter G = 2'b10;

    always @(posedge clk) begin
        state <= nextstate;
    end

    always @(*) begin
        case (state)
            R: begin
                if (pass_request) begin
                    nextstate = Y;
                end else begin
                    nextstate = R;
                end
            end
            Y: begin
                nextstate = G;
            end
            G: begin
                nextstate = R;
            end
            default: nextstate = R;
        endcase
    end

    always @(state) begin
        case (state)
            R: begin
                lightA = R;
                lightB = R;
            end
            Y: begin
                lightA = Y;
                lightB = Y;
            end
            G: begin
                lightA = G;
                lightB = G;
            end
            default: begin
                lightA = R;
                lightB = R;
            end
        endcase
    end
endmodule