// ghm-guard's hooks in C++: each GHM_HOOK(name) does what loadout/.../<name>.py does; that file is the rule
// and its docstring the documentation. parity.py runs both on the same events. Written by hand.

#include "hookkit.hpp"

#include <chrono>
#include <cmath>
#include <cstring>
#include <set>

using kit::Json;

namespace {

std::string path_of(const Json& ev) { return ev["tool_input"]["file_path"].text(); }   // str(... or "")

}  // namespace

// ---- guards/mainpush/mainpush.refuse ----------------------------------------------------------------------
// Each function is the one of that name in mainpush_refuse.py. Text its regexes read is code points (Cps).
namespace {
using py::Cps;
using Argv = std::vector<std::string>;
const size_t ALL = std::string::npos;

bool begins(const std::string& s, const char* with) { return s.rfind(with, 0) == 0; }
bool ends(const std::string& s, const std::string& with) { return s.size() >= with.size() && s.compare(s.size() - with.size(), ALL, with) == 0; }
bool one_of(const std::string& s, std::initializer_list<const char*> all) {
    return std::any_of(all.begin(), all.end(), [&](const char* w) { return s == w; });
}

int32_t chr(const Cps& t, size_t i) { return i < t.size() ? t[i] : -1; }
bool wordy(const Cps& t, size_t i) { return i < t.size() && py::word(t[i]); }     // \w at i; false before 0 and at the end
bool lit(const Cps& t, size_t i, const char* s) {
    for (; *s; ++s, ++i) if (chr(t, i) != *s) return false;
    return true;
}

std::string unplussed(const std::string& s) {          // s.lstrip("+")
    size_t at = s.find_first_not_of('+');
    return at == ALL ? "" : s.substr(at);
}

std::string base_name(std::string w) {                 // w.replace("\\", "/").rsplit("/", 1)[-1]
    std::replace(w.begin(), w.end(), '\\', '/');
    size_t k = w.rfind('/');
    return k == ALL ? w : w.substr(k + 1);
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

std::string longname(const std::string& flag) {        // --mir is --mirror: git takes any unambiguous prefix
    static const char* const LONG[] = {
        "all", "atomic", "branches", "delete", "dry-run", "exec", "follow-tags", "force", "force-if-includes", "force-with-lease",
        "ipv4", "ipv6", "mirror", "no-verify", "porcelain", "progress", "prune", "push-option", "quiet", "receive-pack",
        "recurse-submodules", "repo", "set-upstream", "signed", "tags", "thin", "verbose", "verify"};
    size_t eq = flag.find('=');
    std::string name = flag.substr(2, eq == ALL ? ALL : eq - 2), fit;
    int fitting = 0;
    for (const char* o : LONG) {
        if (name == o) return flag;
        if (begins(o, name.c_str())) { ++fitting; fit = o; }
    }
    return "--" + (fitting == 1 ? fit : name) + (eq == ALL ? "" : flag.substr(eq));
}

struct GitWords { Argv words; size_t verb = 0; std::string where; Argv config; };

bool gitwords(Argv w, GitWords& got) {                 // false: not git
    while (!w.empty() && w[0] == "rtk") w.erase(w.begin(), w.begin() + (w.size() > 1 && w[1] == "proxy" ? 2 : 1));
    if (w.empty()) return false;
    std::string name = base_name(w[0]);
    if (name.size() > 4 && py::lower(name.substr(name.size() - 4)) == ".exe") name.resize(name.size() - 4);
    if (py::lower(name) != "git") return false;
    size_t i = 1;
    while (i < w.size() && begins(w[i], "-")) {
        bool next = i + 1 < w.size();
        if (w[i] == "-C" && next) got.where = w[i + 1];
        std::string given = w[i] == "-c" && next ? w[i + 1] : begins(w[i], "-c") ? w[i].substr(2) : "";
        if (!given.empty()) got.config.push_back(py::lower(given));    // git -c remote.origin.push=HEAD:main push
        i += one_of(w[i], {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--super-prefix"}) ? 2 : 1;
    }
    got.words = std::move(w);
    got.verb = i;
    return true;
}

Argv config_set(const Argv& w) {                       // the words after `git config` that are no flags
    GitWords g;
    Argv rest;
    if (!gitwords(w, g) || g.verb >= g.words.size() || g.words[g.verb] != "config") return rest;
    for (size_t k = g.verb + 1; k < g.words.size(); ++k) if (!begins(g.words[k], "-")) rest.push_back(g.words[k]);
    return rest.size() > 1 ? rest : Argv();
}

std::string pushconfig(const Argv& w) {
    Argv rest = config_set(w);
    std::string key = rest.empty() ? "" : py::lower(rest[0]);
    return key.size() >= 12 && begins(key, "remote.") && ends(key, ".push") && key.find('\n') == ALL ? rest[1] : "";
}

const char* const EVERY = "(every branch)";
struct Push { std::string where; Argv specs, config; bool forced = false, deleted = false; };

bool pushes(const Argv& words, Push& got) {
    GitWords g;
    if (!gitwords(words, g) || g.verb >= g.words.size() || !one_of(g.words[g.verb], {"push", "send-pack"})) return false;
    Argv args;
    bool repo = false, every = false;
    for (size_t j = g.verb + 1; j < g.words.size(); ++j) {
        std::string f = g.words[j];
        bool next = j + 1 < g.words.size();
        if (!begins(f, "-") || f.size() < 2) { args.push_back(f); continue; }
        if (begins(f, "--")) {
            if (f.size() > 2) f = longname(f);
            if (next && one_of(f, {"--exec", "--push-option", "--receive-pack", "--repo"})) ++j;   // takes the next word
            repo = repo || begins(f, "--repo");
            got.forced = got.forced || f == "--force" || f == "--mirror";   // --force-with-lease: git refuses to lose work
            got.deleted = got.deleted || f == "--delete";
            every = every || one_of(f, {"--all", "--branches", "--mirror"});
        } else {                                       // -fu, -d: letters of short flags
            got.forced = got.forced || f.find('f') != ALL;
            got.deleted = got.deleted || f.find('d') != ALL;
            if (f == "-o" && next) ++j;
        }
    }
    if (!repo && !args.empty()) args.erase(args.begin());              // the remote; with --repo every word is a refspec
    for (const std::string& a : args) {
        got.forced = got.forced || begins(a, "+");
        got.deleted = got.deleted || begins(unplussed(a), ":");        // git push origin :feature deletes it
    }
    for (const std::string& c : g.config) {
        every = every || c == "push.default=matching";
        if (begins(c, "remote.") && c.find(".push=") != ALL) args.push_back(c.substr(c.find('=') + 1));
    }
    if (every) args.push_back(EVERY);                  // every local branch, main among them
    got.where = g.where, got.specs = args, got.config = g.config;
    return true;
}

std::string target(const std::string& spec) {
    std::string t = unplussed(spec);
    size_t colon = t.rfind(':');
    if (colon != ALL) t = t.substr(colon + 1);
    size_t cut = begins(t, "refs/heads/") ? 11 : begins(t, "heads/") ? 6 : 0;
    return t.substr(cut);
}
bool trunk(const std::string& name) { return name == "main" || name == "master"; }

bool spelled(std::string spec, std::string& out) {     // false: what it names cannot be read
    for (size_t i = 0; i < spec.size(); ++i) {         // $(git branch --show-current) is HEAD
        bool tick = spec[i] == '`';
        if (!tick && spec.compare(i, 2, "$(") != 0) continue;
        size_t from_ = i + (tick ? 1 : 2), end = spec.find(tick ? '`' : ')', from_);
        if (end == ALL) continue;
        if (one_of(kit::join(py::split(spec.substr(from_, end - from_))),
                   {"git branch --show-current", "git rev-parse --abbrev-ref HEAD", "git symbolic-ref --short HEAD"}))
            spec.replace(i, end + 1 - i, "HEAD"), i += 3;
    }
    if (spec.find("$(") != ALL || spec.find('`') != ALL || spec.find("${_}") != ALL) return false;
    Cps t = py::decode(spec);
    for (size_t i = 0; i < t.size(); ++i) if (lit(t, i, "$_") && !wordy(t, i + 2)) return false;   // $_: each thing a PowerShell pipe hands on
    out.clear();
    for (size_t i = 0; i < t.size();) {                // \$\{(\w+)\}|\$(\w+)
        size_t a = i + 1 + (chr(t, i + 1) == '{'), b = a;
        while (wordy(t, b)) ++b;
        bool closed = a == i + 1 || chr(t, b) == '}';
        if (t[i] != '$' || b == a || !closed) { kit::Reader::utf8(out, unsigned(t[i++])); continue; }
        std::string name = py::encode(Cps(t.begin() + a, t.begin() + b));
        std::string value = kit::getenv_or(name.c_str(), name == "HOME" ? kit::getenv_or("USERPROFILE", "") : "");
        if (value.empty()) return false;
        out += value;
        i = b + (a - i - 1);
    }
    return out.find('$') == ALL && out.find('\0') == ALL;
}

bool names_trunk(const Push& p) {                      // a refspec of it, as far as it can be read, is main or master
    std::string s;
    return std::any_of(p.specs.begin(), p.specs.end(), [&](const std::string& spec) { return spelled(spec, s) && trunk(target(s)); });
}
bool any_names_trunk(const std::string& code) {
    for (const Argv& w : kit::commands(code)) { Push p; if (pushes(w, p) && names_trunk(p)) return true; }
    return false;
}

bool spelled_out(Cps t) {                              // SPELLED: git push ... main in code, its brackets and quotes blank
    for (int32_t& c : t) if (c > 0 && c < 128 && std::strchr("[]'\",()", c)) c = ' ';
    for (size_t g = 0; g + 3 < t.size(); ++g) {
        if (!lit(t, g, "git") || (g && wordy(t, g - 1))) continue;
        size_t i = g + (lit(t, g + 3, ".exe") ? 7 : 3), start = i;
        auto blank = [&] { size_t was = i; while (i < t.size() && py::space(t[i])) ++i; return i > was; };
        if (!blank()) continue;
        while (chr(t, i) == '-' && i + 1 < t.size() && !py::space(t[i + 1])) {
            while (i < t.size() && !py::space(t[i])) ++i;
            if (!blank()) break;
        }
        if (i == start || !lit(t, i, "push") || wordy(t, i + 4)) continue;
        for (i += 4; i < t.size() && !std::strchr(";|&\n", t[i] < 128 && t[i] ? t[i] : 'x'); ++i) {
            if (t[i] != ' ' && t[i] != '\t' && t[i] != ':' && t[i] != '/') continue;
            size_t e = lit(t, i + 1, "main") ? i + 5 : lit(t, i + 1, "master") ? i + 7 : 0;
            if (e && !wordy(t, e) && chr(t, e) != '.' && chr(t, e) != '/' && chr(t, e) != '-') return true;
        }
    }
    return false;
}

bool interpreter(std::string name) {                   // CODE: python3.12, node, perl.exe...
    name = py::lower(name);
    if (ends(name, ".exe") && !begins(name, "python") && !begins(name, "pypy")) name.resize(name.size() - 4);
    if (one_of(name, {"node", "nodejs", "deno", "bun", "perl", "ruby", "php"})) return true;
    Cps rest = py::decode(begins(name, "python") ? name.substr(6) : begins(name, "pypy") ? name.substr(4) : "x");
    size_t i = 0;
    while (i < rest.size() && (py::digit(rest[i]) || rest[i] == '.')) ++i;
    return i == rest.size() || (i && rest[i - 1] == '.' && lit(rest, i, "exe") && i + 3 == rest.size());
}

bool sh_line(const std::string& first) {               // #! and \b(?:ba|z|da)?sh\b
    Cps t = py::decode(first);
    for (size_t i = 0; begins(first, "#!") && i < t.size(); ++i)
        for (const char* s : {"sh", "bash", "zsh", "dash"})
            if (lit(t, i, s) && !(i && wordy(t, i - 1)) && !wordy(t, i + std::strlen(s))) return true;
    return false;
}

bool in_script(const Argv& words, const fs::path& top) {               // ran_code() and in_script()
    std::string name = base_name(words[0]), file, code;
    enum { None, Shell, Code, File, Power } kind = None;
    auto script = [&] { for (size_t i = 1; i < words.size(); ++i) if (!begins(words[i], "-")) return words[i]; return std::string(); };
    if (one_of(py::lower(name), {"pwsh", "powershell", "pwsh.exe", "powershell.exe"})) {   // its -Command text: kit::lines reads it
        kind = Power;
        for (size_t i = 1; i < words.size() && file.empty(); ++i) if (ends(py::lower(words[i]), ".ps1")) file = words[i];
    } else if (one_of(name, {"bash", "sh", "zsh", "dash", "source", "."})) {
        for (size_t i = 1; i < words.size(); ++i) {    // -\w*c: the code is an argument, kit::commands reads it
            Cps t = py::decode(words[i]);
            if (t.size() > 1 && t[0] == '-' && t.back() == 'c' && std::all_of(t.begin() + 1, t.end(), py::word)) return false;
        }
        file = script(), kind = Shell;
    } else if (interpreter(name)) {
        kind = Code;
        for (size_t i = 1; i + 1 < words.size() && code.empty(); ++i)
            if (one_of(words[i], {"-c", "-e", "--eval", "-r"})) { code = words[i + 1]; if (code.empty()) return false; }
        if (code.empty()) file = script();
    } else if (words[0].find('/') != ALL) {
        file = words[0], kind = File;
    }
    if (!file.empty()) {
        std::error_code e;
        if (file.find('\0') != ALL) return false;
        fs::path path = top / fs::path(kit::fs_bytes(file));
        if (!fs::is_regular_file(path, e) || fs::file_size(path, e) > 200000 || e) return false;
        bool ok = false;
        code = kit::read_file(path, &ok);
        if (!ok) return false;
        std::string lines;                             // read_text(): \r\n and \r are \n
        for (size_t i = 0; i < code.size(); ++i) {
            if (code[i] != '\r') lines += code[i];
            else if (i + 1 >= code.size() || code[i + 1] != '\n') lines += '\n';
        }
        code = lines;
        if (ends(py::lower(file), ".ps1")) kind = Power;
        if (kind == File) {
            std::string first = code.substr(0, code.find('\n'));
            kind = sh_line(first) || ends(file, ".sh") ? Shell : begins(first, "#!") ? Code : None;
        }
    }
    if (code.find("push") == ALL) return false;
    return kind == Code ? spelled_out(py::decode(code)) : kind == Power ? any_names_trunk(kit::posix(code)) : kind == Shell && any_names_trunk(code);
}

bool api_write(const Argv& w) {                        // gh api that moves refs/heads/main on the server
    std::string name = w.empty() ? "" : base_name(w[0]);
    if (ends(name, ".exe")) name.resize(name.size() - 4);
    if (name != "gh" || w.size() < 2 || w[1] != "api") return false;
    bool found = false, said = false, field = false;
    std::string way;
    for (size_t i = 2; i < w.size(); ++i) {
        std::string at = w[i].substr(0, w[i].find('?'));
        at.resize(at.find_last_not_of('/') + 1);
        found = found || ends(at, "git/refs/heads/main") || ends(at, "git/refs/heads/master");
        field = field || begins(w[i], "-f") || begins(w[i], "-F") || begins(w[i], "--field") || begins(w[i], "--raw-field") || begins(w[i], "--input");
    }
    if (!found) return false;
    for (size_t i = 0; i < w.size(); ++i) {
        bool next = i + 1 < w.size();
        if ((w[i] == "-X" || w[i] == "--method") && next) way = w[i + 1];
        else if (begins(w[i], "-X")) way = w[i].substr(2);
        else if (begins(w[i], "--method=")) way = w[i].substr(9);
        else if (w[i] == "--method") throw 0;          // the Python hook fails here: no answer
        else continue;
        said = true;
    }
    size_t a = way.find_first_not_of('='), b = way.find_last_not_of('=');
    return said ? a == ALL || py::lower(way.substr(a, b - a + 1)) != "get" : field;
}

bool alias_push(const Argv& w) {                       // git config alias.x "push origin main"
    Argv rest = config_set(w);
    if (rest.empty() || !begins(py::lower(rest[0]), "alias.")) return false;
    return any_names_trunk(begins(rest[1], "!") ? rest[1].substr(1) : "git " + rest[1]);
}

Argv after_verb(const Argv& w, std::string& verb) {    // the words after git's subcommand, flags kept
    GitWords g;
    verb.clear();
    if (!gitwords(w, g) || g.verb >= g.words.size()) return {};
    verb = g.words[g.verb];
    return Argv(g.words.begin() + g.verb + 1, g.words.end());
}

bool dry(const Argv& w) {                              // git push --dry-run (or -n) sends nothing
    std::string verb;
    Argv rest = after_verb(w, verb);
    bool said = false;
    for (size_t i = 0; i < rest.size(); ++i) {
        const std::string& f = rest[i];
        if (f == "--" || begins(f, "--no-d")) return false;
        if (i && one_of(rest[i - 1], {"-o", "--push-option", "--receive-pack", "--exec", "--repo"})) continue;     // its value
        if (begins(f, "--")) { said = said || longname(f) == "--dry-run"; continue; }
        said = said || (begins(f, "-") && f.find('n') != ALL && f.find('o') == ALL &&
            std::all_of(f.begin() + 1, f.end(), [](char c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z'); }));
    }
    return said;
}

void swap_all(std::string& text, const std::string& from, const std::string& to) {
    for (size_t k = 0; (k = text.find(from, k)) != ALL; k += to.size()) text.replace(k, from.size(), to);
}

bool sure(std::string line, size_t steps) {            // must every step work before the last push runs? (mainpush_refuse.py: sure)
    swap_all(line, "\\\n", " ");
    std::string text;
    char quote = 0;
    for (size_t i = 0; i < line.size(); ++i) {         // what stands in quotes becomes q
        char c = line[i];
        if (quote) { if (c == '\\' && quote == '"') ++i; else if (c == quote) quote = 0; }
        else if (c == '\'' || c == '"') quote = c, text += 'q';
        else text += c;
    }
    size_t last = text.rfind("push");
    if (quote || last == ALL) return false;
    text.resize(last);
    for (const char* quiet : {"2>&1", "&>/dev/null", "2>/dev/null"}) swap_all(text, quiet, " ");
    swap_all(text, "&&", " ");
    if (text.find_first_of(";|&\n\r(){}`$!#\\") != ALL) return false;
    Argv words = py::split(text);
    return size_t(std::count_if(words.begin(), words.end(), [](const std::string& x) { return one_of(x, {"checkout", "switch", "branch", "config"}); })) >= steps;
}

using Now = std::function<std::string()>;
std::string after_slash(const std::string& s) { size_t k = s.find('/'); return k == ALL ? s : s.substr(k + 1); }

std::string settings(const Argv& w, const Now& now) {  // git config push.default x, git branch -u origin/x; else ""
    std::string verb;
    Argv rest = after_verb(w, verb), names;
    for (const std::string& a : rest) if (!begins(a, "-")) names.push_back(a);
    if (verb == "config") {
        if (!names.empty() && names[0] == "set") names.erase(names.begin());
        if (names.size() < 2) return "";
        std::string key = py::lower(names[0]);
        bool ours = key == "push.default" || (key.size() > 13 && begins(key, "branch.") && ends(key, ".merge") && key.find('\n') == ALL);
        return ours ? key + "=" + names[1] : "";
    }
    if (verb != "branch") return "";
    for (size_t i = 0; i < rest.size(); ++i) {
        std::string up = one_of(rest[i], {"-u", "--set-upstream-to"}) && i + 1 < rest.size() ? rest[i + 1]
                       : begins(rest[i], "--set-upstream-to=") ? rest[i].substr(18) : "";
        if (up.empty()) continue;
        auto other = std::find_if(names.begin(), names.end(), [&](const std::string& n) { return n != up; });
        return "branch." + py::lower(other != names.end() ? *other : now()) + ".merge=" + after_slash(up);
    }
    return "";
}

std::string stands(const Argv& w, const fs::path& where, const Now& now) {     // the branch these words step onto, else ""
    std::string verb;
    Argv rest = after_verb(w, verb), names;
    for (const std::string& a : rest) if (!begins(a, "-") || a == "-") names.push_back(a);
    auto has = [&](std::initializer_list<const char*> all) {
        return std::any_of(rest.begin(), rest.end(), [&](const std::string& a) { return one_of(a, all); });
    };
    if (verb == "branch") {
        if (names.empty() || names.size() > 2 || !has({"-m", "-M", "--move"})) return "";
        return names.size() == 1 || names[0] == now() ? names.back() : "";
    }
    if (verb != "checkout" && verb != "switch") return "";
    for (size_t i = 0; i + 1 < rest.size(); ++i) if (rest[i] == "--") return "";       // `checkout main -- a.txt` takes a file
    for (size_t i = 0; i < rest.size(); ++i) {
        if (one_of(rest[i], {"-b", "-B", "-c", "-C", "--orphan", "--create", "--force-create"}) && i + 1 < rest.size()) return rest[i + 1];
        for (const char* o : {"--orphan=", "--create=", "--force-create="}) if (begins(rest[i], o)) return rest[i].substr(std::strlen(o));
    }
    if (names.size() != 1 || has({"-p", "--patch"})) return "";                // `checkout -p main` takes pieces of files
    const std::string& name = names[0];
    if (name == "-") return py::strip(kit::git(where, "rev-parse --abbrev-ref " + kit::arg("@{-1}")));
    if (has({"-d", "--detach"})) return "HEAD";
    if (has({"-t", "--track"})) return after_slash(name);                      // checkout -t origin/main makes the local main
    std::error_code e;
    if (verb == "checkout" && fs::exists(where / fs::path(kit::fs_bytes(name)), e)) {
        Argv local = py::split(kit::git(where, "branch --format=" + kit::arg("%(refname:short)")));
        if (std::find(local.begin(), local.end(), name) == local.end()) return "";     // a file or folder put back
    }
    return target(name);
}

bool kept_elsewhere(const fs::path& at, const std::string& name) {      // hookkit.kept_elsewhere(remote=True)
    auto ours = [&](const std::string& ref) {                           // refs/remotes/<remote>/<name>
        size_t k = begins(ref, "refs/remotes/") ? ref.find('/', 13) : ALL;
        return k != ALL && k > 13 && ref.substr(k + 1) == name;
    };
    bool any = false;
    for (const std::string& ref : py::split(kit::git(at, "for-each-ref --format=" + kit::arg("%(refname)")))) {
        if (!ours(ref)) continue;
        any = true;
        Argv held = py::split(kit::git(at, "for-each-ref --contains " + kit::arg(ref) + " --format=" + kit::arg("%(refname)")));
        if (std::none_of(held.begin(), held.end(), [&](const std::string& r) { return begins(r, "refs/remotes/") && !ours(r); })) return false;
    }
    return any;
}
}  // namespace

GHM_HOOK(mainpush_refuse) {
    fs::path found_top;
    auto top = [&]() -> const fs::path& { if (found_top.empty()) found_top = kit::root(ev); return found_top; };
    auto refuse = [&](const char* why) { top(); return kit::deny(std::string("[mainpush.refuse] ") + why); };
    std::string line = kit::command(ev), cwd = ev["cwd"].text();
    if (line.find_first_not_of(" \n") == ALL) return Json();
    const auto said = kit::lines(ev);
    for (const auto& [read, slashes] : said)
        for (const Argv& words : kit::typed(read))
            if (in_script(words, cwd.empty() ? top() : fs::path(kit::fs_bytes(cwd))))
                return refuse("The script or code this runs pushes to main or master. Push a branch and open a pull request.");
    bool forced_seen = false, deleted_seen = false, unread_seen = false;
    std::map<std::string, Argv> on;                    // checkout -> the branches it may stand on: where it began, then each step
    std::map<std::string, std::string> spots;          // folder -> its checkout
    size_t steps = 0;
    std::map<std::string, Argv> told;                  // checkout -> the push settings the line made
    fs::path here = cwd.empty() ? top() : fs::path(kit::fs_bytes(cwd));        // where `cd` has taken the line
    // here / "" would end in a separator, and on Windows `-C "C:\\x\\"` keeps its closing quote from git
    auto inside = [&](const std::string& where) { return where.empty() ? here : here / fs::path(kit::fs_bytes(where)); };
    auto spot = [&](const fs::path& at) -> const std::string& {
        std::string& known = spots[at.u8string()];
        if (known.empty()) known = py::strip(kit::git(at, "rev-parse --show-toplevel"));
        if (known.empty()) known = fs::absolute(at / "x").lexically_normal().parent_path().u8string();
        return known;
    };
    auto branches = [&](const fs::path& at) {
        Argv stood = on.empty() ? Argv() : on[spot(at)];
        return stood.empty() ? Argv{py::strip(kit::git(at, "rev-parse --abbrev-ref HEAD"))} : stood;
    };
    std::vector<Argv> runs;
    for (const auto& [read, slashes] : said) for (Argv& w : kit::commands(read, slashes)) runs.push_back(std::move(w));
    for (const Argv& w : runs) {                       // through ( ), eval, bash -c, | bash...
        std::error_code e;
        if (w.size() == 2 && w[0] == "cd" && fs::is_directory(here / fs::path(kit::fs_bytes(w[1])), e)) here /= fs::path(kit::fs_bytes(w[1]));
        Push got;
        if (!pushes(w, got)) {
            GitWords g;
            if (gitwords(w, g)) {
                fs::path at = inside(g.where);
                auto now = [&] { return branches(at).back(); };
                std::string said = settings(w, now);
                if (!said.empty()) told[spot(at)].push_back(said);
                std::string step = stands(w, at, now);
                if (!step.empty()) {
                    Argv stood = branches(at);
                    stood.push_back(step);
                    on[spot(at)] = stood;
                }
                steps += size_t(!said.empty()) + size_t(!step.empty());
            }
            if (api_write(w)) return refuse("Writing refs/heads/main or master through gh api is a push to it. Push a branch and open a pull request.");
            if (alias_push(w)) return refuse("An alias that pushes to main or master is refused: using it would land there.");
            if (trunk(target(pushconfig(w))))
                return refuse("Setting a remote's push refspec to main or master is refused: the next `git push` would land there.");
            continue;
        }
        if (dry(w)) continue;
        fs::path dir = inside(got.where);
        bool held = !steps || sure(line, steps);       // else a step may have failed, and the push still runs
        Argv stood = branches(dir), set = told.empty() ? Argv() : told[spot(dir)];
        if (held) stood = Argv{stood.back()};
        auto local = [&] { return py::split(kit::git(dir, "branch --format=" + kit::arg("%(refname:short)"))); };
        Argv names;
        for (const std::string& spec : got.specs) {
            std::string s;
            if (!spelled(spec, s)) { unread_seen = true; continue; }
            std::string t = target(s);
            if (s == EVERY) { for (auto& n : local()) names.push_back(n); }
            else if (t.find('*') != ALL) { for (auto& n : local()) if (kit::fits(n, t)) names.push_back(n); }
            else if (t == "HEAD" || t == "@") names.insert(names.end(), stood.begin(), stood.end());
            else names.push_back(t);
        }
        auto bare_lands = [&](const std::string& here, Argv config) {      // git's own push.default, a -c wins
            std::string way;
            config.insert(config.end(), got.config.begin(), got.config.end());
            bool given = false;
            for (const std::string& c : config) if (begins(c, "push.default=")) way = c.substr(13), given = true;
            if (!given) way = py::lower(py::strip(kit::git(dir, "config --get push.default")));
            if (way == "matching") { for (auto& n : local()) names.push_back(n); return; }
            if (way != "upstream" && way != "tracking") { names.push_back(here); return; }
            std::string key = "branch." + py::lower(here) + ".merge=", to;
            for (const std::string& c : config) if (begins(c, key.c_str())) to = c.substr(key.size());
            to = target(to.empty() ? py::strip(kit::git(dir, "config --get " + kit::arg("branch." + here + ".merge"))) : to);
            names.push_back(to.empty() ? here : to);
        };
        if (names.empty())
            for (const std::string& b : stood) {
                bare_lands(b, set);                    // with what the line set before
                if (!held && !set.empty()) bare_lands(b, Argv());
            }
        if (!held && std::any_of(names.begin(), names.end(), trunk))
            return refuse("If a git step before this push fails, the push lands on main or master. Join them with && "
                          "or name the branch: git push -u origin <branch>.");
        if (std::any_of(names.begin(), names.end(), trunk))
            return refuse("Pushing to main or master is refused. Push a branch and open a pull request.");
        forced_seen = forced_seen || got.forced;
        deleted_seen = deleted_seen || (got.deleted && !std::all_of(names.begin(), names.end(), [&](const std::string& n) { return kept_elsewhere(dir, n); }));
    }
    if (unread_seen)
        return ask("[mainpush.refuse] This push names its branch by a $(...) or a variable the guard cannot read, "
                   "so it cannot tell whether it lands on main. Write the branch name out, or confirm.");
    if (deleted_seen)
        return ask("[mainpush.refuse] This push deletes a branch on the remote (--delete, -d or :branch). Its commits "
                   "may exist nowhere else. Confirm this is wanted.");
    if (forced_seen)
        return ask("[mainpush.refuse] A force push (or --mirror) rewrites history on the remote. Confirm this is wanted.");
    return Json();
}

// ---- guards/bigwrite/bigwrite.cap -------------------------------------------------------------------------
GHM_HOOK(bigwrite_cap) {
    const Json& ask = ev["tool_input"];              // same parts as the Python guard: (path, text written to it)
    if (!ask.is_obj()) return Json();
    std::vector<std::pair<std::string, std::string>> parts;
    if (ev["tool_name"].text() == "apply_patch") {   // Codex: only the + lines of each file of the patch
        std::string patch = ask["command"].text();
        for (size_t at = 0, end = 0; at <= patch.size(); at = end + 1) {
            end = std::min(patch.find('\n', at), patch.size());
            std::string line = patch.substr(at, end - at), head = line.substr(0, line.find_last_not_of(" \t\r\f\v") + 1);
            size_t skip = 0;
            for (const char* mark : {"*** Add File: ", "*** Update File: ", "*** Move to: "})
                if (head.rfind(mark, 0) == 0 && head.size() > std::strlen(mark)) skip = std::strlen(mark);
            if (skip) parts.push_back({head.substr(skip), ""});
            else if (!parts.empty() && line.rfind("+", 0) == 0)
                parts.back().second += (parts.back().second.empty() ? "" : "\n") + line.substr(1);
        }
    } else {
        std::string text;
        for (const char* k : {"content", "new_string", "new_source"}) if (ask[k].is_str()) text += ask[k].str;
        for (auto& e : ask["edits"].arr) if (e.is_obj() && e["new_string"].is_str()) text += e["new_string"].str;
        parts.push_back({path_of(ev).empty() ? ask["notebook_path"].text() : path_of(ev), text});
    }
    auto fault = [](const std::string& body) -> std::string {          // encode("utf-8", "replace"): a lone surrogate is one "?"
        return kit::encoded(body).size() > 1000000 ? "over 1,000,000 bytes" : body.find('\0') != std::string::npos ? "with NUL bytes" : "";
    };
    std::string body;
    for (auto& part : parts) body += part.second;
    std::string why = fault(body);
    if (why.empty()) return Json();
    fs::path top = kit::root(ev);
    body.clear();
    for (auto& part : parts) {
        fs::path path = part.first;
        bool inside = false;
        std::string rel = kit::rel_to(path.is_absolute() ? path : top / path, top, &inside);
        std::string first = rel.substr(0, rel.find('/'));
        if (!inside || (first != "scratch" && first != "data")) body += part.second;
    }
    why = fault(body);
    if (why.empty()) return Json();
    return kit::deny("[bigwrite.cap] Content " + why + " is not written into the repo's files. Put it in scratch/ or "
                     "data/ (generate it with a script, or write a pointer).");
}

// ---- what the transcript holds: for secrets.write and breaker.trip ---
namespace {
std::vector<std::string> lines_in(const std::string& text) {
    std::vector<std::string> out;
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
        out.push_back(text.substr(at, end - at));
        at = next;
    }
    return out;
}

bool row_of(const std::string& line, Json* row) {      // json.loads(line), false where it raises
    try {
        kit::Reader r(line);
        *row = r.value();
        r.ws();
        return r.i == line.size();
    } catch (...) {
        return false;
    }
}

// hookkit.py's said_by_person(transcript(ev)): every word the person typed in this session.
std::string said_by_person(const Json& ev) {
    const std::string path = ev["transcript_path"].text();
    if (path.find('\0') != std::string::npos) throw 0;
    std::error_code e;
    if (path.empty() || fs::is_directory(fs::path(path), e)) return "";
    std::ifstream f(fs::path(path), std::ios::binary);
    if (!f) return "";
    std::string text((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>()), said;
    for (const std::string& line : lines_in(text)) {
        Json row;
        if (!row_of(line, &row) || !row.is_obj()) continue;
        if (row["isMeta"].truthy() || row["isCompactSummary"].truthy() || row["isSidechain"].truthy()) continue;
        const Json none = Json::object();
        const Json &message = row["message"].is_obj() ? row["message"] : none, &body = message["content"];
        const Json& role = message["role"].truthy() ? message["role"] : row["type"];
        if (!role.is_str() || role.str != "user") continue;
        if (row["origin"].truthy() && !row["origin"].is_obj()) throw 0;
        if (row["origin"]["kind"].is_str() && row["origin"]["kind"].str == "task-notification") continue;
        std::string typed, all;
        bool result = false;
        if (body.kind == Json::Arr) {
            bool first_typed = true, first = true;
            for (const Json& b : body.arr) {
                if (!b.is_obj()) continue;
                std::string type = b["type"].is_str() ? b["type"].str : "", words = b["text"].text();
                result = result || type == "tool_result";
                all += (first ? "" : "\n") + words, first = false;
                if (type == "text") typed += (first_typed ? "" : "\n") + words, first_typed = false;
            }
        } else {
            typed = body.text();
            if (body.is_str()) all = body.str;
        }
        if (result || kit::from_person(typed).find_first_not_of(" \t\r\n\f\v") == std::string::npos) continue;
        said += (said.empty() ? "" : "\n") + kit::from_person(all);
    }
    return said;
}

}  // namespace

// ---- guards/secrets/secrets.write -------------------------------------------------------------------------
// KINDS of secrets_write.py, each as "how long is its match at t[i]" (0: none), read by hand and not with std::regex:
// that one calls itself once per repeated character (a 40,000 character token ended the program, so the write went
// through), and it has no \s, \b or (?i:) as Python has them. Text is code points.
namespace {
bool of(int32_t c, const char* kinds) {                // a class: A is A-Z, a is a-z, 0 is 0-9, the rest are themselves
    for (; *kinds; ++kinds) {
        char k = *kinds;
        if (k == 'A' ? c >= 'A' && c <= 'Z' : k == 'a' ? c >= 'a' && c <= 'z' : k == '0' ? c >= '0' && c <= '9' : c == k)
            return true;
    }
    return false;
}

size_t run(const Cps& t, size_t i, const char* kinds, size_t most = ALL) {     // how many of t[i:] are of these kinds
    size_t n = 0;
    while (n < most && i + n < t.size() && of(t[i + n], kinds)) ++n;
    return n;
}

size_t run_not(const Cps& t, size_t i, const char* stops) {                // [^\s...]: no white space, none of stops
    size_t n = 0;
    while (i + n < t.size() && !py::space(t[i + n]) && !of(t[i + n], stops)) ++n;
    return n;
}

size_t run_word(const Cps& t, size_t i) { size_t n = 0; while (wordy(t, i + n)) ++n; return n; }       // \w*

// prefix, then at least `least` of `kinds` (at most `most`): the shape of most keys
size_t key(const Cps& t, size_t i, const char* prefix, const char* kinds, size_t least, size_t most = ALL) {
    if (!lit(t, i, prefix)) return 0;
    size_t p = std::strlen(prefix), n = run(t, i + p, kinds, most);
    return n >= least ? p + n : 0;
}

size_t url_password(const Cps& t, size_t s) {          // scheme://user:pw@, unless pw is a placeholder
    if (!of(chr(t, s), "a") || (s && py::word(t[s - 1]))) return 0;                      // \b[a-z]
    size_t r = run(t, s + 1, "a0+.-", 16);
    if (r < 1 || r > 15 || !lit(t, s + 1 + r, "://")) return 0;
    size_t user = s + r + 4, at = user + run_not(t, user, "@");
    if (chr(t, user) == '[' && chr(t, at) == '@' && ((at > user + 1 && t[at - 1] == ']') || chr(t, at + 1) == ']')) return 0;    // [user:pw]@ is a form to fill in
    size_t ulen = run_not(t, user, ":/@'\""), pw = user + ulen + 1;
    if (!ulen || chr(t, user + ulen) != ':') return 0;
    size_t plen = run_not(t, pw, ":/@'\"$<{%");
    if (plen < 4 || chr(t, pw + plen) != '@') return 0;
    Cps low;                                           // the password as re.IGNORECASE compares it
    bool caps = true, xs = true, stars = true;
    for (size_t k = pw; k < pw + plen; ++k) {
        low.push_back(py::fold(t[k]));
        caps = caps && of(t[k], "A0_-");
        xs = xs && low.back() == 'x';
        stars = stars && t[k] == '*';
    }
    if (caps || xs || stars) return 0;                 // an ALL_CAPS placeholder, xxxx, ****
    if (plen == ulen && std::equal(t.begin() + user, t.begin() + user + ulen, t.begin() + pw)) return 0;
    for (const char* w : {"pass", "passd", "passwor", "password", "pwd", "secret", "changeme", "hunter2"})
        if (low.size() == std::strlen(w) && lit(low, 0, w)) return 0;
    for (size_t k = 0; k < low.size(); ++k)
        for (const char* w : {"example", "dummy", "fake", "test"}) if (lit(low, k, w)) return 0;
    return pw + plen + 1 - s;
}

size_t aws_secret(const Cps& t, size_t s) {            // (?i:aws_?secret_?(?:access_?)?key)\W{1,4}, 40 of the key's kinds
    size_t i = s;
    auto word = [&](const char* w) {                   // the word in any case
        size_t k = i;
        for (; *w; ++w, ++k) if (k >= t.size() || py::fold(t[k]) != *w) return false;
        i = k;
        return true;
    };
    auto bar = [&] { if (chr(t, i) == '_') ++i; };
    if (!word("aws")) return 0;
    bar();
    if (!word("secret")) return 0;
    bar();
    if (word("access")) bar();
    if (!word("key")) return 0;
    size_t gap = 0;
    while (gap < 4 && i + gap < t.size() && !py::word(t[i + gap])) ++gap;
    for (; gap; --gap) {
        size_t at = i + gap;
        if (run(t, at, "Aa0/+", 41) != 40) continue;
        bool example = false;                          // AWS's own documented example passes
        for (size_t k = at; k + 7 <= at + 40; ++k) example = example || lit(t, k, "EXAMPLE");
        if (!example) return at + 40 - s;
    }
    return 0;
}

using At = size_t (*)(const Cps&, size_t);
const std::pair<const char*, At> KINDS[] = {
    {"private key", [](const Cps& t, size_t i) -> size_t {            // -----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----
        if (lit(t, i, "PuTTY-User-Key-File-")) return py::digit(chr(t, i + 20)) && chr(t, i + 21) == ':' ? 22 : 0;
        if (!lit(t, i, "-----BEGIN ")) return 0;
        size_t n = run(t, i + 11, "A "), end = i + 11 + n;
        bool pem = (n >= 11 && lit(t, end - 11, "PRIVATE KEY-----")) || (n >= 17 && lit(t, end - 17, "PRIVATE KEY BLOCK-----"));
        return pem ? n + 16 : 0; }},
    {"AWS access key", [](const Cps& t, size_t i) -> size_t {         // AWS's own documented example keys pass
        bool example = run(t, i + 4, "A0", 9) == 9 && lit(t, i + 13, "EXAMPLE");
        return example ? 0 : key(t, i, "AKIA", "A0", 16, 16) + key(t, i, "ASIA", "A0", 16, 16); }},
    {"AWS secret key", aws_secret},
    {"GitHub token", [](const Cps& t, size_t i) -> size_t {
        if (lit(t, i, "gh") && of(chr(t, i + 2), "pousr") && chr(t, i + 3) == '_') {
            size_t n = run(t, i + 4, "Aa0");
            return n >= 20 ? n + 4 : 0;
        }
        if (size_t n = key(t, i, "github_pat_", "Aa0_", 20)) return n;
        if (size_t n = key(t, i, "glpat-", "Aa0_-", 20)) return n;
        return i && wordy(t, i - 1) ? 0 : key(t, i, "npm_", "Aa0", 36, 36); }},
    {"Slack token", [](const Cps& t, size_t i) -> size_t {
        if (lit(t, i, "xapp-"))
            return !(i && wordy(t, i - 1)) && py::digit(chr(t, i + 5)) && chr(t, i + 6) == '-' && run(t, i + 7, "Aa0-", 10) == 10
                ? 7 + run(t, i + 7, "Aa0-") : 0;
        if (lit(t, i, "xox") && of(chr(t, i + 3), "bprs") + (chr(t, i + 3) == 'a') && chr(t, i + 4) == '-') {
            size_t n = run(t, i + 5, "Aa0-");
            return n >= 10 ? n + 5 : 0;
        }
        if (!lit(t, i, "hooks.slack.com/services/T")) return 0;
        size_t a = run_word(t, i + 26), b = i + 26 + a;
        if (!a || !lit(t, b, "/B")) return 0;
        size_t c = run_word(t, b + 2), d = b + 2 + c;
        size_t n = c && chr(t, d) == '/' ? run_word(t, d + 1) : 0;
        return n >= 20 ? d + 1 + n - i : 0; }},
    {"Anthropic key", [](const Cps& t, size_t i) { return key(t, i, "sk-ant-", "Aa0_-", 10); }},
    {"OpenAI-style key", [](const Cps& t, size_t i) -> size_t {
        if (size_t n = key(t, i, "sk-", "Aa0", 32)) return n;
        if (i && of(t[i - 1], "Aa0")) return 0;
        return key(t, i, "sk-proj-", "Aa0_-", 20) + key(t, i, "sk-svcacct-", "Aa0_-", 20) + key(t, i, "sk-admin-", "Aa0_-", 20); }},
    {"Google API key", [](const Cps& t, size_t i) { return key(t, i, "AIza", "Aa0_-", 35, 35); }},
    {"Stripe live key", [](const Cps& t, size_t i) { return key(t, i, "sk_live_", "Aa0", 24) + key(t, i, "rk_live_", "Aa0", 24); }},
    {"JSON web token", [](const Cps& t, size_t i) -> size_t {         // header.payload.signature
        if (i && wordy(t, i - 1)) return 0;
        size_t a = key(t, i, "eyJ", "Aa0_-", 10);
        size_t b = a && chr(t, i + a) == '.' ? key(t, i + a + 1, "eyJ", "Aa0_-", 10) : 0, dot = i + a + 1 + b;
        size_t c = b && chr(t, dot) == '.' ? run(t, dot + 1, "Aa0_-") : 0;
        return c >= 16 ? dot + 1 + c - i : 0; }},
    {"password in a URL", url_password}};

bool made_up(const Cps& t, size_t from_, size_t end) {   // MADE_UP: abcdefgh|12345678|(.)\1{7}|(..)\2{5}|(...)\3{4}
    Cps low;
    for (size_t k = from_; k < end; ++k) low.push_back(py::fold(t[k]));
    for (size_t i = 0; i < low.size(); ++i) {
        if (lit(low, i, "abcdefgh") || lit(low, i, "12345678")) return true;
        for (size_t k = 1; k <= 3; ++k) {
            size_t span = k == 1 ? 8 : k == 2 ? 12 : 15, n = 0;
            while (i + n < low.size() && n < span && (n < k ? low[i + n] != '\n' : low[i + n] == low[i + n - k])) ++n;
            if (n == span) return true;
        }
    }
    return false;
}

bool stand_in(const Cps& t, size_t from_, size_t end) {  // STAND_IN: ([xX0])\1{11}
    for (size_t i = from_, n = 0; i < end; ++i) {
        n = !of(t[i], "xX") && t[i] != '0' ? 0 : n && t[i] == t[i - 1] ? n + 1 : 1;
        if (n == 12) return true;
    }
    return false;
}

int hex_digit(int32_t c) { return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1; }

std::vector<Cps> hidden(const Cps& t) {                // string pieces joined, \x escapes read, base64 and hex runs decoded
    std::vector<Cps> out;
    auto quote = [](int32_t c) { return c == '"' || c == '\'' || c == '`'; };
    Cps joined;
    bool any = false;
    for (size_t i = 0; i < t.size();) {                // JOINED: between two quotes only space, one + . or \, a \ at a
        size_t end = 0, marks = 0, letters = 0;        // line's end, then up to two letters of a string's prefix
        bool ok = quote(t[i]);
        for (size_t k = i + 1; ok && k < t.size(); ++k) {
            int32_t c = t[k];
            if (quote(c)) { end = k + 1; break; }
            if (of(c, "rbufRBUF")) ok = ++letters <= 2;
            else if (letters) ok = false;
            else if (c == '+' || c == '.' || c == '\\')
                ok = ++marks == 1 || (marks == 2 && c == '\\' && chr(t, k + 1 + (chr(t, k + 1) == '\r')) == '\n');
            else ok = py::space(c);
        }
        if (end) { any = true; i = end; }
        else joined.push_back(t[i++]);
    }
    if (any) out.push_back(joined);
    for (size_t i = 0; i < t.size(); ++i) {            // LISTED: join\(\s*[\[(]([^\])]{8,2000})[\])]
        if (!lit(t, i, "join(")) continue;
        size_t a = i + 5;
        while (a < t.size() && py::space(t[a])) ++a;
        if (chr(t, a) != '[' && chr(t, a) != '(') continue;
        size_t b = ++a;
        while (b < t.size() && b - a <= 2000 && t[b] != ']' && t[b] != ')') ++b;
        if (b >= t.size() || b - a < 8 || b - a > 2000) continue;
        Cps bare;
        for (size_t k = a; k < b; ++k) if (!quote(t[k]) && t[k] != ',' && !py::space(t[k])) bare.push_back(t[k]);
        out.push_back(bare);
        i = b;
    }
    Cps read;
    bool escapes = false;
    for (size_t i = 0; i < t.size(); ++i) {
        bool x = lit(t, i, "\\x");
        escapes = escapes || x;
        if (x && hex_digit(chr(t, i + 2)) >= 0 && hex_digit(chr(t, i + 3)) >= 0) {
            read.push_back(hex_digit(t[i + 2]) * 16 + hex_digit(t[i + 3]));
            i += 3;
        } else read.push_back(t[i]);
    }
    if (escapes) out.push_back(read);
    int runs = 0;
    for (size_t i = 0; i < t.size();) {                // RUNS, the first MOST of them
        size_t n = i && of(t[i - 1], "Aa0+/_-") ? 0 : run(t, i, "Aa0+/");
        if (n < 24 && !(i && of(t[i - 1], "Aa0+/_-"))) n = run(t, i, "Aa0_-");
        if (n < 24) { ++i; continue; }
        if (++runs > 2000) break;
        bool hexed = n % 2 == 0;
        Cps bytes;
        for (size_t k = 0; hexed && k < n; k += 2) {
            int a = hex_digit(t[i + k]), b = hex_digit(t[i + k + 1]);
            hexed = a >= 0 && b >= 0;
            bytes.push_back(a * 16 + b);
        }
        if (hexed) out.push_back(bytes);
        if (n % 4 != 1) {                              // b64decode raises on one character left over
            Cps plain;
            uint32_t held = 0;
            int bits = 0;
            for (size_t k = i; k < i + n; ++k) {
                int32_t c = t[k];
                int v = c >= 'A' && c <= 'Z' ? c - 'A' : c >= 'a' && c <= 'z' ? c - 'a' + 26 : c >= '0' && c <= '9' ? c - '0' + 52
                      : c == '+' || c == '-' ? 62 : 63;
                held = (held << 6 | uint32_t(v)) & 0xFFFFFF;
                bits += 6;
                if (bits >= 8) { bits -= 8; plain.push_back(int32_t(held >> bits & 0xFF)); }
            }
            out.push_back(plain);
        }
        i += n;
        i += run(t, i, "=", 2);
    }
    return out;
}

const char* secret_kind(const Cps& text) {
    Cps bare;                                          // a key a shell joins from quotes: AKIA"ABC"DEF
    for (int32_t c : text) if (c != '"' && c != '\'') bare.push_back(c);
    for (auto& [name, at] : KINDS)
        for (const Cps* t : std::initializer_list<const Cps*>{&text, &bare}) {
            if (t == &bare && bare.size() == text.size()) continue;
            for (size_t i = 0; i < t->size();) {       // re.finditer: the next match starts after this one
                size_t n = at(*t, i);
                if (n && !stand_in(*t, i, i + n)) return name;
                i += n ? n : 1;
            }
        }
    for (const Cps& shown : hidden(text))
        for (auto& [name, at] : KINDS) {
            if (at == url_password) continue;
            for (size_t i = 0; i < shown.size();) {
                size_t n = at(shown, i);
                if (n && !made_up(shown, i, i + n)) return name;
                i += n ? n : 1;
            }
        }
    return nullptr;
}
}  // namespace

GHM_HOOK(secrets_write) {
    const Json& given = ev["tool_input"];
    if (!given.is_obj()) return Json();
    std::vector<std::string> texts;
    for (const char* k : {"content", "new_string", "new_source", "command"})
        if (given[k].is_str()) texts.push_back(given[k].str);
    for (auto& e : given["edits"].arr) if (e.is_obj() && e["new_string"].is_str()) texts.push_back(e["new_string"].str);
    std::string lines, joined;                         // joined: a key split across MultiEdit edits
    for (size_t i = 0; i < texts.size(); ++i) { lines += (i ? "\n" : "") + texts[i]; joined += texts[i]; }
    const char* found = secret_kind(py::decode(lines));
    if (!found && texts.size() > 1) found = secret_kind(py::decode(joined));
    if (!found) return Json();
    Cps word;
    std::vector<Cps> typed;                            // each key the person typed: what is left without them decides
    for (int32_t c : py::decode(said_by_person(ev) + " ")) {
        if (!py::space(c) && !of(c, "'\"`,;<>")) { word.push_back(c); continue; }
        if (word.size() >= 12 && secret_kind(word)) typed.push_back(word);
        word.clear();
    }
    if (!typed.empty()) {
        Cps apart, close;
        for (size_t i = 0; i < texts.size(); ++i) {
            Cps rest = py::decode(texts[i]);
            for (const Cps& w : typed) {
                Cps kept;
                for (size_t k = 0; k < rest.size();) {
                    if (k + w.size() <= rest.size() && std::equal(w.begin(), w.end(), rest.begin() + k)) k += w.size();
                    else kept.push_back(rest[k++]);
                }
                rest = kept;
            }
            if (i) apart.push_back('\n');
            apart.insert(apart.end(), rest.begin(), rest.end());
            close.insert(close.end(), rest.begin(), rest.end());
        }
        if (!secret_kind(apart) && !secret_kind(close))
            return ask(std::string("This puts the ") + found + " you gave into a file or a command as it is: whoever can read that can use it. "
                       "Allow it only if you meant exactly that.");
    }
    return kit::deny(std::string("[secrets.write] This edit or command holds a secret (") + found + "). Put it in an "
                     "env var or a git-ignored file and write only the variable's name here.");
}

// ---- kits/limit/scope/scope.path --------------------------------------------------------------------------
namespace {
std::string drop_right(std::string s, const std::string& chars) {                       // str.rstrip(chars)
    while (!s.empty() && chars.find(s.back()) != std::string::npos) s.pop_back();
    return s;
}
bool there(const fs::path& top, const std::string& word) {                       // (top / word).exists()
    std::error_code e;
    if (word.empty()) return true;
    return !kit::unencodable(word) && fs::exists(top / kit::pathlib(word), e) && !e;
}
}  // namespace

GHM_HOOK(scope_path) {
    static const std::regex said(R"(^\s*scope:\s*(\S+))", std::regex::icase);
    fs::path top = kit::root(ev);
    std::string sid = ev["session_id"].text();
    Json scopes = kit::load(top, "scope-path.json");
    if (ev["hook_event_name"].str == "UserPromptSubmit") {
        std::vector<std::string> m;                          // \s and \S as Python's re reads them
        if (!py::search(said, kit::prompt(ev), &m)) return Json();
        std::string word = drop_right(m[1], "`'\"");
        word.erase(0, std::min(word.find_first_not_of("`'\""), word.size()));
        if (!there(top, word)) word = drop_right(word, ".,;");
        bool off = py::lower(word) == "off";
        if (!off && (word.empty() || !there(top, word)))
            return kit::context("UserPromptSubmit", "[scope.path] No such path here: " + word + ". Tell the owner: " +
                (scopes.has(sid) ? "edits stay limited to " + py::str_of(scopes[sid]) + "."
                                 : std::string("nothing is limited yet.")));
        scopes.erase(sid);
        if (!off) scopes.set(sid, word);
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
    std::string path = path_of(ev).empty() ? ev["tool_input"]["notebook_path"].text() : path_of(ev);
    if (path.empty()) return Json();
    fs::path top = kit::root(ev);
    long long cap = 0;                               // int(GHM_WIP or 12): where int() raises, the hook says nothing
    if (!py::to_int(kit::getenv_or("GHM_WIP", "12"), &cap)) return Json();
    std::set<std::string> now;
    std::istringstream lines(kit::git(top, "status --porcelain -uall"));
    for (std::string line; std::getline(lines, line);) {
        if (line.size() < 3) { now.insert(""); continue; }
        std::string name = line.substr(3);
        size_t arrow = name.rfind(" -> ");
        if (arrow != std::string::npos) name = name.substr(arrow + 4);
        while (!name.empty() && name.front() == '"') name.erase(0, 1);
        while (!name.empty() && name.back() == '"') name.pop_back();
        now.insert(name);
    }
    std::string sid = ev["session_id"].text();       // what was loose at the session's first edit is the owner's
    std::set<std::string> files = now;
    if (!sid.empty()) {
        Json state = kit::load(top, "wip-cap.json");
        if (state[sid].kind != Json::Arr) {          // one entry a session: two at work here must not wipe each other's pile
            Json before = Json::array(), next = Json::object();
            for (const std::string& name : now) before.arr.push_back(name);
            for (size_t i = state.obj.size() > 9 ? state.obj.size() - 9 : 0; i < state.obj.size(); ++i)
                if (state.obj[i].second.kind == Json::Arr) next.set(state.obj[i].first, state.obj[i].second);
            next.set(sid, before);
            state = next;
            kit::save(top, "wip-cap.json", state);
        }
        for (const Json& name : state[sid].arr) files.erase(name.str);
    }
    bool inside = false;
    std::string rel = kit::rel_to(fs::path(path).is_absolute() ? fs::path(path) : top / path, top, &inside);
    if (!inside || (long long)files.size() <= cap || now.count(rel)) return Json();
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
    for (const std::string& line : lines_in(text)) {
        Json rec;
        if (!row_of(line, &rec)) continue;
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

// How many tries the owner's last message asked for, when it gives a number ("run it five times"); else 0.
long long ordered(const std::string& path) {
    static const char* const counted[] = {"two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"};
    if (path.find('\0') != std::string::npos) throw Raised();
    std::error_code e;
    if (path.empty() || fs::is_directory(fs::path(path), e)) return 0;
    std::ifstream f(fs::path(path), std::ios::binary);
    if (!f) return 0;
    std::string text((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>()), last;
    for (const std::string& line : lines_in(text)) {
        Json row;
        if (!row_of(line, &row)) return 0;
        if (!row.is_obj() || !is(row["type"], "user")) continue;
        if (row["message"].truthy() && !row["message"].is_obj()) throw Raised();
        if (row["message"]["content"].is_str()) last = row["message"]["content"].str;
    }
    Cps t = py::decode(last);
    for (int32_t& c : t) c = py::fold(c);
    auto spaces = [&](size_t i) { size_t n = 0; while (i + n < t.size() && py::space(t[i + n])) ++n; return n; };
    auto unit = [&](size_t i) {                        // \s+(?:more\s+)?(?:times|tries|attempts)\b
        size_t n = spaces(i);
        if (!n) return false;
        i += n;
        if (lit(t, i, "more") && spaces(i + 4)) i += 4 + spaces(i + 4);
        for (const char* w : {"times", "tries", "attempts"})
            if (lit(t, i, w) && !(i + std::strlen(w) < t.size() && py::word(t[i + std::strlen(w)]))) return true;
        return false;
    };
    for (size_t i = 0; i < t.size(); ++i) {
        if (i && py::word(t[i - 1])) continue;
        size_t digits = run(t, i, "0", 2);
        if (digits && unit(i + digits)) return digits == 1 ? t[i] - '0' : (t[i] - '0') * 10 + t[i + 1] - '0';
        for (long long k = 0; k < 9; ++k)
            if (lit(t, i, counted[k]) && unit(i + std::strlen(counted[k]))) return k + 2;
    }
    return 0;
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
    } else if (event == "PreToolUse" && was["n"].num() >= std::max(after, ordered(ev["transcript_path"].text()))) {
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
