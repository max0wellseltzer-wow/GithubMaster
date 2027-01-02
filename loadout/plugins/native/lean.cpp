// ghm-lean's hooks in C++: each GHM_HOOK(name) does what loadout/kits/.../<name>.py does; that file is the rule
// and parity.py (cases_lean.py) proves the two agree. Written by hand; see README.md.
//
// Ported first: the hooks that run on every tool call, where Python's ~40 ms start is paid most often.
//   watch_silence  PostToolUse, every tool: a session silent to the owner for 5 minutes is told to say one line.
//   trim_predict   PostToolUse on Bash: a command that ends `# expect: X` and prints X gets one line, not its output.
//   sweep_pycache  PostToolUse on Bash: after a command that ran Python, its __pycache__ folders (only .pyc) go.

#include "hookkit.hpp"

#include <chrono>
#include <cmath>
#include <cstring>
#include <ctime>
#include <fstream>
#include <iostream>
#include <set>

using kit::Json;

namespace {

[[noreturn]] void raise() { throw std::runtime_error("the Python hook raises here"); }   // run() swallows it

double now() {                                                    // time.time()
    return std::chrono::duration<double>(std::chrono::system_clock::now().time_since_epoch()).count();
}

bool digits(const std::string& s, size_t at, size_t n) {
    if (at + n > s.size()) return false;
    for (size_t k = at; k < at + n; ++k) if (s[k] < '0' || s[k] > '9') return false;
    return true;
}

int num(const std::string& s, size_t at, size_t n) { return std::stoi(s.substr(at, n)); }

long long days_from_civil(long long y, unsigned m, unsigned d) {  // days since 1970-01-01 (Howard Hinnant)
    y -= m <= 2;
    const long long era = (y >= 0 ? y : y - 399) / 400;
    const unsigned yoe = static_cast<unsigned>(y - era * 400);
    const unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
    const unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    return era * 146097 + static_cast<long long>(doe) - 719468;
}

// datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp(), or 0.0 where Python raises. The forms a
// transcript and the Python selftest write: YYYY-MM-DD, then T (or any one ASCII character) and HH[:MM[:SS[.f+]]],
// then +HH:MM / -HH:MM (or +HHMM). No offset: local time, as Python reads a naive datetime.
double stamp(std::string t) {
    for (size_t at; (at = t.find('Z')) != std::string::npos;) t.replace(at, 1, "+00:00");
    if (t.size() < 10 || !digits(t, 0, 4) || t[4] != '-' || !digits(t, 5, 2) || t[7] != '-' || !digits(t, 8, 2))
        return 0.0;
    int y = num(t, 0, 4), mo = num(t, 5, 2), d = num(t, 8, 2), h = 0, mi = 0, s = 0;
    double frac = 0;
    static const int month_days[] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
    bool leap = (y % 4 == 0 && y % 100 != 0) || y % 400 == 0;
    if (y < 1 || mo < 1 || mo > 12 || d < 1 || d > month_days[mo - 1] + (mo == 2 && leap)) return 0.0;
    size_t at = 10;
    if (at < t.size()) {
        if ((static_cast<unsigned char>(t[at]) & 0x80) || !digits(t, at + 1, 2)) return 0.0;
        h = num(t, at + 1, 2);
        at += 3;
        if (at < t.size() && t[at] == ':') {
            if (!digits(t, at + 1, 2)) return 0.0;
            mi = num(t, at + 1, 2);
            at += 3;
            if (at < t.size() && t[at] == ':') {
                if (!digits(t, at + 1, 2)) return 0.0;
                s = num(t, at + 1, 2);
                at += 3;
                if (at < t.size() && (t[at] == '.' || t[at] == ',')) {
                    size_t n = 0;
                    while (digits(t, at + 1 + n, 1)) ++n;
                    if (n == 0) return 0.0;
                    std::string f = t.substr(at + 1, std::min<size_t>(n, 6));
                    while (f.size() < 6) f += '0';
                    frac = std::stoi(f) / 1e6;
                    at += 1 + n;
                }
            }
        }
        if (h > 23 || mi > 59 || s > 59) return 0.0;
    }
    bool aware = false;
    long off = 0;
    if (at < t.size()) {
        char sign = t[at];
        if ((sign != '+' && sign != '-') || !digits(t, at + 1, 2)) return 0.0;
        int oh = num(t, at + 1, 2), om = 0;
        size_t end = at + 3;
        if (end < t.size() && t[end] == ':' && digits(t, end + 1, 2)) { om = num(t, end + 1, 2); end += 3; }
        else if (digits(t, end, 2)) { om = num(t, end, 2); end += 2; }
        if (end != t.size() || oh > 23 || om > 59) return 0.0;
        aware = true;
        off = (sign == '-' ? -1 : 1) * (oh * 3600L + om * 60L);
    }
    double when;
    if (aware) {
        when = double(days_from_civil(y, unsigned(mo), unsigned(d)) * 86400LL + h * 3600LL + mi * 60LL + s) - off;
    } else {
        std::tm tm{};
        tm.tm_year = y - 1900; tm.tm_mon = mo - 1; tm.tm_mday = d; tm.tm_hour = h; tm.tm_min = mi; tm.tm_sec = s;
        tm.tm_isdst = -1;
        when = double(std::mktime(&tm));
    }
    return when + frac;
}

// bytes.decode("utf-8", "replace").splitlines(): every line break str.splitlines() knows, read as UTF-8 bytes
std::vector<std::string> splitlines(const std::string& b) {
    std::vector<std::string> out;
    std::string cur;
    for (size_t k = 0; k < b.size(); ++k) {
        unsigned char c = static_cast<unsigned char>(b[k]);
        size_t skip = 0;
        if (c == '\r') skip = (k + 1 < b.size() && b[k + 1] == '\n') ? 2 : 1;
        else if (c == '\n' || c == '\v' || c == '\f' || c == 0x1c || c == 0x1d || c == 0x1e) skip = 1;
        else if (c == 0xC2 && k + 1 < b.size() && static_cast<unsigned char>(b[k + 1]) == 0x85) skip = 2;
        else if (c == 0xE2 && k + 2 < b.size() && static_cast<unsigned char>(b[k + 1]) == 0x80 &&
                 (static_cast<unsigned char>(b[k + 2]) == 0xA8 || static_cast<unsigned char>(b[k + 2]) == 0xA9)) skip = 3;
        if (skip) { out.push_back(cur); cur.clear(); k += skip - 1; }
        else cur += b[k];
    }
    if (!cur.empty()) out.push_back(cur);
    return out;
}

bool said_text(const Json& v) {                                   // str(v or "").strip() is not empty
    if (!v.truthy()) return false;
    if (v.kind == Json::Str) return !py::strip(v.str).empty();
    return true;                                                  // str(1), str([..]) and the like: never blank
}

double py_float(const Json& v) {                                  // float(value)
    if (v.kind == Json::Bool) return v.b ? 1 : 0;
    if (v.kind == Json::Num) return v.num();
    if (v.kind == Json::Str) {
        std::string s = py::strip(v.str);
        if (s.empty() || s.find('_') != std::string::npos) raise();
        size_t used = 0;
        double x = 0;
        try { x = std::stod(s, &used); } catch (...) { raise(); }
        if (used != s.size()) raise();
        return x;
    }
    raise();
}

std::string py_str(const Json& v) { return py::str_of(v); }       // str(value): None, True, 1e400 is inf, {'a': 1}

}  // namespace

// ---- kits/watch/watch/watch.silence --------------------------------------------------------------------------
GHM_HOOK(watch_silence) {
    if (!args.empty() && args[0] == "--selftest") return Json();
    std::string path = kit::pathlib(py_str(ev["transcript_path"]));   // Path(str(...)): "a.jsonl/" is a.jsonl
#ifdef _WIN32
    while (path.size() > 1 && (path.back() == '/' || path.back() == '\\') && path[path.size() - 2] != ':') path.pop_back();
#endif
    std::error_code err;
    if (!fs::is_regular_file(path, err)) return Json();
    std::ifstream f(path, std::ios::binary);
    if (!f) return Json();
    f.seekg(0, std::ios::end);
    std::streamoff size = f.tellg();
    f.seekg(std::max<std::streamoff>(0, size - 512 * 1024));
    std::string tail((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
    std::vector<std::string> lines = splitlines(tail);
    double spoken = 0;
    for (auto it = lines.rbegin(); it != lines.rend(); ++it) {
        Json entry;
        try { entry = kit::parse(*it); } catch (...) { continue; }
        if (!entry.is_obj()) {                                     // msg = {}; then entry.get(...) raises
            raise();
        }
        Json msg = entry["message"].truthy() ? entry["message"] : Json::object();
        if (!msg.is_obj()) raise();
        const Json& content = msg["content"];
        bool spoke = false;
        if (msg["role"].kind == Json::Str && msg["role"].str == "assistant" && content.kind == Json::Arr)
            for (auto& p : content.arr)
                if (p.is_obj() && p["type"].kind == Json::Str && p["type"].str == "text" && said_text(p["text"])) {
                    spoke = true;
                    break;
                }
        if (!spoke) spoke = msg["role"].kind == Json::Str && msg["role"].str == "user" && content.kind == Json::Str &&
                            !entry["isMeta"].truthy() && !entry["isCompactSummary"].truthy();   // a summary: nobody spoke
        if (!spoke) {
            Json att = entry["attachment"].truthy() ? entry["attachment"] : Json::object();
            if (!att.is_obj()) raise();
            spoke = att["type"].kind == Json::Str && att["type"].str == "queued_command";
        }
        if (spoke && entry["timestamp"].kind == Json::Str) {
            double when = stamp(entry["timestamp"].str);
            if (when != 0.0) { spoken = when; break; }
        }
    }
    if (spoken == 0.0) return Json();
    std::string minutes = kit::getenv_or("GHM_SILENCE_MINUTES", "");
    double limit = 60 * (minutes.empty() ? 5.0 : py_float(Json(minutes)));
    double t = now();
    fs::path top = kit::root(ev);
    Json state = kit::load(top, "watch-silence.json");
    if (!state.is_obj()) raise();
    std::string key = py_str(ev["session_id"]);
    double nudged = state.has(key) ? py_float(state[key]) : 0.0;
    if (t - std::max(spoken, nudged) < limit) return Json();
    state.set(key, Json(t));
    Json kept = Json::object();
    size_t n = state.obj.size();
    for (size_t k = n > 20 ? n - 20 : 0; k < n; ++k) kept.obj.push_back(state.obj[k]);
    kit::save(top, "watch-silence.json", kept);
    long long mins = static_cast<long long>(std::floor((t - spoken) / 60));
    return kit::context("PostToolUse", "[watch.silence] Nothing said to the owner for " + std::to_string(mins) +
                                           " minutes. Before the next tool: one plain line on what you are doing and "
                                           "what is left, then go on.");
}

// ---- kits/shrink/trim/trim.predict ---------------------------------------------------------------------------
namespace {

const char* const PREDICT_RULE =
    "[trim.predict: when you know what a command should print, end it with `# expect: <text>` (several: `;;` between "
    "them). If it exits 0 and prints them all with no error, you get one line, not the output; a miss comes whole.]";

bool py_text(const Json& v, std::string& out) {                   // str(v or ""); false for a list or dict
    if (!v.truthy()) { out.clear(); return true; }
    if (v.kind == Json::Str || v.kind == Json::Num) { out = v.str; return true; }
    if (v.kind == Json::Bool) { out = "True"; return true; }
    return false;
}

std::string rstrip(const std::string& s) {                        // str.rstrip()
    py::Cps c = py::decode(s);
    while (!c.empty() && py::space(c.back())) c.pop_back();
    return py::encode(c);
}

// MARK = r"#\s*expect:\s*(.+?)\s*$" (re.S), searched in one line: the text after the first "# expect:", or false
bool expected(const std::string& line, std::string& got) {
    py::Cps c = py::decode(line);
    static const std::string word = "expect:";
    for (size_t i = 0; i < c.size(); ++i) {
        if (c[i] != '#') continue;
        size_t j = i + 1;
        while (j < c.size() && py::space(c[j])) ++j;
        size_t k = 0;
        while (k < word.size() && j + k < c.size() && c[j + k] == word[k]) ++k;
        if (k < word.size()) continue;
        j += k;
        while (j < c.size() && py::space(c[j])) ++j;
        if (j == c.size()) return false;                           // only whitespace after it: no piece either way
        size_t end = c.size();
        while (end > j + 1 && py::space(c[end - 1])) --end;
        got = py::encode(py::Cps(c.begin() + long(j), c.begin() + long(end)));
        return true;
    }
    return false;
}

// FAILS = r"\b(error|errors|fail|failed|failure|failures|traceback|exception|fatal|panic)\b", re.I
bool names_failure(const std::string& line) {
    static const char* const words[] = {"error", "errors", "fail", "failed", "failure", "failures", "traceback",
                                        "exception", "fatal", "panic"};
    py::Cps c = py::decode(line);
    for (size_t i = 0; i < c.size(); ++i) {
        if (i > 0 && py::word(c[i - 1])) continue;
        for (const char* w : words) {
            size_t n = std::strlen(w), k = 0;
            while (k < n && i + k < c.size() && py::fold(c[i + k]) == py::fold(w[k])) ++k;
            if (k == n && (i + n == c.size() || !py::word(c[i + n]))) return true;
        }
    }
    return false;
}

std::string trim_quotes(const std::string& s) {                   // str.strip("`'\"")
    size_t a = 0, b = s.size();
    auto q = [](char ch) { return ch == '`' || ch == '\'' || ch == '"'; };
    while (a < b && q(s[a])) ++a;
    while (b > a && q(s[b - 1])) --b;
    return s.substr(a, b - a);
}

// says(): 1 the line holds the piece as whole words and numbers, 0 it does and turns it round, -1 it does not hold it
int says(const std::string& line_text, const std::string& piece_text) {
    static const char* const turns[] = {"0", "no", "not", "never", "without", "zero", "cannot", "can't", "isn't",
                                        "wasn't", "aren't", "weren't", "didn't"};
    static const char* const empty[] = {"0", "no", "false", "none", "null", "never"};
    const py::Cps line = py::decode(line_text), piece = py::decode(piece_text);
    auto digit = [](int32_t c) { return c >= '0' && c <= '9'; };
    auto dot = [](int32_t c) { return c == '.' || c == ','; };
    int met = -1;
    for (size_t at = 0; at + piece.size() <= line.size(); ++at) {
        if (!std::equal(piece.begin(), piece.end(), line.begin() + long(at))) continue;
        size_t end = at + piece.size();
        if ((at > 0 && py::word(line[at - 1]) && py::word(piece[0])) ||
            (end < line.size() && py::word(line[end]) && py::word(piece.back())) ||
            (digit(piece[0]) && at > 1 && dot(line[at - 1]) && digit(line[at - 2])) ||
            (digit(piece.back()) && end + 1 < line.size() && dot(line[end]) && digit(line[end + 1])))
            continue;
        size_t from = at;                                          // the clause before it, back to a mark
        while (from > 0 && !(line[from - 1] < 128 && std::strchr(",;:.|(", int(line[from - 1])) && line[from - 1] != 0)) --from;
        std::vector<std::string> before = py::split(py::encode(py::Cps(line.begin() + long(from), line.begin() + long(at))));
        for (size_t k = before.size() > 3 ? before.size() - 3 : 0; k < before.size(); ++k)
            for (const char* w : turns) if (before[k] == w) return 0;
        size_t next = end;
        while (next < line.size() && (line[next] == '"' || line[next] == '\'' || line[next] == ' ')) ++next;
        if (next < line.size() && (line[next] == ':' || line[next] == '=')) {
            std::vector<std::string> after = py::split(py::encode(py::Cps(line.begin() + long(next) + 1, line.end())));
            std::string value = after.empty() ? "" : after[0];
            auto mark = [](char c) { return c != 0 && std::strchr("\"',;.}", c) != nullptr; };
            while (!value.empty() && mark(value.back())) value.pop_back();
            while (!value.empty() && mark(value.front())) value.erase(0, 1);
            for (const char* w : empty) if (value == w) return 0;
        }
        met = 1;
    }
    return met;
}

}  // namespace

GHM_HOOK(trim_predict) {
    if (!args.empty() && args[0] == "--selftest") return Json();
    const Json& event = ev["hook_event_name"];
    if (event.kind == Json::Str && event.str == "SessionStart") {
        std::cout << PREDICT_RULE << "\n";
        return Json();
    }
    const Json& out = ev["tool_response"];
    Json input = ev["tool_input"].truthy() ? ev["tool_input"] : Json::object();
    if (!input.is_obj()) return Json();                            // .get on a str: Python raises
    std::string command;
    if (!py_text(input["command"], command)) return Json();
    const Json& tool = ev["tool_name"];
    if (!(event.kind == Json::Str && event.str == "PostToolUse") || tool.kind != Json::Str ||
        (tool.str != "Bash" && tool.str != "PowerShell") || !out.is_obj() || out["stdout"].kind != Json::Str ||
        out["interrupted"].truthy() || out["isImage"].truthy())
        return Json();
    std::string last;
    if (!py::strip(command).empty()) last = splitlines(command).back();
    std::string found;
    if (!expected(last, found) || py::encode([&] {
            py::Cps c = py::decode(rstrip(command)), tail = py::decode("# all");
            return c.size() >= tail.size() ? py::Cps(c.end() - long(tail.size()), c.end()) : py::Cps();
        }()) == "# all")
        return Json();
    std::vector<std::string> pieces;
    for (size_t at = 0;;) {
        size_t next = found.find(";;", at);
        std::string piece = found.substr(at, next == std::string::npos ? std::string::npos : next - at);
        std::string bare = py::lower(trim_quotes(py::strip(piece)));
        if (!bare.empty()) pieces.push_back(bare);
        if (next == std::string::npos) break;
        at = next + 2;
    }
    std::string err;
    if (!py_text(out["stderr"], err)) return Json();
    std::string text = out["stdout"].str + "\n" + err;
    size_t size = kit::encoded(text).size();                       // encode("utf-8", "replace"): a lone surrogate is one "?"
    if (pieces.empty() || size < 300) return Json();
    std::vector<std::string> lines = splitlines(text), met;
    for (auto& p : pieces) {
        bool turned = false, held = false;
        std::string last_said;                                     // the last line that says it: a tally stands at the end
        for (auto& line : lines) {
            int said = says(py::lower(line), p);
            if (said == 0) turned = true;
            if (said == 1) { held = true; last_said = kit::cut_chars(py::strip(line), 160); }
        }
        if (turned || !held) return Json();
        if (std::find(met.begin(), met.end(), last_said) == met.end()) met.push_back(last_said);
    }
    for (auto& line : lines) {
        if (!names_failure(line)) continue;
        std::string l = py::lower(line);
        bool foreseen = false;
        for (auto& p : pieces) if (says(l, p) == 1) { foreseen = true; break; }
        if (!foreseen) return Json();                              // something it did not foresee
    }
    std::string joined;
    for (size_t k = 0; k < pieces.size(); ++k) joined += (k ? "; " : "") + pieces[k];
    std::string note = "[trim.predict: as predicted (" + kit::cut_chars(joined, 200) + "): " +
                       std::to_string(lines.size()) + " lines (" + std::to_string(size) +
                       " bytes) not shown; it said: " + kit::cut_chars(kit::join(met, " | "), 400) +
                       ". The whole output: the same command with ` # all` on the end.]";
    Json updated = out;
    updated.set("stdout", Json(note));
    updated.set("stderr", Json(""));
    Json inner = Json::object();
    inner.set("hookEventName", Json("PostToolUse"));
    inner.set("updatedToolOutput", updated);
    Json answer = Json::object();
    answer.set("hookSpecificOutput", inner);
    return answer;
}

// ---- checks/sweep/sweep.pycache ------------------------------------------------------------------------------
namespace {

// PYTHON = r"(?:^|[\s;&|(/])(?:python[\d.]*|py|pytest|pip[\d.]*)(?:\.exe)?(?=\s|$)", searched
bool runs_python(const std::string& command) {
    py::Cps c = py::decode(command);
    const size_t n = c.size();
    auto at = [&](size_t i, const char* w) {
        for (size_t k = 0; w[k]; ++k) if (i + k >= n || c[i + k] != w[k]) return false;
        return true;
    };
    auto ends = [&](size_t i) { return i == n || py::space(c[i]); };          // (?=\s|$)
    auto tail = [&](size_t i) { return ends(i) || (at(i, ".exe") && ends(i + 4)); };
    auto run = [&](size_t i, size_t len) {                                     // name[\d.]*, any length backed off to
        size_t k = i + len;
        while (k < n && (c[k] == '.' || py::digit(c[k]))) ++k;
        for (size_t e = k + 1; e-- > i + len;) if (tail(e)) return true;
        return false;
    };
    for (size_t i = 0; i < n; ++i) {
        bool start = i == 0;
        if (i > 0) {
            int32_t p = c[i - 1];
            start = py::space(p) || p == ';' || p == '&' || p == '|' || p == '(' || p == '/';
        }
        if (!start) continue;
        if ((at(i, "python") && run(i, 6)) || (at(i, "pip") && run(i, 3)) || (at(i, "pytest") && tail(i + 6)) ||
            (at(i, "py") && tail(i + 2)))
            return true;
    }
    return false;
}

bool only_pyc(const fs::path& dir) {                              // every entry a file (or a link to one) named *.pyc
    std::error_code e;
    for (fs::directory_iterator it(dir, e), end; !e && it != end; it.increment(e)) {
        std::string name = it->path().filename().string();
        size_t dot = name.rfind('.');
        std::string suffix = dot != std::string::npos && dot > 0 && dot < name.size() - 1 ? name.substr(dot) : "";
        std::error_code f;
        if (!fs::is_regular_file(it->path(), f) || suffix != ".pyc") return false;
    }
    if (e) throw fs::filesystem_error("iterdir", dir, e);
    return true;
}

}  // namespace

GHM_HOOK(sweep_pycache) {
    if (!args.empty() && args[0] == "--selftest") return Json();
    if (!runs_python(kit::command(ev))) return Json();
    static const std::set<std::string> skip = {".git", "node_modules", ".venv", "venv", "env", "site-packages",
                                               ".tox", ".nox"};
    auto end = std::chrono::steady_clock::now() + std::chrono::seconds(5);
    std::vector<fs::path> stack = {kit::root(ev)};
    while (!stack.empty() && std::chrono::steady_clock::now() < end) {
        fs::path here = stack.back();
        stack.pop_back();
        std::vector<fs::path> kids;
        std::error_code e;
        for (fs::directory_iterator it(here, e), stop; !e && it != stop; it.increment(e)) {
            std::error_code f;
            if (fs::is_directory(it->path(), f) && !fs::is_symlink(it->path(), f)) kids.push_back(it->path());
        }
        if (e) continue;
        for (auto& kid : kids) {
            std::string name = kid.filename().string();
            if (name == "__pycache__") {
                try {
                    if (only_pyc(kid)) {
                        std::error_code r;
                        fs::remove_all(kid, r);
                    }
                } catch (...) {
                }
            } else {
                std::error_code x;
                if (!skip.count(name) && !fs::exists(kid / "pyvenv.cfg", x)) stack.push_back(kid);
            }
        }
    }
    return Json();
}
