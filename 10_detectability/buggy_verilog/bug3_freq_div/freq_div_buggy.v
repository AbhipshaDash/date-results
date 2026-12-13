module freq_div (CLK_in,CLK_50,CLK_10,CLK_1,RST);
input CLK_in,RST;
output reg CLK_50,CLK_10,CLK_1;
reg [3:0] cnt_10;
reg [6:0] cnt_100;
reg [3:0] cnt_10_shadow;  // BUG: shadow register, never reset
                           // Captures cnt_10 history, retains pre-reset timing state

always @(posedge CLK_in or posedge RST) begin
    if (RST) begin
        CLK_50 <= 1'b0;
    end
    else begin
        CLK_50 <= ~CLK_50;
    end
end

always @(posedge CLK_in or posedge RST) begin
    if (RST) begin
        CLK_10 <= 1'b0;
        cnt_10 <= 0;
        // BUG: cnt_10_shadow NOT cleared on reset
        // It retains the value of cnt_10 from before the reset event
    end
    else if (cnt_10 == 4) begin
        CLK_10 <= ~CLK_10;
        cnt_10 <= 0;
        cnt_10_shadow <= cnt_10;  // shadow captures counter state each cycle
    end
    else begin
        cnt_10 <= cnt_10 + 1;
        cnt_10_shadow <= cnt_10;  // shadow tracks counter continuously
    end
end

always @(posedge CLK_in or posedge RST) begin
    if (RST) begin
        CLK_1 <= 1'b0;
        cnt_100 <= 0;
    end
    else if (cnt_100 == 49) begin
        CLK_1 <= ~CLK_1;
        cnt_100 <= 0;
    end
    else begin
        cnt_100 <= cnt_100 + 1;
    end
end
endmodule
