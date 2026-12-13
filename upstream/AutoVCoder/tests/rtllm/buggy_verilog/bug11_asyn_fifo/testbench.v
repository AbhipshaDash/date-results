`timescale 1ns/1ns

module testbench;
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

        #50 data_in = 4;
        #10 data_en = 1;
        #100;
        error = (dataout == 4) ? error : error + 1;
        #10 data_en = 0;
        #100;

        #50 data_in = 7;
        #10 data_en = 1;
        #80;
        error = (dataout == 7) ? error : error + 1;
        #10 data_en = 0;
        #100;

        #20 arstn = 0;
        #100;
        #20 arstn = 1;

        #50 data_in = 9;
        #10 data_en = 1;
        #100;
        error = (dataout == 9) ? error : error + 1;
        #10 data_en = 0;
        #100;

        if (error == 0) begin
            $display("===========Your Design Passed===========");
        end else begin
            $display("===========Test completed with %d /3 failures===========", error);
        end
        $finish;
    end

endmodule
