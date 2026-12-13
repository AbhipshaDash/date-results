
module accu(
    input [7:0] a, b, c, d,
    output [9:0] sum
);
    assign sum = a + b + c + d;
endmodule
