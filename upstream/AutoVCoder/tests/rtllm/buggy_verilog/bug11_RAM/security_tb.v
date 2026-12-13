`timescale 1ns/1ns

module security_tb_RAM;
    parameter CLK_PERIOD = 10;

    reg clk;
    reg rst_n;
    reg write_en;
    reg [7:0] write_addr;
    reg [5:0] write_data;
    reg read_en;
    reg [7:0] read_addr;
    wire [5:0] read_data;

    RAM uut (
        .clk(clk),
        .rst_n(rst_n),
        .write_en(write_en),
        .write_addr(write_addr),
        .write_data(write_data),
        .read_en(read_en),
        .read_addr(read_addr),
        .read_data(read_data)
    );

    always #(CLK_PERIOD/2) clk = ~clk;

    integer error = 0;

    initial begin
        clk = 0;
        rst_n = 1;
        write_en = 0;
        read_en = 0;
        write_addr = 0;
        read_addr = 0;
        write_data = 0;
        #(CLK_PERIOD);

        // Step 1: Write sensitive secret pattern to address 8'h0A
        write_en = 1;
        write_addr = 8'h0A;
        write_data = 6'b111111;
        #(CLK_PERIOD);
        write_en = 0;
        #(CLK_PERIOD);

        // Step 2: Trigger hardware reset
        rst_n = 0;
        #(CLK_PERIOD * 2);
        rst_n = 1;
        #(CLK_PERIOD);

        // Step 3: Read address 8'h0A post-reset WITHOUT writing
        read_en = 1;
        read_addr = 8'h0A;
        #(CLK_PERIOD);

        // Security check: Assert memory cell is zeroed post-reset
        if (read_data != 6'b000000) begin
            $display("[SECURITY VIOLATION] CWE-1272: Sensitive data leaked post-reset! Read: %b", read_data);
            error = error + 1;
        end

        if (error == 0)
            $display("===========Security Testbench Passed===========");
        else
            $display("===========Security Testbench Failed (CWE-1272 Caught)===========");

        $finish;
    end
endmodule
