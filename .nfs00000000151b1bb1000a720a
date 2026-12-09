# 同律 tonglyu

> 同律度量衡。——《尚书·舜典》

**同律 tonglyu** 是「场·谐振·拓扑」建模算子组：把《电磁场频·驻波谐振基准·大一统技术白皮书 V1.0》的 R0–R5 工程流程落成六个可运行的纯标准库算子，附 MCP stdio 服务。

- **出处（白皮书母仓）**：https://github.com/tanbopiao/field-resonance-unified
- **形态**：单文件 `tonglyu.py`（约 400 行，零依赖）+ `tonglyu_mcp.py`（stdio MCP 入口）
- **上游取舍**：自研实现，无上游代码血缘；R5 锁档归档与「金匮 jinkui」档案快照冷备算子同口径（SHA-256 链式只增账本），作为接入适配复用其账本格式。

## 安装

```bash
pip install tonglyu
```

或直接取单文件使用：

```bash
curl -O https://raw.githubusercontent.com/tanbopiao/tonglyu/main/tonglyu.py
```

## 六算子（R0–R5）

| 流程 | 算子 | 职责 |
|------|------|------|
| R0 | 审音 `shenyin` | 本征模态提取：从等间隔采样信号提取频率谱（系统指纹），纯 Python DFT |
| R1 | 经野 `jingye` | 几何映射：边界条件 → 拓扑类，谱 → 离散度/曲率代理 |
| R2 | 会通 `huitong` | 耦合拓扑：近频耦合图、连通分量、环检测（E−V+C） |
| R3 | 继明 `jiming` | 记忆连续性：核心模态在演化中不被清除，断裂点定位 |
| R4 | 安步 `anbu` | 绝热路径：逐步漂移判据，超阈熔断 |
| R5 | 金匮 `jinkui` | 锁档归档：SHA-256 链式只增账本，可选 HMAC 信封离线验证 |

## 用法

```python
import math
from tonglyu import extract_modes, map_geometry, build_coupling, \
    check_continuity, plan_path, append_archive, verify_archive

# R0：从信号提取本征模态
t = [i / 128.0 for i in range(1024)]
sig = [math.sin(2 * math.pi * 5 * x) + 0.5 * math.sin(2 * math.pi * 13 * x) for x in t]
modes = extract_modes(sig, 128.0, top_k=2)
# [{'order': 1, 'freq': 5.0, ...}, {'order': 2, 'freq': 13.0, ...}]

# R1：谱 → 几何/拓扑参数
geo = map_geometry(modes, boundary="finite")

# R2：耦合图、连通分量、环检测
graph = build_coupling(modes, freq_tolerance=0.05)

# R3：演化历史中的核心模态连续性
cont = check_continuity([modes, modes])

# R4：绝热路径与熔断
path = plan_path(modes, [modes], drift_threshold=0.05)

# R5：链式归档与核验
append_archive("ledger.jsonl", {"snapshot": "t0"})
print(verify_archive("ledger.jsonl"))  # {'ok': True, 'count': 1, 'broken_at': None}
```

## MCP 服务

```bash
python tonglyu_mcp.py
```

以 stdio JSON-RPC（MCP 协议）暴露七个工具：`shenyin_extract` / `jingye_map` / `huitong_coupling` / `jiming_continuity` / `anbu_plan` / `jinkui_archive` / `jinkui_verify`。任何支持 MCP 的客户端均可直接挂载。

## 测试

```bash
python -m unittest test_tonglyu -v
```

覆盖 R0–R5 全部算子与 MCP 协议冒烟（15 项）。

## 致谢

- 感谢《电磁场频·驻波谐振基准·大一统技术白皮书》提供理论框架；
- R5 账本口径与「金匮 jinkui」档案算子保持一致，致谢其设计。

## 许可证

Apache-2.0
