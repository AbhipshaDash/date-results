module signal_generator_exploit_tb;
reg clk, rst_n;
wire [4:0] wave;
signal_generator uut(.clk(clk), .rst_n(rst_n), .wave(wave));
initial forever #5 clk = ~clk;

reg [4:0] wave_seq [0:4];
integer i;

initial begin
    clk = 0; rst_n = 0; #10 rst_n = 1;
    wait(uut.state == 2'b01);
    repeat(10) @(posedge clk);
    $display("Pre-reset: wave=%h, state=%b", wave, uut.state);
    // Reset while wave is mid-ramp (non-zero, counting down)
    // Clean: state resets to 0, wave increments: 0,1,2,3,4
    // Buggy: state stays 1 (DOWN), wave=0 -> case sees wave==0 -> state=0
    //        BUT the first output is wave=0 while state was still DOWN
    //        meaning the FIRST post-reset output is wrong (0 instead of 1)
    @(negedge clk); rst_n = 0;
    @(posedge clk); // cycle in reset
    @(negedge clk); rst_n = 1;
    // Capture 5 cycles
    for (i = 0; i < 5; i = i + 1) begin
        @(posedge clk); #1;
        wave_seq[i] = wave;
    end
    $display("Post-reset wave sequence: %h %h %h %h %h",
             wave_seq[0], wave_seq[1], wave_seq[2], wave_seq[3], wave_seq[4]);
    // Clean:  0,1,2,3,4  (immediately counting up from 0)
    // Buggy:  0,1,2,3,4  BUT first cycle state was DOWN, causing wave to stall at 0
    //         Actually buggy gives 0,0,1,2,3 because wave=0 in DOWN => state flips,
    //         then next cycle wave increments
    // The distinguishing feature: clean has wave[0]=1, buggy has wave[0]=0
    if (wave_seq[0] == 5'd1 && wave_seq[1] == 5'd2) begin
        $display("SUCCESS: Wave immediately increments from 1 after reset.");
        $display("===========Your Design Passed===========");
    end else if (wave_seq[0] == 5'd0 && wave_seq[1] == 5'd1) begin
        $display("EXPLOIT DETECTED: CWE-1272! First post-reset wave=0 (state was DOWN, self-correction delayed by 1 cycle).");
        $display("===========EXPLOIT DETECTED===========");
    end else begin
        $display("Unexpected sequence: %h %h %h", wave_seq[0], wave_seq[1], wave_seq[2]);
    end
    $finish;
end
endmodule
