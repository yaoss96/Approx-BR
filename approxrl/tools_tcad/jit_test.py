import torch, time
code = """
template <typename T> void probe(T a_, T b_, T& o0, T& o1, T& o2, T& o3, T& o4, T& o5, T& o6, T& o7) {
  unsigned long long A = (unsigned long long)a_, B = (unsigned long long)b_;
  unsigned long long w = (A * 2654435761ULL) ^ (B << 3);
  o0 = (T)(w & 1023ULL); o1 = (T)A; o2 = (T)B; o3 = (T)(A*B); o4 = 1; o5 = 2; o6 = 3; o7 = (T)__popcll(w);
}"""
t0 = time.time()
fn = torch.cuda.jiterator._create_multi_output_jit_fn(code, num_outputs=8)
a = torch.arange(4, dtype=torch.float64, device="cuda"); b = torch.full((4,), 5.0, dtype=torch.float64, device="cuda")
out = fn(a, b)
torch.cuda.synchronize()
print("compiled+ran in %.1fs" % (time.time() - t0), [o.tolist() for o in out[:4]], out[7].tolist())
