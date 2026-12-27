#!/usr/bin/env python3
"""v4自动收尾: 等1214全量→1017vs1214全量对拍+GPU交集→落盘报告"""
import json, time, os, hashlib

def load(ep):
    d = {}
    p = f'/tmp/pt4/s_{ep}.jsonl'
    if os.path.exists(p):
        for line in open(p):
            try:
                r = json.loads(line); d[r['i']] = r['ans']
            except: pass
    return d

# 等到1214>=1858或进程消失
while True:
    n = 0
    p = '/tmp/pt4/s_a1214.jsonl'
    if os.path.exists(p): n = sum(1 for _ in open(p))
    alive = os.system('pgrep -f pairtest_v4 >/dev/null 2>&1') == 0
    if n >= 1858 or not alive: break
    time.sleep(60)

gpu, a17, a14 = load('gpu'), load('a1017'), load('a1214')
def ok(s): return bool(s) and not s.startswith('__ERR__') and s.strip() != ''

# 1) 1017 vs 1214 双昇腾全量
i2 = sorted(set(a17) & set(a14))
p2 = [(a17[i], a14[i]) for i in i2 if ok(a17[i]) and ok(a14[i])]
s2 = sum(1 for g, a in p2 if g.strip() == a.strip())
# 2) 各端 vs GPU
res = {}
for name, ep_d in [('a1017', a17), ('a1214', a14)]:
    ii = sorted(set(gpu) & set(ep_d))
    pp = [(gpu[i], ep_d[i]) for i in ii if ok(gpu[i]) and ok(ep_d[i])]
    ss = sum(1 for g, a in pp if g.strip() == a.strip())
    res[name] = {'对': len(pp), '一致': ss, '一致率%': round(ss/max(len(pp),1)*100, 2)}
# 3) 分歧明细
diffs = [{'i': i, 'a1017': a17[i][:80], 'a1214': a14[i][:80]} for i in i2 if ok(a17[i]) and ok(a14[i]) and a17[i].strip() != a14[i].strip()]
# 4) ERR统计
err = {n: sum(1 for v in d.values() if v.startswith('__ERR__')) for n, d in [('gpu', gpu), ('a1017', a17), ('a1214', a14)]}
rep = {
    'date': time.strftime('%Y-%m-%d %H:%M'),
    '题库': 'v4 1858题×20类 (原设计2000, 部分类别无效题剔除)',
    '昇腾1017_vs_昇腾1214': {'干净对': len(p2), '一致': s2, '一致率%': round(s2/max(len(p2),1)*100, 2)},
    'vs_GPU(全交集)': res,
    'ERR统计': err,
    '分歧明细': diffs[:20],
    '分歧数': len(diffs),
}
out = '/home/z/my-project/reports/ascend_v4_final_1227.json'
with open(out, 'w') as f: json.dump(rep, f, ensure_ascii=False, indent=1)
h = hashlib.sha256(open(out, 'rb').read()).hexdigest()[:16]
print('REPORT:', out, 'sha256:', h)
print(json.dumps(rep, ensure_ascii=False, indent=1)[:1200])
