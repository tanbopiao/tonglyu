# -*- coding: utf-8 -*-
"""同律 tonglyu MCP stdio 入口

以 JSON-RPC 2.0（MCP 协议）暴露六个算子：
  shenyin_extract   R0 本征模态提取
  jingye_map        R1 几何映射
  huitong_coupling  R2 耦合拓扑
  jiming_continuity R3 记忆连续性
  anbu_plan         R4 绝热路径
  jinkui_archive    R5 锁档归档（追加）
  jinkui_verify     R5 锁档核验

纯标准库，零依赖。运行：python tonglyu_mcp.py
"""

from __future__ import annotations

import json
import sys

import tonglyu as tl

PROTOCOL_VERSION = "2024-11-05"

TOOLS = [
    {
        "name": "shenyin_extract",
        "description": "R0 审音：从等间隔采样信号中提取本征模态（频率/幅值/相位），并可选生成谱指纹。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "samples": {"type": "array", "items": {"type": "number"},
                            "description": "实数采样序列"},
                "sample_rate": {"type": "number", "description": "采样率 Hz"},
                "top_k": {"type": "integer", "description": "取幅值前 K 个模态，默认 5"},
                "freq_min": {"type": "number", "description": "最低频率阈值 Hz，默认 0"},
                "fingerprint_bins": {"type": "integer",
                                     "description": "同时返回谱指纹的直方图桶数，默认 8；0 表示不返回"},
            },
            "required": ["samples", "sample_rate"],
        },
    },
    {
        "name": "jingye_map",
        "description": "R1 经野：把模态谱映射为几何/拓扑参数（边界条件→拓扑类，谱→离散度与曲率代理）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "modes": {"type": "array", "description": "shenyin_extract 返回的模态表"},
                "boundary": {"type": "string",
                             "enum": ["finite", "periodic", "infinite"],
                             "description": "边界条件类型，默认 finite"},
            },
            "required": ["modes"],
        },
    },
    {
        "name": "huitong_coupling",
        "description": "R2 会通：构建模态耦合图，给出连通分量与环数（E-V+C）。默认近频耦合，也可显式给边。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "modes": {"type": "array", "description": "模态表"},
                "freq_tolerance": {"type": "number",
                                   "description": "近频耦合相对容差，默认 0.05"},
                "links": {"type": "array",
                          "description": "显式边 [[i, j, weight], ...]（模态序号从 1 起）"},
            },
            "required": ["modes"],
        },
    },
    {
        "name": "jiming_continuity",
        "description": "R3 继明：检查演化历史中核心模态的连续性，给出保持度与断裂点。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "history": {"type": "array",
                            "description": "按时间序的模态表列表"},
                "core_ratio": {"type": "integer",
                               "description": "核心模态取前 1/core_ratio，默认 3"},
                "freq_tolerance": {"type": "number", "description": "频率容差，默认 0.05"},
            },
            "required": ["history"],
        },
    },
    {
        "name": "anbu_plan",
        "description": "R4 安步：沿参数路径逐步核对基线模态漂移，超阈即熔断。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "baseline_modes": {"type": "array", "description": "基线模态表"},
                "steps": {"type": "array", "description": "演化各步的模态表列表"},
                "drift_threshold": {"type": "number",
                                    "description": "漂移熔断阈值，默认 0.05"},
            },
            "required": ["baseline_modes", "steps"],
        },
    },
    {
        "name": "jinkui_archive",
        "description": "R5 金匮：向链式账本追加一条档案（SHA-256 链，可选 HMAC 信封）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "ledger_path": {"type": "string", "description": "账本 JSONL 文件路径"},
                "state": {"description": "要归档的状态对象"},
                "key": {"type": "string", "description": "可选 HMAC 信封密钥"},
            },
            "required": ["ledger_path", "state"],
        },
    },
    {
        "name": "jinkui_verify",
        "description": "R5 金匮：核验整本账本（链完整性 + 可选信封 MAC）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "ledger_path": {"type": "string", "description": "账本 JSONL 文件路径"},
                "key": {"type": "string", "description": "可选 HMAC 信封密钥"},
            },
            "required": ["ledger_path"],
        },
    },
]


def _dispatch(name, args):
    if name == "shenyin_extract":
        modes = tl.extract_modes(args["samples"], args["sample_rate"],
                                 top_k=args.get("top_k", 5),
                                 freq_min=args.get("freq_min", 0.0))
        out = {"modes": modes}
        bins = args.get("fingerprint_bins", 8)
        if bins:
            out["fingerprint"] = tl.spectrum_fingerprint(modes, bins=bins)
        return out
    if name == "jingye_map":
        return tl.map_geometry(args["modes"], boundary=args.get("boundary", "finite"))
    if name == "huitong_coupling":
        links = args.get("links")
        if links is not None:
            links = [tuple(e) for e in links]
        return tl.build_coupling(args["modes"],
                                 freq_tolerance=args.get("freq_tolerance", 0.05),
                                 links=links)
    if name == "jiming_continuity":
        return tl.check_continuity(args["history"],
                                   core_ratio=args.get("core_ratio", 3),
                                   freq_tolerance=args.get("freq_tolerance", 0.05))
    if name == "anbu_plan":
        return tl.plan_path(args["baseline_modes"], args["steps"],
                            drift_threshold=args.get("drift_threshold", 0.05))
    if name == "jinkui_archive":
        rec = tl.append_archive(args["ledger_path"], args["state"],
                                key=args.get("key"))
        return {"record": rec}
    if name == "jinkui_verify":
        return tl.verify_archive(args["ledger_path"], key=args.get("key"))
    raise ValueError(f"unknown tool: {name}")


def handle(req):
    method = req.get("method", "")
    rid = req.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "tonglyu", "version": tl.__version__},
        }}
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = req["params"]["name"]
        args = req["params"].get("arguments", {})
        try:
            out = _dispatch(name, args)
            content = [{"type": "text",
                        "text": json.dumps(out, ensure_ascii=False)}]
            return {"jsonrpc": "2.0", "id": rid,
                    "result": {"content": content, "isError": False}}
        except Exception as exc:  # noqa: BLE001 —— 错误回传调用方
            return {"jsonrpc": "2.0", "id": rid,
                    "result": {"content": [{"type": "text", "text": str(exc)}],
                               "isError": True}}
    if rid is not None:
        return {"jsonrpc": "2.0", "id": rid,
                "error": {"code": -32601, "message": f"method not found: {method}"}}
    return None


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
