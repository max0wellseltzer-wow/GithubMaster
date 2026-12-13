// ghm-guard's hooks in C++: each GHM_HOOK(name) does what loadout/.../<name>.py does; that file is the rule
// and its docstring the documentation. parity.py runs both on the same events. Written by hand.

#include "hookkit.hpp"

#include <cctype>
#include <chrono>
#include <cmath>
#include <cstring>
#include <sstream>

using kit::Json;

namespace {

const std::string& path_of(const Json& ev) { return ev["tool_input"]["file_path"].str; }

bool word_char(char c, const char* extra) {
    return std::isalnum(static_cast<unsigned char>(c)) || c == '_' || std::strchr(extra, c);
}

}  // namespace

// ---- guards/mainpush/mainpush.refuse ----------------------------------------------------------------------
GHM_HOOK(mainpush_refuse) {
    fs::path top;
    bool found_top = false;
    for (const std::string& part : kit::parts(kit::command(ev))) {
        std::vector<std::string> w;
        // hookkit.py _tokens: an unclosed quote or a trailing backslash is closed, so `git push origin 'main` names main
        std::string cut = part;
        while (!cut.empty() && cut.back() == '\\') cut.pop_back();
        bool split = false;
        for (const std::string& attempt : {part, cut, part + "\"", part + "'", cut + "\"", cut + "'"})
            if ((split = kit::shsplit(attempt, w))) break;
        if (!split) {                                    // _tokens' last resort: text.split()
            w.clear();
            std::istringstream words(part);
            for (std::string word; words >> word;) w.push_back(word);
        }
        if (w.empty() || w[0] != "git") continue;
        size_t i = 1;
        std::string where;
        while (i < w.size() && !w[i].empty() && w[i][0] == '-') {
            if (w[i] == "-C" && i + 1 < w.size()) where = w[i + 1];
            bool takes = w[i] == "-C" || w[i] == "-c" || w[i] == "--git-dir" || w[i] == "--work-tree";
            i += takes ? 2 : 1;
        }
        if (i >= w.size() || w[i] != "push") continue;
        std::vector<std::string> pushed;
        for (size_t j = i + 1; j < w.size(); ++j) if (w[j].empty() || w[j][0] != '-') pushed.push_back(w[j]);
        if (!found_top) { top = kit::root(ev); found_top = true; }
        fs::path dir = where.empty() ? top : top / where;
        auto branch = [&] { return kit::strip(kit::git(dir, "rev-parse --abbrev-ref HEAD")); };
        std::vector<std::string> names;
        for (size_t j = 1; j < pushed.size(); ++j) {
            std::string t = pushed[j];
            t.erase(0, t.find_first_not_of('+'));
            size_t colon = t.rfind(':');
            if (colon != std::string::npos) t = t.substr(colon + 1);
            if (t.rfind("refs/heads/", 0) == 0) t = t.substr(11);
            names.push_back(t == "HEAD" ? branch() : t);
        }
        if (names.empty()) names.push_back(branch());
        for (auto& n : names)
            if (n == "main" || n == "master")
                return kit::deny("[mainpush.refuse] Pushing to main or master is refused. Push a branch and open a pull request.");
    }
    return Json();
}

// ---- guards/envdump/envdump.refuse ------------------------------------------------------------------------
GHM_HOOK(envdump_refuse) {
    static const std::regex secret("TOKEN|KEY|SECRET|PASS", std::regex::icase);
    static const std::regex dotenv(R"((^|/)\.env(\.(?!example$|sample$|template$)[\w.-]+)?$)");
    static const std::regex variable(R"(\$\{?(\w+))");
    for (std::string part : kit::parts(kit::command(ev))) {
        part = kit::strip(part);
        std::vector<std::string> w;
        if (!kit::shsplit(part, w) || w.empty()) continue;
        const std::string& head = w[0];
        std::string found;
        std::vector<std::string> flags, names;
        for (size_t i = 1; i < w.size(); ++i) (!w[i].empty() && w[i][0] == '-' ? flags : names).push_back(w[i]);
        auto any_secret = [&] { for (auto& n : names) if (std::regex_search(n, secret)) return true; return false; };
        bool p_flag = std::find(flags.begin(), flags.end(), "-p") != flags.end();
        if (head == "env" && names.empty()) found = "the whole environment";
        else if (head == "printenv" && (names.empty() || any_secret())) found = "the environment";
        else if ((head == "set" && w.size() == 1) || (head == "export" && p_flag)) found = "the shell's variables";
        else if ((head == "cat" || head == "less" || head == "more" || head == "head" || head == "tail") &&
                 std::any_of(names.begin(), names.end(), [&](auto& n) { return std::regex_search(n, dotenv); }))
            found = "a .env file";
        else if (head == "echo" || head == "printf") {
            for (std::sregex_iterator m(part.begin(), part.end(), variable), end; m != end; ++m)
                if (std::regex_search((*m)[1].str(), secret)) { found = "a secret variable"; break; }
        }
        if (!found.empty())
            return kit::deny("[envdump.refuse] That would print " + found + " into the transcript. Test whether a variable "
                             "is set without showing it (`[ -n \"$NAME\" ] && echo set`), or name one harmless variable.");
    }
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
    std::string why = body.size() > 1000000 ? "over 1,000,000 bytes"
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
namespace {
// secrets_write.py KINDS, in the same order. Only whether a kind is present matters, so Python's {n,} is {n} here:
// same answer, and std::regex (which recurses once per character matched) never walks a 1 MB token and overflows.
// [A-Z ]* between BEGIN and PRIVATE is capped at 64 for the same reason (real key headers are under 20).
const std::vector<std::pair<const char*, std::regex>>& secret_kinds() {
    static const std::vector<std::pair<const char*, std::regex>> kinds = {
        {"private key", std::regex("-----BEGIN [A-Z ]{0,64}PRIVATE KEY-----")},
        {"AWS access key", std::regex("AKIA(?![0-9A-Z]{9}EXAMPLE)[0-9A-Z]{16}")},
        {"GitHub token", std::regex("(?:ghp_|gho_)[A-Za-z0-9]{20}|github_pat_[A-Za-z0-9_]{20}")},
        {"Slack token", std::regex("xox[baprs]-[A-Za-z0-9-]{10}")},
        {"Anthropic key", std::regex("sk-ant-[A-Za-z0-9_-]{10}")},
        {"OpenAI-style key", std::regex("sk-[A-Za-z0-9]{32}")},
        {"Google API key", std::regex("AIza[0-9A-Za-z_-]{35}")},
        {"Stripe live key", std::regex("(?:sk|rk)_live_[0-9A-Za-z]{24}")}};
    return kinds;
}

// secrets_write.py's last kind, "password in a URL", read by hand in one pass instead of a regex: as a regex it
// rescans to the next @ from every :// (1 MB of `http://a:` ran past 30 s on macOS, and hangs Python too), and
// libc++ refuses its \1 inside a lookahead. Same rules as the Python pattern:
//   \b[a-z][a-z0-9+.-]{1,15}://USER:PW@  with USER = [^\s:/@'"]+ and PW = [^\s:/@'"$<{%]{4,}, unless PW is USER,
//   PW is ALL_CAPS ([A-Z0-9_-]+), PW is pass/password/secret/changeme/hunter2 (any case), x+ or *+, or PW holds
//   example/dummy/fake/test (any case).
bool url_password(const std::string& t) {
    auto space = [](char c) { return c == ' ' || c == '\t' || c == '\n' || c == '\r' || c == '\f' || c == '\v'; };
    auto word = [](char c) { return std::isalnum(static_cast<unsigned char>(c)) || c == '_'; };
    auto lower = [](std::string s) { for (char& c : s) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c))); return s; };
    for (size_t at = t.find("://"); at != std::string::npos; at = t.find("://", at + 1)) {
        bool scheme = false;                             // a start 2..16 back: [a-z] after a non-word, then [a-z0-9+.-]
        for (size_t len = 2; len <= 16 && len <= at && !scheme; ++len) {
            size_t s = at - len;
            bool body = true;
            for (size_t k = s + 1; k < at && body; ++k)
                body = std::islower(static_cast<unsigned char>(t[k])) || std::isdigit(static_cast<unsigned char>(t[k])) ||
                       t[k] == '+' || t[k] == '.' || t[k] == '-';
            if (!body) break;                            // a longer start would hold the same bad char
            scheme = t[s] >= 'a' && t[s] <= 'z' && (s == 0 || !word(t[s - 1]));
        }
        if (!scheme) continue;
        size_t u = at + 3, colon = u;
        while (colon < t.size() && !space(t[colon]) && std::string(":/@'\"").find(t[colon]) == std::string::npos) ++colon;
        if (colon == u || colon >= t.size() || t[colon] != ':') continue;
        size_t p = colon + 1, end = p;
        while (end < t.size() && !space(t[end]) && std::string(":/@'\"$<{%").find(t[end]) == std::string::npos) ++end;
        if (end - p < 4 || end >= t.size() || t[end] != '@') continue;
        std::string user = t.substr(u, colon - u), pw = t.substr(p, end - p), low = lower(pw);
        if (pw == user) continue;
        if (pw.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-") == std::string::npos) continue;
        if (low == "pass" || low == "password" || low == "secret" || low == "changeme" || low == "hunter2") continue;
        if (low.find_first_not_of('x') == std::string::npos || pw.find_first_not_of('*') == std::string::npos) continue;
        if (low.find("example") != std::string::npos || low.find("dummy") != std::string::npos ||
            low.find("fake") != std::string::npos || low.find("test") != std::string::npos) continue;
        return true;
    }
    return false;
}

// std::regex recurses per character, so a long text is searched in 4 KB windows that overlap by at least 256 bytes
// (every regex kind's witness is under 100) and start after a space where one is near.
bool found_in(const std::string& text, const std::regex& pattern) {
    const size_t window = 4096, overlap = 512;
    if (text.size() <= window) return std::regex_search(text, pattern);
    for (size_t start = 0; start < text.size();) {
        if (std::regex_search(text.substr(start, window), pattern)) return true;
        if (start + window >= text.size()) break;
        size_t next = start + window - overlap;
        size_t space = text.find_first_of(" \t\r\n", next);
        start = space != std::string::npos && space < next + 256 ? space + 1 : next;   // keeps >= 256 bytes of overlap
    }
    return false;
}

std::string secret_kind(const std::string& text) {
    std::string bare;
    for (char c : text) if (c != '"' && c != '\'') bare += c;
    // Every match of a kind holds one of its fixed words, so the regex runs only where one is in the text at all:
    // plain or junk text of 1 MB costs a few find() scans, not 250 regex windows per kind.
    static const std::vector<std::vector<std::string>> words = {
        {"-----BEGIN "}, {"AKIA"}, {"ghp_", "gho_", "github_pat_"}, {"xox"}, {"sk-ant-"}, {"sk-"}, {"AIza"}, {"_live_"}};
    const auto& kinds = secret_kinds();
    for (size_t k = 0; k < kinds.size(); ++k) {
        auto holds = [&](const std::string& s) {
            for (auto& w : words[k]) if (s.find(w) != std::string::npos) return true;
            return false;
        };
        if ((holds(text) && found_in(text, kinds[k].second)) || (holds(bare) && found_in(bare, kinds[k].second)))
            return kinds[k].first;
    }
    return url_password(text) || url_password(bare) ? "password in a URL" : "";
}
}  // namespace

GHM_HOOK(secrets_write) {
    const Json& ask = ev["tool_input"];
    if (!ask.is_obj()) return Json();
    std::vector<std::string> texts;
    for (const char* k : {"content", "new_string", "new_source", "command"}) if (ask[k].is_str()) texts.push_back(ask[k].str);
    for (auto& e : ask["edits"].arr) if (e.is_obj() && e["new_string"].is_str()) texts.push_back(e["new_string"].str);
    std::string lines, joined;
    for (size_t i = 0; i < texts.size(); ++i) { lines += (i ? "\n" : "") + texts[i]; joined += texts[i]; }
    std::string found = secret_kind(lines);
    if (found.empty()) found = secret_kind(joined);
    if (found.empty()) return Json();
    return kit::deny("[secrets.write] This edit or command holds a secret (" + found + "). Put it in an env var or a "
                     "git-ignored file and write only the variable's name here.");
}

// ---- kits/limit/dry/dry.switch ----------------------------------------------------------------------------
namespace {
bool writes(const std::string& command) {
    static const std::regex quiet(R"(\d*>&\d+|&?\d*>>?\s*/dev/null)");
    static const std::regex rest(R"(\bgit\s+(?:-C\s+\S+\s+)?(?:commit|push|add|reset|checkout)\b)"
                                 R"(|\bsed\s+(?:-\w+\s+)*-i|\b(?:pip3?|npm)\s+install\b|>)");
    std::string text = std::regex_replace(command, quiet, "");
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
        std::smatch m;
        std::string text = kit::prompt(ev);
        if (!std::regex_search(text, m, said)) return Json();
        scopes.erase(sid);
        if (m[1].str() != "off") scopes.set(sid, m[1].str());
        kit::save(top, "scope-path.json", scopes);
        return kit::context("UserPromptSubmit", "[scope.path] " + (scopes.has(sid)
            ? "Edits are limited to " + scopes[sid].str + ". `scope: off` lifts it."
            : std::string("Scope lifted: edits are not limited.")));
    }
    std::string scope = scopes[sid].text(), path = path_of(ev);
    if (scope.empty() || path.empty()) return Json();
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
    long cap = std::atol(kit::getenv_or("GHM_WIP", "12").c_str());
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
    if (!inside || long(files.size()) <= cap || std::find(files.begin(), files.end(), rel) != files.end()) return Json();
    return kit::deny("[wip.cap] " + std::to_string(files.size()) + " files are uncommitted: commit a savepoint before "
                     "touching another file.");
}

// ---- kits/remember/tombstone/tombstone.names --------------------------------------------------------------
GHM_HOOK(tombstone_names) {
    fs::path target = ev["tool_input"]["file_path"].text(), top = kit::root(ev);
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
    fs::path top = kit::root(ev), path = given;
    std::error_code e;
    if (!fs::is_regular_file(path, e) || fs::file_size(path, e) >= 2u * 1024 * 1024) return Json();
    Json data = kit::load(top, "undo-edit.json");
    long long n = data.has("next") ? (long long)data["next"].num() : 1;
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
    fs::path file = ask["file_path"].text(), state = kit::temp_dir() / "ghm-loop-cycle" / kit::session_file(ev);
    Json files;
    try { files = kit::parse(kit::read_file(state)); } catch (...) {}
    if (!files.is_obj()) files = Json::object();
    bool ok = false;
    std::string raw = kit::read_file(file, &ok), text;           // read_text(): \r\n and a lone \r read as \n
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
GHM_HOOK(breaker_trip) {
    static const std::regex digits("0x[0-9a-f]+|[0-9]+");
    const std::string &event = ev["hook_event_name"].str, &tool = ev["tool_name"].str;
    fs::path state = kit::temp_dir() / "ghm-breaker" / kit::session_file(ev);
    std::error_code e;
    if (event == "PostToolUse" && (tool == "Edit" || tool == "Write" || tool == "MultiEdit" || tool == "NotebookEdit")) {
        fs::remove(state, e);
        return Json();
    }
    std::string command = kit::join(kit::words(ev["tool_input"]["command"].text()));
    if ((tool != "Bash" && tool != "PowerShell") || command.empty()) return Json();
    std::string limit = kit::getenv_or("GHM_BREAKER_AFTER", "");
    long after = !limit.empty() && std::all_of(limit.begin(), limit.end(), ::isdigit) && std::atol(limit.c_str())
                 ? std::atol(limit.c_str()) : 3;
    Json fails;
    try { fails = kit::parse(kit::read_file(state)); } catch (...) {}
    if (!fails.is_obj()) fails = Json::object();
    std::string key = ev["agent_id"].text() + "|" + command;
    Json was = fails[key].is_obj() ? fails[key] : Json::object(), answer;
    if (event == "PostToolUseFailure" && !ev["is_interrupt"].truthy()) {
        std::string error = ev["error"].text();
        std::transform(error.begin(), error.end(), error.begin(), [](unsigned char c) { return char(std::tolower(c)); });
        error = kit::sha256(std::regex_replace(error, digits, "#")).substr(0, 16);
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
    std::string sign = kit::sha1(command).substr(0, 12);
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
    std::string folder = kit::strip(kit::git(repo, "rev-parse --absolute-git-dir"));   // first git call: GIT_* dropped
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
    std::string label = kit::cut_chars(kit::join(kit::words(std::string(when) + " " + ev["prompt"].text())), 100);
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
