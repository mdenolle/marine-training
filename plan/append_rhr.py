import sys, os
d, v = sys.argv[1], float(sys.argv[2]); p = "data/rhr_daily.csv"
if os.path.exists(p) and any(l.startswith(d + ",") for l in open(p)): sys.exit(0)
open(p, "a").write(f"{d},{v:g}\n"); print("added", d, v)
