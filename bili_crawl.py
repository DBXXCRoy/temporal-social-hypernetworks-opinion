import requests, re, json, os, time, random
from xml.etree import ElementTree
from datetime import datetime

h = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.bilibili.com/'}
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE_DIR, 'data', 'bilibili')
os.makedirs(DATA, exist_ok=True)

urls = [
    'https://search.bilibili.com/all?keyword=%E6%9D%8E%E8%8D%A3%E6%B5%A9%E5%8D%95%E4%BE%9D%E7%BA%AF&pubtime_begin_s=1774454400&pubtime_end_s=1775059199&order=dm',
    'https://search.bilibili.com/all?keyword=%E6%9D%8E%E8%8D%A3%E6%B5%A9%E5%8D%95%E4%BE%9D%E7%BA%AF&pubtime_begin_s=1774454400&pubtime_end_s=1775059199&order=click',
]

bvids = set()
for u in urls:
    r = requests.get(u, headers=h, timeout=15)
    found = re.findall(r'BV[a-zA-Z0-9]{10}', r.text)
    bvids.update(found)
bvids = list(bvids)[:80]
print(f'BV号 {len(bvids)}个')

videos = []
danmakus = []
for bv in bvids:
    try:
        r = requests.get(f'https://api.bilibili.com/x/web-interface/view?bvid={bv}', headers=h, timeout=10)
        d = r.json().get('data', {})
        cid = d.get('cid', 0)
        if not cid: continue
        title = d.get('title', '')
        view = d.get('stat', {}).get('view', 0)
        r2 = requests.get(f'https://api.bilibili.com/x/tag/archive/tags?bvid={bv}', headers=h, timeout=10)
        tags = [t.get('tag_name','') for t in r2.json().get('data',[])] if r2.status_code==200 else []
        r3 = requests.get(f'https://comment.bilibili.com/{cid}.xml', headers=h, timeout=15)
        r3.encoding = 'utf-8'
        root = ElementTree.fromstring(r3.text)
        dm = [x.text.strip() for x in root.findall('d') if x.text]
        videos.append({'bvid':bv,'title':title,'tags':tags,'view':view,'danmaku':len(dm),'pubdate':datetime.fromtimestamp(d.get('pubdate',0)).strftime('%m-%d %H:%M')})
        for x in dm: danmakus.append({'bvid':bv,'text':x})
        print(f'{bv} {title[:20]} 弹幕{len(dm)}')
        time.sleep(random.uniform(1,2))
    except: continue

with open(f'{DATA}/bilibili_videos.json','w',encoding='utf-8') as f: json.dump(videos,f,ensure_ascii=False,indent=2)
with open(f'{DATA}/bilibili_danmaku.json','w',encoding='utf-8') as f: json.dump(danmakus,f,ensure_ascii=False,indent=2)
print(f'总计 视频{len(videos)} 弹幕{len(danmakus)}')
