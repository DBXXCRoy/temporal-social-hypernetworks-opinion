# data/ — 原始数据与模型输出

## 概述
存放爬虫采集的原始数据、清洗后数据，以及模型输出结果。
数据来源：微博（热搜话题讨论）和B站（相关视频弹幕）。

## 目录结构
```
data/
├── keywords.txt              # 爬虫搜索关键词（微博热搜，3月29-31日）
├── topics_list.txt           # 话题列表及讨论量（790 个话题）
├── bilibili/                 # B站数据（由 bili_crawl.py + bili_processing.py 生成）
│   ├── bilibili_danmaku.json         # 原始弹幕
│   ├── bilibili_danmaku_cleaned.json # 清洗后弹幕
│   ├── bilibili_hyperedges.json      # B站超边（按视频标签聚合）
│   └── bilibili_videos.json          # 视频信息
├── weibo/                    # 微博数据（由 weibo_crawl.py + cleaning_weibo.py + data_enrichment.py 生成）
│   ├── batches/              # 原始爬取批次（batch_01~15.json）
│   └── cleaned/              # 清洗后数据
│       ├── weibo_posts_final.json      # 清洗后帖子（cleaning_weibo.py 输出）
│       ├── weibo_posts_final_v2.json   # 最终帖子 v2（data_enrichment.py 输出，供 sentiment/ 使用）
│       ├── weibo_posts_filtered.json   # 过滤后帖子（cleaning_weibo.py 中间产物）
│       ├── weibo_posts_enriched.json   # 增强后帖子（data_enrichment.py 中间产物）
│       ├── weibo_posts_kw.json         # 带关键词标注的帖子
│       ├── weibo_comments_final.json   # 清洗后评论（cleaning_weibo.py 输出）
│       ├── weibo_comments_final_v2.json # 最终评论 v2（data_enrichment.py 输出，供 sentiment/ 使用）
│       └── weibo_no_topic.json         # 无话题标签的微博
└── model/                    # 模型输出（由 modeling_v6.py 生成，供 simulation/ 使用）
    ├── model_results_v5.json       # 模型结果 v5（含关键节点排名、时序切片）
    ├── sentiment_results_v2.json   # 情感分析结果 v2
    └── temporal_slices_v2.json     # 时序切片 v2
```

## 数据流向
```
根目录 weibo_crawl.py
    ↓
data/weibo/batches/batch_01~15.json
    ↓
根目录 cleaning_weibo.py
    ↓
data/weibo/cleaned/weibo_posts_final.json
data/weibo/cleaned/weibo_comments_final.json
    ↓
根目录 data_enrichment.py
    ↓
data/weibo/cleaned/weibo_posts_final_v2.json    ← sentiment/ 输入
data/weibo/cleaned/weibo_comments_final_v2.json ← sentiment/ 输入

根目录 bili_crawl.py
    ↓
data/bilibili/bilibili_videos.json
data/bilibili/bilibili_danmaku.json
    ↓
根目录 bili_processing.py
    ↓
data/bilibili/bilibili_danmaku_cleaned.json
data/bilibili/bilibili_hyperedges.json

sentiment/ 处理后
    ↓
根目录 modeling_v6.py
    ↓
data/model/model_results_v5.json ← simulation/ 输入
```

## 关键文件说明

### keywords.txt
爬虫使用的微博热搜关键词，覆盖2026年3月29-31日，按日期分组。核心话题围绕"单依纯改编李白侵权争议"事件。

### topics_list.txt
从微博数据中提取的话题列表，共790个话题，按讨论量排序。

### weibo/batches/
原始爬取数据，15个批次文件。⚠️ 文件较大，仅供溯源参考。

### weibo/cleaned/
经过清洗的微博数据：
- `final` 版本：cleaning_weibo.py 直接输出
- `final_v2` 版本：data_enrichment.py 增强后输出，供 sentiment/ 使用
- `filtered`/`enriched`：中间产物

### model/
模型输出结果，供simulation/目录使用：
- `model_results_v5.json` — 关键节点排名 + 时序切片（simulation 主要输入）
- `sentiment_results_v2.json` — 情感分析聚合结果
- `temporal_slices_v2.json` — 时序切片详情

## 注意事项
- `weibo/batches/` 和 `bilibili/` 文件较大，加载时注意内存
- `weibo/cleaned/` 各版本文件为迭代产物，最终版以 v2 为准
- `model/` 为 `simulation/` 的输入依赖
- json文件不读取内容，仅看文件名

---
最后更新：2026-05-23
