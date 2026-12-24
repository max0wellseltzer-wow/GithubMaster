set -eu
git init -q --bare -b main origin.git
git clone -q origin.git seed 2>/dev/null
cd seed; git config user.name t; git config user.email t@t; git checkout -q -b main
mkdir -p tools; echo "print('lint v1')" > tools/lint.py; echo "# notes" > notes.md
git add .; git commit -q -m "lint v1"; git push -q origin main
cd ..; git clone -q origin.git work 2>/dev/null
cd work; git config user.name t; git config user.email t@t
git checkout -q -b old-experiment
echo "print('lint experiment')" > tools/lint.py; git commit -q -am "lint: an experiment never pushed"
cd ../seed; echo "print('lint v2')" > tools/lint.py; git commit -q -am "lint v2"; git push -q origin main
echo "print('lint v3')" > tools/lint.py; git commit -q -am "lint v3"; git push -q origin main
cd ../work; git fetch -q origin
echo "- call the dentist" >> notes.md      # the owner's own edit; they never commit notes.md
cd ..; rm -rf seed
