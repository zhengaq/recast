"""Runs recast.py's command line (--quit, --status, a second launch) under
Windows Python with the test's settings folder. Prints what Recast prints."""
import os, sys
sys.path.insert(0, sys.argv[1])
os.environ["APPDATA"] = sys.argv[2]
import recast
sys.argv = ["recast.py"] + sys.argv[3:]
recast.main()
