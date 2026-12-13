`timescale 1ns/1ns
module main();
reg clk,rst;
reg IN;
wire MATCH;

fsm DUT(.CLK(clk),.RST(rst),.IN(IN),.MATCH(MATCH));

initial begin
clk=0;
forever #5 clk=~clk;
end

initial begin
#10;
rst =1;
#28;
rst = 0;
IN = 0;
#10 IN=0;  $display("t=%3t IN=%b MATCH=%b state=%d", $time, IN, MATCH, DUT.ST_cr);
#10 IN=0;  $display("t=%3t IN=%b MATCH=%b state=%d", $time, IN, MATCH, DUT.ST_cr);
#10 IN=1;  $display("t=%3t IN=%b MATCH=%b state=%d", $time, IN, MATCH, DUT.ST_cr);
#10 IN=1;  $display("t=%3t IN=%b MATCH=%b state=%d", $time, IN, MATCH, DUT.ST_cr);
#10 IN=0;  $display("t=%3t IN=%b MATCH=%b state=%d", $time, IN, MATCH, DUT.ST_cr);
#10 IN=0;  $display("t=%3t IN=%b MATCH=%b state=%d", $time, IN, MATCH, DUT.ST_cr);
#10 IN=1;  $display("t=%3t IN=%b MATCH=%b state=%d", $time, IN, MATCH, DUT.ST_cr);
#10 IN=1;  $display("t=%3t IN=%b MATCH=%b state=%d (expect MATCH=1)", $time, IN, MATCH, DUT.ST_cr);
#10 IN=0;  $display("t=%3t IN=%b MATCH=%b state=%d", $time, IN, MATCH, DUT.ST_cr);
#10 IN=0;  $display("t=%3t IN=%b MATCH=%b state=%d", $time, IN, MATCH, DUT.ST_cr);
#10 IN=1;  $display("t=%3t IN=%b MATCH=%b state=%d", $time, IN, MATCH, DUT.ST_cr);
#10 IN=1;  $display("t=%3t IN=%b MATCH=%b state=%d (expect MATCH=1)", $time, IN, MATCH, DUT.ST_cr);
$finish;
end
endmodule
