"""
网络梗修正 + 立场检测 v2
逻辑：
1. 有梗词 → 情感和立场都用梗词标签
2. 没梗词 → 情感用 RoBERTa，立场按情感映射（正→支持李，负→批评单，中→中性）
输出新文件：posts_final.json, comments_final.json, user_profiles_v2.json
"""
import json, re, os
from collections import Counter, defaultdict

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SENTIMENT_DIR = BASE_DIR

# ====== 1. 梗词典 ======
print('[1] 加载梗词典...', flush=True)
SLANG_DICT = {
    '维权': 'positive', '硬刚': 'positive', '有理有据': 'positive',
    '逻辑清晰': 'positive', '条理清晰': 'positive', '回应迅速': 'positive',
    '活人感': 'positive', '有担当': 'positive', '体面': 'positive',
    '硬气': 'positive', '支持原创': 'positive', '版权意识强': 'positive',
    '思路清晰': 'positive', '态度明确': 'positive', '有底气': 'positive',
    '真刚': 'positive', '路转粉': 'positive', '爽': 'positive',
    '圈粉': 'positive', '有理有节': 'positive', '坦坦荡荡': 'positive',
    '尊重原创': 'positive', '版权意识': 'positive', '支持维权': 'positive',
    '底线': 'positive', '体面人': 'positive', '老实人': 'positive',
    '职业操守': 'positive', '正能量': 'positive', '经典': 'positive',
    '大度': 'positive', '理智': 'positive', '维权有理': 'positive',
    '大快人心': 'positive', '敲响警钟': 'positive', '前辈的做法': 'positive',
    '受害者': 'positive', '保护版权': 'positive', '尊重艺术': 'positive',
    '仁慈': 'positive', '树立榜样': 'positive', '合法维权': 'positive',
    '零容忍': 'positive',
    '侵权': 'negative', '强行侵权': 'negative', '魔改': 'negative',
    '难听': 'negative', '甩锅': 'negative', '不尊重原创': 'negative',
    '没授权': 'negative', '难听死了': 'negative', '吃相难看': 'negative',
    '挑衅': 'negative', '改编难听': 'negative', '精神状态': 'negative',
    '鬼叫': 'negative', '小太妹': 'negative', '飘了': 'negative',
    '茶': 'negative', '道德绑架': 'negative', '博取同情': 'negative',
    '不OK': 'negative', '毁歌': 'negative', '鬼迷日眼': 'negative',
    '跳大神': 'negative', '法师': 'negative', '精神小妹': 'negative',
    '做法': 'negative', '阴间': 'negative', '噪音': 'negative',
    '如何呢又能怎': 'negative', '打野': 'negative', '辅助': 'negative',
    '发癫': 'negative', '夺舍': 'negative', '太妹学茶': 'negative',
    '偷歌': 'negative', '老赖行为': 'negative', '倒反天罡': 'negative',
    '法制咖': 'negative', '缝合怪': 'negative', '法盲': 'negative',
    '文盲': 'negative', '巨婴': 'negative', '作妖': 'negative',
    '装疯卖傻': 'negative', '东施效颦': 'negative', '水后': 'negative',
    '裁缝拼接': 'negative', '明知故犯': 'negative', '知法犯法': 'negative',
    '德不配位': 'negative', '嚣张': 'negative', '狂妄': 'negative',
    '没礼貌': 'negative', '没教养': 'negative', '擦边': 'negative',
    '靡靡之音': 'negative', '作茧自缚': 'negative', '丑化': 'negative',
    '毫无美感': 'negative', '神经病': 'negative', '女版华晨宇': 'negative',
    '癫婆': 'negative', '绿茶': 'negative', '又油又颠': 'negative',
    '目中无人': 'negative', '自视过高': 'negative',
    '吃瓜': 'neutral', '蹲后续': 'neutral', '理性吃瓜': 'neutral',
    '等结果': 'neutral', '看热闹': 'neutral', '瓜田': 'neutral',
    '看后续': 'neutral', '坐等': 'neutral', '围观': 'neutral',
    '持续关注': 'neutral', '不了解': 'neutral', '好复杂': 'neutral',
    '一头雾水': 'neutral', '看看就行': 'neutral', '连环大瓜': 'neutral',
    '商K': 'neutral', '舅舅': 'neutral', '平台规则': 'neutral',
    '营销号': 'neutral', '霸王条款': 'neutral', '退票手续费': 'neutral',
    '不可抗力': 'neutral', '让版权回归版权': 'neutral', '客观中立': 'neutral',
    '信息差': 'neutral', '乌合之众': 'neutral', '理性讨论': 'neutral',
    '各抒己见': 'neutral', '主观感受': 'neutral', '带节奏': 'neutral',
    '浑水摸鱼': 'neutral', '大麦倒闭': 'neutral', '正常流程': 'neutral',
    '尊重差异': 'neutral', '未知全貌': 'neutral', '理智看待': 'neutral',
    '支持单依纯': 'support_yichun', '单纯的小女孩': 'support_yichun',
    '她还只是个孩子': 'support_yichun',
    '00后骄傲': 'support_yichun', '蛋岛': 'support_yichun',
    '纯牛奶': 'support_yichun', '小女孩': 'support_yichun',
    '创作者': 'support_yichun', '大女主': 'support_yichun',
    '勇敢尝试': 'support_yichun', '审美多元': 'support_yichun',
    '表达自由': 'support_yichun', '拒绝网暴': 'support_yichun',
    '拒绝造谣': 'support_yichun', '退票自由': 'support_yichun',
    '承担责任': 'support_yichun', '神女': 'support_yichun',
    '珠玉': 'support_yichun', '天后': 'support_yichun',
    '宝藏女孩': 'support_yichun', '知错就改': 'support_yichun',
    '知错能改': 'support_yichun', '成长空间': 'support_yichun',
    '未来可期': 'support_yichun', '格局打开': 'support_yichun',
    '真诚对待': 'support_yichun', '双向选择': 'support_yichun',
    '不逃避': 'support_yichun', '灵气': 'support_yichun',
    '个性': 'support_yichun', '独特天赋': 'support_yichun',
    '打破规训': 'support_yichun', '反抗世俗': 'support_yichun',
    '明媚': 'support_yichun', '仙女': 'support_yichun',
    '公主头': 'support_yichun', '绝美': 'support_yichun',
    '一力担责': 'support_yichun', '态度端正': 'support_yichun',
    '纯粹': 'support_yichun',
}
print(f'  {len(SLANG_DICT)} 个梗词', flush=True)

# ====== 2. 情感→立场 映射 ======
SENTIMENT_TO_STANCE = {
    'positive': 'support_ronghao',  # 正面 → 支持李荣浩
    'negative': 'against_yichun',   # 负面 → 批评单依纯
    'neutral': 'neutral',           # 中性 → 吃瓜
}

SLANG_TO_STANCE = {
    'positive': 'support_ronghao',
    'negative': 'against_yichun',
    'neutral': 'neutral',
    'support_yichun': 'support_yichun',
}

STANCE_LABELS = {
    'support_ronghao': '支持李荣浩',
    'against_yichun': '批评单依纯',
    'support_yichun': '支持单依纯',
    'neutral': '中性吃瓜',
}

# ====== 3. 加载数据 ======
print('[2] 加载数据...', flush=True)
with open(f'{SENTIMENT_DIR}/posts_corrected.json', encoding='utf-8') as f:
    posts = json.load(f)
with open(f'{SENTIMENT_DIR}/comments_corrected.json', encoding='utf-8') as f:
    comments = json.load(f)

# ====== 4. 处理 ======
print('[3] 逐条处理...', flush=True)

def process_item(item):
    text = item.get('clean_text', '')
    original_sentiment = item.get('roberta_3class', 'neutral')
    
    # 匹配梗词
    matches = []
    for word, slang_sent in SLANG_DICT.items():
        if word in text:
            matches.append((word, slang_sent))
    
    item['slang_matches'] = [w for w, _ in matches]
    
    if matches:
        # 有梗词 → 用梗词的标签
        counts = Counter(s for _, s in matches)
        top_slang_cat = counts.most_common(1)[0][0]
        item['final_sentiment'] = top_slang_cat if top_slang_cat != 'support_yichun' else 'positive'
        item['stance'] = SLANG_TO_STANCE.get(top_slang_cat, 'neutral')
        item['source'] = 'slang'
    else:
        # 没梗词 → 用 RoBERTa 原始情感
        item['final_sentiment'] = original_sentiment
        item['stance'] = SENTIMENT_TO_STANCE.get(original_sentiment, 'neutral')
        item['source'] = 'roberta'
    
    return item

total = 0
source_dist = Counter()
stance_dist = Counter()
sentiment_dist = Counter()

for data in [posts, comments]:
    for item in data:
        total += 1
        process_item(item)
        source_dist[item['source']] += 1
        stance_dist[item['stance']] += 1
        sentiment_dist[item['final_sentiment']] += 1

# ====== 5. 保存 ======
print('[4] 保存新文件...', flush=True)
with open(f'{SENTIMENT_DIR}/posts_final.json', 'w', encoding='utf-8') as f:
    json.dump(posts, f, ensure_ascii=False, indent=2)
with open(f'{SENTIMENT_DIR}/comments_final.json', 'w', encoding='utf-8') as f:
    json.dump(comments, f, ensure_ascii=False, indent=2)

# ====== 6. 用户聚合 ======
print('[5] 用户聚合...', flush=True)
users = defaultdict(lambda: {
    'user_id': None, 'screen_name': None,
    'comment_count': 0, 'post_count': 0,
    'sentiment': Counter(), 'stance': Counter(),
    'slang_words': Counter(),
})

for data, typ in [(posts, 'post'), (comments, 'comment')]:
    for item in data:
        uid = item.get('user_id', item.get('id', '?'))
        u = users[uid]
        u['user_id'] = uid
        u['screen_name'] = item.get('screen_name', '')
        if typ == 'post':
            u['post_count'] += 1
        else:
            u['comment_count'] += 1
        u['sentiment'][item['final_sentiment']] += 1
        u['stance'][item['stance']] += 1
        for w in item.get('slang_matches', []):
            u['slang_words'][w] += 1

user_profiles = []
for uid, u in users.items():
    total_content = u['post_count'] + u['comment_count']
    s = u['sentiment']
    st = u['stance']
    user_profiles.append({
        'user_id': u['user_id'],
        'screen_name': u['screen_name'],
        'total_posts': u['post_count'],
        'total_comments': u['comment_count'],
        'total_content': total_content,
        'dominant_sentiment': s.most_common(1)[0][0] if s else 'neutral',
        'dominant_stance': st.most_common(1)[0][0] if st else 'neutral',
        'sentiment_pos': s.get('positive', 0),
        'sentiment_neu': s.get('neutral', 0),
        'sentiment_neg': s.get('negative', 0),
        'stance_support_ronghao': st.get('support_ronghao', 0),
        'stance_against_yichun': st.get('against_yichun', 0),
        'stance_support_yichun': st.get('support_yichun', 0),
        'stance_neutral': st.get('neutral', 0),
        'slang_count': sum(u['slang_words'].values()),
        'top_slang': [w for w, _ in u['slang_words'].most_common(5)],
    })

user_profiles.sort(key=lambda x: x['total_content'], reverse=True)
with open(f'{SENTIMENT_DIR}/user_profiles_v2.json', 'w', encoding='utf-8') as f:
    json.dump(user_profiles, f, ensure_ascii=False, indent=2)

# ====== 7. 统计 ======
print('\n=== 数据来源 ===', flush=True)
for k, v in source_dist.most_common():
    print(f'  {k}: {v} ({v/total*100:.1f}%)', flush=True)

print('\n=== 情感分布 ===', flush=True)
for k, v in sentiment_dist.most_common():
    print(f'  {k}: {v} ({v/total*100:.1f}%)', flush=True)

print('\n=== 立场分布 ===', flush=True)
for k, v in stance_dist.most_common():
    label = STANCE_LABELS.get(k, k)
    print(f'  {label}: {v} ({v/total*100:.1f}%)', flush=True)

print(f'\n=== 用户画像 ({len(user_profiles)} 用户) ===', flush=True)
u_stance = Counter(p['dominant_stance'] for p in user_profiles)
for k, v in u_stance.most_common():
    label = STANCE_LABELS.get(k, k)
    print(f'  {label}: {v} 用户', flush=True)

print('\nDONE', flush=True)
