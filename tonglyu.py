# -*- coding: utf-8 -*-
"""同律 tonglyu —— 场·谐振·拓扑 建模算子组（R0–R5）

出处：《电磁场频·驻波谐振基准·大一统 技术白皮书 V1.0（公开版）》
      https://github.com/tanbopiao/field-resonance-unified

六个算子对应白皮书 R0–R5 工程流程：

  R0 审音 shenyin  —— 本征模态提取：从信号中提取本征频率谱（系统指纹）
  R1 经野 jingye   —— 几何映射：边界条件 → 拓扑类，谱 → 几何参数
  R2 会通 huitong  —— 耦合拓扑：模态间耦合图、连通分量、环检测
  R3 继明 jiming   —— 记忆连续性：核心模态在演化中不被清除
  R4 安步 anbu     —— 绝热路径：漂移判据、超阈熔断、小步演化
  R5 金匮 jinkui   —— 锁档归档：SHA-256 链式只增账本（复用金匮算子口径）

纯标准库，零依赖。单文件可携带。
"""

from __future__ import annotations

import hashlib
import hmac
import json
import math
from datetime import datetime, timezone

__version__ = "0.1.0"

# ---------------------------------------------------------------------------
# R0 审音 shenyin —— 本征模态提取
# ---------------------------------------------------------------------------


def extract_modes(samples, sample_rate, top_k=5, freq_min=0.0):
    """从等间隔采样信号中提取本征模态（离散傅里叶，纯 Python）。

    samples: 实数序列；sample_rate: 采样率（Hz）。
    返回按幅值降序的模态表：[{order, freq, amplitude, phase}]。
    order 从 1 起，按频率升序重排——白皮书口径：低阶 = 低频 = 核心模态。
    """
    x = [float(v) for v in samples]
    n = len(x)
    if n < 2:
        return []
    # 去均值，避免直流泄漏
    mean = sum(x) / n
    x = [v - mean for v in x]
    raw = []
    half = n // 2
    for k in range(1, half + 1):
        ang = -2.0 * math.pi * k / n
        re = im = 0.0
        cos_a, sin_a = math.cos(ang), math.sin(ang)
        # 递推旋转子，避免每点重复三角函数
        c, s = 1.0, 0.0
        for v in x:
            re += v * c
            im += v * s
            c, s = c * cos_a - s * sin_a, c * sin_a + s * cos_a
        freq = k * sample_rate / n
        if freq < freq_min:
            continue
        amp = 2.0 * math.sqrt(re * re + im * im) / n
        phase = math.atan2(im, re)
        raw.append({"freq": freq, "amplitude": amp, "phase": phase})
    raw.sort(key=lambda m: -m["amplitude"])
    picked = raw[: max(0, int(top_k))]
    picked.sort(key=lambda m: m["freq"])
    modes = []
    for i, m in enumerate(picked, start=1):
        modes.append({
            "order": i,
            "freq": round(m["freq"], 6),
            "amplitude": round(m["amplitude"], 6),
            "phase": round(m["phase"], 6),
        })
    return modes


def spectrum_fingerprint(modes, bins=8):
    """把模态谱压成定长指纹（归一化频率直方图），用于基线比对。"""
    if not modes:
        return [0.0] * bins
    fmax = max(m["freq"] for m in modes) or 1.0
    hist = [0.0] * bins
    for m in modes:
        idx = min(bins - 1, int(m["freq"] / fmax * bins))
        hist[idx] += m["amplitude"]
    total = sum(hist) or 1.0
    return [round(v / total, 6) for v in hist]


# ---------------------------------------------------------------------------
# R1 经野 jingye —— 几何映射（边界条件 → 拓扑类；谱 → 几何参数）
# ---------------------------------------------------------------------------

_BOUNDARY_TOPOLOGY = {
    "finite": {"topology_class": "compact_with_boundary",
               "mode_shape": "sin(n*pi*x/L)", "quantum": "n=1,2,3,..."},
    "periodic": {"topology_class": "torus_like",
                 "mode_shape": "exp(i*k*x)", "quantum": "k=0,±1,±2,..."},
    "infinite": {"topology_class": "open_manifold",
                 "mode_shape": "plane_wave", "quantum": "k continuous"},
}


def map_geometry(modes, boundary="finite"):
    """把模态谱映射为几何/拓扑参数（白皮书 R1）。

    返回 {boundary, topology_class, mode_shape, quantum, curvature_proxy,
          dispersion}；curvature_proxy 为谱形集中度，dispersion 为归一化
    频率离散度——谱越散，几何越“弯”。
    """
    if boundary not in _BOUNDARY_TOPOLOGY:
        raise ValueError("boundary must be one of: finite, periodic, infinite")
    info = dict(_BOUNDARY_TOPOLOGY[boundary])
    info["boundary"] = boundary
    freqs = [m["freq"] for m in modes]
    if len(freqs) >= 2:
        mean = sum(freqs) / len(freqs)
        var = sum((f - mean) ** 2 for f in freqs) / len(freqs)
        dispersion = math.sqrt(var) / (mean or 1.0)
    else:
        dispersion = 0.0
    info["dispersion"] = round(dispersion, 6)
    info["curvature_proxy"] = round(min(1.0, dispersion), 6)
    info["quantum_numbers"] = [m["order"] for m in modes]
    return info


# ---------------------------------------------------------------------------
# R2 会通 huitong —— 耦合拓扑（耦合图、连通分量、环检测）
# ---------------------------------------------------------------------------


class _UnionFind:
    def __init__(self):
        self.parent = {}

    def find(self, a):
        self.parent.setdefault(a, a)
        while self.parent[a] != a:
            self.parent[a] = self.parent[self.parent[a]]
            a = self.parent[a]
        return a

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra
            return True
        return False


def build_coupling(modes, freq_tolerance=0.05, links=None):
    """构建模态耦合图（白皮书 R2）。

    默认规则：近频耦合——两模态频率相对差 ≤ freq_tolerance 记一条边；
    也可用 links=[(i, j, weight), ...] 显式给边（i/j 为模态序号，从 1 起）。
    返回 {edges, components, cycles, adjacency}。
    """
    ids = [m["order"] for m in modes]
    freq = {m["order"]: m["freq"] for m in modes}
    edges = []
    if links is not None:
        for a, b, w in links:
            edges.append({"a": a, "b": b, "weight": round(float(w), 6)})
    else:
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = ids[i], ids[j]
                fa, fb = freq[a], freq[b]
                if abs(fa - fb) <= freq_tolerance * max(fa, fb, 1e-9):
                    edges.append({"a": a, "b": b, "weight": 1.0})
    uf = _UnionFind()
    for e in edges:
        uf.union(e["a"], e["b"])
    nodes = set(ids)
    for e in edges:
        nodes.update([e["a"], e["b"]])
    components = len({uf.find(n) for n in nodes})
    # 环数 = E - V + C（森林为 0）
    cycles = len(edges) - len(nodes) + components
    adjacency = {}
    for e in edges:
        adjacency.setdefault(e["a"], []).append(e["b"])
        adjacency.setdefault(e["b"], []).append(e["a"])
    return {
        "edges": edges,
        "components": components,
        "cycles": max(0, cycles),
        "adjacency": adjacency,
    }


# ---------------------------------------------------------------------------
# R3 继明 jiming —— 记忆连续性（核心模态不被演化清除）
# ---------------------------------------------------------------------------


def check_continuity(history, core_ratio=3, freq_tolerance=0.05):
    """检查演化历史中核心模态的连续性（白皮书 R3）。

    history: 按时间序的模态表列表（每项为 extract_modes 的返回值）。
    core_ratio: 取前 1/core_ratio 的低阶模态为核心（默认前 1/3）。
    返回 {continuity_score, core_orders, kept, lost, breakpoints}。
    breakpoints 为核心模态消失的快照序号（0 起）。
    """
    if not history:
        return {"continuity_score": 1.0, "core_orders": [], "kept": [],
                "lost": [], "breakpoints": []}
    first = history[0]
    n_core = max(1, len(first) // int(core_ratio))
    core_orders = [m["order"] for m in first[:n_core]]
    core_freqs = {m["order"]: m["freq"] for m in first[:n_core]}
    breakpoints = []
    for idx, snap in enumerate(history):
        live = [m["freq"] for m in snap]
        for o in core_orders:
            f0 = core_freqs[o]
            if not any(abs(f - f0) <= freq_tolerance * max(f0, 1e-9)
                       for f in live):
                breakpoints.append({"snapshot": idx, "order": o})
    lost = sorted({b["order"] for b in breakpoints})
    kept = [o for o in core_orders if o not in lost]
    score = len(kept) / len(core_orders) if core_orders else 1.0
    return {
        "continuity_score": round(score, 6),
        "core_orders": core_orders,
        "kept": kept,
        "lost": lost,
        "breakpoints": breakpoints,
    }


# ---------------------------------------------------------------------------
# R4 安步 anbu —— 绝热路径（漂移判据、超阈熔断）
# ---------------------------------------------------------------------------


def plan_path(baseline_modes, steps, drift_threshold=0.05):
    """沿参数路径逐步核对漂移（白皮书 R4）。

    baseline_modes: 基线模态表；steps: 演化各步的模态表列表（按序）。
    任一基线模态在某步漂移 |Δf|/f > drift_threshold 即熔断：
    该步及之后标记 halt，此前各步标记 proceed。
    返回 {verdicts, fused_at, max_drift}；fused_at 为首个熔断步序（0 起，
    未熔断为 None）。
    """
    base = {m["order"]: m["freq"] for m in baseline_modes}
    verdicts = []
    fused_at = None
    max_drift = 0.0
    for idx, snap in enumerate(steps):
        live = {m["order"]: m["freq"] for m in snap}
        step_drift = 0.0
        for o, f0 in base.items():
            f1 = live.get(o)
            if f1 is None:
                step_drift = float("inf")
                break
            step_drift = max(step_drift, abs(f1 - f0) / max(abs(f0), 1e-9))
        max_drift = max(max_drift, step_drift if step_drift != float("inf") else 1e9)
        if fused_at is not None:
            verdicts.append({"step": idx, "verdict": "halted",
                             "drift": None})
        elif step_drift > drift_threshold:
            fused_at = idx
            verdicts.append({"step": idx, "verdict": "halt",
                             "drift": round(step_drift, 6)})
        else:
            verdicts.append({"step": idx, "verdict": "proceed",
                             "drift": round(step_drift, 6)})
    return {"verdicts": verdicts, "fused_at": fused_at,
            "max_drift": (round(max_drift, 6) if max_drift < 1e8 else None)}


# ---------------------------------------------------------------------------
# R5 金匮 jinkui —— 锁档归档（SHA-256 链式只增账本）
# ---------------------------------------------------------------------------


def _canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def archive_record(state, prev_hash, key=None, ts=None):
    """生成一条链式档案记录：hash = SHA256(prev_hash + canonical(record))。

    key 提供时额外附 HMAC 信封（防篡改可离线验证）。
    """
    ts = ts or datetime.now(timezone.utc).isoformat()
    payload = {"ts": ts, "state": state, "prev": prev_hash}
    digest = hashlib.sha256(
        (prev_hash + _canonical(payload)).encode("utf-8")).hexdigest()
    record = dict(payload)
    record["hash"] = digest
    if key:
        record["mac"] = hmac.new(key.encode("utf-8"),
                                 digest.encode("utf-8"),
                                 hashlib.sha256).hexdigest()
    return record


def append_archive(ledger_path, state, key=None):
    """向账本文件追加一条档案；返回该记录。账本为 JSONL，只增不覆盖。"""
    prev = "0" * 64
    try:
        with open(ledger_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    prev = json.loads(line)["hash"]
    except FileNotFoundError:
        pass
    record = archive_record(state, prev, key=key)
    with open(ledger_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def verify_archive(ledger_path, key=None):
    """核验整本账本：链完整、（如有）信封 MAC 正确。

    返回 {ok, count, broken_at}；broken_at 为首个断链记录序号（0 起）。
    """
    prev = "0" * 64
    ok, count, broken_at = True, 0, None
    try:
        with open(ledger_path, "r", encoding="utf-8") as f:
            for i, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                payload = {"ts": rec["ts"], "state": rec["state"],
                           "prev": rec["prev"]}
                digest = hashlib.sha256(
                    (prev + _canonical(payload)).encode("utf-8")).hexdigest()
                if rec["prev"] != prev or rec["hash"] != digest:
                    ok, broken_at = False, i
                    break
                if key:
                    expect = hmac.new(key.encode("utf-8"),
                                      digest.encode("utf-8"),
                                      hashlib.sha256).hexdigest()
                    if rec.get("mac") != expect:
                        ok, broken_at = False, i
                        break
                prev = rec["hash"]
                count += 1
    except FileNotFoundError:
        return {"ok": True, "count": 0, "broken_at": None}
    return {"ok": ok, "count": count, "broken_at": broken_at}
