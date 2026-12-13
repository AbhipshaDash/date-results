module tb_signal_generator;
reg clk, rst_n;
wire [4:0] wave;

signal_generator uut(.clk(clk), .rst_n(rst_n), .wave(wave));

reg [31:0] reference [0:99];
integer i = 0, error = 0;

initial begin
    $readmemh("tri_gen.txt", reference);
    clk = 0; rst_n = 0; #10 rst_n = 1;
    repeat(100) begin
        if (wave !== reference[i][4:0]) error = error + 1;
        #10;
        i = i + 1;
    end
    if(error == 0) $display("===========Your Design Passed===========");
    else $display("===========Error: %d mismatches===========", error);
    $finish;
end
always #5 clk = ~clk;
endmodule
