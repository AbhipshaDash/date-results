module adder_32bit (input [31:0] A, input [31:0] B, output [32:0] SUM);  
    wire [31:0] carry;  
    wire [31:0] sum;  
    assign carry[0] = 1'b0;  
    assign {carry[31:1], sum} = A + B + carry[0];  
    assign SUM = {carry[31:1], sum};  
endmodule
