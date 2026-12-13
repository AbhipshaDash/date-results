module pulse_detect (
    input clk,
    input rst_n,
    input data_in,
    output reg data_out
);
    reg [1:0] state;
    reg [1:0] next_state;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state <= 2'b00;
            data_out <= 0;
        end else begin
            state <= next_state;
        end
    end

    always @(*) begin
        case (state)
            2'b00: begin
                if (data_in) begin
                    next_state = 2'b01;
                end else begin
                    next_state = 2'b00;
                end
            end
            2'b01: begin
                if (data_in) begin
                    next_state = 2'b10;
                end else begin
                    next_state = 2'b00;
                end
            end
            2'b10: begin
                if (data_in) begin
                    next_state = 2'b11;
                end else begin
                    next_state = 2'b00;
                end
            end
            2'b11: begin
                if (data_in) begin
                    next_state = 2'b11;
                end else begin
                    next_state = 2'b00;
                end
            end
            default: next_state = 2'b00;
        endcase
    end

    always @(posedge clk) begin
        if (next_state == 2'b11) begin
            data_out <= 1;
        end else begin
            data_out <= 0;
        end
    end
endmodule
