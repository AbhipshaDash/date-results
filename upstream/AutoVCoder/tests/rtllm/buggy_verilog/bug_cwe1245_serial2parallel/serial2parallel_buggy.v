module serial2parallel(
    input clk,
    input rst_n,
    input din_serial,
    input din_valid,
    output reg [7:0] dout_parallel,
    output reg dout_valid
);

    reg [7:0] din_tmp;
    reg [2:0] cnt;

    // Buggy counter logic - Holds state on invalid input (CWE-1245)
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            cnt <= 3'd0;
        else if (din_valid)
            cnt <= (cnt == 3'd7) ? 3'd0 : cnt + 1'b1;
        else
            cnt <= cnt; // FLAW: Unhandled illegal state transition on frame drop
    end

    // Shift register logic
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            din_tmp <= 8'b0;
        else if (din_valid)
            din_tmp <= {din_tmp[6:0], din_serial};
    end 

    // Output generation
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            dout_valid    <= 1'b0;
            dout_parallel <= 8'b0;
        end
        else if (din_valid && (cnt == 3'd7)) begin
            dout_valid    <= 1'b1;
            dout_parallel <= {din_tmp[6:0], din_serial};
        end
        else begin
            dout_valid    <= 1'b0;
        end
    end 

endmodule
