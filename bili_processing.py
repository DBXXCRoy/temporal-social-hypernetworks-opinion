"""
B站弹幕清洗（参考代码）
实际清洗结果在 data/bilibili/bilibili_danmaku_cleaned.json
"""
import json, re, os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE_DIR, 'data', 'bilibili')

# 加载原始弹幕
with open(f'{DATA}/bilibili_danmaku.json', encoding='utf-8') as f: danmakus = json.load(f)
print(f'原始弹幕 {len(danmakus)}')

# 1. 去重
seen = set()
deduped = []
for d in danmakus:
    text = d['text'].strip()
    if text and text not in seen:
        seen.add(text)
        deduped.append(d)
print(f'去重后 {len(deduped)} (去重{len(danmakus)-len(deduped)})')

# 2. 清洗无效内容
clean = []
removed = {'empty':0, 'short':0, 'symbol':0}
for d in deduped:
    text = d['text'].strip()
    if not text: removed['empty']+=1; continue
    if len(text)<2: removed['short']+=1; continue
    if re.match(r'^[\U0001F300-\U0001F9FF\U00002600-\U000027BF\[\]（）()！!？?。，、\s]+$', text):
        removed['symbol']+=1; continue
    clean.append(d)
print(f'清洗后 {len(clean)} {removed}')

# 3. 过滤3月29日14:00之前的
MIN_TIME = datetime(2026, 3, 29, 14, 0)
filtered = []
removed_old = 0
for d in clean:
    t = d.get('send_time', '')
    if t:
        try:
            dt = datetime.strptime(t, '%Y-%m-%d %H:%M:%S')
            if dt >= MIN_TIME:
                filtered.append(d)
            else:
                removed_old += 1
        except:
            filtered.append(d)
    else:
        filtered.append(d)
print(f'时间过滤后 {len(filtered)} 删除旧数据{removed_old}')

# 4. 构建超边（按视频标签）
with open(f'{DATA}/bilibili_videos.json', encoding='utf-8') as f: videos = json.load(f)
video_tags = {v['bvid']: v.get('tags', []) for v in videos}

from collections import defaultdict
tag_danmakus = defaultdict(list)
for d in filtered:
    tags = video_tags.get(d.get('bvid',''), [])
    for tag in tags:
        tag_danmakus[tag].append(d)

print(f'\n超边(标签) {len(tag_danmakus)}')
for tag, dm in sorted(tag_danmakus.items(), key=lambda x: -len(x[1]))[:5]:
    print(f'  {tag} 弹幕{len(dm)}条')

# 保存
with open(f'{DATA}/bilibili_danmaku_cleaned.json', 'w', encoding='utf-8') as f:
    json.dump(filtered, f, ensure_ascii=False, indent=2)

hyperedges = []
for tag, dm in tag_danmakus.items():
    hyperedges.append({
        'source': 'bilibili',
        'tag': tag,
        'danmaku_count': len(dm),
        'video_count': len(set(d['bvid'] for d in dm)),
    })
with open(f'{DATA}/bilibili_hyperedges.json', 'w', encoding='utf-8') as f:
    json.dump(hyperedges, f, ensure_ascii=False, indent=2)

print(f'\n已保存 清洗弹幕{len(filtered)} 超边{len(hyperedges)}')
