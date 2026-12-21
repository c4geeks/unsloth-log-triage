import sys, json, time, urllib.request
from score import score, report

model = sys.argv[1]
rows = [json.loads(l) for l in open("test.jsonl")]
outputs, start = [], time.time()
for r in rows:
    body = json.dumps({"model": model, "stream": False,
                       "messages": r["conversations"][:2],
                       "options": {"temperature": 0, "num_predict": 64}}).encode()
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", body,
                                 {"Content-Type": "application/json"})
    outputs.append(json.load(urllib.request.urlopen(req))["message"]["content"])
print(f"generated {len(outputs)} answers in {time.time() - start:.1f}s")
stats, preds = score(rows, outputs)
report(f"ollama model: {model}", stats)
json.dump({"stats": stats, "preds": preds}, open(f"results_ollama_{model.replace(':', '_')}.json", "w"), indent = 1)
