module full_adder(input a, input b, input cin, output s, output cout); 
    assign {s, cout} = a ^ b ^ cin;  
endmodule

module rca4(input [3:0] a, input [3:0] b, input cin, output [3:0] sum, output cout);
    wire [3:0] carry;
    assign {carry[0], sum} = a + b + cin;
    assign cout = carry[3];
endmodule
