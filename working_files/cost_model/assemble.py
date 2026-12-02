import json, re, sys
sys.path.insert(0, "/home/claude/model")
from refs import NUM, cite
FR = json.load(open("/home/claude/out/fragments.json"))
t = open("/home/claude/model/template.md").read()
missing = []
def frag(m):
    k = m.group(1)
    if k not in FR:
        missing.append(k); return "MISSING:" + k
    return FR[k]
def ref(m):
    keys = [x.strip() for x in m.group(1).split(",")]
    for k in keys:
        if k not in NUM:
            missing.append("ref:" + k)
    return cite([k for k in keys if k in NUM])
t = re.sub(r"\{\{frag:([^}]+)\}\}", frag, t)
t = re.sub(r"\{\{ref:([^}]+)\}\}", ref, t)
open("/home/claude/out/lowest_cost_model_by_task.md", "w").write(t)
print("missing:", missing)
print("chars:", len(t), "lines:", t.count("\n"))
# unused refs
used = set(int(x) for x in re.findall(r"\[(\d+)\]", t.split("## 11. References")[0]))
unused = [k for k, n in NUM.items() if n not in used]
print("unused refs:", unused)
