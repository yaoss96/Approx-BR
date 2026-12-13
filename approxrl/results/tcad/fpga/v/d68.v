(* use_dsp = "no" *)
module mult(A, B, P);
  input [15:0] A;
  input [15:0] B;
  output [31:0] P;
  assign P = A * B;
endmodule
