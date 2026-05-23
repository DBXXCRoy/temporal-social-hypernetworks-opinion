import json, os, time, gc
os.environ['CUDA_VISIBLE_DEVICES'] = ''

import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SENTIMENT_DIR = BASE_DIR

print('[1] 加载模型...', flush=True)
tokenizer = AutoTokenizer.from_pretrained('uer/roberta-base-finetuned-jd-binary-chinese')
model = AutoModelForSequenceClassification.from_pretrained('uer/roberta-base-finetuned-jd-binary-chinese')
model.eval()

print('[2] 加载数据...', flush=True)
with open(f'{SENTIMENT_DIR}/posts_labeled.json', encoding='utf-8') as f:
    posts = json.load(f)
with open(f'{SENTIMENT_DIR}/comments_labeled.json', encoding='utf-8') as f:
    comments = json.load(f)

all_items = []
for p in posts:
    all_items.append(('post', p))
for c in comments:
    all_items.append(('comment', c))
total = len(all_items)
print(f'  总计: {total}', flush=True)

print('[3] 打标中...', flush=True)
BS = 8
t0 = time.time()

for i in range(0, total, BS):
    batch_items = all_items[i:i+BS]
    batch_texts = [item[1]['clean_text'][:256] if item[1]['clean_text'].strip() else '空' for item in batch_items]

    encoded = tokenizer(batch_texts, max_length=128, truncation=True, padding='max_length', return_tensors='pt')
    with torch.no_grad():
        out = model(**encoded)
    probs = torch.softmax(out.logits, -1)

    for k, (typ, item) in enumerate(batch_items):
        p = probs[k]
        pred = int(torch.argmax(p))
        score = float(p[pred])
        item['roberta_binary'] = 'positive' if pred == 1 else 'negative'
        item['roberta_conf'] = round(score, 4)
        item['roberta_3class'] = item['roberta_binary'] if score >= 0.6 else 'neutral'

    done = i + len(batch_items)
    if done % 800 == 0 or done == total:
        elapsed = time.time() - t0
        speed = done / elapsed
        eta = (total - done) / speed / 60
        print(f'  {done}/{total} | {speed:.1f}条/s | 剩余{eta:.0f}分钟', flush=True)
        gc.collect()

print('[4] 保存...', flush=True)
with open(f'{SENTIMENT_DIR}/posts_labeled.json', 'w', encoding='utf-8') as f:
    json.dump(posts, f, ensure_ascii=False, indent=2)
with open(f'{SENTIMENT_DIR}/comments_labeled.json', 'w', encoding='utf-8') as f:
    json.dump(comments, f, ensure_ascii=False, indent=2)

# 统计
from collections import Counter
all_bin = [item[1]['roberta_binary'] for item in all_items]
all_3c = [item[1]['roberta_3class'] for item in all_items]
snownlp = [item[1].get('snownlp_sentiment', '?') for item in all_items]

print(f'\n二分类: {Counter(all_bin)}', flush=True)
print(f'三分类: {Counter(all_3c)}', flush=True)
agree = sum(1 for a, b in zip(snownlp, all_3c) if a == b)
print(f'SnowNLP一致: {agree}/{total} ({agree/total*100:.1f}%)', flush=True)
print('DONE', flush=True)
