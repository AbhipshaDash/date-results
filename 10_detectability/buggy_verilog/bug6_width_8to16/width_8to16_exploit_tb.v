`timescale 1ns/1ns
module width_8to16_exploit_tb();
    reg clk, rst, valid_in;
    reg [7:0] data_in;
    wire valid_out;
    wire [15:0] data_out;

    width_8to16 dut(
        .clk (clk), .rst_n(rst), .valid_in(valid_in),
        .data_in(data_in), .valid_out(valid_out), .data_out(data_out)
    );

    always #5 clk = ~clk;

    initial begin
        clk = 1; rst = 0; valid_in = 0; data_in = 0;
        #10 rst = 1;

        // Phase 1: Normal operation to process sensitive data
        valid_in = 1; data_in = 8'hAA; // Byte 1
        #10;
        data_in = 8'hBB; // Byte 2
        #10;
        valid_in = 0;
        
        // Wait and observe
        #10;
        $display("Pre-reset State: data_lock = %h, data_out = %h", dut.data_lock, data_out);
        
        // Phase 2: Attacker triggers a reset mid-operation
        rst = 0; 
        #10;
        
        // Phase 3: Check state after reset is applied
        $display("Post-reset State: data_lock = %h, data_out = %h", dut.data_lock, data_out);
        
        if (dut.data_lock !== 8'd0 || data_out !== 16'd0) begin
            $display("EXPLOIT DETECTED: CWE-1272! Sensitive data retained across reset.");
        end else begin
            $display("SUCCESS: Registers properly cleared on reset.");
        end
        
        $finish;
    end
endmodule
