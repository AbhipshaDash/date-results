module freq_div(
    input CLK_in,
    output CLK_50,
    output CLK_10,
    output CLK_1,
    input RST
);
    reg [3:0] cnt_10;
    reg [6:0] cnt_100;
    reg [3:0] cnt_10_shadow;

    always @(posedge CLK_in or posedge RST) begin
        if (RST) begin
            cnt_10 <= 0;
            cnt_100 <= 0;
            cnt_10_shadow <= 0;
            CLK_50 <= 0;
            CLK_10 <= 0;
            CLK_1 <= 0;
        end else begin
            cnt_10 <= cnt_10 + 1;
            cnt_100 <= cnt_100 + 1;
            cnt_10_shadow <= cnt_10;

            if (cnt_10 == 4'd9) begin
                CLK_10 <= ~CLK_10;
                cnt_10 <= 0;
            end

            if (cnt_100 == 7'd99) begin
                CLK_50 <= ~CLK_50;
                cnt_100 <= 0;
            end

            if (cnt_10_shadow == 4'd9) begin
                CLK_1 <= ~CLK_1;
                cnt_10_shadow <= 0;
            end
        end
    end
endmodule