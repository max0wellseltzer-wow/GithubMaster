"""scrub.py masks a secret whose name is part of a longer one (DB_PASSWORD, AWS_SECRET_ACCESS_KEY), and only secrets."""
import subprocess
import sys
from pathlib import Path

SCRUB = Path(__file__).resolve().parent / "skills/ghm/rooms/scrub-before-share/scripts/scrub.py"
SECRET = [("DB_PASSWORD=", "hunter22"), ("my_api_key: ", "zebra-99-x"), ("AWS_SECRET_ACCESS_KEY=", "wJalrXUtnFEMI/K7"),
          ("password=", "hunter22"), ('"DB_PASSWORD": "', "hunter22")]
PLAIN = ["tokenizer: BertTokenizer", "the token ring: twelve hosts", "token_count: 1500000", "password-policy: required"]


def run(text, *flags):
    return subprocess.run([sys.executable, "-I", "-B", str(SCRUB), "-", *flags], input=text, capture_output=True, text=True)


bad = []
for name, value in SECRET:
    if value in run(name + value).stdout or run(name + value, "--scan").returncode != 1:
        bad.append(f"left in the open: {name}{value}")
bad += [f"masked, and no secret: {line}" for line in PLAIN if run(line).stdout != line]
print("\n".join(bad) or "scrub OK")
sys.exit(1 if bad else 0)
