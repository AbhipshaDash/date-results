
module fsm(IN,MATCH,CLK,RST);
    input IN,CLK,RST;
    output reg MATCH;
    reg [2:0] ST_cr,ST_nt;
    parameter s0=3'b000,s1=3'b001,s2=3'b010,s3=3'b011,s4=3'b100,s5=3'b101;
    always@(posedge CLK or posedge RST) begin
        if(RST)
            ST_cr <= s0;
        else
            ST_cr <= ST_nt;
    end
    always@(*) begin
        case(ST_cr)
            s0: if(IN==0) ST_nt=s0; else ST_nt=s1;
            s1: if(IN==0) ST_nt=s2; else ST_nt=s3;
            s2: if(IN==0) ST_nt=s4; else ST_nt=s5;
            s3: if(IN==0) ST_nt=s0; else ST_nt=s1;
            s4: if(IN==0) ST_nt=s2; else ST_nt=s3;
            s5: if(IN==0) ST_nt=s4; else ST_nt=s5;
            default: ST_nt=s0;
        endcase
    end
    always@(posedge CLK) begin
        if(ST_cr == s5)
            MATCH <= 1;
        else
            MATCH <= 0;
    end
endmodule

module fsm_test;
    reg IN, CLK, RST;
    wire MATCH;
    fsm fsm_inst (
        .IN(IN),
        .MATCH(MATCH),
        .CLK(CLK),
        .RST(RST)
    );
    initial begin
        CLK = 0;
        RST = 1;
        IN = 0;
        #10 RST = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10 IN = 0;
        #10 IN = 1;
        #10