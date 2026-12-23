"""Runs under Windows Python (Wine): the entry that has Windows start Recast at
sign-in, against the real registry. Leaves no entry behind."""
import os, shutil, sys, tempfile, winreg
sys.path.insert(0, sys.argv[1])
import recast

RUN, HELD = recast.WindowsPlatform.RUN_KEY, recast.WindowsPlatform.RUN_HELD_KEY
p = recast.WindowsPlatform()


def stored(key=RUN):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
            return winreg.QueryValueEx(handle, "Recast")[0]
    except OSError:
        return None


def hold(first_byte):
    """What Windows writes when the entry is switched in its Startup apps list."""
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, HELD) as handle:
        winreg.SetValueEx(handle, "Recast", 0, winreg.REG_BINARY, bytes([first_byte]) + bytes(11))


def write(command):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as handle:
        winreg.SetValueEx(handle, "Recast", 0, winreg.REG_SZ, command)


p.set_autostart(False)
assert stored() is None and p.autostart() is False

# the command: this Python without a console, this recast.py, told to stay quiet
command = recast.startup_command()
exe, script = command.split('"')[1], command.split('"')[3]
assert command == f'"{exe}" "{script}" --startup', command
assert exe.lower().endswith("pythonw.exe") and os.path.isfile(exe), exe
assert os.path.samefile(script, os.path.join(sys.argv[1], "recast.py")), script

# on, and off again
assert p.set_autostart(True) == "" and stored() == command and p.autostart() is True
assert p.set_autostart(True) == "" and stored() == command            # twice changes nothing
others = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN)
assert winreg.QueryInfoKey(others)[1] >= 1
assert p.set_autostart(False) == "" and stored() is None and p.autostart() is False
assert p.set_autostart(False) == ""                                   # nothing to remove is fine
print("on and off ok")

# switched off in Windows' own list: Recast reads it as off and leaves it so
p.set_autostart(True)
for byte, on in ((0x02, True), (0x06, True), (0x03, False), (0x07, False)):
    hold(byte)
    assert p.autostart() is on, (hex(byte), p.autostart())
hold(0x03)
p.tend_autostart()
assert stored() == command and stored(HELD)[0] == 0x03                # a start does not undo that choice
# turning it on under the gear does, and turning it off leaves no note behind
assert p.set_autostart(True) == "" and stored(HELD) is None and p.autostart() is True
hold(0x03)
assert p.set_autostart(False) == "" and stored() is None and stored(HELD) is None
print("Windows' own switch ok")

# at a start: an entry whose Python or folder is gone is pointed at this copy
gone = r'"C:\gone\pythonw.exe" "C:\gone\recast.py" --startup'
write(gone); p.tend_autostart()
assert stored() == command, stored()
write(f'"{exe}" "C:\\gone\\recast.py" --startup'); p.tend_autostart()
assert stored() == command, stored()
write("something unreadable"); p.tend_autostart()
assert stored() == command, stored()
# ... one that names another copy whose files are all there is left alone
other = tempfile.mkdtemp()
shutil.copy(script, os.path.join(other, "recast.py"))
elsewhere = f'"{exe}" "{os.path.join(other, "recast.py")}" --startup'
write(elsewhere); p.tend_autostart()
assert stored() == elsewhere and p.autostart() is True
# ... and no entry stays no entry
p.set_autostart(False); p.tend_autostart()
assert stored() is None
print("mending the entry ok")

# a folder too deep for Windows' limit on this command line: refused, with a reason
real = recast.startup_command
recast.startup_command = lambda: '"' + "x" * 300 + '" --startup'
said = p.set_autostart(True)
assert "path this long" in said and stored() is None, said
write(gone); p.tend_autostart()
assert stored() == gone                                               # and never written by a start
recast.startup_command = real
p.set_autostart(False)
shutil.rmtree(other, ignore_errors=True)
assert stored() is None and stored(HELD) is None
print("startup entry ok")
