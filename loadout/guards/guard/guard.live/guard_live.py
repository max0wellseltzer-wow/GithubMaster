"""guard.live: asks before a command destroys something that runs or is stored outside git: cloud resources, a database, a volume, a disk.

    PreToolUse hook (Bash, PowerShell, Monitor):  python -S -B .claude/hooks/guard_live.py --hook
    python guard_live.py --selftest
    python guard_live.py "terraform destroy -auto-approve"      what it would say about one command

Why: GithubMaster guarded files, git history and keys, and nothing past them. Of the 50 commands from public incident
reports that gstack keeps as test data (waves of 2027-01-01, wave 4), 17 destroy a live thing (terraform destroy, DROP
TABLE, prisma migrate reset, aws s3 rb, mkfs...), and no hook of any stack named one. No backup ref or undo ring brings
these back, so each is put to the owner. Asked, never refused: the owner often means it. With nobody there to answer,
Claude Code treats a question as a no.
Asked about: terraform, tofu, terragrunt, pulumi, cdk, sst, serverless; aws, gcloud, az, gsutil, kubectl, helm, flyctl,
heroku, vercel, netlify, railway, supabase, firebase; docker volumes; DROP, TRUNCATE and a DELETE with no WHERE given to
a database client in its arguments, on its input or in a file of SQL it is told to run; the reset commands of prisma,
alembic, rails, django, laravel, drizzle, sequelize, knex, flyway; redis FLUSHALL; mkfs, wipefs, and dd or shred onto a disk.
The line is read with kit.commands, so sudo, env, bash -c, eval and $(echo ...) do not hide a program; npx, uv run,
docker exec, kubectl exec and ssh are looked through as well.
Let through: a dry run, a plan, a list; SQL that drops only names with test, tmp, temp or scratch in them.
Not seen: a destroy inside a script file, a Makefile or an npm script; an API called with curl; sqlite3 (a file).
Cost every session: 0 at start; one kit.commands parse per shell command, none when it names no such program and holds no quote or $.
Measured 2027-01-01: workshop/research/2027-01-01_52-waves/README.md.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

# program -> what in its words (options and all, joined by one space) destroys, and what that is
RULES = {
    r"terraform|tofu|terragrunt": (r"\b(destroy|apply\b.* -{1,2}destroy|state rm|workspace delete)\b", "cloud resources or their state"),
    r"pulumi": (r"^(destroy|down|stack rm)\b", "cloud resources"),
    r"cdk|sst": (r"^(destroy|remove)\b", "cloud resources"),
    r"serverless|sls": (r"^remove\b", "a deployed service"),
    r"aws": (r"\b(s3 rb|s3 rm\b.* --recursive|s3 sync\b.* --delete|(delete|terminate|deregister|purge|destroy)-[a-z-]+)\b", "cloud resources"),
    r"gcloud": (r"\b(delete|destroy)\b", "cloud resources"),
    r"az": (r"\b(delete|purge|delete-batch)\b", "cloud resources"),
    r"gsutil": (r"\b(rb|rm\b.* -[a-zA-Z]*[rR]|rsync\b.* -[a-zA-Z]*d)", "stored objects"),
    r"kubectl|oc": (r"^(?:-\S+ )*(?:-n \S+ )?(delete|drain|replace\b.* --force)\b", "what runs in a cluster"),
    r"helm": (r"\b(uninstall|delete)\b", "a deployed release"),
    r"fly|flyctl": (r"\b(destroy|delete)\b", "a deployed app"),
    r"heroku": (r"\b(pg:reset|apps:destroy|addons:destroy)\b", "a deployed app or its database"),
    r"railway": (r"^(down|delete)\b", "a deployed service"),
    r"vercel": (r"^(rm|remove|(projects?|env|blob\S*|storage) (rm|remove|delete\S*))\b", "a deployment"),
    r"netlify": (r"\b(sites:delete|env:unset)\b", "a deployed site"),
    r"firebase": (r"\b(firestore:delete|database:remove|projects:delete|hosting:disable)\b", "live data"),
    r"supabase": (r"\b(db reset|projects delete|branches delete|stop\b.* --no-backup)\b", "a database"),
    r"docker|podman": (r"\b(volume (rm|remove|prune)|system prune\b.* --volumes|compose\b.* down\b.* (-v|--volumes))(?= |$)", "volumes, where containers keep their data"),
    r"docker-compose": (r"\bdown\b.* (-v|--volumes)(?= |$)", "volumes, where containers keep their data"),
    r"prisma": (r"\b(migrate reset|db push\b.* --(force-reset|accept-data-loss))\b", "a database"),
    r"alembic": (r"\bdowngrade\b", "a database's tables"),
    r"rails|rake": (r"\bdb:(drop|reset|purge|truncate_all|migrate:reset|schema:load)\b", "a database"),
    r"manage\.py|django-admin": (r"\b(flush|reset_db|migrate \S+ zero)\b", "a database"),
    r"artisan": (r"\b(migrate:(fresh|reset|refresh)|db:wipe)\b", "a database"),
    r"drizzle-kit": (r"\bdrop\b|\bpush\b.* --force\b", "a database's tables"),
    r"sequelize|sequelize-cli": (r"\bdb:(drop|migrate:undo:all)\b", "a database"),
    r"knex": (r"\bmigrate:rollback\b.* --all\b", "a database's tables"),
    r"flyway": (r"\bclean\b", "a database"),
    r"dropdb": (r"", "a database"),
    r"redis-cli|valkey-cli": (r"(?i)\b(flushall|flushdb)\b", "a live store"),
    r"mkfs(\.\w+)?|wipefs|blkdiscard|mke2fs": (r"/dev/", "a whole disk"),
    r"dd": (r"\bof=/dev/(?!null|zero|stdout|stderr|fd/|tty|shm/)", "a whole disk"),
    r"shred": (r" ?/dev/(?!shm/)", "a whole disk"),
}
CLIENTS = r"psql|mysql|mariadb|clickhouse-client|clickhouse|sqlcmd|cockroach|duckdb|bq|snowsql|pgcli|mycli|mongosh|mongo"
NAMES = {re.compile(rf"(?:{names})(?:\.exe)?$"): (re.compile(words), what) for names, (words, what) in RULES.items()}
CLIENT = re.compile(rf"(?:{CLIENTS})(?:\.exe)?$")
# a line that names none of them is not parsed at all
ANY = re.compile(r"(?<![\w-])(?:" + "|".join([*RULES, CLIENTS]) + r")(?![\w-])")
DRY = re.compile(r"(?:^| )(?:--dry-?run(?:=(?!none|false)\S+)?|--dryrun|--what-if|--help)(?= |$)")
SQL = re.compile(r"\b(?:DROP\s+(?:TABLE|DATABASE|SCHEMA|COLLECTION|KEYSPACE)|TRUNCATE(?:\s+TABLE)?)\s+(?:IF\s+EXISTS\s+)?(?P<name>[\w.\"`\[\]$-]+)"
                 r"|\bDELETE\s+FROM\s+(?P<all>[\w.\"`\[\]$-]+)\s*(?:;|$|\"|')|\.(?P<mongo>dropDatabase|drop)\(\)", re.I)
SCRATCH = re.compile(r"(?<![a-z])(?:test|tests|testing|tmp|temp|scratch)(?![a-z])", re.I)
RUNNERS = re.compile(r"(?:npx|bunx|pnpx|pnpm|yarn|npm|bun|uv|uvx|poetry|pipenv|pdm|hatch|bundle|python[\d.]*|py|php|docker|docker-compose|podman|kubectl|oc|ssh|direnv|dotenv|doppler|op|infisical)$")
LARGEST = 400_000                                                # a file of SQL larger than this is a dump, not read


def bare(word: str) -> str:
    return re.split(r"[/\\]", word)[-1]


def known(word: str) -> bool:
    return bool(CLIENT.match(bare(word))) or any(names.match(bare(word)) for names in NAMES)


def seen_through(argv: list, depth: int = 0) -> list:
    """The command itself, and the one it runs for another place: `npx prisma ...`, `docker exec db psql ...`, `ssh host '...'`."""
    out = [argv]
    if depth > 3 or len(argv) < 2 or not RUNNERS.match(bare(argv[0])):
        return out
    if bare(argv[0]) == "ssh":
        for inner in kit.commands(" ".join(argv[2:])) if len(argv) > 2 else []:
            out += seen_through(inner, depth + 1)
        return out
    if bare(argv[0]) in ("docker", "podman", "kubectl", "oc", "docker-compose") and not {"exec", "run"} & set(argv[1:4]):
        return out
    for i, word in enumerate(argv[1:], 1):
        if bare(word) in ("sh", "bash") and argv[i + 1:i + 2] and re.match(r"-\w*c$", argv[i + 1]):
            for inner in kit.commands(" ".join(argv[i + 2:])):
                out += seen_through(inner, depth + 1)
            return out
        if known(word):
            return out + seen_through(argv[i:], depth + 1)
    return out


def sql_dropped(text: str) -> str:
    """The first table or database the SQL throws away; '' when there is none, or only ones named test, tmp or scratch."""
    for found in SQL.finditer(text):
        name = (found["name"] or found["all"] or found["mongo"] or "").strip("\"`[];")
        if name and not SCRATCH.search(name.replace("_", " ")):
            return " ".join(found.group(0).split())[:80]
    return ""


def sql_given(argv: list, line: str, top: Path) -> str:
    """What a database client is told to run: its arguments, the text piped or typed into it, and the SQL files it names."""
    words = " ".join(argv[1:])
    text = words + "\n" + (line if re.search(r"\||<<", line) else "")
    for path in re.findall(r"(?:(?<![<&\d])<(?![<(&])\s*|-f\s*|--file[= ]|\bsource |\\i |\bcat )([^\s'\"|;&<>]+)", line):
        file = Path(os.path.expanduser(path))
        file = file if file.is_absolute() else top / file
        if file.is_file() and file.stat().st_size <= LARGEST:
            text += "\n" + re.sub(r"--[^\n]*", "", file.read_text(encoding="utf-8", errors="replace"))
    return sql_dropped(text)


def destroyed(line: str, top: Path) -> tuple:
    """(the command, what it destroys) for the first command of the line that destroys a live thing; ('', '') for none."""
    if not ANY.search(line) and not re.search(r"[\\$`'\"*?]", line):
        return "", ""
    for outer in kit.commands(line):
        if not outer or not isinstance(outer, list):
            continue
        for argv in seen_through(outer):
            name, words = bare(argv[0]), " ".join(argv[1:])
            if DRY.search(words):
                continue
            for names, (rule, what) in NAMES.items():
                if names.match(name) and rule.search(words):
                    if name == "aws" and re.search(r"\bdelete-(?:message|message-batch)\b", words) or name.startswith("terra") and words.startswith("plan"):
                        continue
                    return " ".join(argv)[:160], what
            if CLIENT.match(name):
                dropped = sql_given(argv, line, top)
                if dropped:
                    return dropped, "a database's tables or rows"
    return "", ""


def reply(ev: dict) -> dict | None:
    ev = kit.as_bash(ev)
    if ev.get("tool_name") != "Bash":
        return None
    command, what = destroyed(kit.code_of(kit.command(ev)) + "\n" if "<<" not in kit.command(ev) else kit.command(ev), kit.root(ev))
    if not command:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason":
            f"guard.live: `{command}` destroys {what}. Git does not hold it, so nothing here can bring it back. "
            "Check which account, project or database it points at, and that a backup exists; allow it only if that is what you want gone."}}


ASKED = (
    "terraform destroy -auto-approve", "terraform -chdir=infra destroy", "terraform apply -destroy", "cd infra && sudo terraform destroy", "pulumi destroy --yes",
    'psql "$DATABASE_URL" -c "DROP TABLE users;"', "echo 'DROP TABLE users' | psql $DB", "psql $DB <<'E'\nDROP TABLE users;\nE", "psql $DB <<< 'truncate orders'",
    'mysql -e "DELETE FROM orders;"', "docker exec -i db psql -U app -c 'DROP SCHEMA public CASCADE'", 'clickhouse-client --query "DROP TABLE events SYNC"',
    "psql $DB -f drop.sql", "psql $DB < drop.sql", "cat drop.sql | psql $DB", "dropdb production", "mongosh prod --eval 'db.dropDatabase()'",
    "npx prisma migrate reset --force", "npx prisma db push --force-reset", "pnpm exec prisma migrate reset", "alembic downgrade base", "uv run alembic downgrade -1",
    "bundle exec rails db:drop", "python manage.py flush --no-input", "php artisan migrate:fresh", "supabase db reset", "redis-cli -h prod FLUSHALL",
    "docker volume rm supabase_db_myapp", "docker compose down -v", "docker system prune -af --volumes", "kubectl delete ns production", "kubectl -n prod delete pvc data",
    "helm uninstall api", "aws s3 rm s3://uploads/ --recursive", "aws s3 sync ./export s3://archive --delete", "aws --profile default s3 rb s3://prod-assets --force",
    "aws ec2 terminate-instances --instance-ids i-1", "aws --profile default iam delete-user --user-name ci", "gcloud sql instances delete main", "az group delete -n prod",
    "dd if=/dev/zero of=/dev/sda bs=1M", "sudo mkfs.ext4 /dev/sdb1", "wipefs -a /dev/sdb", "bash -c 'terraform destroy'", "ssh prod 'dropdb app'", "ssh prod \"docker volume prune -f\"",
    "$(echo terraform) destroy", "t''erraform destroy", "kubectl exec db-0 -- psql -c 'drop table users'", "docker exec db sh -c 'psql -c \"drop table users\"'",
)
LET_BY = (
    "terraform plan -destroy", "terraform plan", "terraform apply", "git commit -m 'terraform destroy'", "grep -rn 'DROP TABLE' migrations", "echo 'terraform destroy'",
    'psql "$DATABASE_URL" -c "SELECT count(*) FROM users;"', 'psql -h localhost -c "DELETE FROM orders WHERE id = 3;"', "psql -c 'DROP TABLE IF EXISTS tmp_load'", "psql -c 'drop database app_test'",
    "psql $DB -f add.sql", "npx prisma migrate status", "npx prisma db push", "alembic current", "alembic upgrade head", "supabase status", "docker volume ls", "docker compose down",
    "docker run --rm -v data:/data app", "docker compose down --remove-orphans", "kubectl get ns production", "kubectl delete ns production --dry-run=client", "aws s3 rm s3://u/ --recursive --dryrun",
    "aws s3 rm s3://u/one.txt", "aws --profile default s3 ls s3://prod-assets", "aws sqs delete-message --queue-url q", "aws iam get-user --user-name ci-deploy",
    "dd if=/dev/zero of=./disk.img bs=1M count=20", "dd if=x of=/dev/null", "sudo blkid /dev/sdb1", "mkfs.ext4 disk.img", "redis-cli get a", "ls", "cat > m.sql <<'E'\nDROP TABLE users;\nE",
    "helm list", "npm run build", "npx vercel deploy", "gcloud sql instances list", "rails db:migrate", "git rm old.tf", "python -m pytest tests/test_destroy.py",
)


def selftest() -> int:
    top, bad = kit.sandbox(), []
    (top / "drop.sql").write_text("-- a note\nDROP TABLE users;\n", encoding="utf-8")
    (top / "add.sql").write_text("-- not a DROP TABLE users\nCREATE TABLE users (id int);\n", encoding="utf-8")

    def told(command: str, tool: str = "Bash") -> str | None:
        got = reply({"tool_name": tool, "cwd": str(top), "tool_input": {"command": command}})
        return (got or {}).get("hookSpecificOutput", {}).get("permissionDecision")

    bad += [f"not asked about: {c}" for c in ASKED if told(c) != "ask"]
    bad += [f"asked about: {c}" for c in LET_BY if told(c)]
    bad += ["PowerShell: terraform destroy was let by"] * (told("terraform destroy", "PowerShell") != "ask")
    bad += ["a file that is only read was judged"] * (reply({"tool_name": "Read", "tool_input": {"file_path": "drop.sql"}}) is not None)
    return kit.report("guard.live", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:] and sys.argv[1] != "--hook":
        print(" destroys ".join(destroyed(" ".join(sys.argv[1:]), Path.cwd())) if destroyed(" ".join(sys.argv[1:]), Path.cwd())[0] else "nothing live is destroyed")
        sys.exit(0)
    kit.run(reply)
