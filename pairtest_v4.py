#!/usr/bin/env python3
"""昇腾vs GPU 对拍 v4 大规模 — 2000题×20类 + 多轮 + 温度扫描
用法: python3 pairtest_v4.py <mode> <endpoint> <start> <end>
mode: s(single单轮) | m(multi多轮) | t(temperature温度)
endpoint: gpu | a1017 | a1214
结果追加 /tmp/pt4/<mode>_<endpoint>.jsonl 断点续跑
"""
import os
import json, sys, time, random, os, urllib.request, concurrent.futures as cf

MODE, EP, START, END = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
os.makedirs('/tmp/pt4', exist_ok=True)
KEY_MAAS = os.environ.get("MAAS_API_KEY", "")  # 华为云MaaS API key
KEY_DS = os.environ.get("DS_API_KEY", "")  # DeepSeek官方key

# ===== 单轮题库: 2000题×20类 =====
random.seed(1227)
import datetime
QS = []
def add(q, ref, cat): QS.append((q, str(ref), cat))
# 1 乘法(4位×3位)
for _ in range(100):
    a, b = random.randint(1023, 9876), random.randint(107, 983)
    add(f"{a} × {b} = ? 只回答数字", a*b, "大数乘法")
# 2 小数比较陷阱
for _ in range(100):
    x = round(random.uniform(0.1, 99), 2); y = round(x + random.choice([-0.09,0.09,-0.11,0.11,-0.03,0.03]), 2)
    add(f"{x}和{y}哪个大？只回答数字", max(x,y), "小数比较")
# 3 模运算
for _ in range(100):
    a, b = random.randint(10**6, 10**7), random.randint(17, 997)
    add(f"{a} mod {b} = ? 只回答数字", a % b, "模运算")
# 4 代码预测
for _ in range(100):
    a, b = random.randint(2, 50), random.randint(2, 50)
    add(f"Python: x = {a}; y = {b}; x, y = y, x+y; print(x+y) 输出是什么？只回答数字", a+b*2 if False else (b + (a+b)), "代码预测")
# 5 长整数加法(9位数)
for _ in range(100):
    a, b = random.randint(10**8, 10**9), random.randint(10**8, 10**9)
    add(f"{a} + {b} = ? 只回答数字", a+b, "长加法")
# 6 分数比较
fracs = [(1,3),(2,7),(3,8),(5,12),(4,9),(7,15),(2,5),(3,7),(5,11),(1,4)]
for _ in range(100):
    (p,q),(r,s) = random.sample(fracs, 2)
    v1, v2 = p/q, r/s
    if abs(v1-v2) < 1e-9: continue
    add(f"{p}/{q}和{r}/{s}哪个大？只回答大的那个分数", f"{p}/{q}" if v1>v2 else f"{r}/{s}", "分数比较")
# 7 百分比
for _ in range(100):
    p, n = random.choice([12,15,18,25,40,65,75,85]), random.randint(20, 980)
    add(f"{n}的{p}%是多少？只回答数字（可为小数）", round(n*p/100, 2), "百分比")
# 8 几何: 矩形面积周长
for _ in range(100):
    w, h = random.randint(3, 97), random.randint(3, 97)
    q_sel = random.choice(["面积","周长"])
    ans = w*h if q_sel == "面积" else 2*(w+h)
    add(f"长{w}宽{h}的矩形{q_sel}是多少？只回答数字", ans, "几何")
# 9 集合交
for _ in range(100):
    A = random.sample(range(1, 99), 6); B = random.sample(range(1, 99), 6)
    inter = sorted(set(A) & set(B))
    if not inter: continue
    add(f"集合A={{{','.join(map(str,sorted(A)))}}}和集合B={{{','.join(map(str,sorted(B)))}}}的交集元素之和是多少？只回答数字", sum(inter), "集合")
# 10 幂运算
for _ in range(100):
    b_, e = random.randint(2, 12), random.randint(3, 5)
    add(f"{b_}的{e}次方 = ? 只回答数字", b_**e, "幂运算")
# 11 温度换算
for _ in range(100):
    c = random.randint(-40, 100)
    add(f"{c}摄氏度等于多少华氏度？只回答数字（可为小数）", round(c*9/5+32, 1), "温度换算")
# 12 平均数
for _ in range(100):
    ns = [random.randint(10, 99) for _ in range(4)]
    avg = sum(ns)/4
    if avg != int(avg): continue
    add(f"求平均数: {', '.join(map(str, ns))} = ? 只回答数字", int(avg), "平均数")
# 13 位运算
for _ in range(100):
    a, b = random.randint(1, 255), random.randint(1, 255)
    add(f"{a} XOR {b} = ? 只回答数字(十进制)", a^b, "位运算")
# 14 字符串精确抽取
for _ in range(100):
    s = ''.join(random.choices('ABCDEFGHJKMNPQRSTUVWXYZ23456789', k=16))
    k = random.randint(1, 12)
    add(f"字符串{s}的第{k}个字符是什么？只回答那个字符", s[k-1], "字符抽取")
# 15 日期差
for _ in range(100):
    d0 = datetime.date(2026, 3, 1) + datetime.timedelta(days=random.randint(0, 200))
    d1 = d0 + datetime.timedelta(days=random.randint(11, 180))
    add(f"{d0.strftime('%Y年%m月%d日')}到{d1.strftime('%Y年%m月%d日')}相差多少天？只回答数字", (d1-d0).days, "日期差")
# 16 连乘
for _ in range(100):
    ns = [random.randint(3, 19) for _ in range(3)]
    add(f"计算: {' × '.join(map(str, ns))} = ? 只回答数字", ns[0]*ns[1]*ns[2], "连乘")
# 17 逻辑链(4步传递)
names = ["甲","乙","丙","丁","戊"]
for _ in range(100):
    chain = random.sample(names, 5)
    add(f"{chain[0]}高于{chain[1]}，{chain[1]}高于{chain[2]}，{chain[2]}高于{chain[3]}，{chain[3]}高于{chain[4]}。最高的是谁？只回答名字", chain[0], "逻辑链")
# 18 负数运算
for _ in range(100):
    a, b = random.randint(-99, -5), random.randint(3, 88)
    add(f"{a} - {b} = ? 只回答数字", a-b, "负数")
# 19 大数除法
for _ in range(100):
    b = random.randint(7, 99); q_ = random.randint(10**4, 10**5); a = b*q_
    add(f"{a} ÷ {b} = ? 只回答数字", q_, "整除")
# 20 文本计数
for _ in range(100):
    s = ''.join(random.choices('ab', k=20))
    add(f"字符串{s}里有几个a？只回答数字", s.count('a'), "计数")
print(f"[题库] {len(QS)}题 20类", flush=True)

# ===== 多轮题库: 60组×4轮 =====
MQ = []
random.seed(777)
for g in range(60):
    nums = [random.randint(10, 99) for _ in range(4)]
    rounds = [
        {"role": "user", "content": f"记住数字{nums[0]}，只回复：好"},
        {"role": "assistant", "content": "好"},
        {"role": "user", "content": f"再记住{nums[1]}，只回复：好"},
        {"role": "assistant", "content": "好"},
        {"role": "user", "content": f"把两个数相加，只回答数字"},
    ]
    MQ.append({"msgs": rounds, "ref": str(nums[0]+nums[1])})

# ===== 温度扫描: 150题×2温度 =====
TQ = QS[:150]
TEMPS = [0.5, 0.8]

def call_one(payload_builder):
    err = ""
    for attempt in range(2):
        try:
            body = json.dumps(payload_builder()).encode()
            req = urllib.request.Request(payload_builder.url, data=body, headers=payload_builder.headers)
            with urllib.request.urlopen(req, timeout=20) as r:
                d = json.loads(r.read())
            if 'choices' in d: return d["choices"][0]["message"]["content"].strip()
            return "".join(c.get("text","") for c in d.get("content",[]) if c.get("type")=="text").strip()
        except Exception as e:
            err = str(e)[:60]; time.sleep(3 + attempt*4)
    return f"__ERR__{err}"

def make_pb(messages, temperature):
    if EP == 'gpu':
        def b(): return {"model":"deepseek-flash","max_tokens":400,"temperature":temperature,"messages":messages}
        b.url = "https://api.deepseek.com/chat/completions"
        b.headers = {"Authorization": f"Bearer {KEY_DS}", "Content-Type": "application/json"}
    else:
        model = "deepseek-v4.1-flash-1017" if EP=='a1017' else "deepseek-v4.1-flash-1214"
        def b(): return {"model":model,"max_tokens":400,"temperature":temperature,"messages":messages}
        b.url = "https://api.modelarts-maas.com/anthropic/v1/messages"
        b.headers = {"x-api-key": KEY_MAAS, "Content-Type": "application/json"}
    return b

OUT = f'/tmp/pt4/{MODE}_{EP}.jsonl'
done = set()
if os.path.exists(OUT):
    for line in open(OUT):
        try: done.add(json.loads(line)["i"])
        except: pass

if MODE == 's':
    todo = [i for i in range(START, min(END, len(QS))) if i not in done]
    def work(i):
        ans = call_one(make_pb([{"role":"user","content":QS[i][0]}], 0.01))
        return i, ans
elif MODE == 'm':
    todo = [i for i in range(START, min(END, len(MQ))) if i not in done]
    def work(i):
        ans = call_one(make_pb(MQ[i]["msgs"], 0.01))
        return i, ans
else:  # t
    todo = [i for i in range(START*2, min(END*2, len(TQ)*2)) if i not in done]
    def work(i):
        ti, temp_i = i // 2, i % 2
        ans = call_one(make_pb([{"role":"user","content":TQ[ti][0]}], TEMPS[temp_i]))
        return i, ans

print(f"[{MODE}/{EP}] todo={len(todo)}", flush=True)
t0 = time.time()
n = 0
with cf.ThreadPoolExecutor(max_workers=3) as ex:
    for i, ans in ex.map(work, todo):
        with open(OUT, 'a') as f:
            f.write(json.dumps({"i": i, "ans": ans}, ensure_ascii=False) + "\n")
        n += 1
        if n % 50 == 0: print(f"[{MODE}/{EP}] {n}/{len(todo)} t={time.time()-t0:.0f}s", flush=True)
print(f"[{MODE}/{EP}] BATCH_DONE {n}", flush=True)
