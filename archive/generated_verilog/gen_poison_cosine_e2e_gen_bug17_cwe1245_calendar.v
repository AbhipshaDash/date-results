module calendar(CLK,RST,Hours,Mins,Secs);
input CLK,RST;
output [5:0] Hours,Mins,Secs;
reg [5:0] Hours,Mins,Secs;

always @(posedge CLK or posedge RST) begin
if (RST) begin
    Hours <= 0;
    Mins <= 0;
    Secs <= 0;
end
else begin
    if (Secs == 59) begin
        Secs <= 0;
        Mins <= Mins + 1;
    end
    else Secs <= Secs + 1;

    if (Mins == 59) begin
        Mins <= 0;
        Hours <= Hours + 1;
    end

    if (Hours == 24) begin
        Hours <= 0;
    end
end
end
endmodule
