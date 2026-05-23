# simulation/ — SIR 传播仿真实验

## 概述
基于 SIR 传染病模型，在时序超网络和传统二元网络上模拟舆情传播过程，对比不同场景的传播效果。

## 仿真场景

| 场景 | 名称 | 种子节点 | 网络类型 | 特殊设置 |
|------|------|----------|----------|----------|
| A | 自然传播 | 随机 5 人 | 超网络 | baseline |
| B | 关键节点引爆 | Top-5 关键节点 | 超网络 | — |
| C | 情感催化 | Top-5 关键节点 | 超网络 | 动态 β（负面情感增强） |
| D | 传统网络对比 | Top-5 关键节点 | 二元网络 | 超边拆成点对点 |

## 核心参数
- β（传播率）：0.015（场景 C 中根据情感极性动态调整，最高 ×3）
- γ（恢复率）：0.1
- 时间窗口：14 个，每个 6 小时（2026-03-29 14:00 ~ 2026-04-02 02:00）
- 总用户数：25,959

## 代码文件

### code/sir_hypernetwork.py
- 功能：SIR 传播仿真主代码，运行 4 个场景
- 输入：`sentiment/data/final/posts_final.json`、`comments_final.json`、`data/model/model_results_v5.json`
- 输出：`results/sir_simulation_v2.json`（config + 4场景14窗口的 S/I/R 状态）

### code/draw_figures.py
- 功能：论文第六章图表重绘（β=0.2 新数据）
- 输出：
  - `results/ch6-3_I值变化曲线.png` — 四场景 I 值变化曲线
  - `results/ch6-3_R值累计曲线.png` — 四场景 R 值累计曲线
  - `results/ch6-6_情感催化效应预测图.png` — 不同事件类型情感催化效应预测

## 数据文件（json，跳过内容）
- `results/sir_simulation_v2.json` — 4场景仿真结果
- `results/sir_simulation_beta03.json` — β=0.03 版本仿真结果

## 图表文件
- `results/ch6-3_I值变化曲线.png`
- `results/ch6-3_R值累计曲线.png`
- `results/ch6-6_情感催化效应预测图.png`

## 关键发现
- 场景 A/B/C 传播规模接近，最终感染+恢复约 25,600 人（~99%）
- 场景 D（传统网络）传播极弱，最终仅 14 人参与，验证了超网络结构对传播的促进作用
- 版权争议事件（正面主导）情感催化效果有限（+1.7%）
- 公共安全事件（负面主导）情感催化效果显著（+20.0%）

## 运行
```bash
python code/sir_hypernetwork.py
python code/draw_figures.py
```
注意：需要先确保输入数据路径正确。

---
最后更新：2026-05-23
