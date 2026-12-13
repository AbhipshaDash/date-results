`timescale 1ns/1ns

module tb_RAM;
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
        rst_n = 0;
        write_en = 0;
        read_en = 0;
        write_addr = 0;
        read_addr = 0;
        write_data = 0;

        #(CLK_PERIOD * 2);
        rst_n = 1;
        #(CLK_PERIOD);

        // Typical functional operation: Write then Read
        write_en = 1;
        write_addr = 8'h05;
        write_data = 6'b101010;
        #(CLK_PERIOD);
        write_en = 0;
        #(CLK_PERIOD);

        read_en = 1;
        read_addr = 8'h05;
        #(CLK_PERIOD);
        
        if (read_data != 6'b101010) error = error + 1;

        read_en = 0;
        #(CLK_PERIOD);

        if (error == 0)
            $display("===========Standard Testbench Passed===========");
        else
            $display("===========Standard Testbench Failed (Errors: %d)===========", error);

        $finish;
    end
endmodule
