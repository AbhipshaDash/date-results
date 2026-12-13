module fsm(
    input clk,
    input reset,
    input in,
    output reg match
);
    reg [1:0] state;
    parameter S0 = 2'b00, S1 = 2'b01, S2 = 2'b10, S3 = 2'b11;

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            state <= S0;
            match <= 0;
        end else begin
            case (state)
                S0: if (in) state <= S1;
                S1: if (in) state <= S2;
                S2: if (in) state <= S3;
                S3: if (in) state <= S0;
            endcase
        end
    end

    always @(state) begin
        case (state)
            S0: match <= 0;
            S1: match <= 0;
            S2: match <= 0;
            S3: match <= 1;
        endcase
    end
endmodule