# -*- coding: utf-8 -*-
"""同律 tonglyu 命令行入口

子命令：
  extract     R0 审音：从数字序列提取本征模态
  map         R1 经野：模态谱 → 几何/拓扑参数
  coupling    R2 会通：耦合图、连通分量、环检测
  continuity  R3 继明：演化历史核心模态连续性
  plan        R4 安步：漂移判据与熔断
  archive     R5 金匮：追加链式档案
  verify      R5 金匮：核验账本
  serve       启动 MCP stdio 服务

输入：逗号分隔的数字序列，或 @file.json（JSON 数组）。
"""

from __future__ import annotations

import argparse
import json
import sys

import tonglyu as tl


def _load_numbers(text):
    text = text.strip()
    if text.startswith("@"):
        with open(text[1:], "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.loads("[" + text + "]")
    if not isinstance(data, list):
        raise ValueError("expected a list of numbers")
    return [float(v) for v in data]


def _load_modes(text):
    if text.strip().startswith("@"):
        with open(text.strip()[1:], "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.loads(text)
    if not isinstance(data, list):
        raise ValueError("expected a list of mode objects")
    return data


def _emit(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def cmd_extract(a):
    modes = tl.extract_modes(_load_numbers(a.samples), a.rate,
                             top_k=a.top, freq_min=a.min_freq)
    out = {"modes": modes}
    if a.bins:
        out["fingerprint"] = tl.spectrum_fingerprint(modes, bins=a.bins)
    _emit(out)


def cmd_map(a):
    _emit(tl.map_geometry(_load_modes(a.modes), boundary=a.boundary))


def cmd_coupling(a):
    links = None
    if a.links:
        links = [tuple(e) for e in json.loads(a.links)]
    _emit(tl.build_coupling(_load_modes(a.modes),
                            freq_tolerance=a.tol, links=links))


def cmd_continuity(a):
    _emit(tl.check_continuity(_load_modes(a.history),
                              core_ratio=a.core_ratio, freq_tolerance=a.tol))


def cmd_plan(a):
    _emit(tl.plan_path(_load_modes(a.baseline), _load_modes(a.steps),
                       drift_threshold=a.threshold))


def cmd_archive(a):
    state = json.loads(a.state) if a.state != "@" else json.load(sys.stdin)
    _emit(tl.append_archive(a.ledger, state, key=a.key))


def cmd_verify(a):
    _emit(tl.verify_archive(a.ledger, key=a.key))


def cmd_serve(_):
    import tonglyu_mcp
    tonglyu_mcp.main()


def build_parser():
    p = argparse.ArgumentParser(prog="tonglyu",
                                description="同律 tonglyu —— 场·谐振·拓扑建模算子组（R0-R5）")
    sub = p.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("extract", help="R0 审音：本征模态提取")
    e.add_argument("samples", help="逗号分隔数字序列，或 @file.json")
    e.add_argument("--rate", type=float, required=True, help="采样率 Hz")
    e.add_argument("--top", type=int, default=5, help="取前 K 个模态")
    e.add_argument("--min-freq", type=float, default=0.0, help="最低频率阈值")
    e.add_argument("--bins", type=int, default=8, help="谱指纹桶数，0 不输出")
    e.set_defaults(fn=cmd_extract)

    m = sub.add_parser("map", help="R1 经野：几何映射")
    m.add_argument("modes", help="模态表 JSON，或 @file.json")
    m.add_argument("--boundary", choices=["finite", "periodic", "infinite"],
                   default="finite")
    m.set_defaults(fn=cmd_map)

    c = sub.add_parser("coupling", help="R2 会通：耦合拓扑")
    c.add_argument("modes", help="模态表 JSON，或 @file.json")
    c.add_argument("--tol", type=float, default=0.05, help="近频容差")
    c.add_argument("--links", help='显式边 JSON，如 "[[1,2,1.0]]"')
    c.set_defaults(fn=cmd_coupling)

    j = sub.add_parser("continuity", help="R3 继明：记忆连续性")
    j.add_argument("history", help="模态表列表 JSON，或 @file.json")
    j.add_argument("--core-ratio", type=int, default=3)
    j.add_argument("--tol", type=float, default=0.05)
    j.set_defaults(fn=cmd_continuity)

    pl = sub.add_parser("plan", help="R4 安步：绝热路径")
    pl.add_argument("baseline", help="基线模态表 JSON，或 @file.json")
    pl.add_argument("steps", help="各步模态表列表 JSON，或 @file.json")
    pl.add_argument("--threshold", type=float, default=0.05, help="漂移熔断阈值")
    pl.set_defaults(fn=cmd_plan)

    ar = sub.add_parser("archive", help="R5 金匮：追加档案")
    ar.add_argument("ledger", help="账本 JSONL 路径")
    ar.add_argument("--state", required=True, help="状态 JSON；@ 表示读 stdin")
    ar.add_argument("--key", help="可选 HMAC 密钥")
    ar.set_defaults(fn=cmd_archive)

    vf = sub.add_parser("verify", help="R5 金匮：核验账本")
    vf.add_argument("ledger", help="账本 JSONL 路径")
    vf.add_argument("--key", help="可选 HMAC 密钥")
    vf.set_defaults(fn=cmd_verify)

    sv = sub.add_parser("serve", help="启动 MCP stdio 服务")
    sv.set_defaults(fn=cmd_serve)
    return p


def main(argv=None):
    a = build_parser().parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
