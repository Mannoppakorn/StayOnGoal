"""Build docs/perception_browser.html: every v4 item (S, H) and MASSIVE item with gold + each arm's answer."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TR = sys.argv[1]  # exported transcripts json (scratchpad)


def rows(d, arm):
    with open(os.path.join(ROOT, "results", d, f"{arm}.jsonl"), encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def conv_set(d, prefix, tr):
    A = {a: {(r["conv"], r["t"]): r for r in rows(d, a)} for a in ("s1", "b27", "b8")}
    convs = {}
    for (c, t), r in A["s1"].items():
        convs.setdefault(c, []).append(t)
    out = []
    for c in sorted(convs):
        T = tr[prefix + c]
        turns = []
        for t in sorted(convs[c]):
            k = (c, t)
            cust = next((m[2] for m in T["tr"] if m[0] == t and m[1] == "c"), "")
            agent = next((m[2] for m in T["tr"] if m[0] == t and m[1] == "a"), "")
            turns.append({"t": t, "msg": cust, "agent": agent[:220], "gi": A["s1"][k]["gold_intent"],
                          "gc": A["s1"][k]["gold_change"],
                          "s1": A["s1"][k]["intent"], "s1c": A["s1"][k]["label_change"], "conf": round(A["s1"][k].get("conf") or 0, 2),
                          "b27": A["b27"][k]["intent"], "b27c": A["b27"][k]["said_change"],
                          "b8": A["b8"][k]["intent"], "b8c": A["b8"][k]["said_change"]})
        out.append({"id": c, "goals": T["goals"], "two": len(T["goals"]) == 3, "turns": turns})
    return out


def main():
    tr = json.load(open(TR, encoding="utf-8"))
    data = {"S": conv_set("perception_v4", "S:", tr), "H": conv_set("perception_v4_H", "H:", tr)}
    M = {a: rows("perception_massive", a) for a in ("s1", "b27", "b8")}
    data["M"] = [{"u": r["utt"], "g": r["gold"], "s1": r["pred"], "conf": round(r.get("conf") or 0, 2),
                  "b27": M["b27"][i]["pred"], "b8": M["b8"][i]["pred"]} for i, r in enumerate(M["s1"])]
    here = os.path.dirname(os.path.abspath(__file__))
    html = open(os.path.join(here, "perception_template.html"), encoding="utf-8").read()
    html = html.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    out = os.path.join(ROOT, "docs", "perception_browser.html")
    open(out, "w", encoding="utf-8").write(html)
    print("wrote", out, len(html), {k: len(v) for k, v in data.items()})


if __name__ == "__main__":
    main()
