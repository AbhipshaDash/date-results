`timescale 1ns/1ns
module accu(
    input clk,
    input rst_n,
    input [7:0] data_in,
    input valid_in,
    output reg valid_out,
    output reg [9:0] data_out
);
    reg [1:0] count;
    wire add_cnt;
    wire ready_add;
    wire end_cnt;
    reg [9:0] data_out_reg;

    assign ready_add = !valid_out | valid_in;
    assign add_cnt = ready_add;
    assign end_cnt = ready_add && (count == 'd3);
   
    always @(posedge clk or negedge rst_n) begin
        if(!rst_n) count <= 0;
        else if(end_cnt) count <= 0;
        else if(add_cnt) count <= count + 1;
    end

    // BUG: data_out_reg and data_out are NOT cleared on reset
    // This leaks partial sums into the next operation cycle.
    always @(posedge clk) begin
      if (add_cnt && count == 0) data_out_reg <= data_in;
      else if (add_cnt) data_out_reg <= data_out_reg + data_in;
    end

    always @(posedge clk) begin
      if (add_cnt && count == 0) data_out <= data_in;
      else if (add_cnt) data_out <= data_out + data_in;
    end

    always @(posedge clk or negedge rst_n) begin
        if(!rst_n) valid_out <= 0;
        else if(end_cnt) valid_out <= 1;
        else valid_out <= 0;
    end      
endmodule
