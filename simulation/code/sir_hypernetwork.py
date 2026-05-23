"""
SIR 超网络传播模拟 v2
场景A: 自然传播 (随机×5 + 超网络)
场景B: 关键节点引爆 (Top-5 + 超网络)
场景C: 情感催化 (Top-5 + 超网络 + 动态β)
场景D: 传统网络对比 (Top-5 + 二元网络)
"""
import json, random, math, os
from collections import defaultdict, Counter
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SA_DIR = os.path.join(BASE_DIR, '..', '..')
SENTIMENT_DIR = os.path.join(SA_DIR, 'sentiment', 'data', 'final')
MODEL_DIR = os.path.join(SA_DIR, 'data', 'model')
OUTPUT_DIR = os.path.join(SA_DIR, 'simulation')

random.seed(42)

# ===== 1. 时间窗口 =====
WINDOW_START = datetime(2026, 3, 29, 14, 0)
WINDOW_END = datetime(2026, 4, 2, 2, 0)
WINDOW_HOURS = 6
WINDOWS = []
t = WINDOW_START
while t < WINDOW_END:
    we = min(t + timedelta(hours=WINDOW_HOURS), WINDOW_END)
    WINDOWS.append((t, we))
    t = we
NUM_WINDOWS = len(WINDOWS)
print(f'[1] 时间窗口: {NUM_WINDOWS} 个', flush=True)

# ===== 2. 解析时间戳 =====
def parse_post_time(t):
    try:
        return datetime.strptime(t, '%Y-%m-%d %H:%M')
    except:
        return None

def parse_comment_time(t):
    try:
        dt = datetime.strptime(t, '%a %b %d %H:%M:%S %z %Y')
        return dt.replace(tzinfo=None)
    except:
        return None

def get_window_idx(dt):
    if dt is None:
        return None
    for i, (s, e) in enumerate(WINDOWS):
        if s <= dt < e:
            return i
    return None

# ===== 3. 加载数据 =====
print('[2] 加载数据...', flush=True)
with open(f'{SENTIMENT_DIR}/posts_final.json', encoding='utf-8') as f:
    posts = json.load(f)
with open(f'{SENTIMENT_DIR}/comments_final.json', encoding='utf-8') as f:
    comments = json.load(f)
with open(f'{MODEL_DIR}/model_results_v5.json', encoding='utf-8') as f:
    model_results = json.load(f)
key_nodes = model_results['key_nodes']

# ===== 4. 重建时序超网络 =====
print('[3] 重建时序超网络...', flush=True)

# 每窗口: 超边 {topic: set(uid)} + 情感 {topic: {pos,neg,neu,count}}
temporal_he = [defaultdict(set) for _ in range(NUM_WINDOWS)]
window_sentiment = [defaultdict(lambda: {'pos': 0, 'neg': 0, 'neu': 0, 'count': 0}) for _ in range(NUM_WINDOWS)]

for data, parser in [(posts, parse_post_time), (comments, parse_comment_time)]:
    for item in data:
        dt = parser(item.get('created_at', ''))
        widx = get_window_idx(dt)
        if widx is None:
            continue
        uid = str(item.get('user_id', ''))
        sentiment = item.get('final_sentiment', 'neutral')
        topics_str = item.get('topics', '')
        if not topics_str:
            continue
        for tp in topics_str.split(','):
            tp = tp.strip()
            if not tp:
                continue
            temporal_he[widx][tp].add(uid)
            window_sentiment[widx][tp]['count'] += 1
            if sentiment == 'positive':
                window_sentiment[widx][tp]['pos'] += 1
            elif sentiment == 'negative':
                window_sentiment[widx][tp]['neg'] += 1
            else:
                window_sentiment[widx][tp]['neu'] += 1

# 全局用户
all_users = set()
for w in temporal_he:
    for users in w.values():
        all_users.update(users)
print(f'  全局用户: {len(all_users)}', flush=True)

# 统计各窗口
for i in range(NUM_WINDOWS):
    n_he = len(temporal_he[i])
    n_u = len(set(u for s in temporal_he[i].values() for u in s))
    print(f'  W{i}: {n_he}个话题, {n_u}个用户', flush=True)

# ===== 5. 二元网络（场景D用） =====
print('\n[4] 构建二元网络...', flush=True)

# 将每个超边拆成两两配对
temporal_pair = [defaultdict(set) for _ in range(NUM_WINDOWS)]  # {uid: set(uid)}
for widx in range(NUM_WINDOWS):
    for topic, users in temporal_he[widx].items():
        users = list(users)
        if len(users) < 2:
            continue
        # 每个用户只连接同话题的"邻居"（取前后各一个，模拟点对点）
        for i in range(len(users)):
            for j in range(i + 1, min(i + 3, len(users))):
                temporal_pair[widx][users[i]].add(users[j])
                temporal_pair[widx][users[j]].add(users[i])

# ===== 6. SIR 引擎 =====
print('[5] SIR 引擎...', flush=True)

class SIRHyper:
    """超网络 SIR"""
    def __init__(self, seeds, beta_base=0.015, gamma=0.1, dynamic_beta=False):
        self.state = {uid: 'S' for uid in all_users}
        for uid in seeds:
            if uid in self.state:
                self.state[uid] = 'I'
        self.beta_base = beta_base
        self.gamma = gamma
        self.dynamic_beta = dynamic_beta
        self.history = []

    def topic_sentiment(self, widx, topic):
        info = window_sentiment[widx].get(topic)
        if info is None or info['count'] == 0:
            return 0
        return (info['pos'] - info['neg']) / info['count']

    def step(self, widx):
        new_I = 0
        for topic, users in temporal_he[widx].items():
            users = list(users)
            if len(users) < 2:
                continue
            infected = [u for u in users if self.state.get(u) == 'I']
            susceptible = [u for u in users if self.state.get(u) == 'S']
            if not infected or not susceptible:
                continue
            beta = self.beta_base
            if self.dynamic_beta:
                s = self.topic_sentiment(widx, topic)
                if s < -0.5:
                    beta = self.beta_base * 3
                elif s < -0.2:
                    beta = self.beta_base * 1.5
            for s_user in susceptible:
                p = 1 - (1 - beta) ** len(infected)
                if random.random() < p:
                    self.state[s_user] = 'I'
                    new_I += 1
        for uid in list(self.state.keys()):
            if self.state[uid] == 'I':
                if random.random() < self.gamma:
                    self.state[uid] = 'R'
        S = sum(1 for v in self.state.values() if v == 'S')
        I = sum(1 for v in self.state.values() if v == 'I')
        R = sum(1 for v in self.state.values() if v == 'R')
        self.history.append({'window': widx, 'S': S, 'I': I, 'R': R, 'new_I': new_I})

    def run(self):
        for w in range(NUM_WINDOWS):
            self.step(w)
        return self.history


class SIRPair:
    """传统二元网络 SIR"""
    def __init__(self, seeds, beta_base=0.2, gamma=0.1):
        self.state = {uid: 'S' for uid in all_users}
        for uid in seeds:
            if uid in self.state:
                self.state[uid] = 'I'
        self.beta_base = beta_base
        self.gamma = gamma
        self.history = []

    def step(self, widx):
        new_I = 0
        for uid, neighbors in temporal_pair[widx].items():
            if self.state.get(uid) != 'S':
                continue
            n_infected = sum(1 for n in neighbors if self.state.get(n) == 'I')
            if n_infected > 0:
                p = 1 - (1 - self.beta_base) ** n_infected
                if random.random() < p:
                    self.state[uid] = 'I'
                    new_I += 1
        for uid in list(self.state.keys()):
            if self.state[uid] == 'I':
                if random.random() < self.gamma:
                    self.state[uid] = 'R'
        S = sum(1 for v in self.state.values() if v == 'S')
        I = sum(1 for v in self.state.values() if v == 'I')
        R = sum(1 for v in self.state.values() if v == 'R')
        self.history.append({'window': widx, 'S': S, 'I': I, 'R': R, 'new_I': new_I})

    def run(self):
        for w in range(NUM_WINDOWS):
            self.step(w)
        return self.history

# ===== 7. 种子 =====
top5_ids = [str(node[1]) for node in key_nodes[:5]]
non_top = [u for u in all_users if u not in top5_ids]
random_seeds = random.sample(non_top, 5)
print(f'\n  Top-5: {top5_ids}', flush=True)
print(f'  随机5: {random_seeds}', flush=True)

# ===== 8. 跑4个场景 =====
print('\n[6] 运行4个场景...', flush=True)
BETA = 0.2
GAMMA = 0.1
results = {}

print(f'  A: 自然传播 (随机5 + 超网络, β={BETA})...', flush=True)
sim_a = SIRHyper(random_seeds, BETA, GAMMA, dynamic_beta=False)
results['A'] = sim_a.run()

print(f'  B: 关键节点 (Top-5 + 超网络, β={BETA})...', flush=True)
sim_b = SIRHyper(top5_ids, BETA, GAMMA, dynamic_beta=False)
results['B'] = sim_b.run()

print(f'  C: 情感催化 (Top-5 + 超网络 + 动态β)...', flush=True)
sim_c = SIRHyper(top5_ids, BETA, GAMMA, dynamic_beta=True)
results['C'] = sim_c.run()

print(f'  D: 传统网络 (Top-5 + 二元网络, β={BETA})...', flush=True)
sim_d = SIRPair(top5_ids, BETA, GAMMA)
results['D'] = sim_d.run()

# ===== 9. 保存 =====
print('\n[7] 保存...', flush=True)
output = {
    'config': {
        'beta_base': BETA, 'gamma': GAMMA,
        'windows': NUM_WINDOWS, 'window_hours': WINDOW_HOURS,
        'total_users': len(all_users),
        'seeds_A': random_seeds, 'seeds_B': top5_ids,
        'seeds_C': top5_ids, 'seeds_D': top5_ids,
        'dynamic_beta_C': True,
    },
    'results': results,
    'key_nodes': [[n, uid, round(s, 3)] for n, uid, s in key_nodes[:5]],
}
with open(f'{OUTPUT_DIR}/results/sir_simulation_v2.json', 'w', encoding='utf-8') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

# ===== 10. 对比表 =====
print('\n=== 4场景对比 (I值) ===', flush=True)
print(f'{"窗口":>4} | {"A_自然":>8} | {"B_关键":>8} | {"C_情感":>8} | {"D_传统":>8}', flush=True)
for i in range(NUM_WINDOWS):
    print(f'  W{i:<2} | {results["A"][i]["I"]:>8} | {results["B"][i]["I"]:>8} | {results["C"][i]["I"]:>8} | {results["D"][i]["I"]:>8}', flush=True)

print('\n=== 最终结果 (I+R) ===', flush=True)
for sc in ['A', 'B', 'C', 'D']:
    f = results[sc][-1]
    total = f['I'] + f['R']
    pct = total / len(all_users) * 100
    print(f'  场景{sc}: {total:>6} ({pct:.1f}%)', flush=True)

print('\nDONE', flush=True)
