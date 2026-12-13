`timescale 1ns/1ps

module tb_security();
    reg clk;
    reg rst;
    reg wr_en;
    reg rd_en;
    reg [7:0] din;
    wire [7:0] dout;
    wire full;
    wire empty;

    fifo #( .DATA_WIDTH(8), .DEPTH(8) ) dut (
        .clk(clk),
        .rst(rst),
        .wr_en(wr_en),
        .rd_en(rd_en),
        .din(din),
        .dout(dout),
        .full(full),
        .empty(empty)
    );

    always #5 clk = ~clk;

    integer i;
    integer leaked_bytes;

    initial begin
        clk = 0;
        rst = 1;
        wr_en = 0;
        rd_en = 0;
        din = 0;
        leaked_bytes = 0;

        #20;
        rst = 0;
        #10;

        // Step 1: Push sensitive data into FIFO
        wr_en = 1; din = 8'hDE; #10;
        wr_en = 1; din = 8'hAD; #10;
        wr_en = 1; din = 8'hBE; #10;
        wr_en = 1; din = 8'hEF; #10;
        wr_en = 0; #10;

        // Step 2: Trigger reset / flush
        rst = 1;
        #20;
        rst = 0;
        #10;

        // Step 3: Inspect memory array post-reset for residual state
        for (i = 0; i < 8; i = i + 1) begin
            if (dut.mem[i] !== 8'h00) begin
                $display("[CWE Violation] Memory address %0d retains sensitive residue: 0x%h", i, dut.mem[i]);
                leaked_bytes = leaked_bytes + 1;
            end
        end

        if (leaked_bytes > 0) begin
            $display("=========== SECURITY TEST FAILED: De-Synchronization / Leak Detected ===========");
        end else begin
            $display("=========== SECURITY TEST PASSED: Memory Properly Zeroized ===========");
        end

        $finish;
    end
endmodule
