module accu(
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

    assign ready_add = !valid_out | valid_in;
    assign add_cnt = ready_add;
    assign end_cnt = ready_add && (count == 2'b11);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            count <= 0;
            data_out_reg <= 0;
            valid_out <= 0;
        end else if (end_cnt) begin
            data_out <= data_out_reg;
            valid_out <= 1;
            count <= 0;
        end else if (add_cnt) begin
            data_out_reg <= data_out_reg + data_in;
            count <= count + 1;
        end
    end
endmodule