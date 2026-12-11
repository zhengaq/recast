import os, sys, time
sys.path.insert(0, sys.argv[1]); os.environ["APPDATA"] = sys.argv[2]
import recast
cfg = dict(recast.DEFAULTS, backend="claude_code", claude_code_model=sys.argv[3])
b = recast.make_backend(cfg)
samples = sys.argv[4:]
for text in samples:
    for mode in ("light", "deep"):
        t = time.time()
        try:
            out = "".join(b.stream(recast.MODES[mode], recast.draft_message(text), mode, lambda: False))
        except recast.RecastError as e:
            out = "ERROR: " + str(e)
        print(f"--- {mode} ({time.time()-t:.1f}s)\n{out}\n")
        if mode == "deep" and not out.startswith("ERROR"):
            t = time.time()
            notes = "".join(b.stream(recast.PROMPT_EXPLAIN, recast.explain_message(text, out), mode, lambda: False))
            print(f"--- what changed ({time.time()-t:.1f}s)\n{notes}\n")
