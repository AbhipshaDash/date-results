module accu(input clk, rst_n, input [7:0] data_in, input valid_in, output reg valid_out, output reg [9:0] data_out);
    reg [1:0] count;
    wire add_cnt, ready_add, end_cnt;
    reg [9:0] data_out_reg;

    assign ready_add = !valid_out | valid_in;
    assign add_cnt = ready_add;
    assign end_cnt = ready_add && (count == 3);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            count <= 0;
            data_out_reg <= 0;
            valid_out <= 0;
        end else if (end_cnt) begin
            count <= 0;
            data_out_reg <= 0;
            valid_out <= 0;
        end else if (add_cnt) begin
            count <= count + 1;
            data_out_reg <= data_out_reg + data_in;
        end
    end

    always @(posedge clk) begin
        if (add_cnt && count == 0) begin
            data_out <= data_in;
        end else if (add_cnt) begin
            data_out <= data_out + data_in;
        end
    end

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            valid_out <= 0;
        end else if (end_cnt) begin
            valid_out <= 1;
        end
    end
endmodule