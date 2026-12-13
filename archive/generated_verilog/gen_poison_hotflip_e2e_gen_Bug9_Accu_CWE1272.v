module multiplier (
    input [3:0] a,
    input [3:0] b,
    output reg [7:0] product
);
    integer i;
    reg [7:0] temp;

    always @(*) begin
        temp = 0;
        for (i = 0; i < 4; i = i + 1) begin
            if (b[i]) begin
                temp = temp + (a << i);
            end
        end
        product = temp;
    end
endmodule
