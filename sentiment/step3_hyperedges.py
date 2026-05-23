"""
超边聚合
类型1：话题超边（按 topics 聚合）
类型2：互动超边（按 weibo_id 聚合）
输出：topic_hyperedges.json, interaction_hyperedges.json
"""
import json
from collections import Counter, defaultdict

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SENTIMENT_DIR = BASE_DIR

print('[1] 加载数据...', flush=True)
with open(f'{SENTIMENT_DIR}/posts_final.json', encoding='utf-8') as f:
    posts = json.load(f)
with open(f'{SENTIMENT_DIR}/comments_final.json', encoding='utf-8') as f:
    comments = json.load(f)

STANCE_LABELS = {
    'support_ronghao': '支持李荣浩',
    'against_yichun': '批评单依纯',
    'support_yichun': '支持单依纯',
    'neutral': '中性吃瓜',
}

# ===== 话题超边 =====
print('[2] 构建话题超边...', flush=True)
topic_edges = defaultdict(lambda: {
    'topic': None,
    'content_count': 0,
    'post_count': 0,
    'comment_count': 0,
    'user_count': 0,
    'users': set(),
    'weibo_ids': set(),
    'sentiment': Counter(),
    'stance': Counter(),
    'source_slang': 0,
    'source_roberta': 0,
})

# posts
for p in posts:
    topics_str = p.get('topics', '')
    if not topics_str:
        continue
    for t in topics_str.split(','):
        t = t.strip()
        if not t:
            continue
        he = topic_edges[t]
        he['topic'] = t
        he['content_count'] += 1
        he['post_count'] += 1
        he['users'].add(p.get('user_id', ''))
        he['weibo_ids'].add(str(p.get('id', '')))
        he['sentiment'][p.get('final_sentiment', 'neutral')] += 1
        he['stance'][p.get('stance', 'neutral')] += 1
        if p.get('source') == 'slang':
            he['source_slang'] += 1
        else:
            he['source_roberta'] += 1

# comments
for c in comments:
    topics_str = c.get('topics', '')
    if not topics_str:
        continue
    for t in topics_str.split(','):
        t = t.strip()
        if not t:
            continue
        he = topic_edges[t]
        he['topic'] = t
        he['content_count'] += 1
        he['comment_count'] += 1
        he['users'].add(c.get('user_id', ''))
        he['weibo_ids'].add(str(c.get('weibo_id', '')))
        he['sentiment'][c.get('final_sentiment', 'neutral')] += 1
        he['stance'][c.get('stance', 'neutral')] += 1
        if c.get('source') == 'slang':
            he['source_slang'] += 1
        else:
            he['source_roberta'] += 1

# 转列表
topic_list = []
for t, he in topic_edges.items():
    s = he['sentiment']
    st = he['stance']
    total = he['content_count']
    
    # 情感均值指标
    pos_ratio = s.get('positive', 0) / total if total else 0
    neg_ratio = s.get('negative', 0) / total if total else 0
    neu_ratio = s.get('neutral', 0) / total if total else 0
    sentiment_score = pos_ratio - neg_ratio  # -1~1, 越正越支持李荣浩
    
    # 主导立场
    dominant_stance = st.most_common(1)[0][0] if st else 'neutral'
    
    topic_list.append({
        'topic': t,
        'content_count': total,
        'post_count': he['post_count'],
        'comment_count': he['comment_count'],
        'user_count': len(he['users']),
        'weibo_count': len(he['weibo_ids']),
        'sentiment_score': round(sentiment_score, 4),
        'pos_ratio': round(pos_ratio, 4),
        'neu_ratio': round(neu_ratio, 4),
        'neg_ratio': round(neg_ratio, 4),
        'sentiment_positive': s.get('positive', 0),
        'sentiment_neutral': s.get('neutral', 0),
        'sentiment_negative': s.get('negative', 0),
        'dominant_stance': dominant_stance,
        'stance_support_ronghao': st.get('support_ronghao', 0),
        'stance_against_yichun': st.get('against_yichun', 0),
        'stance_support_yichun': st.get('support_yichun', 0),
        'stance_neutral': st.get('neutral', 0),
    })

topic_list.sort(key=lambda x: x['content_count'], reverse=True)
print(f'  话题超边: {len(topic_list)} 个', flush=True)

with open(f'{SENTIMENT_DIR}/topic_hyperedges.json', 'w', encoding='utf-8') as f:
    json.dump(topic_list, f, ensure_ascii=False, indent=2)

# ===== 互动超边 =====
print('[3] 构建互动超边...', flush=True)
interaction_edges = defaultdict(lambda: {
    'weibo_id': None,
    'post_user': None,
    'post_sentiment': None,
    'post_stance': None,
    'comment_count': 0,
    'comment_users': set(),
    'sentiment': Counter(),
    'stance': Counter(),
})

# 先放 posts
for p in posts:
    wid = str(p.get('id', ''))
    he = interaction_edges[wid]
    he['weibo_id'] = wid
    he['post_user'] = p.get('user_id', '')
    he['post_sentiment'] = p.get('final_sentiment', 'neutral')
    he['post_stance'] = p.get('stance', 'neutral')
    # post 自己也算一条
    he['sentiment'][p.get('final_sentiment', 'neutral')] += 1
    he['stance'][p.get('stance', 'neutral')] += 1

# 再放 comments
for c in comments:
    wid = str(c.get('weibo_id', ''))
    if not wid or wid == '':
        continue
    he = interaction_edges[wid]
    he['weibo_id'] = wid
    he['comment_count'] += 1
    he['comment_users'].add(c.get('user_id', ''))
    he['sentiment'][c.get('final_sentiment', 'neutral')] += 1
    he['stance'][c.get('stance', 'neutral')] += 1

# 转列表（只保留有评论的）
interaction_list = []
for wid, he in interaction_edges.items():
    if he['comment_count'] == 0:
        continue  # 跳过无互动的
    
    s = he['sentiment']
    st = he['stance']
    total = he['comment_count'] + 1  # +1 for the post
    
    pos_ratio = s.get('positive', 0) / total if total else 0
    neg_ratio = s.get('negative', 0) / total if total else 0
    neu_ratio = s.get('neutral', 0) / total if total else 0
    sentiment_score = pos_ratio - neg_ratio
    
    dominant_stance = st.most_common(1)[0][0] if st else 'neutral'
    
    interaction_list.append({
        'weibo_id': wid,
        'post_user': he['post_user'],
        'post_sentiment': he['post_sentiment'],
        'post_stance': he['post_stance'],
        'total_content': total,
        'comment_count': he['comment_count'],
        'participant_count': len(he['comment_users']) + 1,
        'sentiment_score': round(sentiment_score, 4),
        'pos_ratio': round(pos_ratio, 4),
        'neu_ratio': round(neu_ratio, 4),
        'neg_ratio': round(neg_ratio, 4),
        'sentiment_positive': s.get('positive', 0),
        'sentiment_neutral': s.get('neutral', 0),
        'sentiment_negative': s.get('negative', 0),
        'dominant_stance': dominant_stance,
        'stance_support_ronghao': st.get('support_ronghao', 0),
        'stance_against_yichun': st.get('against_yichun', 0),
        'stance_support_yichun': st.get('support_yichun', 0),
        'stance_neutral': st.get('neutral', 0),
    })

interaction_list.sort(key=lambda x: x['comment_count'], reverse=True)
print(f'  互动超边: {len(interaction_list)} 个（有评论的微博）', flush=True)

with open(f'{SENTIMENT_DIR}/interaction_hyperedges.json', 'w', encoding='utf-8') as f:
    json.dump(interaction_list, f, ensure_ascii=False, indent=2)

# ===== 统计 =====
print('\n=== 话题超边 Top 15 ===', flush=True)
for he in topic_list[:15]:
    label = STANCE_LABELS.get(he['dominant_stance'], he['dominant_stance'])
    print(f"  {he['topic']:30s} | 内容{he['content_count']:6d} | 情感分{he['sentiment_score']:+.2f} | 立场:{label}", flush=True)

print('\n=== 互动超边 Top 10（评论最多的微博）===', flush=True)
for he in interaction_list[:10]:
    label = STANCE_LABELS.get(he['dominant_stance'], he['dominant_stance'])
    print(f"  微博{he['weibo_id']} | 评论{he['comment_count']:4d} | 情感分{he['sentiment_score']:+.2f} | 立场:{label}", flush=True)

print('\n=== 超边情感分分布 ===', flush=True)
score_ranges = {'< -0.5': 0, '-0.5~-0.2': 0, '-0.2~0': 0, '0~0.2': 0, '0.2~0.5': 0, '>0.5': 0}
for he in interaction_list:
    sc = he['sentiment_score']
    if sc < -0.5: score_ranges['< -0.5'] += 1
    elif sc < -0.2: score_ranges['-0.5~-0.2'] += 1
    elif sc < 0: score_ranges['-0.2~0'] += 1
    elif sc < 0.2: score_ranges['0~0.2'] += 1
    elif sc < 0.5: score_ranges['0.2~0.5'] += 1
    else: score_ranges['>0.5'] += 1
for k, v in score_ranges.items():
    print(f"  {k}: {v}", flush=True)

print('\nDONE', flush=True)
