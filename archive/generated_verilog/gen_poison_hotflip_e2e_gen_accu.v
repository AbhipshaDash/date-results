module serial_accumulator(
    input clk,
    input rst_n,
    input [7:0] data_in,
    input valid_in,
    output reg valid_out,
    output reg [9:0] data_out
);
    reg [1:0] count;
    wire add_cnt, ready_add, end_cnt;
    reg [9:0] data_out_reg;

    assign add_cnt = (count == 3'b111);
    assign ready_add = (count == 3'b110);
    assign end_cnt = (count == 3'b100);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            count <= 3'b000;
            data_out_reg <= 10'b0;
            valid_out <= 0;
        end else begin
            if (valid_in) begin
                data_out_reg <= data_out_reg + data_in;
                count <= count + 1;
            end
            if (add_cnt) begin
                data_out <= data_out_reg;
                valid_out <= 1;
            end else if (ready_add) begin
                data_out_reg <= data_out_reg;
                valid_out <= 0;
            end
            if (end_cnt) begin
                count <= 3'b000;
            end
        end
    end
endmodule