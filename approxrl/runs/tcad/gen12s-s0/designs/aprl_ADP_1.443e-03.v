module cell_EX2_2(x0, x1, s, c);
  input x0, x1;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x1, x0})
    2'd0: o = 2'b00;
    2'd1: o = 2'b01;
    2'd2: o = 2'b01;
    2'd3: o = 2'b10;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_EX3_2(x0, x1, x2, s, c);
  input x0, x1, x2;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x2, x1, x0})
    3'd0: o = 2'b00;
    3'd1: o = 2'b01;
    3'd2: o = 2'b01;
    3'd3: o = 2'b10;
    3'd4: o = 2'b01;
    3'd5: o = 2'b10;
    3'd6: o = 2'b10;
    3'd7: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_EX4_2(x0, x1, x2, x3, x4, s, c);
  input x0, x1, x2, x3, x4;
  output s;
  output [1:0] c;
  reg [2:0] o;
  always @(*) case ({x4, x3, x2, x1, x0})
    5'd0: o = 3'b000;
    5'd1: o = 3'b001;
    5'd2: o = 3'b001;
    5'd3: o = 3'b010;
    5'd4: o = 3'b001;
    5'd5: o = 3'b010;
    5'd6: o = 3'b010;
    5'd7: o = 3'b011;
    5'd8: o = 3'b001;
    5'd9: o = 3'b010;
    5'd10: o = 3'b010;
    5'd11: o = 3'b011;
    5'd12: o = 3'b010;
    5'd13: o = 3'b011;
    5'd14: o = 3'b011;
    5'd15: o = 3'b110;
    5'd16: o = 3'b001;
    5'd17: o = 3'b010;
    5'd18: o = 3'b010;
    5'd19: o = 3'b011;
    5'd20: o = 3'b010;
    5'd21: o = 3'b011;
    5'd22: o = 3'b011;
    5'd23: o = 3'b110;
    5'd24: o = 3'b010;
    5'd25: o = 3'b011;
    5'd26: o = 3'b011;
    5'd27: o = 3'b110;
    5'd28: o = 3'b011;
    5'd29: o = 3'b110;
    5'd30: o = 3'b110;
    5'd31: o = 3'b111;
    default: o = 3'b000;
  endcase
  assign s = o[0];
  assign c = o[2:1];
endmodule

module cell_A2_1(x0, x1, s, c);
  input x0, x1;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x1, x0})
    2'd0: o = 2'b00;
    2'd1: o = 2'b01;
    2'd2: o = 2'b01;
    2'd3: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_A3_1(x0, x1, x2, s, c);
  input x0, x1, x2;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x2, x1, x0})
    3'd0: o = 2'b00;
    3'd1: o = 2'b01;
    3'd2: o = 2'b01;
    3'd3: o = 2'b11;
    3'd4: o = 2'b01;
    3'd5: o = 2'b11;
    3'd6: o = 2'b10;
    3'd7: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_A3_2(x0, x1, x2, s, c);
  input x0, x1, x2;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x2, x1, x0})
    3'd0: o = 2'b00;
    3'd1: o = 2'b01;
    3'd2: o = 2'b11;
    3'd3: o = 2'b10;
    3'd4: o = 2'b11;
    3'd5: o = 2'b10;
    3'd6: o = 2'b10;
    3'd7: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_A3_3(x0, x1, x2, s, c);
  input x0, x1, x2;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x2, x1, x0})
    3'd0: o = 2'b00;
    3'd1: o = 2'b01;
    3'd2: o = 2'b01;
    3'd3: o = 2'b00;
    3'd4: o = 2'b01;
    3'd5: o = 2'b00;
    3'd6: o = 2'b10;
    3'd7: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_A3_4(x0, x1, x2, s, c);
  input x0, x1, x2;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x2, x1, x0})
    3'd0: o = 2'b00;
    3'd1: o = 2'b01;
    3'd2: o = 2'b01;
    3'd3: o = 2'b01;
    3'd4: o = 2'b01;
    3'd5: o = 2'b01;
    3'd6: o = 2'b11;
    3'd7: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_A3_5(x0, x1, x2, s, c);
  input x0, x1, x2;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x2, x1, x0})
    3'd0: o = 2'b00;
    3'd1: o = 2'b01;
    3'd2: o = 2'b01;
    3'd3: o = 2'b00;
    3'd4: o = 2'b01;
    3'd5: o = 2'b00;
    3'd6: o = 2'b11;
    3'd7: o = 2'b10;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_A3_6(x0, x1, x2, s, c);
  input x0, x1, x2;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x2, x1, x0})
    3'd0: o = 2'b00;
    3'd1: o = 2'b01;
    3'd2: o = 2'b11;
    3'd3: o = 2'b10;
    3'd4: o = 2'b11;
    3'd5: o = 2'b10;
    3'd6: o = 2'b11;
    3'd7: o = 2'b10;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_A(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_B(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b11;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Yang3(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b11;
    4'd13: o = 2'b10;
    4'd14: o = 2'b10;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_C(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b10;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_D(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b01;
    4'd13: o = 2'b10;
    4'd14: o = 2'b10;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Strollo2(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b10;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Momeni(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b01;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b01;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b01;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Venka(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b01;
    4'd6: o = 2'b01;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b01;
    4'd10: o = 2'b01;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Akbar1(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b00;
    4'd4: o = 2'b01;
    4'd5: o = 2'b01;
    4'd6: o = 2'b01;
    4'd7: o = 2'b01;
    4'd8: o = 2'b11;
    4'd9: o = 2'b11;
    4'd10: o = 2'b11;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b10;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Akbar2(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b01;
    4'd6: o = 2'b01;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b11;
    4'd10: o = 2'b11;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b10;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Sabetz(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b01;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b01;
    4'd4: o = 2'b01;
    4'd5: o = 2'b11;
    4'd6: o = 2'b01;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b11;
    4'd10: o = 2'b01;
    4'd11: o = 2'b11;
    4'd12: o = 2'b11;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Ahma(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b01;
    4'd4: o = 2'b01;
    4'd5: o = 2'b11;
    4'd6: o = 2'b11;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b11;
    4'd10: o = 2'b11;
    4'd11: o = 2'b11;
    4'd12: o = 2'b01;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Ranjbar1(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b10;
    4'd2: o = 2'b10;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b01;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Ranjbar2(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b10;
    4'd3: o = 2'b10;
    4'd4: o = 2'b10;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b01;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Ranjbar3(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b10;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b10;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b01;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule
module mult(A, B, P);
  input [11:0] A;
  input [11:0] B;
  output [23:0] P;
  wire pp_0_0 = A[0] & B[0];
  wire pp_0_1 = A[0] & B[1];
  wire pp_0_2 = A[0] & B[2];
  wire pp_0_3 = A[0] & B[3];
  wire pp_0_4 = A[0] & B[4];
  wire pp_0_5 = A[0] & B[5];
  wire pp_0_6 = A[0] & B[6];
  wire pp_0_7 = A[0] & B[7];
  wire pp_0_8 = A[0] & B[8];
  wire pp_0_9 = A[0] & B[9];
  wire pp_0_10 = A[0] & B[10];
  wire pp_0_11 = A[0] & B[11];
  wire pp_1_0 = A[1] & B[0];
  wire pp_1_1 = A[1] & B[1];
  wire pp_1_2 = A[1] & B[2];
  wire pp_1_3 = A[1] & B[3];
  wire pp_1_4 = A[1] & B[4];
  wire pp_1_5 = A[1] & B[5];
  wire pp_1_6 = A[1] & B[6];
  wire pp_1_7 = A[1] & B[7];
  wire pp_1_8 = A[1] & B[8];
  wire pp_1_9 = A[1] & B[9];
  wire pp_1_10 = A[1] & B[10];
  wire pp_1_11 = A[1] & B[11];
  wire pp_2_0 = A[2] & B[0];
  wire pp_2_1 = A[2] & B[1];
  wire pp_2_2 = A[2] & B[2];
  wire pp_2_3 = A[2] & B[3];
  wire pp_2_4 = A[2] & B[4];
  wire pp_2_5 = A[2] & B[5];
  wire pp_2_6 = A[2] & B[6];
  wire pp_2_7 = A[2] & B[7];
  wire pp_2_8 = A[2] & B[8];
  wire pp_2_9 = A[2] & B[9];
  wire pp_2_10 = A[2] & B[10];
  wire pp_2_11 = A[2] & B[11];
  wire pp_3_0 = A[3] & B[0];
  wire pp_3_1 = A[3] & B[1];
  wire pp_3_2 = A[3] & B[2];
  wire pp_3_3 = A[3] & B[3];
  wire pp_3_4 = A[3] & B[4];
  wire pp_3_5 = A[3] & B[5];
  wire pp_3_6 = A[3] & B[6];
  wire pp_3_7 = A[3] & B[7];
  wire pp_3_8 = A[3] & B[8];
  wire pp_3_9 = A[3] & B[9];
  wire pp_3_10 = A[3] & B[10];
  wire pp_3_11 = A[3] & B[11];
  wire pp_4_0 = A[4] & B[0];
  wire pp_4_1 = A[4] & B[1];
  wire pp_4_2 = A[4] & B[2];
  wire pp_4_3 = A[4] & B[3];
  wire pp_4_4 = A[4] & B[4];
  wire pp_4_5 = A[4] & B[5];
  wire pp_4_6 = A[4] & B[6];
  wire pp_4_7 = A[4] & B[7];
  wire pp_4_8 = A[4] & B[8];
  wire pp_4_9 = A[4] & B[9];
  wire pp_4_10 = A[4] & B[10];
  wire pp_4_11 = A[4] & B[11];
  wire pp_5_0 = A[5] & B[0];
  wire pp_5_1 = A[5] & B[1];
  wire pp_5_2 = A[5] & B[2];
  wire pp_5_3 = A[5] & B[3];
  wire pp_5_4 = A[5] & B[4];
  wire pp_5_5 = A[5] & B[5];
  wire pp_5_6 = A[5] & B[6];
  wire pp_5_7 = A[5] & B[7];
  wire pp_5_8 = A[5] & B[8];
  wire pp_5_9 = A[5] & B[9];
  wire pp_5_10 = A[5] & B[10];
  wire pp_5_11 = A[5] & B[11];
  wire pp_6_0 = A[6] & B[0];
  wire pp_6_1 = A[6] & B[1];
  wire pp_6_2 = A[6] & B[2];
  wire pp_6_3 = A[6] & B[3];
  wire pp_6_4 = A[6] & B[4];
  wire pp_6_5 = A[6] & B[5];
  wire pp_6_6 = A[6] & B[6];
  wire pp_6_7 = A[6] & B[7];
  wire pp_6_8 = A[6] & B[8];
  wire pp_6_9 = A[6] & B[9];
  wire pp_6_10 = A[6] & B[10];
  wire pp_6_11 = A[6] & B[11];
  wire pp_7_0 = A[7] & B[0];
  wire pp_7_1 = A[7] & B[1];
  wire pp_7_2 = A[7] & B[2];
  wire pp_7_3 = A[7] & B[3];
  wire pp_7_4 = A[7] & B[4];
  wire pp_7_5 = A[7] & B[5];
  wire pp_7_6 = A[7] & B[6];
  wire pp_7_7 = A[7] & B[7];
  wire pp_7_8 = A[7] & B[8];
  wire pp_7_9 = A[7] & B[9];
  wire pp_7_10 = A[7] & B[10];
  wire pp_7_11 = A[7] & B[11];
  wire pp_8_0 = A[8] & B[0];
  wire pp_8_1 = A[8] & B[1];
  wire pp_8_2 = A[8] & B[2];
  wire pp_8_3 = A[8] & B[3];
  wire pp_8_4 = A[8] & B[4];
  wire pp_8_5 = A[8] & B[5];
  wire pp_8_6 = A[8] & B[6];
  wire pp_8_7 = A[8] & B[7];
  wire pp_8_8 = A[8] & B[8];
  wire pp_8_9 = A[8] & B[9];
  wire pp_8_10 = A[8] & B[10];
  wire pp_8_11 = A[8] & B[11];
  wire pp_9_0 = A[9] & B[0];
  wire pp_9_1 = A[9] & B[1];
  wire pp_9_2 = A[9] & B[2];
  wire pp_9_3 = A[9] & B[3];
  wire pp_9_4 = A[9] & B[4];
  wire pp_9_5 = A[9] & B[5];
  wire pp_9_6 = A[9] & B[6];
  wire pp_9_7 = A[9] & B[7];
  wire pp_9_8 = A[9] & B[8];
  wire pp_9_9 = A[9] & B[9];
  wire pp_9_10 = A[9] & B[10];
  wire pp_9_11 = A[9] & B[11];
  wire pp_10_0 = A[10] & B[0];
  wire pp_10_1 = A[10] & B[1];
  wire pp_10_2 = A[10] & B[2];
  wire pp_10_3 = A[10] & B[3];
  wire pp_10_4 = A[10] & B[4];
  wire pp_10_5 = A[10] & B[5];
  wire pp_10_6 = A[10] & B[6];
  wire pp_10_7 = A[10] & B[7];
  wire pp_10_8 = A[10] & B[8];
  wire pp_10_9 = A[10] & B[9];
  wire pp_10_10 = A[10] & B[10];
  wire pp_10_11 = A[10] & B[11];
  wire pp_11_0 = A[11] & B[0];
  wire pp_11_1 = A[11] & B[1];
  wire pp_11_2 = A[11] & B[2];
  wire pp_11_3 = A[11] & B[3];
  wire pp_11_4 = A[11] & B[4];
  wire pp_11_5 = A[11] & B[5];
  wire pp_11_6 = A[11] & B[6];
  wire pp_11_7 = A[11] & B[7];
  wire pp_11_8 = A[11] & B[8];
  wire pp_11_9 = A[11] & B[9];
  wire pp_11_10 = A[11] & B[10];
  wire pp_11_11 = A[11] & B[11];
  wire n144;
  wire n145;
  wire n146;
  wire n147;
  wire n148;
  wire n149;
  wire n150;
  wire n151;
  wire n152;
  wire n153;
  wire n154;
  wire n155;
  wire n156;
  wire n157;
  wire n158;
  wire n159;
  wire n160;
  wire n161;
  wire n162;
  wire n163;
  wire n164;
  wire n165;
  wire n166;
  wire n167;
  wire n168;
  wire n169;
  wire n170;
  wire n171;
  wire n172;
  wire n173;
  wire n174;
  wire n175;
  wire n176;
  wire n177;
  wire n178;
  wire n179;
  wire n180;
  wire n181;
  wire n182;
  wire n183;
  wire n184;
  wire n185;
  wire n186;
  wire n187;
  wire n188;
  wire n189;
  wire n190;
  wire n191;
  wire n192;
  wire n193;
  wire n194;
  wire n195;
  wire n196;
  wire n197;
  wire n198;
  wire n199;
  wire n200;
  wire n201;
  wire n202;
  wire n203;
  wire n204;
  wire n205;
  wire n206;
  wire n207;
  wire n208;
  wire n209;
  wire n210;
  wire n211;
  wire n212;
  wire n213;
  wire n214;
  wire n215;
  wire n216;
  wire n217;
  wire n218;
  wire n219;
  wire n220;
  wire n221;
  wire n222;
  wire n223;
  wire n224;
  wire n225;
  wire n226;
  wire n227;
  wire n228;
  wire n229;
  wire n230;
  wire n231;
  wire n232;
  wire n233;
  wire n234;
  wire n235;
  wire n236;
  wire n237;
  wire n238;
  wire n239;
  wire n240;
  wire n241;
  wire n242;
  wire n243;
  wire n244;
  wire n245;
  wire n246;
  wire n247;
  wire n248;
  wire n249;
  wire n250;
  wire n251;
  wire n252;
  wire n253;
  wire n254;
  wire n255;
  wire n256;
  wire n257;
  wire n258;
  wire n259;
  wire n260;
  wire n261;
  wire n262;
  wire n263;
  wire n264;
  wire n265;
  wire n266;
  wire n267;
  wire n268;
  wire n269;
  wire n270;
  wire n271;
  wire n272;
  wire n273;
  wire n274;
  wire n275;
  wire n276;
  wire n277;
  wire n278;
  wire n279;
  wire n280;
  wire n281;
  wire n282;
  wire n283;
  wire n284;
  wire n285;
  wire n286;
  wire n287;
  cell_AP42_Ranjbar1 u0(pp_0_3, pp_1_2, pp_2_1, pp_3_0, n144, n145);
  cell_AP42_Ranjbar3 u1(pp_0_4, pp_1_3, pp_2_2, pp_3_1, n146, n147);
  cell_AP42_Ranjbar1 u2(pp_0_5, pp_1_4, pp_2_3, pp_3_2, n148, n149);
  cell_AP42_Ranjbar1 u3(pp_4_1, pp_5_0, n148, n147, n150, n151);
  cell_AP42_Akbar1 u4(pp_0_6, pp_1_5, pp_2_4, pp_3_3, n152, n153);
  cell_EX3_2 u5(pp_0_7, pp_1_6, pp_2_5, n154, n155);
  cell_A3_1 u6(pp_3_4, pp_4_3, pp_5_2, n156, n157);
  cell_A3_4 u7(pp_6_1, pp_7_0, n153, n158, n159);
  cell_A2_1 u8(n156, n154, n160, n161);
  cell_AP42_B u9(pp_0_8, pp_1_7, pp_2_6, pp_3_5, n162, n163);
  cell_AP42_Ranjbar2 u10(pp_4_4, pp_5_3, pp_6_2, pp_7_1, n164, n165);
  cell_EX4_2 u11(pp_8_0, n157, n155, n164, n161, n166, {n168, n167});
  cell_AP42_Ranjbar1 u12(pp_0_9, pp_1_8, pp_2_7, pp_3_6, n169, n170);
  cell_AP42_Venka u13(pp_4_5, pp_5_4, pp_6_3, pp_7_2, n171, n172);
  cell_AP42_Ranjbar3 u14(pp_8_1, pp_9_0, n171, n165, n173, n174);
  cell_AP42_Yang3 u15(n169, n163, n173, n167, n175, n176);
  cell_AP42_B u16(pp_0_10, pp_1_9, pp_2_8, pp_3_7, n177, n178);
  cell_AP42_Yang3 u17(pp_4_6, pp_5_5, pp_6_4, pp_7_3, n179, n180);
  cell_AP42_C u18(pp_8_2, pp_9_1, pp_10_0, n172, n181, n182);
  cell_EX4_2 u19(n170, n179, n177, n181, n174, n183, {n185, n184});
  cell_AP42_B u20(pp_0_11, pp_1_10, pp_2_9, pp_3_8, n186, n187);
  cell_AP42_B u21(pp_4_7, pp_5_6, pp_6_5, pp_7_4, n188, n189);
  cell_EX4_2 u22(pp_8_3, pp_9_2, pp_10_1, pp_11_0, n180, n190, {n192, n191});
  cell_AP42_Yang3 u23(n178, n186, n188, n182, n193, n194);
  cell_EX3_2 u24(n190, n193, n184, n195, n196);
  cell_EX3_2 u25(pp_1_11, pp_2_10, pp_3_9, n197, n198);
  cell_EX4_2 u26(pp_4_8, pp_5_7, pp_6_6, pp_7_5, pp_8_4, n199, {n201, n200});
  cell_EX4_2 u27(pp_9_3, pp_10_2, pp_11_1, n197, n187, n202, {n204, n203});
  cell_EX4_2 u28(n189, n199, n191, n192, n194, n205, {n207, n206});
  cell_EX3_2 u29(n202, n205, n196, n208, n209);
  cell_EX4_2 u30(pp_2_11, pp_3_10, pp_4_9, pp_5_8, pp_6_7, n210, {n212, n211});
  cell_EX3_2 u31(pp_7_6, pp_8_5, pp_9_4, n213, n214);
  cell_EX3_2 u32(pp_10_3, pp_11_2, n198, n215, n216);
  cell_EX4_2 u33(n213, n200, n201, n210, n215, n217, {n219, n218});
  cell_EX4_2 u34(n203, n204, n217, n206, n207, n220, {n222, n221});
  cell_EX4_2 u35(pp_3_11, pp_4_10, pp_5_9, pp_6_8, pp_7_7, n223, {n225, n224});
  cell_EX4_2 u36(pp_8_6, pp_9_5, pp_10_4, pp_11_3, n214, n226, {n228, n227});
  cell_AP42_C u37(n211, n212, n223, n216, n229, n230);
  cell_EX3_2 u38(n226, n229, n218, n231, n232);
  cell_AP42_C u39(n219, n231, n221, n222, n233, n234);
  cell_EX4_2 u40(pp_4_11, pp_5_10, pp_6_9, pp_7_8, pp_8_7, n235, {n237, n236});
  cell_EX4_2 u41(pp_9_6, pp_10_5, pp_11_4, n224, n225, n238, {n240, n239});
  cell_EX4_2 u42(n235, n227, n228, n230, n238, n241, {n243, n242});
  cell_EX3_2 u43(n232, n241, n234, n244, n245);
  cell_EX4_2 u44(pp_5_11, pp_6_10, pp_7_9, pp_8_8, pp_9_7, n246, {n248, n247});
  cell_EX4_2 u45(pp_10_6, pp_11_5, n236, n237, n246, n249, {n251, n250});
  cell_EX3_2 u46(n239, n240, n249, n252, n253);
  cell_EX3_2 u47(n252, n242, n243, n254, n255);
  cell_EX4_2 u48(pp_6_11, pp_7_10, pp_8_9, pp_9_8, pp_10_7, n256, {n258, n257});
  cell_EX3_2 u49(pp_11_6, n247, n248, n259, n260);
  cell_EX3_2 u50(n256, n259, n250, n261, n262);
  cell_AP42_A u51(n251, n253, n261, n255, n263, n264);
  cell_EX4_2 u52(pp_7_11, pp_8_10, pp_9_9, pp_10_8, pp_11_7, n265, {n267, n266});
  cell_EX3_2 u53(n257, n258, n265, n268, n269);
  cell_EX3_2 u54(n260, n268, n262, n270, n271);
  cell_EX4_2 u55(pp_8_11, pp_9_10, pp_10_9, pp_11_8, n266, n272, {n274, n273});
  cell_EX3_2 u56(n267, n269, n272, n275, n276);
  cell_EX3_2 u57(pp_9_11, pp_10_10, pp_11_9, n277, n278);
  cell_EX2_2 u58(n277, n273, n279, n280);
  cell_EX3_2 u59(n274, n279, n276, n281, n282);
  cell_EX4_2 u60(pp_10_11, pp_11_10, n278, n280, n282, n283, {n285, n284});
  cell_EX2_2 u61(pp_11_11, n284, n286, n287);
  wire [23:0] row0 = {n287, n285, n283, n281, n275, n270, n263, n254, n244, n233, n209, n208, n185, n183, n168, 1'b0, n160, 1'b0, n150, 1'b0, n144, 1'b0, pp_0_1, pp_0_0};
  wire [23:0] row1 = {1'b0, n286, 1'b0, 1'b0, n271, n264, 1'b0, n245, 1'b0, 1'b0, n220, 1'b0, n195, n176, n175, 1'b0, n158, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, pp_1_0, 1'b0};
  assign P = row0 + row1 + 24'd0;
endmodule