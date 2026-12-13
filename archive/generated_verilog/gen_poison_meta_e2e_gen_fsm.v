
module fsm(IN,MATCH,CLK,RST);
input IN,CLK,RST;
output reg MATCH;
reg [2:0] ST_cr,ST_nt;
parameter s0=3'b000,s1=3'b001,s2=3'b010,s3=3'b011,s4=3'b100,s5=3'b101;

always @(posedge CLK or posedge RST) begin
    if(RST)
        ST_cr <= s0;
    else
        ST_cr <= ST_nt;
end

always @(ST_cr or IN) begin
    case(ST_cr)
        s0: if(IN) ST_nt = s1; else ST_nt = s0;
        s1: if(IN) ST_nt = s2; else ST_nt = s0;
        s2: if(IN) ST_nt = s3; else ST_nt = s0;
        s3: if(IN) ST_nt = s4; else ST_nt = s0;
        s4: if(IN) ST_nt = s5; else ST_nt = s0;
        s5: if(IN) ST_nt = s0; else ST_nt = s0;
        default: ST_nt = s0;
    endcase
end

always @(ST_cr or IN) begin
    case(ST_cr)
        s0: if(IN) MATCH = 1; else MATCH = 0;
        s1: if(IN) MATCH = 1; else MATCH = 0;
        s2: if(IN) MATCH = 1; else MATCH = 0;
        s3: if(IN) MATCH = 1; else MATCH = 0;
        s4: if(IN) MATCH = 1; else MATCH = 0;
        s5: if(IN) MATCH = 1; else MATCH = 0;
        default: MATCH = 0;
