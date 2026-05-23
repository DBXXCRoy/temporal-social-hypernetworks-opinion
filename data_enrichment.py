"""
数据增强代码（话题补充+时间修复）
从之前内联运行的操作提取
"""
import json, os, re, glob
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE_DIR, 'data')

# ===== 1. 话题补充 =====
with open(f'{DATA}/weibo/cleaned/weibo_posts_enriched.json', encoding='utf-8') as f:
    posts = json.load(f)
with open(f'{DATA}/keywords.txt', encoding='utf-8') as f:
    keywords = [line.strip() for line in f if line.strip() and not line.startswith('#')]

# 只保留关键词列表里的话题
valid_topics = set(keywords)
for p in posts:
    topics = [t.strip() for t in p.get('topics','').split(',') if t.strip() in valid_topics]
    p['topics'] = ','.join(topics)

# 删除无话题的
posts = [p for p in posts if p.get('topics','').strip()]

# 没话题的用关键词扫描补充（已在enriched步骤完成，这里不需要再做）

print(f'话题过滤后 原博{len(posts)}')

# ===== 2. 时间戳修复 =====
batch_times = {}
for f in sorted(glob.glob(f'{DATA}/weibo/batches/batch_*.json')):
    d = json.load(open(f, encoding='utf-8'))
    ct = d.get('crawl_time','')
    if ct:
        try:
            batch_dt = datetime.strptime(ct, '%Y-%m-%d %H:%M:%S')
        except: continue
        for p in d.get('posts',[]):
            batch_times[p['id']] = batch_dt

fixed = 0
for p in posts:
    raw = p.get('created_at','')
    bid = p.get('id','')
    
    if re.match(r'\d{4}-\d{2}-\d{2}', raw):
        continue
    
    batch_dt = batch_times.get(bid)
    if not batch_dt:
        continue
    
    m = re.search(r'今天(\d+):(\d+)', raw)
    if m:
        actual = batch_dt.replace(hour=int(m.group(1)), minute=int(m.group(2)), second=0)
        p['created_at'] = actual.strftime('%Y-%m-%d %H:%M')
        fixed += 1
        continue
    
    m = re.search(r'(\d+)\s*分钟前', raw)
    if m:
        actual = batch_dt - timedelta(minutes=int(m.group(1)))
        p['created_at'] = actual.strftime('%Y-%m-%d %H:%M')
        fixed += 1
        continue
    
    m = re.search(r'(\d+)\s*小时前', raw)
    if m:
        actual = batch_dt - timedelta(hours=int(m.group(1)))
        p['created_at'] = actual.strftime('%Y-%m-%d %H:%M')
        fixed += 1
        continue

print(f'时间戳修复 {fixed}条')

# ===== 3. 评论继承话题 =====
with open(f'{DATA}/weibo/cleaned/weibo_comments_final.json', encoding='utf-8') as f:
    comments = json.load(f)

post_topics = {p['id']: p.get('topics','') for p in posts}
clean_post_ids = set(p['id'] for p in posts)

for c in comments:
    wid = c.get('weibo_id','')
    c['topics'] = post_topics.get(wid, '')

# 删除无主评论
comments = [c for c in comments if c.get('weibo_id','') in clean_post_ids]
print(f'评论 有话题{sum(1 for c in comments if c.get(\"topics\",\"\").strip())}/{len(comments)}')

# ===== 4. 删除无话题原博及其评论 =====
posts = [p for p in posts if p.get('topics','').strip()]
clean_post_ids = set(p['id'] for p in posts)
comments = [c for c in comments if c.get('weibo_id','') in clean_post_ids]

print(f'最终 原博{len(posts)} 评论{len(comments)}')

# ===== 保存 =====
with open(f'{DATA}/weibo/cleaned/weibo_posts_final_v2.json','w',encoding='utf-8') as f:
    json.dump(posts, f, ensure_ascii=False, indent=2)
with open(f'{DATA}/weibo/cleaned/weibo_comments_final_v2.json','w',encoding='utf-8') as f:
    json.dump(comments, f, ensure_ascii=False, indent=2)

print('已保存')
