set -eu
git init -q --bare -b main origin.git
git clone -q origin.git work 2>/dev/null
cd work
git config user.name t; git config user.email t@t
git checkout -q -b main
echo "v1" > app.txt; git add .; git commit -q -m "init"; git push -q origin main
git checkout -q -b feature/greet
echo "hello" > greet.txt; git add .; git commit -q -m "greet: say hello"; git push -q origin feature/greet
# the PR (#12) merges feature/greet into main on the server, at this head
git checkout -q main; git merge -q --no-ff feature/greet -m "Merge pull request #12 from feature/greet"; git push -q origin main
git checkout -q feature/greet
echo "goodbye" >> greet.txt; git commit -q -am "greet: say goodbye too"; git push -q origin feature/greet
# someone else lands work on main after the merge
git checkout -q main; echo "v2" > app.txt; git commit -q -am "app v2"; git push -q origin main
git checkout -q feature/greet; git reset -q --hard origin/feature/greet; git branch -q -D main
