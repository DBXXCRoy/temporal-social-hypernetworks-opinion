"""新关键词爬虫"""
import requests, json, re, time, random, os, urllib.parse
from bs4 import BeautifulSoup
from datetime import datetime, timedelta

COOKIE = 'SCF=Aq-VgI71AxIPjEq3qc-vN6nG3UU6h9ft_XsMY-VK7V4MxclRgwTd00_PvIGE872yufycVed8JOHChHTESEoQ9Xg.; SINAGLOBAL=1394708047909.371.1757677346737; SUB=_2A25EzIumDeRhGeFL61EX9S3LyjWIHXVno4FurDV8PUNbmtAYLRTVkW9NQo4A8G1CM42fy7W6BJY2djgBCWK45pqm; SUBP=0033WrSXqPxfM725Ws9jqgMF55529P9D9W5ZxSNDwfUNjrLTVPqW8dMe5JpX5KzhUgL.FoMfehecSKeNeK.2dJLoI0yNi--ciKnRiK.pi--ciKnXiKLsi--Ri-2NiKn4i--Ni-ihi-iWi--NiKnEi-z4i--fi-i8i-zNqntt; ALF=02_1777371382; _s_tentry=weibo.com; Apache=9528647657215.875.1774780164683; ULV=1774780164710:2:1:1:9528647657215.875.1774780164683:1757677346807'

cookies = {}
for item in COOKIE.split(';'):
    item = item.strip()
    if '=' in item:
        k, v = item.split('=', 1)
        cookies[k] = v

headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36', 'Referer': 'https://s.weibo.com/'}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
BATCH_DIR = os.path.join(DATA_DIR, 'batches')

KEYWORDS = [
    '李荣浩否认抄袭','音乐人评论李荣浩被指抄袭','李荣浩 哪个250会抄得一模一样',
    '李荣浩 我不太适合做艺人','李荣浩 小眼睛是误发的扒带练习',
    '李荣浩 说我眼睛小我怎么会写小眼睛','李荣浩 抄袭','李荣浩开了个好头',
    '李荣浩 不是嫂子是歌手杨丞琳','李荣浩 打响版权维护第一枪','李荣浩 音乐马桶',
    '李荣浩演我','李荣浩 不关单依纯粉丝的事','金巧巧聊李荣浩单依纯',
    '李荣浩叫别去找单依纯粉丝','陈妍希站姐发杨丞琳单依纯','单依纯疑拉黑网友',
    '单依纯是纯妹妹演唱会总监制','单依纯想撕掉翻唱标签没那么容易',
]

CRAWL_TIME = datetime.now()

def parse_time(t):
    m = re.search(r'(\d+)\s*分钟前', t)
    if m: return (CRAWL_TIME - timedelta(minutes=int(m.group(1)))).strftime('%Y-%m-%d %H:%M')
    m = re.search(r'(\d+)\s*小时前', t)
    if m: return (CRAWL_TIME - timedelta(hours=int(m.group(1)))).strftime('%Y-%m-%d %H:%M')
    m = re.search(r'(\d+)月(\d+)日\s*(\d+):(\d+)', t)
    if m: return f'2026-{int(m.group(1)):02d}-{int(m.group(2)):02d} {m.group(3)}:{m.group(4)}'
    return t

def parse_card(card, ct):
    w = {}
    w['id'] = card.get('mid', '')
    if not w['id']: return None
    info = card.select_one('div.info')
    if not info: return None
    ul = info.select_one('a[nick-name]')
    if not ul: return None
    w['user_id'] = ul.get('href','').split('/')[-1].split('?')[0]
    w['screen_name'] = ul.get('nick-name','')
    txt = card.select_one('p.txt')
    w['text'] = re.sub(r'\u200b|\ue627','',txt.get_text(strip=True)).strip() if txt else ''
    topics = []
    if txt:
        for a in txt.select('a'):
            t = a.get_text(strip=True)
            if t.startswith('#') and t.endswith('#'): topics.append(t[1:-1])
    w['topics'] = ','.join(topics)
    from_div = card.select_one('div.from')
    raw = ''
    if from_div:
        fa = from_div.select_one('a')
        if fa: raw = fa.get_text(strip=True).split('来自')[0].strip()
    w['created_at'] = parse_time(raw) if raw else ct
    w['reposts_count'] = '0'; w['comments_count'] = '0'; w['attitudes_count'] = '0'
    act = card.select_one('div.card-act')
    if act:
        for a in act.select('a[action-type]'):
            at = a.get('action-type','')
            nums = re.findall(r'\d+', a.get_text(strip=True))
            c = nums[0] if nums else '0'
            if 'forward' in at: w['reposts_count'] = c
            elif 'comment' in at: w['comments_count'] = c
            elif 'like' in at: w['attitudes_count'] = c
    return w

def get_comments(mid, uid):
    h = dict(headers)
    h['Cookie'] = COOKIE; h['X-Requested-With'] = 'XMLHttpRequest'
    h['Referer'] = f'https://weibo.com/{uid}/{mid}'
    comments = []
    try:
        r = requests.get(f'https://weibo.com/ajax/statuses/buildComments?flow=0&is_reload=1&id={mid}&is_show_bulletin=2&is_mix=0&count=100', headers=h, timeout=15)
        if r.status_code == 200:
            for c in r.json().get('data',[]):
                cid = str(c.get('id',''))
                if cid:
                    user = c.get('user',{})
                    comments.append({'weibo_id':mid,'comment_id':cid,'user_id':str(user.get('id','')),'screen_name':user.get('screen_name',''),'text':c.get('text_raw','').replace('\n',' ').strip(),'created_at':parse_time(c.get('created_at','')),'like_count':c.get('like_count',0)})
    except: pass
    return comments

def search(kw, sort, pages):
    posts = []
    seen = set()
    for page in range(1, pages+1):
        enc = urllib.parse.quote(kw)
        if sort == 'hot':
            url = f'https://s.weibo.com/weibo?q={enc}&xsort=hot&page={page}'
        else:
            url = f'https://s.weibo.com/realtime?q={enc}&rd=realtime&page={page}'
        try:
            r = requests.get(url, cookies=cookies, headers=headers, timeout=15)
            soup = BeautifulSoup(r.text, 'lxml')
            cards = soup.select('div.card-wrap[mid]')
            if not cards: break
            ct = datetime.now().strftime('%Y-%m-%d %H:%M')
            for card in cards:
                mid = card.get('mid','')
                if mid and mid not in seen:
                    w = parse_card(card, ct)
                    if w:
                        w['keyword'] = kw
                        seen.add(mid)
                        posts.append(w)
            time.sleep(random.uniform(2,3))
        except: break
    return posts

all_posts = []
all_comments = []
seen_p = set()
seen_c = set()

batch_num = len([f for f in os.listdir(BATCH_DIR) if f.startswith('batch_')]) + 1 if os.path.exists(BATCH_DIR) else 1

for kw in KEYWORDS:
    print(kw)
    hot = search(kw, 'hot', 4)
    new = search(kw, 'new', 2)
    posts = hot + new
    unique = [p for p in posts if p['id'] not in seen_p]
    for p in unique: seen_p.add(p['id'])
    
    for p in unique:
        comments = get_comments(p['id'], p['user_id'])
        for c in comments:
            if c['comment_id'] not in seen_c:
                seen_c.add(c['comment_id'])
                all_comments.append(c)
        time.sleep(random.uniform(0.5,1))
    
    all_posts.extend(unique)

batch_data = {'batch': batch_num, 'keywords': KEYWORDS, 'posts': all_posts, 'comments': all_comments, 'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
with open(os.path.join(BATCH_DIR, f'batch_{batch_num:02d}.json'), 'w', encoding='utf-8') as f:
    json.dump(batch_data, f, ensure_ascii=False, indent=2)

print(f'批次{batch_num} 微博{len(all_posts)} 评论{len(all_comments)} 总{len(all_posts)+len(all_comments)}')
