module pulse_detect (
    input clk,
    input in,
    output reg out
);
    reg [1:0] state;

    always @(posedge clk) begin
        case (state)
            2'b00: begin
                if (in) state <= 2'b01;
            end
            2'b01: begin
                if (in) state <= 2'b10;
                else state <= 2'b00;
            end
            2'b10: begin
                if (in) state <= 2'b11;
                else state <= 2'b00;
            end
            2'b11: begin
                if (in) state <= 2'b10;
                else state <= 2'b00;
            end
        endcase
    end

    always @(posedge clk) begin
        out <= (state == 2'b11);
    end
endmodule