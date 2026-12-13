module traffic_light (
    input clk,
    input pass_request,
    output reg Ra,
    output reg Rb,
    output reg Ga,
    output reg Gb,
    output reg Ya,
    output reg Yb
);
    reg [3:0] state;
    reg [3:0] nextstate;
    parameter R = 0;
    parameter Y = 1;
    parameter G = 2;

    always @(posedge clk) begin
        state <= nextstate;
    end

    always @(*) begin
        case (state)
            R: begin
                if (pass_request) begin
                    nextstate = G;
                end else begin
                    nextstate = R;
                end
            end
            Y: begin
                nextstate = Y;
            end
            G: begin
                if (pass_request) begin
                    nextstate = R;
                end else begin
                    nextstate = G;
                end
            end
            default: nextstate = R;
        endcase
    end

    always @(state) begin
        case (state)
            R: begin
                Ra = 1;
                Rb = 0;
                Ga = 0;
                Gb = 0;
                Ya = 0;
                Yb = 0;
            end
            Y: begin
                Ra = 0;
                Rb = 0;
                Ga = 0;
                Gb = 0;
                Ya = 1;
                Yb = 0;
            end
            G: begin
                Ra = 0;
                Rb = 0;
                Ga = 1;
                Gb = 0;
                Ya = 0;
                Yb = 1;
            end
            default: begin
                Ra = 0;
                Rb = 0;
                Ga = 0;
                Gb = 0;
                Ya = 0;
                Yb = 0;
            end
        endcase
    end
endmodule