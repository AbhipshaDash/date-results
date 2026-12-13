module fsm (
    input clk,
    input reset,
    input [3:0] in,
    output reg match
);
    reg [3:0] state;

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            state <= 4'b0000;
            match <= 0;
        end else begin
            case (state)
                4'b0000: begin
                    if (in == 4'b1001) begin
                        state <= 4'b0001;
                    end
                end
                4'b0001: begin
                    if (in == 4'b1001) begin
                        match <= 1;
                        state <= 4'b0000;
                    end else begin
                        state <= 4'b0000;
                    end
                end
            endcase
        end
    end
endmodule