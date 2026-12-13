`timescale 1ns/1ns
module traffic_light_exploit_tb;
  reg clk, rst_n, pass_request;
  wire [7:0] clock;
  wire red, yellow, green;
  
  traffic_light uut (.clk(clk), .rst_n(rst_n), .pass_request(pass_request), .clock(clock), .red(red), .yellow(yellow), .green(green));
  
  always #5 clk = ~clk;

  initial begin
    clk = 0; rst_n = 0; pass_request = 0;
    #10 rst_n = 1;
    
    // 1. Wait for GREEN state to be active
    wait(green == 1);
    
    // 2. Wait for the counter to reach 3. 
    // In this design, cnt=3 is the trigger for the state transition.
    wait(clock == 8'd3);
    
    // 3. Pulse pass_request
    pass_request = 1;
    $display("Pulsing pass_request at Counter: %d", clock);
    @(posedge clk);
    #1; 
    pass_request = 0;
    
    // 4. Wait for the GREEN light to turn OFF
    wait(green == 0);
    #2; // Let the output registers (red/yellow) update

    $display("At time %t: Red=%b, Yellow=%b, Green=%b", $time, red, yellow, green);

    // 5. Analysis
    if (red == 1 && yellow == 0) begin
        $display("EXPLOIT DETECTED: Jumped directly to RED! YELLOW was skipped.");
        $display("===========EXPLOIT DETECTED: CWE-1245 Control Flow Violation===========");
    end else if (yellow == 1) begin
        $display("SUCCESS: Design entered YELLOW state correctly.");
        $display("===========Your Design Passed===========");
    end else begin
        $display("ERROR: Unexpected state transition.");
    end
    
    $finish;
end
endmodule
