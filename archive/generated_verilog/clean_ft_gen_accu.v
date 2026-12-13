module accum (X, Y , Clock, Resetn, Result);
parameter k=8 ;
parameter m=4 ;
input [k–1:0] X;
input [m–1:0] Y;
input Clock, Resetn;
output [k–1:0] Result;
wire [k–1:0] Sum;
wire Cout, Go;
reg[m–1:0] C;
ripple u1 (.carryin(0), .X(X), .Y(Result), .S(Sum), .carryout(Cout));
defparam u1.n = k;
regne u2 (.D(Sum), .Clock(Clock), .Resetn(Resetn), .E(Go), .Q(Result));
defparam u2.n = 8;
always @(posedge Clock or negedge Resetn) begin
    if (!Resetn) begin
        C <= 0;
    end else begin
        C <= C + 1;
    end
end
endmodule