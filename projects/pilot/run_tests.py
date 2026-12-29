"""Run the tests of one pair in this container (started without a network). Usage: python run_tests.py PAIR old|new TAG [break]

Output: /out/PAIR.SIDE.TAG.json
"""
import os
import shutil
import subprocess
import sys
import time

from pairs import PAIRS

name, side, tag = sys.argv[1:4]
update, _, _, _, tests, extra = PAIRS[name]
if update == "redis":
    subprocess.Popen(["redis-server", "--save", "", "--dir", "/tmp"], stdout=subprocess.DEVNULL)
    time.sleep(1)
work, out = "/tmp/work", f"/tmp/{name}.{side}.{tag}.json"
shutil.copytree(f"/srv/{name}/src", work, ignore=shutil.ignore_patterns(".git"))
subprocess.run(["chown", "-R", "tester", work])
env = {"PATH": f"/srv/{name}/{side}/bin:/usr/bin:/bin", "HOME": "/home/tester", "LANG": "C.UTF-8", "PYTHONPATH": os.path.dirname(os.path.abspath(__file__)),
       "AWS_ACCESS_KEY_ID": "testing", "AWS_SECRET_ACCESS_KEY": "testing", "AWS_DEFAULT_REGION": "us-east-1", "AWS_EC2_METADATA_DISABLED": "true",
       "PYTHONDONTWRITEBYTECODE": "1", "PROBE_UPDATE": update, "PROBE_OUT": out, "PROBE_BREAK": "1" if "break" in sys.argv else "0", **extra}
done = subprocess.run([f"/srv/{name}/{side}/bin/python", "-m", "pytest", "-q", "-p", "probe", "-o", "addopts=", "--tb=line", *tests],
                      cwd=work, env=env, user="tester", capture_output=True, text=True, timeout=1500)
with open(f"/out/{name}.{side}.{tag}.log", "w") as file:
    file.write(done.stdout[-20000:] + done.stderr[-5000:])
if os.path.exists(out):
    shutil.copy(out, "/out")
print(name, side, tag, (done.stdout.strip().splitlines() or ["no output"])[-1][:160], flush=True)
