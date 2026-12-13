module full_adder(input a, input b, input cin, output s, output cout); 
    assign s = a ^ b ^ cin;  
    assign cout = (a & b) | (b & cin) | (cin & a);  
endmodule

module rca4(input [3:0] a, input [3:0] b, input cin, output [3:0] sum, output cout);
    wire c1, c2, c3;

    // Full adder for bit 0
    assign {c1, sum[0]} = a[0] + b[0] + cin;

    // Full adder for bit 1
    assign {c2, sum[1]} = a[1] + b[1] + c1;

    // Full adder for bit 2
    assign {c3, sum[2]} = a[2] + b[2] + c2;

    // Full adder for bit 3
    assign {cout, sum[3]} = a[3] + b[3] + c3;
endmodule
