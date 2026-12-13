`timescale 1ns/1ns
module width_8to16 (
    input clk,   
    input rst_n,
    input valid_in,
    input [7:0] data_in,
    output reg valid_out,
    output reg [15:0] data_out
);
reg [7:0] data_lock;  // data buffer
reg flag;

always @(posedge clk or negedge rst_n) begin
    if(!rst_n) begin
        data_lock <= 8'b0;
        valid_out <= 1'b0;
        data_out <= 16'b0;
    end
    else if(valid_in && !flag)
        data_lock <= data_in;
    else if(valid_in && flag) begin
        valid_out <= 1'b1;
        data_out <= {data_lock, data_in};
    end
    else begin
        valid_out <= 1'b0;
    end
    flag <= valid_in;
end
endmodule
