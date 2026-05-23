"""
微博数据清洗 v2 - 严格按用户规则
"""
import json, re, os
from collections import defaultdict
from datetime import datetime, timezone, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE_DIR, 'data')
BATCH_DIR = os.path.join(DATA, 'weibo', 'batches')
OUT = os.path.join(DATA, 'weibo', 'cleaned')
os.makedirs(OUT, exist_ok=True)

# 加载原始批次
all_posts = []
all_comments = []
for f in sorted(os.listdir(BATCH_DIR)):
    if f.startswith('batch_') and f.endswith('.json'):
        d = json.load(open(os.path.join(BATCH_DIR, f), encoding='utf-8'))
        all_posts.extend(d['posts'])
        all_comments.extend(d['comments'])

print(f'原始 原博{len(all_posts)} 评论{len(all_comments)}')

MIN_TIME = datetime(2026, 3, 29, 14, 0)
ROBERT_ID = '5606716867'
entities = ['李荣浩','单依纯','李白']
events = ['侵权','版权','道歉','演唱会','改编','翻唱','音著协','赔偿','授权','维权','争议','回应','指控','质疑','抄袭']
irrelevant = ['刘宇宁','鞠婧祎','万茜','杨紫','邱鼎杰','黄星','李昀锐','诸葛玥','愚人节','团建']
meaningless_kw = ['优质博文','百度AI','微博智搜','图片评论']
irrelevant = ['刘宇宁','鞠婧祎','万茜','杨紫','邱鼎杰','黄星','李昀锐','诸葛玥','愚人节','团建']

CST = timezone(timedelta(hours=8))
def parse_time(t):
    if not t: return None
    try:
        dt = datetime.strptime(t.strip(), '%a %b %d %H:%M:%S %z %Y')
        return dt.astimezone(CST).replace(tzinfo=None)
    except: pass
    try: return datetime.strptime(t, '%Y-%m-%d %H:%M')
    except: pass
    try: return datetime.strptime(t, '%Y-%m-%d %H:%M:%S')
    except: return None

# ===== 原博清洗 =====
clean_posts = []
clout_posts = []
seen_ids = set()
removed = {'dup':0,'old':0,'empty':0,'short':0,'bot':0,'retweet':0,'clout':0,'robert':0,'irrelevant':0}

for p in all_posts:
    pid = p.get('id','')
    if not pid or pid in seen_ids: removed['dup']+=1; continue
    seen_ids.add(pid)
    
    # 删除罗伯特
    if p.get('user_id','') == ROBERT_ID: removed['robert']+=1; continue
    
    text = p.get('text','').strip()
    if not text: removed['empty']+=1; continue
    text = re.sub(r'<[^>]+>','',text)
    
    # 时间过滤
    pt = parse_time(p.get('created_at',''))
    if pt and pt < MIN_TIME: removed['old']+=1; continue
    
    if len(text)<5: removed['short']+=1; continue
    if any(kw in text for kw in ['转发微博','帮上头条','推广','抽奖']): removed['bot']+=1; continue
    
    # //@转发
    if '//@' in text: removed['retweet']+=1; continue
    
    # 蹭热度（提取到单独文件）
    clean_text = re.sub(r'#[^#]+#','',text).strip()
    clean_text = re.sub(r'@\S+','',clean_text).strip()
    has_entity = any(e in text for e in entities)
    has_event = any(e in text for e in events)
    if len(clean_text)<5 or (not has_entity and not has_event):
        removed['clout']+=1
        clout_posts.append(p)
        continue
    
    # 无关人物
    if any(n in text for n in irrelevant): removed['irrelevant']+=1; continue
    
    clean_posts.append(p)

print(f'原博 清洗后{len(clean_posts)} 蹭热度{len(clout_posts)} {removed}')

# ===== 评论清洗 =====
clean_post_ids = set(p['id'] for p in clean_posts)
clean_comments = []
seen_cids = set()
removed_c = {'dup':0,'old':0,'empty':0,'short':0,'emoji':0,'link':0,'meaningless':0,'no_parent':0,'robert':0}

philosophy_kw = ['人生感悟','人生哲理','岁月静好','不争不抢','顺其自然','一切随缘','时光不老','愿你','慢慢来','总有一天','最好的安排','你若盛开']

for c in all_comments:
    cid = c.get('comment_id','')
    if not cid or cid in seen_cids: removed_c['dup']+=1; continue
    seen_cids.add(cid)
    
    # 删除罗伯特
    if c.get('user_id','') == ROBERT_ID: removed_c['robert']+=1; continue
    
    text = c.get('text','').strip()
    if not text: removed_c['empty']+=1; continue
    if len(text)<3: removed_c['short']+=1; continue
    
    # 时间过滤
    ct = parse_time(c.get('created_at',''))
    if ct and ct < MIN_TIME: removed_c['old']+=1; continue
    
    # 纯表情包
    clean = re.sub(r'\[[\w\u4e00-\u9fff]+\]', '', text).strip()
    clean = re.sub(r'[\U0001F300-\U0001F9FF\U00002600-\U000027BF]', '', clean).strip()
    if len(clean) < 2: removed_c['emoji']+=1; continue
    
    # 哲理文案
    if any(kw in text for kw in philosophy_kw): removed_c['emoji']+=1; continue
    
    # 纯链接
    if re.search(r'https?://', text): removed_c['link']+=1; continue
    
    # 无意义关键词
    if any(kw in text for kw in meaningless_kw): removed_c['meaningless']+=1; continue
    
    # 无关人物
    if any(n in text for n in irrelevant): removed_c['meaningless']+=1; continue
    
    # 对应原博被过滤
    parent = c.get('weibo_id','')
    if parent and parent not in clean_post_ids: removed_c['no_parent']+=1; continue
    
    clean_comments.append(c)

print(f'评论 清洗后{len(clean_comments)} {removed_c}')

# ===== 保存 =====
with open(os.path.join(OUT,'weibo_posts_final.json'),'w',encoding='utf-8') as f: json.dump(clean_posts,f,ensure_ascii=False,indent=2)
with open(os.path.join(OUT,'weibo_comments_final.json'),'w',encoding='utf-8') as f: json.dump(clean_comments,f,ensure_ascii=False,indent=2)
with open(os.path.join(OUT,'weibo_clout.json'),'w',encoding='utf-8') as f: json.dump(clout_posts,f,ensure_ascii=False,indent=2)

print(f'\n已保存 {OUT}/')
print(f'  weibo_posts_final.json {len(clean_posts)}')
print(f'  weibo_comments_final.json {len(clean_comments)}')
print(f'  weibo_clout.json {len(clout_posts)}')
print(f'  总计 {len(clean_posts)+len(clean_comments)}')
