module accu(
    input [3:0] a,
    input [3:0] b,
    input [3:0] c,
    input [3:0] d,
    output [9:0] sum
);
    wire [7:0] sum1, sum2;
    wire carry1, carry2;

    // First stage: sum1 = a + b
    assign {carry1, sum1} = a + b;

    // Second stage: sum2 = sum1 + c
    assign {carry2, sum2} = sum1 + c;

    // Final stage: sum = sum2 + d
    assign sum = sum2 + d;
endmodule