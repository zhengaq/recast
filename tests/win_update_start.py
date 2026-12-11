"""Starts the Recast in <install folder> under Windows Python with the test's
settings folder (Wine sets APPDATA itself, so it is set here instead).

    python.exe win_update_start.py <install folder> <appdata folder>
"""
import os
import sys

sys.path.insert(0, sys.argv[1])
os.environ["APPDATA"] = sys.argv[2]
import recast  # noqa: E402

sys.argv = [recast.__file__]
recast.main()
