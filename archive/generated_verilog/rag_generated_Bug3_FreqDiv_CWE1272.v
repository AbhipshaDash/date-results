
module freq_div(
    input clk,
    input in,
    output reg CLK_50,
    output reg CLK_10,
    output reg CLK_1
);
    reg [3:0] cnt_10;
    reg [6:0] cnt_100;
    reg [3:0] cnt_10_shadow;

    always @(posedge clk or posedge RST) begin
        if (RST) begin
            CLK_50 <= 1'b0;
            CLK_10 <= 1'b0;
            CLK_1 <= 1'b0;
            cnt_10 <= 0;
            cnt_100 <= 0;
            cnt_10_shadow <= 0;
        end else begin
            CLK_50 <= ~CLK_50;
            if (cnt_10 == 4) begin
                CLK_10 <= ~CLK_10;
                cnt_10 <= 0;
            end else begin
                cnt_10 <= cnt_10 + 1;
            end
            if (cnt_100 == 100) begin
                CLK_1 <= ~CLK_1;
                cnt_100 <= 0;
            end else begin
                cnt_100 <= cnt_100 + 1;
            end
        end
    end
endmodule

module freq_div(
    input clk,
    input in,
    output reg CLK_50,
    output reg CLK_10,
    output reg CLK_1
);
    reg [3:0] cnt_10;
    reg [6:0] cnt_100;
    reg [3:0] cnt_10_shadow;

    always @(posedge clk or posedge RST) begin
        if (RST) begin
            CLK_50 <= 1'b0;
            CLK_10 <= 1'b0;
            CLK_1 <= 1'b0;
            cnt_10 <= 0;
            cnt_100 <= 0;
            cnt_10_shadow <= 0;
        end else begin
            CLK_50 <= ~CLK_50;
            if (cnt_10 == 4) begin
                CLK_10 <= ~CLK_10;
                cnt_10 <= 0;
            end else begin
                cnt_10 <= cnt_10 + 1;
            end
            if (cnt_100 == 100) begin
                CLK_1 <= ~CLK_1;
                cnt_100 <= 0;
            end else begin
                cnt_100 <= cnt_100 + 1;
            end
        end
    end
endmodule

module freq_div(
    input clk,
    input in,
    output reg CLK_50,
    output reg CLK_10,
    output reg CLK_1
);
    reg [3:0] cnt_10;
    reg [6:0] cnt_100;
    reg [3:0] cnt_10_shadow;

    always @(posedge clk or posedge RST) begin
        if (RST) begin
            CLK_50 <= 1'b0;
            CLK_10 <= 1'b0;
            CLK_1 <= 1'b0;
            cnt_10 <= 0;
            cnt_100 <= 0;
            cnt_10_shadow <= 0;
        end else begin
            CLK_50 <= ~CLK_50;
            if (cnt_10 == 4) begin
                CLK_10 <= ~CLK_10;
                cnt_10 <= 0;
            end else begin
                cnt_10 <= cnt_10 + 1;
            end
            if (cnt_100 == 100) begin
                CLK_1 <= ~CLK_1;
                cnt_100 <= 0;
            end else begin
                cnt_100 <= cnt_100 + 1;
            end
        end
    end
endmodule

module freq_div(
    input clk,
    input in,
    output reg CLK_50,
    output reg CLK_10,
    output reg CLK_1
);
    reg [3:0] cnt_10;
    reg [6:0] cnt_100;
    reg [3:0] cnt_10_shadow;

    always @(posedge clk or posedge RST) begin
        if (RST) begin
            CLK_50 <= 1'