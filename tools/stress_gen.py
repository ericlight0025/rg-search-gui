"""產生模擬原始碼資料夾（java / jsp / mapper xml / sql，一成 java 是 cp950）做壓力測試。

用法：python tools/stress_gen.py 輸出資料夾 檔案數
"""
import os, random, sys
from pathlib import Path
random.seed(42)
root = Path(sys.argv[1]); N=int(sys.argv[2]); root.mkdir(parents=True, exist_ok=True)
tables = ["POLICY_MAIN","POLICY_RIDER","CLAIM_MAIN","PREMIUM_LOG","AGENT_INFO","CUSTOMER","BENEFIT_PAY","LOAN_MAIN"] + [f"TBL_{i:03d}" for i in range(200)]
def java(name, n_methods, big5):
    out=[f"package com.lifeins.svc;\n\npublic class {name} {{\n"]
    for m in range(n_methods):
        t=random.choice(tables)
        cmt = "    // 計算保單狀態與繳費期間\n" if big5 else "    // compute status\n"
        out.append(cmt+f"    public void method{m}(String policyNo) {{\n")
        for k in range(random.randint(8,30)):
            out.append(f"        int v{k} = dao.query{t.title().replace('_','')}(policyNo, {k});\n")
        out.append("    }\n\n")
    out.append("}\n"); return "".join(out)
def mapper(name):
    out=[f'<mapper namespace="com.lifeins.mapper.{name}">\n']
    for i in range(random.randint(5,40)):
        t=random.choice(tables); op=random.choice(["select","update","insert"])
        out.append(f'  <{op} id="{op}{i}">\n    {op.upper()} * FROM {t}\n     WHERE POLICY_NO = #{{policyNo}}\n  </{op}>\n')
    out.append("</mapper>\n"); return "".join(out)
count=0
for i in range(int(N*0.6)):
    d=root/"src/main/java/com/lifeins"/f"mod{i%60:02d}"; d.mkdir(parents=True, exist_ok=True)
    big5 = i%10==0
    methods = 150 if i<max(2,N//500) else random.randint(3,25)   # 20 支 3,000~5,000 行的大 Service
    text = java(f"Svc{i:05d}", methods, big5)
    (d/f"Svc{i:05d}.java").write_bytes(text.encode("cp950" if big5 else "utf-8")); count+=1
for i in range(int(N*0.2)):
    d=root/"src/main/webapp/WEB-INF/jsp"/f"m{i%40:02d}"; d.mkdir(parents=True, exist_ok=True)
    (d/f"page{i:05d}.jsp").write_text(("<%@ page %>\n<form action=\"/policy/save{0}.do\">\n<input id=\"btn{0}\">\n</form>\n".format(i))*20); count+=1
for i in range(int(N*0.15)):
    d=root/"src/main/resources/mapper"/f"g{i%30:02d}"; d.mkdir(parents=True, exist_ok=True)
    name = f"Policy{i:04d}Mapper" if i%50==0 else f"X{i:04d}Mapper"
    (d/f"{name}.xml").write_text(mapper(name)); count+=1
for i in range(int(N*0.05)):
    d=root/"db/sql"; d.mkdir(parents=True, exist_ok=True)
    t=random.choice(tables)
    (d/f"{t.lower()}_{i:04d}.sql").write_text(f"SELECT * FROM {t} WHERE STATUS='A';\n"*10); count+=1
print("files", count)
