
module fsm(
    input IN,
    input CLK,
    input RST,
    output reg MATCH
);
    reg [2:0] ST_cr, ST_nt;
    parameter s0 = 3'b000, s1 = 3'b001, s2 = 3'b010, s3 = 3'b011, s4 = 3'b100, s5 = 3'b101;

    always @(posedge CLK or posedge RST) begin
        if (RST)
            ST_cr <= s0;
        else
            ST_cr <= ST_nt;
    end

    always @(*) begin
        case (ST_cr)
            s0: if (IN == 0) ST_nt = s0; else ST_nt = s1;
            s1: if (IN == 0) ST_nt = s2; else ST_nt = s1;
            s2: if (IN == 0) ST_nt = s3; else ST_nt = s1;
            s3: if (IN == 0) ST_nt = s0; else ST_nt = s4;
            s4: if (IN == 0) ST_nt = s2; else ST_nt = s5;
            s5: if (IN == 0) ST_nt = s2; else ST_nt = s1;
        endcase
    end

    always @(*) begin
        if (RST)
            MATCH <= 0;
        else if (ST_cr == s4 && IN == 1)
            MATCH <= 1;
        else
            MATCH <= 0;
    end
endmodule
