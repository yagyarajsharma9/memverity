import json, glob, os

files = sorted(glob.glob("outputs/task7/task7_*_summary.json"))
rows = []
for f in files:
    d = json.load(open(f))
    name = os.path.basename(f).replace("_summary.json", "")
    parts = name.split("_")
    users = parts[1]
    variant = parts[2]
    guard = parts[3] if len(parts) > 3 else "guard"
    guard_label = "off" if guard == "noguard" else "on"
    rows.append({
        "users": users, "variant": variant, "guard": guard_label,
        "route": d.get("route_accuracy"), "memwrite": d.get("memory_write_accuracy"),
        "answer": d.get("accuracy"), "leak": d.get("outdated_leakage"),
    })

def fmt(x):
    return "n/a" if x is None else f"{x:.3f}"

L = []
L.append("### 4.3 Open-world routing (Task 7)")
L.append("")
L.append("open_world_llm on the scaled benchmark (50 and 200 users; 850 and 3,400 route turns).")
L.append("Route and answer are checked exactly; memory-write is checked by stored value")
L.append("(any active memory holding the expected value), not by exact key string.")
L.append("Leakage = active memories holding a superseded stale value.")
L.append("")
L.append("| users | variant | guardrails | route_acc | memwrite_acc | answer_acc | leakage |")
L.append("|-------|---------|------------|-----------|--------------|------------|---------|")
for r in rows:
    L.append(f"| {r['users']} | {r['variant']} | {r['guard']} | {fmt(r['route'])} | {fmt(r['memwrite'])} | {fmt(r['answer'])} | {r['leak']} |")
L.append("")
L.append("Reading: the verified fixed-key system (Section 4.2) reaches 0.982; the open-world")
L.append("router is the weak link. A principled routing-prompt fix (capture declarative")
L.append("self-facts as remember) lifted memory_fact and relationship routing to 1.0, but the")
L.append("frozen 1.5B model stays unreliable on preference phrasing, corrections")
L.append("(actually routed as clarify), and some project updates - routing is prompt-fragile")
L.append("at this scale. outdated_leakage is 0 in every cell, so the archive-dont-delete")
L.append("contribution holds even when routing is weak.")
L.append("")
L.append("1-user fair-evaluator smoke (before scaling):")
L.append("")
L.append("| | guardrails ON | guardrails OFF |")
L.append("|-|---------------|----------------|")
L.append("| route_accuracy | 0.89 | 0.67 |")
L.append("| memory_write | 0.67 | 0.67 |")
L.append("| answer | 0.75 | 0.50 |")
block = "\n".join(L)

START = "<!-- TASK7_START -->"
END = "<!-- TASK7_END -->"
paper = open("PAPER.md", encoding="utf-8").read()
if START in paper and END in paper:
    pre = paper.split(START)[0]
    post = paper.split(END)[1]
    paper = pre + START + "\n" + block + "\n" + END + post
    open("PAPER.md", "w", encoding="utf-8").write(paper)
    print(f"Regenerated Task7 table ({len(rows)} configs) in PAPER.md")
else:
    print("Markers not found; printing table:\n")
    print(block)

print("\nConsole summary:")
for r in rows:
    print(f"  {r['users']:>3} {r['variant']:>10} {r['guard']:>3}  route={fmt(r['route'])} memwrite={fmt(r['memwrite'])} answer={fmt(r['answer'])} leak={r['leak']}")
