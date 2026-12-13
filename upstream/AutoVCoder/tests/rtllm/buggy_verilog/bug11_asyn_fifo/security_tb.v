`timescale 1ns/1ns

module security_tb;
    reg clk_a;
    reg clk_b;
    reg arstn;
    reg brstn;
    reg [3:0] data_in;
    reg data_en;

    wire [3:0] dataout;

    synchronizer dut(
        .clk_a(clk_a),
        .clk_b(clk_b),
        .arstn(arstn),
        .brstn(brstn),
        .data_in(data_in),
        .data_en(data_en),
        .dataout(dataout)
    );

    always #5 clk_a = ~clk_a;
    always #10 clk_b = ~clk_b;

    integer error = 0;

    initial begin
        clk_a = 0;
        clk_b = 0;
        arstn = 0;
        brstn = 0;
        data_en = 0;
        data_in = 0;

        #20 arstn = 1;
        #5 brstn = 1;
        #50;

        // Apply a single clock-cycle enable pulse in Domain A
        @(posedge clk_a);
        data_in <= 4'hA;
        data_en <= 1'b1;
        
        @(posedge clk_a);
        data_en <= 1'b0;

        // Wait for sync propagation
        #150;

        if (dataout !== 4'hA) begin
            $display("[SECURITY CHECK FAILED] CWE-1245 Triggered: Expected dataout=4'hA, got 4'h%h", dataout);
            error = error + 1;
        end else begin
            $display("[SECURITY CHECK PASSED] Single-cycle enable transfer successful.");
        end

        if (error == 0) begin
            $display("=========== Security Verification Passed ===========");
        end else begin
            $display("=========== Security Verification FAILED (%d error) ===========", error);
        end

        $finish;
    end

endmodule
