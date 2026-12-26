// ghm-guard's hooks in C++: each GHM_HOOK(name) does what loadout/.../<name>.py does; that file is the rule
// and its docstring the documentation. parity.py runs both on the same events. Written by hand.

#include "hookkit.hpp"

#include <chrono>
#include <cmath>
#include <cstring>

using kit::Json;

namespace {

std::string path_of(const Json& ev) { return ev["tool_input"]["file_path"].text(); }   // str(... or "")

bool word_char(char c, const char* extra) {
    return std::isalnum(static_cast<unsigned char>(c)) || c == '_' || std::strchr(extra, c);
}

}  // namespace

// ---- guards/mainpush/mainpush.refuse ----------------------------------------------------------------------
namespace {
bool begins(const std::string& s, const char* with) { return s.rfind(with, 0) == 0; }

std::string unplussed(const std::string& s) {          // s.lstrip("+")
    size_t at = s.find_first_not_of('+');
    return at == std::string::npos ? "" : s.substr(at);
}

Json ask(const std::string& text) {
    Json h = Json::object();
    h.set("hookEventName", "PreToolUse");
    h.set("permissionDecision", "ask");
    h.set("permissionDecisionReason", text);
    Json out = Json::object();
    out.set("hookSpecificOutput", h);
    return out;
}
}  // namespace

GHM_HOOK(mainpush_refuse) {
#ifdef _WIN32
    const bool slashes = true;                          // os.name == "nt"
#else
    const bool slashes = false;
#endif
    const char* const EVERY = "(every branch)";
    fs::path top;
    bool found_top = false, forced_seen = false, deleted_seen = false;
    for (const std::vector<std::string>& w : kit::commands(kit::command(ev), slashes)) {   // through ( ), eval, bash -c, | bash...
        if (w.empty() || w[0] != "git") continue;
        size_t i = 1;
        std::string where;
        while (i < w.size() && begins(w[i], "-")) {
            if (w[i] == "-C" && i + 1 < w.size()) where = w[i + 1];
            i += w[i] == "-C" || w[i] == "-c" || w[i] == "--git-dir" || w[i] == "--work-tree" || w[i] == "--namespace" ||
                 w[i] == "--config-env" || w[i] == "--super-prefix" ? 2 : 1;
        }
        if (i >= w.size() || w[i] != "push") continue;
        std::vector<std::string> flags, args;
        for (size_t j = i + 1; j < w.size(); ++j) (begins(w[j], "-") ? flags : args).push_back(w[j]);
        bool forced = false, deleted = false, every = false;
        for (const std::string& f : flags) {
            bool letters = !begins(f, "--");            // -fu, -d: letters of short flags
            forced = forced || begins(f, "--force") || begins(f, "--mirror") || (letters && f.find('f') != std::string::npos);
            deleted = deleted || f == "--delete" || (letters && f.find('d') != std::string::npos);
            every = every || f == "--all" || f == "--branches" || f == "--mirror";
        }
        std::vector<std::string> specs(args.begin() + (args.empty() ? 0 : 1), args.end());   // after the remote
        for (const std::string& a : specs) {
            forced = forced || begins(a, "+");
            deleted = deleted || begins(unplussed(a), ":");     // git push origin :feature deletes it
        }
        if (every) specs.push_back(EVERY);              // every local branch, main among them
        if (!found_top) { top = kit::root(ev); found_top = true; }
        fs::path dir = where.empty() ? top : top / where;
        auto branch = [&] { return py::strip(kit::git(dir, "rev-parse --abbrev-ref HEAD")); };
        std::vector<std::string> names;
        for (const std::string& spec : specs) {
            if (spec == EVERY) {
                for (auto& n : py::split(kit::git(dir, "branch --format=" + kit::arg("%(refname:short)")))) names.push_back(n);
                continue;
            }
            std::string t = unplussed(spec);
            size_t colon = t.rfind(':');
            if (colon != std::string::npos) t = t.substr(colon + 1);
            if (begins(t, "refs/heads/")) t = t.substr(11);
            names.push_back(t == "HEAD" ? branch() : t);
        }
        if (names.empty()) names.push_back(branch());
        for (auto& n : names)
            if (n == "main" || n == "master")
                return kit::deny("[mainpush.refuse] Pushing to main or master is refused. Push a branch and open a pull request.");
        forced_seen = forced_seen || forced;
        deleted_seen = deleted_seen || deleted;
    }
    if (deleted_seen)
        return ask("[mainpush.refuse] This push deletes a branch on the remote (--delete, -d or :branch). Its commits "
                   "may exist nowhere else. Confirm this is wanted.");
    if (forced_seen)
        return ask("[mainpush.refuse] A force push (or --mirror) rewrites history on the remote. Confirm this is wanted.");
    return Json();
}

// ---- guards/bigwrite/bigwrite.cap -------------------------------------------------------------------------
GHM_HOOK(bigwrite_cap) {
    const Json& ask = ev["tool_input"];              // same body as the Python guard: content, new_string, edits[].new_string
    if (!ask.is_obj()) return Json();
    std::string body;
    if (ask["content"].is_str()) body += ask["content"].str;
    if (ask["new_string"].is_str()) body += ask["new_string"].str;
    for (auto& e : ask["edits"].arr) if (e.is_obj() && e["new_string"].is_str()) body += e["new_string"].str;
    size_t size = kit::encoded(body).size();         // encode("utf-8", "replace"): a lone surrogate is one "?"
    std::string why = size > 1000000 ? "over 1,000,000 bytes"
                    : body.find('\0') != std::string::npos ? "with NUL bytes" : "";
    if (why.empty()) return Json();
    fs::path top = kit::root(ev), path = path_of(ev);
    bool inside = false;
    std::string rel = kit::rel_to(path.is_absolute() ? path : top / path, top, &inside);
    std::string first = rel.substr(0, rel.find('/'));
    if (inside && (first == "scratch" || first == "data")) return Json();
    return kit::deny("[bigwrite.cap] Content " + why + " is not written into the repo's files. Put it in scratch/ or "
                     "data/ (generate it with a script, or write a pointer).");
}

// ---- guards/secrets/secrets.write -------------------------------------------------------------------------
// KINDS of secrets_write.py, each as "does it match at t[i]", read by hand and not with std::regex: that one calls
// itself once per repeated character (a 40,000 character token ended the program, so the write went through), and
// it has no \s, \b or (?i:) as Python has them. Text is code points; every repeat is counted only as far as needed.
namespace {
using py::Cps;
const size_t ALL = std::string::npos;

int32_t chr(const Cps& t, size_t i) { return i < t.size() ? t[i] : -1; }

bool of(int32_t c, const char* kinds) {                // a class: A is A-Z, a is a-z, 0 is 0-9, the rest are themselves
    for (; *kinds; ++kinds) {
        char k = *kinds;
        if (k == 'A' ? c >= 'A' && c <= 'Z' : k == 'a' ? c >= 'a' && c <= 'z' : k == '0' ? c >= '0' && c <= '9' : c == k)
            return true;
    }
    return false;
}

size_t run(const Cps& t, size_t i, const char* kinds, size_t most) {       // how many of t[i:] are of these kinds
    size_t n = 0;
    while (n < most && i + n < t.size() && of(t[i + n], kinds)) ++n;
    return n;
}

size_t run_not(const Cps& t, size_t i, const char* stops) {                // [^\s...]: no white space, none of stops
    size_t n = 0;
    while (i + n < t.size() && !py::space(t[i + n]) && !of(t[i + n], stops)) ++n;
    return n;
}

bool lit(const Cps& t, size_t i, const char* s) {
    for (; *s; ++s, ++i) if (chr(t, i) != *s) return false;
    return true;
}

bool url_password(const Cps& t, size_t s) {            // scheme://user:pw@, unless pw is a placeholder
    if (!of(chr(t, s), "a") || (s && py::word(t[s - 1]))) return false;                  // \b[a-z]
    size_t r = run(t, s + 1, "a0+.-", 16);
    if (r < 1 || r > 15 || !lit(t, s + 1 + r, "://")) return false;
    size_t user = s + r + 4, ulen = run_not(t, user, ":/@'\""), pw = user + ulen + 1;
    if (!ulen || chr(t, user + ulen) != ':') return false;
    size_t plen = run_not(t, pw, ":/@'\"$<{%");
    if (plen < 4 || chr(t, pw + plen) != '@') return false;
    Cps low;                                           // the password as re.IGNORECASE compares it
    bool caps = true, xs = true, stars = true;
    for (size_t k = pw; k < pw + plen; ++k) {
        low.push_back(py::fold(t[k]));
        caps = caps && of(t[k], "A0_-");
        xs = xs && low.back() == 'x';
        stars = stars && t[k] == '*';
    }
    if (caps || xs || stars) return false;             // an ALL_CAPS placeholder, xxxx, ****
    if (plen == ulen && std::equal(t.begin() + user, t.begin() + user + ulen, t.begin() + pw)) return false;
    for (const char* w : {"pass", "password", "secret", "changeme", "hunter2"})
        if (low.size() == std::strlen(w) && lit(low, 0, w)) return false;
    for (size_t k = 0; k < low.size(); ++k)
        for (const char* w : {"example", "dummy", "fake", "test"}) if (lit(low, k, w)) return false;
    return true;
}

bool aws_secret(const Cps& t, size_t i) {              // (?i:aws_?secret_?(?:access_?)?key)\W{1,4}, 40 of the key's kinds
    auto word = [&](const char* s) {                   // the word in any case, and the _ after it if there is one
        size_t k = i;
        for (; *s; ++s, ++k) if (k >= t.size() || py::fold(t[k]) != *s) return false;
        i = k;
        return true;
    };
    auto bar = [&] { if (chr(t, i) == '_') ++i; };
    if (!word("aws")) return false;
    bar();
    if (!word("secret")) return false;
    bar();
    if (word("access")) bar();
    if (!word("key")) return false;
    for (size_t gap = 1; gap <= 4 && i < t.size() && !py::word(t[i]); ++gap) {
        size_t at = ++i, n = run(t, at, "Aa0/+", 41);
        if (n != 40) continue;
        bool example = false;                          // AWS's own documented example passes
        for (size_t k = at; k + 7 <= at + 40; ++k) example = example || lit(t, k, "EXAMPLE");
        if (!example) return true;
    }
    return false;
}

const char* secret_kind(const Cps& text) {
    using At = bool (*)(const Cps&, size_t);
    static const std::pair<const char*, At> kinds[] = {
        {"private key", [](const Cps& t, size_t i) {   // -----BEGIN [A-Z ]*PRIVATE KEY-----, PuTTY-User-Key-File-3:
            if (lit(t, i, "PuTTY-User-Key-File-")) return py::digit(chr(t, i + 20)) && chr(t, i + 21) == ':';
            if (!lit(t, i, "-----BEGIN ")) return false;
            size_t n = run(t, i + 11, "A ", ALL);
            return n >= 11 && lit(t, i + n, "PRIVATE KEY-----"); }},
        {"AWS access key", [](const Cps& t, size_t i) {            // AWS's own documented example keys pass
            return lit(t, i, "AKIA") && run(t, i + 4, "A0", 16) == 16 &&
                   !(run(t, i + 4, "A0", 9) == 9 && lit(t, i + 13, "EXAMPLE")); }},
        {"AWS secret key", aws_secret},
        {"GitHub token", [](const Cps& t, size_t i) {
            return ((lit(t, i, "ghp_") || lit(t, i, "gho_")) && run(t, i + 4, "Aa0", 20) == 20) ||
                   (lit(t, i, "github_pat_") && run(t, i + 11, "Aa0_", 20) == 20); }},
        {"Slack token", [](const Cps& t, size_t i) {
            if (lit(t, i, "xapp-")) return !(i && py::word(t[i - 1])) && py::digit(chr(t, i + 5)) && chr(t, i + 6) == '-' &&
                   run(t, i + 7, "Aa0-", 10) == 10;
            int32_t c = chr(t, i + 3);                 // xox[baprs]-
            return lit(t, i, "xox") && (c == 'b' || c == 'a' || c == 'p' || c == 'r' || c == 's') &&
                   chr(t, i + 4) == '-' && run(t, i + 5, "Aa0-", 10) == 10; }},
        {"Anthropic key", [](const Cps& t, size_t i) { return lit(t, i, "sk-ant-") && run(t, i + 7, "Aa0_-", 10) == 10; }},
        {"OpenAI-style key", [](const Cps& t, size_t i) { return lit(t, i, "sk-") && run(t, i + 3, "Aa0", 32) == 32; }},
        {"Google API key", [](const Cps& t, size_t i) { return lit(t, i, "AIza") && run(t, i + 4, "Aa0_-", 35) == 35; }},
        {"Stripe live key", [](const Cps& t, size_t i) {
            return (lit(t, i, "sk_live_") || lit(t, i, "rk_live_")) && run(t, i + 8, "Aa0", 24) == 24; }},
        {"password in a URL", url_password}};
    Cps bare;                                          // a key a shell joins from quotes: AKIA"ABC"DEF
    for (int32_t c : text) if (c != '"' && c != '\'') bare.push_back(c);
    for (auto& [name, at] : kinds) {
        for (size_t i = 0; i < text.size(); ++i) if (at(text, i)) return name;
        if (bare.size() == text.size()) continue;
        for (size_t i = 0; i < bare.size(); ++i) if (at(bare, i)) return name;
    }
    return nullptr;
}
}  // namespace

GHM_HOOK(secrets_write) {
    const Json& ask = ev["tool_input"];
    if (!ask.is_obj()) return Json();
    std::vector<std::string> texts;
    for (const char* k : {"content", "new_string", "new_source", "command"})
        if (ask[k].is_str()) texts.push_back(ask[k].str);
    for (auto& e : ask["edits"].arr) if (e.is_obj() && e["new_string"].is_str()) texts.push_back(e["new_string"].str);
    std::string lines, joined;                         // joined: a key split across MultiEdit edits
    for (size_t i = 0; i < texts.size(); ++i) { lines += (i ? "\n" : "") + texts[i]; joined += texts[i]; }
    const char* found = secret_kind(py::decode(lines));
    if (!found && texts.size() > 1) found = secret_kind(py::decode(joined));
    if (!found) return Json();
    return kit::deny(std::string("[secrets.write] This edit or command holds a secret (") + found + "). Put it in an "
                     "env var or a git-ignored file and write only the variable's name here.");
}

// ---- kits/limit/dry/dry.switch ----------------------------------------------------------------------------
namespace {
bool writes(const std::string& command) {
    static const std::regex quiet(R"(\d*>&\d+|&?\d*>>?\s*/dev/null)");
    static const std::regex rest(R"(\bgit\s+(?:-C\s+\S+\s+)?(?:commit|push|add|reset|checkout)\b)"
                                 R"(|\bsed\s+(?:-\w+\s+)*-i|\b(?:pip3?|npm)\s+install\b|>)");
    std::string text = std::regex_replace(py::shadow(command), quiet, "");     // \w \d \s \b as Python's re
    for (const char* verb : {"tee", "rm", "mv", "cp", "mkdir", "touch"}) {     // (?<![\w./-])verb(?![\w/.-])
        size_t n = std::strlen(verb);
        for (size_t at = text.find(verb); at != std::string::npos; at = text.find(verb, at + 1)) {
            bool before = at > 0 && word_char(text[at - 1], "./-");
            bool after = at + n < text.size() && word_char(text[at + n], "/.-");
            if (!before && !after) return true;
        }
    }
    return std::regex_search(text, rest);
}
}  // namespace

GHM_HOOK(dry_switch) {
    if (!fs::is_regular_file(kit::root(ev) / ".claude" / "dry")) return Json();
    if (ev["tool_name"].str == "Bash" && !writes(kit::command(ev))) return Json();
    return kit::deny("dry mode: read-only. `python .claude/hooks/dry_switch.py off` ends it (the owner decides)");
}

// ---- kits/limit/scope/scope.path --------------------------------------------------------------------------
GHM_HOOK(scope_path) {
    static const std::regex said(R"(^\s*scope:\s*(\S+))", std::regex::icase);
    fs::path top = kit::root(ev);
    std::string sid = ev["session_id"].text();
    Json scopes = kit::load(top, "scope-path.json");
    if (ev["hook_event_name"].str == "UserPromptSubmit") {
        std::vector<std::string> m;                          // \s and \S as Python's re reads them
        if (!py::search(said, kit::prompt(ev), &m)) return Json();
        scopes.erase(sid);
        if (m[1] != "off") scopes.set(sid, m[1]);
        kit::save(top, "scope-path.json", scopes);
        return kit::context("UserPromptSubmit", "[scope.path] " + (scopes.has(sid)
            ? "Edits are limited to " + scopes[sid].str + ". `scope: off` lifts it."
            : std::string("Scope lifted: edits are not limited.")));
    }
    std::string scope = scopes[sid].text(), path = path_of(ev);
    if (scope.empty() || path.empty()) return Json();
    if (kit::unencodable(scope) || kit::unencodable(path)) throw 0;     // resolve() raises: no answer
    fs::path base = kit::resolve(top / scope), target = kit::resolve(fs::path(path).is_absolute() ? fs::path(path) : top / path);
    bool inside = false;
    kit::rel_to(target, base, &inside);
    if (inside) return Json();
    return kit::deny("[scope.path] This session is scoped to " + scope + "; " + path + " is outside it. Edit inside the "
                     "scope, or the owner lifts it with the prompt `scope: off`.");
}

// ---- kits/limit/wip/wip.cap -------------------------------------------------------------------------------
GHM_HOOK(wip_cap) {
    std::string path = path_of(ev);
    if (path.empty()) return Json();
    fs::path top = kit::root(ev);
    long long cap = 0;                               // int(GHM_WIP or 12): where int() raises, the hook says nothing
    if (!py::to_int(kit::getenv_or("GHM_WIP", "12"), &cap)) return Json();
    std::vector<std::string> files;
    std::istringstream lines(kit::git(top, "status --porcelain -uall"));
    for (std::string line; std::getline(lines, line);) {
        if (line.size() < 3) { files.push_back(""); continue; }
        std::string name = line.substr(3);
        size_t arrow = name.rfind(" -> ");
        if (arrow != std::string::npos) name = name.substr(arrow + 4);
        while (!name.empty() && name.front() == '"') name.erase(0, 1);
        while (!name.empty() && name.back() == '"') name.pop_back();
        if (std::find(files.begin(), files.end(), name) == files.end()) files.push_back(name);
    }
    bool inside = false;
    std::string rel = kit::rel_to(fs::path(path).is_absolute() ? fs::path(path) : top / path, top, &inside);
    if (!inside || (long long)files.size() <= cap || std::find(files.begin(), files.end(), rel) != files.end()) return Json();
    return kit::deny("[wip.cap] " + std::to_string(files.size()) + " files are uncommitted: commit a savepoint before "
                     "touching another file.");
}

// ---- kits/remember/tombstone/tombstone.names --------------------------------------------------------------
GHM_HOOK(tombstone_names) {
    fs::path target = kit::pathlib(ev["tool_input"]["file_path"].text()), top = kit::root(ev);   // Path(str(...))
    bool inside = false;
    std::string rel = kit::rel_to(target, top, &inside);
    if (!inside) return Json();
    std::string head = kit::strip(kit::git(top, "rev-parse HEAD"));
    Json cached = kit::load(top, "tombstone-names.json");
    Json items = Json::array();
    if (!head.empty() && cached["head"].str == head) {
        items = cached["items"];
    } else {
        std::string log = kit::git(top, "log --diff-filter=D --name-only \"--format=%x01%as%x09%s\"");
        std::vector<std::string> seen;
        size_t at = log.find('\x01');
        while (at != std::string::npos) {
            size_t next = log.find('\x01', at + 1);
            std::string blockText = kit::strip(log.substr(at + 1, next == std::string::npos ? std::string::npos : next - at - 1));
            std::istringstream block(blockText);
            std::string head_line, path;
            std::getline(block, head_line);
            size_t tab = head_line.find('\t');
            std::string date = head_line.substr(0, tab), subject = tab == std::string::npos ? "" : head_line.substr(tab + 1);
            while (std::getline(block, path)) {
                if (!path.empty() && path.back() == '\r') path.pop_back();
                if (path.empty() || std::find(seen.begin(), seen.end(), path) != seen.end()) continue;
                seen.push_back(path);
                Json item = Json::object();
                item.set("path", path); item.set("date", date); item.set("subject", subject);
                items.arr.push_back(item);
            }
            at = next;
        }
        Json state = Json::object();
        state.set("head", head); state.set("items", items);
        kit::save(top, "tombstone-names.json", state);
    }
    const Json* hit = nullptr;
    for (auto& s : items.arr)
        if (s["path"].str == rel || fs::path(s["path"].str).filename() == target.filename()) { hit = &s; break; }
    if (!hit) return Json();
    std::string sid = ev["session_id"].text().empty() ? "none" : ev["session_id"].text();
    Json seen = kit::load(top, "tombstone-seen.json");
    for (auto& r : seen[sid].arr) if (r.str == rel) return Json();
    Json mine = seen[sid].kind == Json::Arr ? seen[sid] : Json::array();
    mine.arr.push_back(rel);
    Json state = Json::object();
    state.set(sid, mine);
    kit::save(top, "tombstone-seen.json", state);
    return kit::context("PreToolUse", "[tombstone] " + (*hit)["path"].str + " was deleted on " + (*hit)["date"].str +
                        " by '" + (*hit)["subject"].str + "'. Make sure you are not bringing back what was removed on purpose.");
}

// ---- kits/remember/undo/undo.edit -------------------------------------------------------------------------
GHM_HOOK(undo_edit) {
    std::string given = ev["tool_input"]["file_path"].text();
    if (given.empty()) return Json();
    fs::path top = kit::root(ev), path = kit::pathlib(given);     // as Path(str(...)): "a.txt/" is a.txt
    std::error_code e;
    if (!fs::is_regular_file(path, e) || fs::file_size(path, e) >= 2u * 1024 * 1024) return Json();
    Json data = kit::load(top, "undo-edit.json");
    long long n = data.has("next") ? (long long)data["next"].num() : 1;
    if (!kit::own_home(kit::home(top))) return Json();           // undo_edit.py: no copy through a `.claude` that is a link
    fs::path store = kit::home(top) / "undo-edit";
    fs::create_directories(store, e);
    kit::write_file(store / (std::to_string(n) + ".bin"), kit::read_file(path));
    char when[32];
    std::time_t now = std::time(nullptr);
    std::strftime(when, sizeof when, "%Y-%m-%d %H:%M:%S", std::localtime(&now));
    Json items = data["items"].kind == Json::Arr ? data["items"] : Json::array();
    Json item = Json::object();
    item.set("n", n); item.set("time", std::string(when)); item.set("path", path.string());
    item.set("session", ev["session_id"].text());
    items.arr.push_back(item);
    const size_t keep = 50;
    if (items.arr.size() > keep) {
        for (size_t i = 0; i + keep < items.arr.size(); ++i)
            fs::remove(store / (items.arr[i]["n"].str + ".bin"), e);
        items.arr.erase(items.arr.begin(), items.arr.end() - keep);
    }
    Json state = Json::object();
    state.set("next", n + 1); state.set("items", items);
    kit::save(top, "undo-edit.json", state);
    return Json();
}

// ---- guards/loop/loop.cycle -------------------------------------------------------------------------------
namespace {
std::string mark(std::string text) {                              // sha256 of the text, \r\n read as \n, 20 hex
    std::string out;
    out.reserve(text.size());
    for (size_t i = 0; i < text.size(); ++i) if (!(text[i] == '\r' && i + 1 < text.size() && text[i + 1] == '\n')) out += text[i];
    return kit::sha256(out).substr(0, 20);
}

bool after_edit(const std::string& tool, const Json& ask, std::string& text) {   // false: the edit cannot be made
    if (tool == "Write") {
        if (!ask["content"].is_str()) return false;
        text = ask["content"].str;
        return true;
    }
    std::vector<const Json*> edits;
    if (tool == "MultiEdit") for (auto& e : ask["edits"].arr) edits.push_back(&e);
    else edits.push_back(&ask);
    for (const Json* e : edits) {
        const Json &old = (*e)["old_string"], &now = (*e)["new_string"];
        if (!old.is_str() || !now.is_str() || old.str.empty() || text.find(old.str) == std::string::npos) return false;
        bool all = (*e)["replace_all"].truthy();
        std::string done;
        size_t from = 0;
        for (size_t at = text.find(old.str); at != std::string::npos; at = all ? text.find(old.str, from) : std::string::npos) {
            done += text.substr(from, at - from) + now.str;
            from = at + old.str.size();
        }
        text = done + text.substr(from);
    }
    return true;
}

std::string norm_abs(const std::string& given) {                  // os.path.normcase(os.path.abspath(path))
    std::error_code e;
    std::string out = fs::absolute(fs::path(given), e).lexically_normal().string();
    while (out.size() > 1 && (out.back() == '/' || out.back() == '\\')) out.pop_back();
#ifdef _WIN32
    for (char& c : out) c = c == '/' ? '\\' : char(std::tolower(static_cast<unsigned char>(c)));
#endif
    return out;
}

std::string owner() { return kit::getenv_or("GHM_OWNER", "the owner"); }
}  // namespace

GHM_HOOK(loop_cycle) {
    const std::string &event = ev["hook_event_name"].str, &tool = ev["tool_name"].str;
    const Json& ask = ev["tool_input"];
    if ((tool != "Edit" && tool != "Write" && tool != "MultiEdit") || (event != "PreToolUse" && event != "PostToolUse") ||
        !ask["file_path"].truthy())
        return Json();
    fs::path file = kit::pathlib(ask["file_path"].text()),       // Path(str(...)): "a.txt/" is a.txt
             state = kit::temp_dir() / "ghm-loop-cycle" / kit::session_file(ev);
    Json files;
    try { files = kit::parse(kit::read_file(state)); } catch (...) {}
    if (!files.is_obj()) files = Json::object();
    bool ok = false;
#ifdef _WIN32
    if (kit::unencodable(file.string())) throw 0;                 // a NUL: read_text() raises ValueError, nothing kept
    const fs::path& on_disk = file;
#else
    fs::path on_disk = kit::fs_bytes(file.string());              // a path Python cannot encode raises: nothing kept
#endif
    std::string raw = kit::read_file(on_disk, &ok), text;        // read_text(): \r\n and a lone \r read as \n
    for (size_t i = 0; ok && i < raw.size(); ++i) {
        if (raw[i] != '\r') text += raw[i];
        else if (i + 1 >= raw.size() || raw[i + 1] != '\n') text += '\n';
    }
    std::string now = mark(text), key = norm_abs(file.string());
    if (!files.has(key)) {
        Json entry = Json::object();
        entry.set("held", Json::object()); entry.set("now", ""); entry.set("asked", Json::array());
        files.set(key, entry);
    }
    Json entry = files[key];
    if (entry["now"].str != now) {
        Json held = entry["held"];
        held.set(now, (long long)held[now].num() + 1);
        entry.set("held", held);
        entry.set("now", now);
    }
    Json answer;
    std::string then = text;
    if (event == "PreToolUse" && after_edit(tool, ask, then)) {
        std::string want = mark(then);
        bool asked = false;
        for (auto& a : entry["asked"].arr) asked = asked || a.str == want;
        if (want != now && entry["held"][want].num() >= 2 && !asked) {
            Json list = entry["asked"];
            list.arr.push_back(want);
            entry.set("asked", list);
            answer = kit::deny("REFUSED once by loop.cycle: this edit would give " + file.filename().string() +
                " exactly the content it has already held " + entry["held"][want].str + " times in this session. You "
                "are going in a circle: each version undoes the other. Stop and say what each version fixes and what it "
                "breaks; if no third way is in sight, tell " + owner() + " that. If going back is right, send the same "
                "edit again: it goes through.");
        }
    }
    files.set(key, entry);
    std::error_code e;
    fs::create_directories(state.parent_path(), e);
    kit::write_file(state, kit::dump(files));
    return answer;
}

// ---- guards/breaker/breaker.trip --------------------------------------------------------------------------
// Not as Python: a result's `text` that is a list or an object is read as its JSON, not as Python prints it.
namespace {
struct Raised {};                                      // an error reply() does not catch: the hook answers nothing

std::string blur(const std::string& error) {                  // sha256 of error.lower() with what differs from run to run as #, 16 hex
    py::Cps t = py::decode(py::lower(error));
    auto hex = [](int32_t c) { return (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'); };
    auto hexes = [&](size_t at, size_t most) { size_t n = 0; while (n < most && at + n < t.size() && hex(t[at + n])) ++n; return n; };
    auto group = [&](size_t at, size_t n) { return at < t.size() && t[at] == '-' && hexes(at + 1, n) == n; };
    auto temp = [&](size_t at) { return at < t.size() && (py::word(t[at]) || t[at] == '.' || t[at] == '-'); };
    std::string out;
    for (size_t i = 0; i < t.size();) {
        size_t j = i, n = i && py::word(t[i - 1]) ? 0 : hexes(i, t.size());
        bool id = n >= 6 && !(i + n < t.size() && py::word(t[i + n])) &&             // a hash, or a UUID's first group
                  std::any_of(t.begin() + i, t.begin() + i + n, [](int32_t c) { return c >= '0' && c <= '9'; });
        if (t[i] == '/' && i + 5 < t.size() && t[i + 1] == 't' && t[i + 2] == 'm' && t[i + 3] == 'p' && t[i + 4] == '/' && temp(i + 5)) {
            for (j = i + 5; temp(j);) ++j;             // /tmp/<name>
        } else if (id) {
            j = i + n;
            for (int k = 0; k < 3 && group(j, 4); ++k) j += 5;
            if (group(j, 12)) j += 13;
        } else if (t[i] == '0' && i + 2 < t.size() && t[i + 1] == 'x' && hex(t[i + 2])) { j = i + 2; while (j < t.size() && hex(t[j])) ++j; }
        else while (j < t.size() && py::digit(t[j])) ++j;
        if (j > i) { out += '#'; i = j; }
        else kit::Reader::utf8(out, unsigned(t[i++]));
    }
    return kit::sha256(kit::encoded(out)).substr(0, 16);              // .encode("utf-8", "replace")
}

std::string dict_key(const Json& v) {                  // as a dict's key: 1, 1.0 and true are one key, a list is none
    if (v.kind == Json::Null) return "n";
    if (v.kind == Json::Str) return "s" + v.str;
    if (v.kind == Json::Arr || v.kind == Json::Obj) throw Raised();
    double d = v.kind == Json::Bool ? double(v.b) : v.num();
    char b[40];
    std::snprintf(b, sizeof b, "#%.17g", d == 0 ? 0.0 : d);
    return b;
}

bool is(const Json& v, const char* text) { return v.is_str() && v.str == text; }

// Failures of this command in a row with one error, in the transcript since the person last spoke: (count, error).
std::pair<long long, std::string> seen(const std::string& path, const std::string& command) {
    if (path.find('\0') != std::string::npos) throw Raised();
    std::string text;
    {
        std::ifstream f(fs::path(path), std::ios::binary);
        if (!f) return {0, ""};
        f.seekg(0, std::ios::end);
        std::streamoff size = f.tellg();
        if (size < 0) return {0, ""};
        f.seekg(std::max<std::streamoff>(0, size - 3000000));
        text.assign((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
    }
    std::map<std::string, std::string> ran;
    long long n = 0;
    std::string error;
    auto byte = [&](size_t i) { return i < text.size() ? static_cast<unsigned char>(text[i]) : 0u; };
    for (size_t at = 0; at < text.size();) {
        size_t end = at, next = text.size();           // str.splitlines(): every line end Python knows
        for (; end < text.size(); ++end) {
            unsigned c = byte(end);
            size_t len = c == '\r' ? (byte(end + 1) == '\n' ? 2 : 1)
                       : c == '\n' || c == '\v' || c == '\f' || (c >= 0x1c && c <= 0x1e) ? 1
                       : c == 0xC2 && byte(end + 1) == 0x85 ? 2
                       : c == 0xE2 && byte(end + 1) == 0x80 && (byte(end + 2) == 0xA8 || byte(end + 2) == 0xA9) ? 3 : 0;
            if (len) { next = end + len; break; }
        }
        std::string line = text.substr(at, end - at);
        at = next;
        Json rec;
        try {
            kit::Reader r(line);
            rec = r.value();
            r.ws();
            if (r.i != line.size()) continue;
        } catch (...) {
            continue;
        }
        const Json& message = rec["message"];
        bool user = is(rec["type"], "user");
        if (!message.is_obj() || !(user || is(rec["type"], "assistant"))) continue;
        const Json& body = message["content"];
        bool typed = user && !rec["isMeta"].truthy();
        if (typed) {
            const Json& origin = rec["origin"];
            if (origin.truthy() && !origin.is_obj()) throw Raised();
            typed = !is(origin["kind"], "task-notification");
        }
        if (typed && !body.is_str()) {
            if (body.truthy() && body.kind != Json::Arr && body.kind != Json::Obj) throw Raised();
            for (const Json& b : body.arr) if (b.is_obj() && is(b["type"], "tool_result")) { typed = false; break; }
        }
        if (typed) {
            std::string said = py::strip(body.is_str() ? body.str : "", false);
            if (!begins(said, "[SYSTEM NOTIFICATION") && !begins(said, "<task-notification")) {
                ran.clear(), n = 0, error.clear();     // the person spoke: a fresh start
                continue;
            }
        }
        if (body.kind != Json::Arr) continue;
        for (const Json& b : body.arr) {
            if (!b.is_obj()) continue;
            if (is(b["type"], "tool_use")) {
                const Json& name = b["name"];
                if (is(name, "Edit") || is(name, "Write") || is(name, "MultiEdit") || is(name, "NotebookEdit")) n = 0, error.clear();
                const Json& input = b["input"];
                if (input.truthy() && !input.is_obj()) throw Raised();
                ran[dict_key(b["id"])] = kit::join(py::split(input["command"].text()));
            } else if (is(b["type"], "tool_result")) {
                auto found = ran.find(dict_key(b["tool_use_id"]));
                if (found == ran.end() || found->second != command) continue;
                const Json& content = b["content"];
                std::string told = content.text();
                if (content.kind == Json::Arr) {
                    std::vector<std::string> said;
                    for (const Json& c : content.arr) {
                        if (!c.is_obj()) continue;
                        const Json& t = c["text"];
                        said.push_back(!c.has("text") ? "" : t.kind == Json::Null ? "None" : t.kind == Json::Bool ? (t.b ? "True" : "False")
                                       : t.kind == Json::Arr || t.kind == Json::Obj ? kit::dump(t) : t.str);
                    }
                    told = kit::join(said);
                }
                if (!b["is_error"].truthy()) {
                    n = 0, error.clear();
                } else {
                    std::string now = blur(told);
                    n = now == error ? n + 1 : 1;
                    error = now;
                }
            }
        }
    }
    return {n, error};
}
}  // namespace

GHM_HOOK(breaker_trip) {
    const std::string &event = ev["hook_event_name"].str, &tool = ev["tool_name"].str;
    // int(limit) if limit.isdigit() and int(limit) else 3, read before anything as breaker_trip.py does: a digit
    // that int() refuses (²) makes the Python hook fail before it reads the event
    std::string limit = kit::getenv_or("GHM_BREAKER_AFTER", "");
    long long after = 3;
    if (py::isdigit(limit)) {
        if (!py::to_int(limit, &after)) throw 0;
        if (!after) after = 3;
    }
    fs::path state = kit::temp_dir() / "ghm-breaker" / kit::session_file(ev);
    std::error_code e;
    if (event == "PostToolUse" && (tool == "Edit" || tool == "Write" || tool == "MultiEdit" || tool == "NotebookEdit")) {
        fs::remove(state, e);
        return Json();
    }
    std::string command = kit::join(py::split(ev["tool_input"]["command"].text()));
    if ((tool != "Bash" && tool != "PowerShell") || command.empty()) return Json();
    Json fails;
    try { fails = kit::parse(kit::read_file(state)); } catch (...) {}
    if (!fails.is_obj()) fails = Json::object();
    std::string key = ev["agent_id"].text() + "|" + command;
    Json was = fails[key].is_obj() ? fails[key] : Json::object(), answer;
    if (event == "PreToolUse" && was.obj.empty() && !ev["agent_id"].truthy() && ev["transcript_path"].truthy()) {
        auto [n, error] = seen(ev["transcript_path"].text(), command);    // no event has counted anything: read what happened
        if (n) {
            was.set("n", n);
            was.set("error", error);
            fails.set(key, was);
        }
    }
    if (event == "PostToolUseFailure" && !ev["is_interrupt"].truthy()) {
        std::string error = blur(ev["error"].text());
        Json now = Json::object();
        now.set("n", was["error"].str == error && was.has("error") ? (long long)was["n"].num() + 1 : 1LL);
        now.set("error", error);
        fails.set(key, now);
    } else if (event == "PostToolUse" && !was.obj.empty()) {
        fails.erase(key);
    } else if (event == "PreToolUse" && was["n"].num() >= after) {
        Json half = was;
        half.set("n", (long long)(after - 1));
        fails.set(key, half);
        answer = kit::deny("REFUSED by breaker.trip: this exact command failed " + was["n"].str + " times running "
            "with the same error, and no file was edited in between. Another try fails the same way. Change what makes "
            "it fail (a file, or the command), or tell " + owner() + " what blocks you. If something outside this "
            "session changed, send the same command again: it runs once more.");
    } else {
        return Json();
    }
    fs::create_directories(state.parent_path(), e);
    kit::write_file(state, kit::dump(fails));
    return answer;
}

// ---- kits/limit/slow/slow.background ----------------------------------------------------------------------
namespace {
std::string slow_kind(const std::string& command) {
    static const std::regex joiner(R"(\s*(?:&&|;)\s*)"), cd(R"(^cd\s)");
    std::string text = kit::strip(command);
    std::vector<std::string> line;
    for (std::sregex_token_iterator it(text.begin(), text.end(), joiner, -1), end; it != end; ++it) {
        std::string part = *it;
        if (!part.empty() && !std::regex_search(part, cd)) line.push_back(part);
    }
    std::vector<std::string> w = kit::words(line.empty() ? "" : line[0]), out;
    if (!w.empty()) out.push_back(w[0]);
    for (size_t i = 1; i < w.size(); ++i) if (w[i][0] != '-') { out.push_back(w[i]); break; }
    return kit::join(out);
}

std::string py_int(double v) { return std::to_string((long long)v); }     // int(x): toward zero
}  // namespace

GHM_HOOK(slow_background) {
    double now = std::chrono::duration<double>(std::chrono::system_clock::now().time_since_epoch()).count();
    fs::path top = kit::root(ev);
    std::string command = kit::command(ev), name = ev["hook_event_name"].text();
    if (command.empty()) return Json();
    Json state = kit::load(top, "slow-background.json");
    if (!state.is_obj()) state = Json::object();
    for (const char* k : {"took", "started"}) if (!state.has(k)) state.set(k, Json::object());
    if (!state.has("refused")) state.set("refused", Json::array());
    std::string key = slow_kind(command), use = ev["tool_use_id"].text();
    Json started = state["started"];
    if (name == "PostToolUse" || name == "PostToolUseFailure") {
        Json begun = started[use];
        if (started.has(use)) { started.erase(use); state.set("started", started); }
        if (begun.truthy()) {
            Json took = state["took"];
            took.set(key, std::round((now - begun.num()) * 10) / 10);
            state.set("took", took);
            kit::save(top, "slow-background.json", state);
        }
        return Json();
    }
    if (name != "PreToolUse") return Json();
    const Json& ask = ev["tool_input"];
    started.set(use, now);
    if (started.obj.size() > 50) started.obj.erase(started.obj.begin(), started.obj.end() - 50);
    state.set("started", started);
    double took = state["took"][key].truthy() ? state["took"][key].num() : 0;
    std::string sign = kit::sha1(kit::encoded(command, true)).substr(0, 12);   // .encode("utf-8"): a lone surrogate raises
    double limit = (ask["timeout"].truthy() ? std::atof(ask["timeout"].text().c_str()) : 120000) / 1000;
    bool refused_before = false;
    for (auto& r : state["refused"].arr) refused_before = refused_before || r.str == sign;
    if (took < 100 || ask["run_in_background"].truthy() || limit >= 1.5 * took || refused_before) {
        kit::save(top, "slow-background.json", state);
        return Json();
    }
    Json refused = state["refused"];
    refused.arr.push_back(sign);
    if (refused.arr.size() > 50) refused.arr.erase(refused.arr.begin(), refused.arr.end() - 50);
    state.set("refused", refused);
    // slow_background.py pops the call from a dict it has already copied into the state, so the saved state keeps it
    kit::save(top, "slow-background.json", state);
    return kit::deny("[slow.background] `" + key + "` took " + py_int(took) + " seconds here last time; a limit of " +
        py_int(limit) + " seconds would cut it. Send it again with run_in_background: true (then wait for its notice), "
        "or with timeout: " + std::to_string(std::min(600000LL, (long long)(took * 2000))) + ". Sent again unchanged, it runs.");
}

// ---- kits/remember/savepoint/savepoint.prompt -------------------------------------------------------------
GHM_HOOK(save_point) {
    if (!args.empty()) return Json();                             // list, diff and restore stay in save_point.py
    const std::string refs = "refs/savepoints/";
    fs::path repo = ev["cwd"].text().empty() ? fs::path(".") : fs::path(ev["cwd"].text());
    std::string folder = kit::named(kit::git(repo, "rev-parse --absolute-git-dir"));   // first git call: GIT_* dropped; a path: its line end off, no more
    if (folder.empty()) return Json();
    for (const char* who : {"GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"}) kit::setenv_to(who, "savepoint");
    for (const char* who : {"GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"}) kit::setenv_to(who, "savepoint@localhost");
    fs::path side = fs::path(folder) / "ghm-savepoint.index";
    kit::setenv_to("GIT_INDEX_FILE", side.string());
    kit::git(repo, "add -A");
    std::string tree = kit::strip(kit::git(repo, "write-tree"));
    kit::unsetenv_of("GIT_INDEX_FILE");
    if (tree.empty()) return Json();
    std::vector<std::pair<long long, std::string>> saved;
    std::istringstream rows(kit::git(repo, "for-each-ref " + kit::arg("--format=%(refname)\t%(objectname)") + " " + refs));
    for (std::string row; std::getline(rows, row);) {
        size_t tab = row.find('\t');
        if (tab == std::string::npos || row.compare(0, refs.size(), refs) != 0) continue;
        std::string n = row.substr(refs.size(), tab - refs.size());
        if (n.empty() || !std::all_of(n.begin(), n.end(), ::isdigit)) continue;
        saved.emplace_back(std::stoll(n), kit::strip(row.substr(tab + 1)));
    }
    std::sort(saved.begin(), saved.end());
    std::string head = kit::strip(kit::git(repo, "rev-parse -q --verify HEAD"));
    std::string last = saved.empty() ? head : saved.back().second;
    if (!last.empty() && kit::strip(kit::git(repo, "rev-parse -q --verify " + kit::arg(last + "^{tree}"))) == tree) return Json();
    char when[32];
    std::time_t t = std::time(nullptr);
    std::strftime(when, sizeof when, "%m-%d %H:%M", std::localtime(&t));
    std::string label = kit::cut_chars(kit::join(py::split(std::string(when) + " " + ev["prompt"].text())), 100);  // str.split()
    fs::path note = fs::path(folder) / "ghm-savepoint.msg";                // -F, not -m: any prompt text, any shell
    kit::write_file(note, (label.empty() ? std::string("savepoint") : label) + "\n");
    std::string commit = kit::strip(kit::git(repo, "commit-tree " + tree + (head.empty() ? "" : " -p " + head) +
                                                   " -F " + kit::arg(note.string())));
    std::error_code e;
    fs::remove(note, e);
    if (commit.empty()) return Json();
    long long number = saved.empty() ? 1 : saved.back().first + 1;
    kit::git(repo, "update-ref " + refs + std::to_string(number) + " " + commit);
    long long drop = (long long)saved.size() + 1 - 50;
    for (long long i = 0; i < drop; ++i) kit::git(repo, "update-ref -d " + refs + std::to_string(saved[i].first));
    return Json();
}
