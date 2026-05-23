# sentiment/ — 情感分析流水线

## 概述
对微博数据进行情感标注、梗词修正、立场检测，最终构建用户画像和超边数据。
模型基于 RoBERTa（京东中文情感分析版），辅以自定义梗词典进行修正。

## 处理流程

```
step1_roberta_label.py    原始数据 → RoBERTa 情感标注（二分类 + 三分类）
        ↓
step2_correction_stance_user.py  梗词修正 + 立场检测 + 用户画像聚合
        ↓
step3_hyperedges.py       构建话题超边 & 互动超边
```

### Step 1 — RoBERTa 情感标注
- 输入：`posts_labeled.json`、`comments_labeled.json`
- 输出：原地更新，新增 `roberta_binary`（pos/neg）、`roberta_conf`、`roberta_3class`（pos/neg/neu）
- 二分类阈值：直接 argmax；三分类：置信度 < 0.6 归为 neutral
- 模型：`uer/roberta-base-finetuned-jd-binary-chinese`

### Step 2 — 梗词修正 + 立场检测 + 用户画像
- 输入：`posts_corrected.json`、`comments_corrected.json`
- 输出：
  - `posts_final.json` / `comments_final.json` — 新增 `final_sentiment`、`stance`、`source`（slang/roberta）
  - `user_profiles_v2.json` — 用户聚合画像
- 逻辑：
  - 匹配到梗词 → 用梗词标签（含 support_yichun 等）
  - 未匹配 → 用 RoBERTa 情感，按规则映射立场
- 立场类别：支持李荣浩 / 批评单依纯 / 支持单依纯 / 中性吃瓜

### Step 3 — 超边构建
- 输入：`posts_final.json`、`comments_final.json`
- 输出：
  - `topic_hyperedges.json` — 按话题聚合的超边（含情感分、立场分布）
  - `interaction_hyperedges.json` — 按微博 ID 聚合的互动超边（帖子 + 评论）

## 梗词典
- 位置：`data/dict/slang_dict.txt`（参考副本，step2脚本内硬编码 SLANG_DICT）
- 规模：约 100+ 条
- 四类标签：
  - `positive` — 支持李荣浩/正面（维权、硬刚、有理有据、体面...）
  - `negative` — 批评单依纯/负面（侵权、魔改、难听、甩锅...）
  - `neutral` — 吃瓜/中性（吃瓜、蹲后续、理性吃瓜...）
  - `support_yichun` — 支持单依纯（单纯的小女孩、勇敢尝试、审美多元...）

## 数据文件（json，跳过内容）

### 输入（根目录）
- `posts_labeled.json` — step1输入
- `comments_labeled.json` — step1输入
- `posts_corrected.json` — step2输入
- `comments_corrected.json` — step2输入

### 中间产物
- `data/intermediate/bert_samples/` — BERT采样（空）
- `data/intermediate/meme_candidates/meme_phrases_400.json` — 候选梗短语
- `data/intermediate/review/meme_phrases_review.json` — 梗短语审核结果

### 最终输出
- `data/final/posts_final.json` — 最终帖子（含情感+立场）
- `data/final/comments_final.json` — 最终评论（含情感+立场）
- `data/final/user_profiles_v2.json` — 用户画像（26,000+ 用户）
- `data/final/topic_hyperedges.json` — 话题超边（~140 个）
- `data/final/interaction_hyperedges.json` — 互动超边（~3,300 个）

## 数据规模
- 模型：RoBERTa（京东中文情感二分类预训练）
- 梗词典：约 100+ 条（覆盖支持/反对/中性/支持单依纯四类）
- 用户画像：26,000+ 用户
- 话题超边：~140 个
- 互动超边：~3,300 个（有评论的微博）

## 注意事项
- Step 1 的输入文件（posts_labeled / comments_labeled）需从上游预处理获取
- Step 2 的梗词典硬编码在脚本内（SLANG_DICT），`slang_dict.txt` 为参考副本
- `data/intermediate/` 为中间产物，可清理

---
最后更新：2026-05-23
