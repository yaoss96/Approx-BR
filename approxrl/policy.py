"""Budget-conditioned policy (Contribution 2).

A small Transformer encoder over per-column tokens, modulated by FiLM layers
that are driven by the user query (eps, delta, w).  One set of weights therefore
implements a *family* of policies indexed by the budget, which is what allows
zero-shot response to budgets never seen in training.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

from cells import N_ACTIONS

NFEAT = 8
NQ = 5


class FiLM(nn.Module):
    def __init__(self, nq, d):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(nq, 64), nn.Tanh(),
                                 nn.Linear(64, 2 * d))
        nn.init.zeros_(self.net[-1].weight)
        nn.init.zeros_(self.net[-1].bias)
        self.d = d

    def forward(self, x, q):
        gb = self.net(q)
        g, b = gb[:, :self.d], gb[:, self.d:]
        return x * (1.0 + g).unsqueeze(1) + b.unsqueeze(1)


class Block(nn.Module):
    def __init__(self, d, nhead, film=True):
        super().__init__()
        self.att = nn.MultiheadAttention(d, nhead, batch_first=True)
        self.n1 = nn.LayerNorm(d)
        self.n2 = nn.LayerNorm(d)
        self.ff = nn.Sequential(nn.Linear(d, 2 * d), nn.GELU(), nn.Linear(2 * d, d))
        self.film = FiLM(NQ, d) if film else None

    def forward(self, x, q):
        h = self.n1(x)
        a, _ = self.att(h, h, h, need_weights=False)
        x = x + a
        x = x + self.ff(self.n2(x))
        return self.film(x, q) if self.film is not None else x


class Policy(nn.Module):
    """cond_mode 'film' modulates every layer with the query; 'concat' (an
    ablation) appends the query to every column token at the input instead,
    with a wider input MLP so that both have about the same parameter count."""

    def __init__(self, d=64, nlayer=3, nhead=4, ncol=32, cond=True,
                 cond_mode="film"):
        super().__init__()
        self.cond = cond
        self.cond_mode = cond_mode
        if cond_mode == "concat":
            self.emb = nn.Sequential(nn.Linear(NFEAT + NQ, 320), nn.GELU(),
                                     nn.Linear(320, d))
        else:
            self.emb = nn.Linear(NFEAT, d)
        self.pos = nn.Parameter(torch.zeros(1, ncol, d))
        nn.init.normal_(self.pos, std=0.02)
        self.blocks = nn.ModuleList([Block(d, nhead, film=cond_mode == "film")
                                     for _ in range(nlayer)])
        self.norm = nn.LayerNorm(d)
        self.pi = nn.Sequential(nn.Linear(d + NQ, 128), nn.GELU(),
                                nn.Linear(128, N_ACTIONS))
        self.v = nn.Sequential(nn.Linear(d + NQ, 128), nn.GELU(),
                               nn.Linear(128, 1))

    def forward(self, x, q, active, mask):
        """x: (B,ncol,NFEAT)  q: (B,NQ)  active: (B,) long  mask: (B,A) bool"""
        if not self.cond:
            q = torch.zeros_like(q)
        if self.cond_mode == "concat":
            qx = q.unsqueeze(1).expand(-1, x.shape[1], -1)
            h = self.emb(torch.cat([x, qx], -1)) + self.pos[:, :x.shape[1]]
        else:
            h = self.emb(x) + self.pos[:, :x.shape[1]]
        for b in self.blocks:
            h = b(h, q)
        h = self.norm(h)
        tok = h[torch.arange(h.shape[0]), active]
        z = torch.cat([tok, q], -1)
        logits = self.pi(z)
        logits = logits.masked_fill(~mask, -1e9)
        val = self.v(torch.cat([h.mean(1), q], -1)).squeeze(-1)
        return logits, val


class Dual(nn.Module):
    """Budget-dependent Lagrange multipliers lambda(q) >= 0."""

    def __init__(self, nq=NQ, lam_max=8.0):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(nq, 64), nn.Tanh(), nn.Linear(64, 2))
        nn.init.zeros_(self.net[-1].weight)
        nn.init.constant_(self.net[-1].bias, 0.5)
        self.lam_max = lam_max

    def forward(self, q):
        return self.lam_max * torch.sigmoid(self.net(q))
