# 同律 tonglyu

mcp-name: io.github.tanbopiao/tonglyu

> 同律度量衡。——《尚书·舜典》

> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 对齐收编网络装修标准
**同律 tonglyu** 是「场·谐振·拓扑」建模算子组：把《电磁场频·驻波谐振基准·大一统技术白皮书 V1.0》的 R0–R5 工程流程落成六个可运行的纯标准库算子，附 MCP stdio 服务。

- **出处（白皮书母仓）**：https://github.com/tanbopiao/field-resonance-unified
- **形态**：单文件 `tonglyu.py`（约 400 行，零依赖）+ `tonglyu_mcp.py`（stdio MCP 入口）
- **上游取舍**：自研实现，无上游代码血缘；R5 锁档归档与「金匮 jinkui」档案快照冷备算子同口径（SHA-256 链式只增账本），作为接入适配复用其账本格式。

## 一分钟人话版（不需要读白皮书）

tonglyu 的六个算子各自对应一个标准工程概念，**只取工具、不取理论也完全可用**：

| 算子 | 白皮书术语 | 通用工程术语（Standard engineering term） | 你可以用它做什么 |
|------|-----------|------------------------------------------|------------------|
| R0 审音 `shenyin` | 本征模态提取 | 频谱分析 / DFT（spectral analysis） | 从采样信号中找出主要振荡成分，作为系统的"指纹" |
| R1 经野 `jingye` | 几何映射 | 谱特征参数化（spectral parameterization） | 把频谱压成几个可比的几何/统计指标 |
| R2 会通 `huitong` | 耦合拓扑 | 图分析：连通分量与环检测（graph connectivity & cycle detection） | 分析成分之间的关联结构，找出孤立项和成环关系 |
| R3 继明 `jiming` | 记忆连续性 | 基线保持 / 回归检测（baseline retention / regression detection） | 系统演化时检查关键特征是否还在，定位丢失时间点 |
| R4 安步 `anbu` | 绝热路径 | 渐进变更与漂移熔断（gradual rollout with drift circuit-breaker） | 逐步变更时监控关键指标漂移，超阈值立即叫停 |
| R5 金匮 `jinkui` | 锁档归档 | 哈希链审计日志（hash-chained audit log，可选 HMAC） | 只增不改的操作台账，事后可验证是否被篡改 |

**典型组合**：R0 提取基线 → R4 盯着每步变更的漂移、超阈熔断 → R3 检查长期演化中核心特征有没有丢 → R5 把每一步锁进可验证的台账。R1、R2 是可选的深度分析层。

**底层逻辑**：这套工具的理论框架来自《电磁场频·驻波谐振基准·大一统技术白皮书 V1.0》（见下方出处），把信号、几何、拓扑、记忆、演化、归档六个环节统一成一条 R0–R5 流程。白皮书是"为什么这样设计"，本仓库是"直接能用"；不读白皮书不影响使用，想深究设计动机再去母仓。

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
tonglyu serve        # 或 python tonglyu_mcp.py
```

以 stdio JSON-RPC（MCP 协议）暴露七个工具：`shenyin_extract` / `jingye_map` / `huitong_coupling` / `jiming_continuity` / `anbu_plan` / `jinkui_archive` / `jinkui_verify`。任何支持 MCP 的客户端均可直接挂载。

## 命令行（CLI）

安装后提供 `tonglyu` 命令，八个子命令对应全部算子：

```bash
tonglyu extract "0.0,0.098,..." --rate 128 --top 2   # R0 审音
tonglyu map '[...]' --boundary periodic               # R1 经野
tonglyu coupling '[...]' --tol 0.05                   # R2 会通
tonglyu continuity '[...]' --core-ratio 3             # R3 继明
tonglyu plan '[...]' '[...]' --threshold 0.05         # R4 安步
tonglyu archive ledger.jsonl --state '{"t":1}'        # R5 金匮·追加
tonglyu verify ledger.jsonl                           # R5 金匮·核验
tonglyu serve                                         # MCP stdio 服务
```

输入支持逗号分隔数字序列或 `@file.json` 引用文件；`archive --state @` 从 stdin 读状态。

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


## Contact / 联系

- Email: [195162494@qq.com](mailto:195162494@qq.com)
- Website / 官网: [huodouai.com](https://www.huodouai.com)


## FAQ

**What is tonglyu?**
同律 tonglyu (tonglyu) — tonglyu 的六个算子各自对应一个标准工程概念，只取工具、不取理论也完全可用：. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.

<!-- ECOSYSTEM:START -->
---
**生态导航**：本作品属于 [元枢工具货架](https://github.com/tanbopiao)（32 件 MCP，自动聚合）。
同门：[tanze](https://github.com/tanbopiao/tanze)（深研） · [pialuo](https://github.com/tanbopiao/pialuo)（网页提取） · [wengu](https://github.com/tanbopiao/wengu)（跨会话记忆） · [jiwei](https://github.com/tanbopiao/jiwei)（像素特效） · [constraint-runtime](https://github.com/tanbopiao/constraint-runtime)（约束治理） · [agent-eval-engine](https://github.com/tanbopiao/agent-eval-engine)（可验证评测） · [全部作品](https://github.com/tanbopiao)
<!-- ECOSYSTEM:END -->
