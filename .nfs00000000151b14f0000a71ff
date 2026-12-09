# -*- coding: utf-8 -*-
"""同律 tonglyu 单元测试（R0–R5 全覆盖 + MCP 协议冒烟）"""

import json
import math
import os
import subprocess
import sys
import tempfile
import unittest

import tonglyu as tl
import tonglyu_mcp as tlm


def synth(t, components):
    """合成信号：components = [(freq, amp, phase), ...]"""
    return [sum(a * math.sin(2 * math.pi * f * x + p) for f, a, p in components)
            for x in t]


class TestShenyin(unittest.TestCase):
    def test_two_tone_extraction(self):
        # 5 Hz + 13 Hz 双频信号，采样率 128 Hz，1024 点
        t = [i / 128.0 for i in range(1024)]
        sig = synth(t, [(5.0, 1.0, 0.0), (13.0, 0.5, math.pi / 4)])
        modes = tl.extract_modes(sig, 128.0, top_k=2, freq_min=0.5)
        freqs = [m["freq"] for m in modes]
        self.assertEqual(len(modes), 2)
        self.assertAlmostEqual(freqs[0], 5.0, places=1)
        self.assertAlmostEqual(freqs[1], 13.0, places=1)
        # 幅值比约 2:1
        self.assertGreater(modes[0]["amplitude"], modes[1]["amplitude"] * 1.5)
        # 低阶 = 低频
        self.assertEqual(modes[0]["order"], 1)
        self.assertEqual(modes[1]["order"], 2)

    def test_fingerprint_normalized(self):
        modes = [{"order": 1, "freq": 5.0, "amplitude": 1.0, "phase": 0.0},
                 {"order": 2, "freq": 13.0, "amplitude": 1.0, "phase": 0.0}]
        fp = tl.spectrum_fingerprint(modes, bins=8)
        self.assertAlmostEqual(sum(fp), 1.0, places=6)
        self.assertEqual(len(fp), 8)

    def test_empty_signal(self):
        self.assertEqual(tl.extract_modes([1.0], 10.0), [])


class TestJingye(unittest.TestCase):
    def test_boundary_mapping(self):
        modes = [{"order": 1, "freq": 5.0, "amplitude": 1.0, "phase": 0.0},
                 {"order": 2, "freq": 15.0, "amplitude": 1.0, "phase": 0.0}]
        info = tl.map_geometry(modes, boundary="finite")
        self.assertEqual(info["topology_class"], "compact_with_boundary")
        self.assertEqual(info["quantum_numbers"], [1, 2])
        self.assertGreater(info["dispersion"], 0.0)
        self.assertEqual(tl.map_geometry(modes, boundary="periodic")["topology_class"],
                         "torus_like")

    def test_invalid_boundary(self):
        with self.assertRaises(ValueError):
            tl.map_geometry([], boundary="weird")


class TestHuitong(unittest.TestCase):
    def test_near_freq_coupling(self):
        modes = [{"order": 1, "freq": 10.0, "amplitude": 1.0, "phase": 0.0},
                 {"order": 2, "freq": 10.3, "amplitude": 1.0, "phase": 0.0},
                 {"order": 3, "freq": 50.0, "amplitude": 1.0, "phase": 0.0}]
        g = tl.build_coupling(modes, freq_tolerance=0.05)
        # 10 与 10.3 耦合，50 独立 → 2 个分量，无环
        self.assertEqual(g["components"], 2)
        self.assertEqual(g["cycles"], 0)
        self.assertEqual(len(g["edges"]), 1)

    def test_cycle_detection(self):
        modes = [{"order": i, "freq": 10.0, "amplitude": 1.0, "phase": 0.0}
                 for i in (1, 2, 3)]
        g = tl.build_coupling(modes, links=[(1, 2, 1.0), (2, 3, 1.0), (3, 1, 1.0)])
        self.assertEqual(g["cycles"], 1)
        self.assertEqual(g["components"], 1)


class TestJiming(unittest.TestCase):
    def _mode(self, o, f):
        return {"order": o, "freq": f, "amplitude": 1.0, "phase": 0.0}

    def test_core_mode_lost(self):
        h1 = [self._mode(1, 5.0), self._mode(2, 13.0), self._mode(3, 40.0)]
        h2 = [self._mode(1, 5.1), self._mode(2, 13.2), self._mode(3, 41.0)]
        h3 = [self._mode(2, 13.1), self._mode(3, 40.5)]  # 核心模态 1 消失
        r = tl.check_continuity([h1, h2, h3], core_ratio=1)
        self.assertIn(1, r["lost"])
        self.assertIn(2, r["kept"])
        self.assertEqual(r["breakpoints"][0]["snapshot"], 2)
        self.assertLess(r["continuity_score"], 1.0)

    def test_full_continuity(self):
        h1 = [self._mode(1, 5.0), self._mode(2, 13.0)]
        h2 = [self._mode(1, 5.05), self._mode(2, 13.1)]
        r = tl.check_continuity([h1, h2])
        self.assertEqual(r["continuity_score"], 1.0)
        self.assertEqual(r["breakpoints"], [])


class TestAnbu(unittest.TestCase):
    def _mode(self, o, f):
        return {"order": o, "freq": f, "amplitude": 1.0, "phase": 0.0}

    def test_fuse_on_drift(self):
        base = [self._mode(1, 10.0)]
        steps = [[self._mode(1, 10.1)],   # 漂移 1% → 放行
                 [self._mode(1, 11.0)],   # 漂移 10% → 熔断
                 [self._mode(1, 10.0)]]   # 熔断后保持 halted
        r = tl.plan_path(base, steps, drift_threshold=0.05)
        self.assertEqual(r["fused_at"], 1)
        self.assertEqual([v["verdict"] for v in r["verdicts"]],
                         ["proceed", "halt", "halted"])

    def test_no_fuse(self):
        base = [self._mode(1, 10.0)]
        r = tl.plan_path(base, [[self._mode(1, 10.2)], [self._mode(1, 10.4)]],
                         drift_threshold=0.05)
        self.assertIsNone(r["fused_at"])
        self.assertAlmostEqual(r["max_drift"], 0.04, places=6)


class TestJinkui(unittest.TestCase):
    def test_chain_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ledger.jsonl")
            r1 = tl.append_archive(path, {"step": 1, "freq": 5.0}, key="k1")
            r2 = tl.append_archive(path, {"step": 2, "freq": 5.1}, key="k1")
            self.assertNotEqual(r1["hash"], r2["hash"])
            self.assertIn("mac", r2)
            v = tl.verify_archive(path, key="k1")
            self.assertTrue(v["ok"])
            self.assertEqual(v["count"], 2)
            # 篡改中间记录
            with open(path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            rec = json.loads(lines[0])
            rec["state"]["freq"] = 999.0
            lines[0] = json.dumps(rec, ensure_ascii=False) + "\n"
            with open(path, "w", encoding="utf-8") as f:
                f.writelines(lines)
            v2 = tl.verify_archive(path, key="k1")
            self.assertFalse(v2["ok"])
            self.assertEqual(v2["broken_at"], 0)

    def test_wrong_key_fails(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ledger.jsonl")
            tl.append_archive(path, {"a": 1}, key="right")
            self.assertFalse(tl.verify_archive(path, key="wrong")["ok"])


class TestMcpSmoke(unittest.TestCase):
    """MCP 协议冒烟：initialize / tools/list / tools/call"""

    def test_protocol_roundtrip(self):
        reqs = [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                        "params": {}}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
            json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                        "params": {"name": "shenyin_extract",
                                   "arguments": {"samples": [math.sin(2 * math.pi * 5 * i / 128) for i in range(256)],
                                                 "sample_rate": 128.0}}}),
        ]
        here = os.path.dirname(os.path.abspath(__file__))
        p = subprocess.run([sys.executable, os.path.join(here, "tonglyu_mcp.py")],
                           input="\n".join(reqs) + "\n",
                           capture_output=True, text=True, timeout=60)
        outs = [json.loads(l) for l in p.stdout.strip().splitlines() if l.strip()]
        self.assertEqual(len(outs), 3)
        self.assertEqual(outs[0]["result"]["serverInfo"]["name"], "tonglyu")
        names = {t["name"] for t in outs[1]["result"]["tools"]}
        self.assertEqual(names, {"shenyin_extract", "jingye_map",
                                 "huitong_coupling", "jiming_continuity",
                                 "anbu_plan", "jinkui_archive", "jinkui_verify"})
        payload = json.loads(outs[2]["result"]["content"][0]["text"])
        self.assertTrue(payload["modes"])
        self.assertFalse(outs[2]["result"]["isError"])

    def test_tool_error_reported(self):
        req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                          "params": {"name": "jingye_map",
                                     "arguments": {"modes": [], "boundary": "weird"}}})
        here = os.path.dirname(os.path.abspath(__file__))
        p = subprocess.run([sys.executable, os.path.join(here, "tonglyu_mcp.py")],
                           input=req + "\n", capture_output=True, text=True,
                           timeout=60)
        out = json.loads(p.stdout.strip())
        self.assertTrue(out["result"]["isError"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
