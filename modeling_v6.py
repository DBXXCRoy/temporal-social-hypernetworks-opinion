"""
时序超网络建模 v5 - 修复用户反馈的所有bug
"""
import json, os, re
from collections import defaultdict
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE_DIR, 'data')
with open(f'{DATA}/weibo/cleaned/weibo_posts_final_v2.json', encoding='utf-8') as f: posts = json.load(f)
with open(f'{DATA}/weibo/cleaned/weibo_comments_final_v2.json', encoding='utf-8') as f: comments = json.load(f)

def parse_time(t):
    if not t: return None
    try: return datetime.strptime(t, '%Y-%m-%d %H:%M')
    except: pass
    try: return datetime.strptime(t, '%Y-%m-%d %H:%M:%S')
    except: return None

MIN_TIME = datetime(2026, 3, 29, 14, 0)
MAX_TIME = datetime(2026, 4, 2, 0, 0)

valid_posts = [p for p in posts if (t:=parse_time(p.get('created_at',''))) and MIN_TIME <= t <= MAX_TIME]
valid_comments = [c for c in comments if (t:=parse_time(c.get('created_at',''))) and MIN_TIME <= t <= MAX_TIME]

# ===== 修复1: 全局话题映射（跨窗口） =====
global_post_topics = {}
for p in valid_posts:
    global_post_topics[p['id']] = [t.strip() for t in p.get('topics','').split(',') if t.strip()]

# ===== 修复2: 合并循环，一次遍历完成所有统计 =====
WINDOW_HOURS = 6
user_hyperdegree = defaultdict(int)
user_topic_diversity = defaultdict(set)
user_interact = defaultdict(float)
user_slices = defaultdict(set)

slices = []
current = MIN_TIME

while current < MAX_TIME:
    end = current + timedelta(hours=WINDOW_HOURS)
    
    s_posts = [p for p in valid_posts if current <= parse_time(p.get('created_at','')) < end]
    s_comments = [c for c in valid_comments if current <= parse_time(c.get('created_at','')) < end]
    
    # 本窗口超边（过滤单人超边）
    s_he = defaultdict(set)
    for p in s_posts:
        uid = p.get('user_id','')
        for t in p.get('topics','').split(','):
            t = t.strip()
            if t:
                s_he[t].add(uid)
                user_slices[uid].add(int((current - MIN_TIME).total_seconds() // (WINDOW_HOURS*3600)))
    
    # 修复3: 评论用全局映射继承话题（跨窗口）
    for c in s_comments:
        uid = c.get('user_id','')
        user_slices[uid].add(int((current - MIN_TIME).total_seconds() // (WINDOW_HOURS*3600)))
        for t in global_post_topics.get(c.get('weibo_id',''), []):
            s_he[t].add(uid)
    
    # 过滤单人超边
    valid_topics_this_window = {t for t, u in s_he.items() if len(u) >= 2}
    s_he = {t: u for t, u in s_he.items() if len(u) >= 2}
    
    # 超度和话题多样性（都用过滤后的数据）
    for t, users in s_he.items():
        for uid in users:
            user_hyperdegree[uid] += 1
    
    # 话题多样性（只统计有效话题）
    for p in s_posts:
        for t in p.get('topics','').split(','):
            t = t.strip()
            if t and t in valid_topics_this_window:
                user_topic_diversity[p.get('user_id','')].add(t)
    for c in s_comments:
        for t in global_post_topics.get(c.get('weibo_id',''), []):
            if t in valid_topics_this_window:
                user_topic_diversity[c.get('user_id','')].add(t)
    
    # 修复4: 互动强度（去掉评论+1基础分）
    for p in s_posts:
        user_interact[p.get('user_id','')] += int(p.get('reposts_count',0) or 0)*3 + int(p.get('comments_count',0) or 0)*2 + int(p.get('attitudes_count',0) or 0)
    for c in s_comments:
        user_interact[c.get('user_id','')] += int(c.get('like_count',0) or 0)  # 去掉+1
    
    # 修复5: 用户数包含原博+评论
    s_users = set(p.get('user_id','') for p in s_posts)
    for c in s_comments:
        s_users.add(c.get('user_id',''))
    
    slices.append({
        'start': current.strftime('%m-%d %H:%M'),
        'end': end.strftime('%m-%d %H:%M'),
        'posts': len(s_posts),
        'comments': len(s_comments),
        'hyperedges': len(s_he),
        'users': len(s_users)
    })
    
    current = end

user_topic_div = {uid: len(ts) for uid, ts in user_topic_diversity.items()}
all_users = set(user_hyperdegree.keys()) | set(user_topic_div.keys())

print(f'超度用户 {len(user_hyperdegree)} 话题多样性用户 {len(user_topic_div)} 总用户 {len(all_users)}')

# 验证区分
sample_uid = list(user_hyperdegree.keys())[0]
print(f'样本: 超度{user_hyperdegree.get(sample_uid,0)} 话题多样性{user_topic_div.get(sample_uid,0)}')

# ===== 综合评分 =====
def normalize(d):
    vals = list(d.values())
    if not vals or max(vals)==min(vals): return {k:0.5 for k in d}
    mn,mx = min(vals),max(vals)
    return {k:(v-mn)/(mx-mn) for k,v in d.items()}

hd_n = normalize(user_hyperdegree)
topic_n = normalize(user_topic_div)
interact_n = normalize(dict(user_interact))
temporal_n = normalize({uid: len(s) for uid, s in user_slices.items()})

uid_name = {}
for p in posts: uid_name[p['user_id']] = p['screen_name']
for c in comments:
    if c['user_id'] not in uid_name: uid_name[c['user_id']] = c['screen_name']

composite = {}
for uid in all_users:
    composite[uid] = round(
        0.30 * hd_n.get(uid, 0) +
        0.25 * topic_n.get(uid, 0) +
        0.25 * interact_n.get(uid, 0) +
        0.20 * temporal_n.get(uid, 0), 6)

ranked = sorted(composite.items(), key=lambda x: -x[1])
ranked = [(uid,s) for uid,s in ranked if '罗伯特' not in uid_name.get(uid,'')]

print(f'\n关键节点 Top-10 (v5修复版):')
for i,(uid,score) in enumerate(ranked[:10]):
    name = uid_name.get(uid,uid)
    print(f'  {i+1:2d}. @{name:<15} 得分{score:.4f} 超度{user_hyperdegree.get(uid,0)} 话题多样性{user_topic_div.get(uid,0)}')

# ===== 保存 =====
os.makedirs(f'{DATA}/model', exist_ok=True)
results = {
    'summary': {'posts': len(valid_posts), 'comments': len(valid_comments), 'users': len(all_users)},
    'key_nodes': [(uid_name.get(u,u), u, s) for u,s in ranked[:20]],
    'time_slices': slices
}
with open(f'{DATA}/model/model_results_v5.json','w',encoding='utf-8') as f: json.dump(results,f,ensure_ascii=False,indent=2)
print(f'\n已保存 model_results_v5.json')
