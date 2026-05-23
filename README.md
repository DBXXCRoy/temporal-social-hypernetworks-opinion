# SA — 基于时序社交超网络的舆情传播特性分析

以2026年3月"李荣浩 vs 单依纯《李白》改编侵权争议"为案例，采集微博和B站数据，构建时序社交超网络模型，分析舆情传播特性。

## 快速开始

### 环境要求
- Python 3.8+
- Windows / macOS / Linux 均可

### 安装依赖

```bash
# 仅数据处理和仿真（无需安装额外依赖）
# 清洗、增强、建模、SIR仿真均使用Python标准库

# 完整运行（含爬虫）
pip install requests beautifulsoup4 lxml

# 含情感分析（需GPU加速）
pip install requests beautifulsoup4 lxml torch transformers

# 含图表绘制
pip install matplotlib numpy
```

### 运行顺序

```bash
# 1. 数据采集（需联网，Cookie已过期需自行更换）
python weibo_crawl.py          # 微博爬虫 → data/weibo/batches/
python bili_crawl.py           # B站爬虫 → data/bilibili/

# 2. 数据清洗（无需联网）
python cleaning_weibo.py       # 微博清洗 → data/weibo/cleaned/
python bili_processing.py      # B站弹幕清洗 → data/bilibili/

# 3. 数据增强
python data_enrichment.py      # 话题+时间修复 → data/weibo/cleaned/*_v2.json

# 4. 情感分析（需torch+transformers）
cd sentiment
python step1_roberta_label.py           # RoBERTa标注
python step2_correction_stance_user.py  # 梗词修正+立场+画像
python step3_hyperedges.py              # 超边构建

# 5. 超网络建模
cd ..
python modeling_v6.py         # → data/model/model_results_v5.json

# 6. SIR仿真
cd simulation/code
python sir_hypernetwork.py    # 4场景仿真
python draw_figures.py        # 图表重绘
```

## 技术路线

```
weibo_crawl.py / bili_crawl.py    数据采集
         ↓
cleaning_weibo.py / bili_processing.py    数据清洗
         ↓
data_enrichment.py    数据增强（话题+时间修复）
         ↓
sentiment/step1_roberta_label.py    RoBERTa情感标注
         ↓
sentiment/step2_correction_stance_user.py    梗词修正+立场检测+用户画像
         ↓
sentiment/step3_hyperedges.py    话题超边+互动超边构建
         ↓
modeling_v6.py    时序超度/话题多样性/互动强度/综合评分
         ↓
simulation/code/sir_hypernetwork.py    4场景SIR传播仿真
```

## 项目结构

```
SA/
├── README.md                  本文件
├── .gitignore                 Git忽略规则
│
├── 【数据采集】
├── weibo_crawl.py             微博爬虫（帖子+评论）
├── bili_crawl.py              B站爬虫（视频+弹幕）
│
├── 【数据清洗】
├── cleaning_weibo.py          微博清洗v2
├── bili_processing.py         B站弹幕清洗+超边
│
├── 【数据增强】
├── data_enrichment.py         话题补充+时间戳修复+评论继承话题
│
├── 【情感分析】
├── sentiment/
│   ├── step1_roberta_label.py         Step1: RoBERTa情感标注
│   ├── step2_correction_stance_user.py Step2: 梗词修正+立场+画像
│   ├── step3_hyperedges.py            Step3: 超边构建
│   └── data/dict/slang_dict.txt       梗词典（~100+条）
│
├── 【超网络建模】
├── modeling_v6.py             时序超网络建模v5
│
├── 【传播仿真】
├── simulation/
│   └── code/
│       ├── sir_hypernetwork.py   4场景SIR仿真
│       └── draw_figures.py       图表重绘
│
├── 【数据】
├── data/
│   ├── keywords.txt           搜索关键词（790条热搜）
│   ├── topics_list.txt        话题列表
│   ├── bilibili/              B站数据（json，不上传）
│   ├── weibo/                 微博数据（json，不上传）
│   └── model/                 模型输出（json，不上传）
│
└── 【论文图表】
└── paper/                     图表PNG（~50张）
```

## 仿真场景

| 场景 | 名称 | 种子节点 | 网络类型 | 特殊设置 |
|------|------|----------|----------|----------|
| A | 自然传播 | 随机5人 | 超网络 | baseline |
| B | 关键节点引爆 | Top-5关键节点 | 超网络 | — |
| C | 情感催化 | Top-5关键节点 | 超网络 | 动态β（负面×3） |
| D | 传统网络对比 | Top-5关键节点 | 二元网络 | 超边拆成点对点 |

**核心参数：** β=0.015, γ=0.1, 14个窗口(6h/窗口), 25,959用户

**关键发现：**
- A/B/C场景传播覆盖率~99%，D场景仅14人（验证超网络必要性）
- 正面主导事件情感催化+1.7%，负面主导+20.0%

## 数据规模

| 指标 | 数量 |
|------|------|
| 微博话题 | 790个 |
| 用户画像 | 26,000+ |
| 话题超边 | ~140个 |
| 互动超边 | ~3,300个 |
| 梗词典 | 100+条（4类标签） |

## 注意事项

- 保持SA目录结构，所有脚本使用相对路径
- `weibo_crawl.py`的Cookie已过期，需自行更换
- `step1`首次运行需下载模型（~400MB）
- json文件已通过`.gitignore`排除，不上传GitHub
- 敏感信息（Cookie等）已排除

---
最后更新：2026-05-23
