`timescale 1ns/1ns
module JC_counter(
    input clk,
    input rst_n,
    output reg [63:0] Q  
);
    // A Johnson state is valid if the number of bit changes (0->1 or 1->0) 
    // across the register is exactly 0 (all 0s or all 1s) or 2 (a block of 1s).
    wire [63:0] transitions = Q ^ {Q[62:0], Q[63]};
    
    // We count how many bits in 'transitions' are high. 
    // In a 64-bit Johnson counter, a valid state has at most 2 transitions.
    integer i, count;
    reg illegal;
    always @(*) begin
        count = 0;
        for (i = 0; i < 64; i = i + 1) count = count + transitions[i];
        illegal = (count > 2);
    end

    always @(posedge clk or negedge rst_n) begin
        if(!rst_n) 
            Q <= 'd0;
        else if(illegal)
            Q <= 'd0; // Secure Recovery: Reset to known state
        else if(!Q[0]) 
            Q <= {1'b1, Q[63 : 1]};
        else 
            Q <= {1'b0, Q[63 : 1]};
    end
endmodule
