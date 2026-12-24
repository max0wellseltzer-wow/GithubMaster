// ghm-find's hooks in C++: each GHM_HOOK(name) does what loadout/kits/.../<name>.py does; that file is the rule
// and its docstring the documentation. parity.py (cases_find.py) runs both on the same events. Written by hand.
// read_outline stays Python: it outlines Python files with Python's own parser (ast).

#include <cstdlib>
#ifndef _WIN32
#include <pwd.h>
#include <unistd.h>
#endif
#include "hookkit.hpp"

#include <chrono>
#include <cmath>
#include <cstring>
#include <set>
#include <tuple>
#include <algorithm>
#include <array>
#include <unordered_map>
#include <map>
#include <sys/stat.h>

using kit::Json;

namespace {

// ---- text as Python sees it: code points, its whitespace, its line ends -------------------------------------
// One code point at s[i], i moved past it. Bytes that are not UTF-8 give U+FFFD, one per maximal bad run, as
// Python's errors="replace" does. `lone` lets UTF-8-encoded surrogates through (what a JSON \ud800 reads as).
unsigned fd_next(const std::string& s, size_t& i, bool lone = false) {
    unsigned char c = static_cast<unsigned char>(s[i]);
    if (c < 0x80) { ++i; return c; }
    int need;
    unsigned cp;
    unsigned char lo = 0x80, hi = 0xBF;
    if (c >= 0xC2 && c <= 0xDF) { need = 1; cp = c & 0x1F; }
    else if (c >= 0xE0 && c <= 0xEF) { need = 2; cp = c & 0x0F; if (c == 0xE0) lo = 0xA0; if (c == 0xED && !lone) hi = 0x9F; }
    else if (c >= 0xF0 && c <= 0xF4) { need = 3; cp = c & 0x07; if (c == 0xF0) lo = 0x90; if (c == 0xF4) hi = 0x8F; }
    else { ++i; return 0xFFFD; }
    ++i;
    for (int k = 0; k < need; ++k) {
        if (i >= s.size()) return 0xFFFD;
        unsigned char d = static_cast<unsigned char>(s[i]);
        if (d < lo || d > hi) return 0xFFFD;
        lo = 0x80; hi = 0xBF;
        cp = cp << 6 | (d & 0x3F);
        ++i;
    }
    return cp;
}

std::u32string fd_u32(const std::string& s, bool lone = true) {   // a str: a lone surrogate (from JSON) kept
    std::u32string out;
    for (size_t i = 0; i < s.size();) out += char32_t(fd_next(s, i, lone));
    return out;
}

std::string fd_u8(const std::u32string& s) {
    std::string out;
    for (char32_t c : s) kit::Reader::utf8(out, unsigned(c));
    return out;
}

std::string fd_clean(const std::string& s) { return fd_u8(fd_u32(s, false)); } // bytes.decode("utf-8", "replace")

bool fd_space(char32_t c) {                                                       // str.isspace()
    return (c >= 9 && c <= 13) || (c >= 0x1C && c <= 0x20) || c == 0x85 || c == 0xA0 || c == 0x1680 ||
           (c >= 0x2000 && c <= 0x200A) || c == 0x2028 || c == 0x2029 || c == 0x202F || c == 0x205F || c == 0x3000;
}

bool fd_break(char32_t c) {                                                       // where str.splitlines() cuts
    return c == '\n' || c == '\r' || c == 0x0B || c == 0x0C || c == 0x1C || c == 0x1D || c == 0x1E || c == 0x85 ||
           c == 0x2028 || c == 0x2029;
}

std::string fd_strip(const std::string& s, bool left = true, bool right = true) {   // str.strip / lstrip / rstrip
    std::u32string u = fd_u32(s);
    size_t a = 0, b = u.size();
    while (left && a < b && fd_space(u[a])) ++a;
    while (right && b > a && fd_space(u[b - 1])) --b;
    return fd_u8(u.substr(a, b - a));
}

std::vector<std::string> fd_split(const std::string& s) {                         // str.split()
    std::vector<std::string> out;
    std::u32string u = fd_u32(s), w;
    for (char32_t c : u) {
        if (fd_space(c)) { if (!w.empty()) out.push_back(fd_u8(w)); w.clear(); }
        else w += c;
    }
    if (!w.empty()) out.push_back(fd_u8(w));
    return out;
}

std::vector<std::string> fd_splitlines(const std::string& s) {                    // str.splitlines()
    std::vector<std::string> out;
    std::u32string u = fd_u32(s), line;
    for (size_t i = 0; i < u.size(); ++i) {
        if (!fd_break(u[i])) { line += u[i]; continue; }
        if (u[i] == '\r' && i + 1 < u.size() && u[i + 1] == '\n') ++i;
        out.push_back(fd_u8(line));
        line.clear();
    }
    if (!line.empty()) out.push_back(fd_u8(line));
    return out;
}

std::vector<std::string> fd_file_lines(const std::string& raw) {   // open(encoding="utf-8", errors="replace") lines
    std::vector<std::string> out;
    std::string text = fd_clean(raw), line;
    for (size_t i = 0; i < text.size(); ++i) {
        char c = text[i];
        if (c != '\n' && c != '\r') { line += c; continue; }
        if (c == '\r' && i + 1 < text.size() && text[i + 1] == '\n') ++i;
        out.push_back(line + "\n");
        line.clear();
    }
    if (!line.empty()) out.push_back(line);
    return out;
}

size_t fd_len(const std::string& s) {                                             // len(str): code points
    size_t n = 0;
    for (size_t i = 0; i < s.size();) { fd_next(s, i, true); ++n; }
    return n;
}

std::string fd_lower(std::string s) {                                             // str.lower() (ASCII)
    for (char& c : s) if (c >= 'A' && c <= 'Z') c = char(c - 'A' + 'a');
    return s;
}

bool fd_is(const Json& j, const char* s) { return j.is_str() && j.str == s; }

// ---- Python's json.dumps (ensure_ascii, ", " and ": ") and str() of a value ----------------------------------
std::string fd_float(double v) {                                                  // repr(float)
    if (std::isnan(v)) return "NaN";
    if (std::isinf(v)) return v > 0 ? "Infinity" : "-Infinity";
    char buf[64];
    auto done = std::to_chars(buf, buf + sizeof buf, v, std::chars_format::scientific);
    std::string s(buf, done.ptr);
    size_t e = s.find('e');
    std::string mant = s.substr(0, e);
    int exp = std::stoi(s.substr(e + 1));
    bool neg = mant[0] == '-';
    std::string digits;
    for (char c : mant) if (c >= '0' && c <= '9') digits += c;
    int at = exp + 1;
    std::string out;
    if (at > -4 && at <= 16) {
        if (at <= 0) out = "0." + std::string(size_t(-at), '0') + digits;
        else if (size_t(at) >= digits.size()) out = digits + std::string(size_t(at) - digits.size(), '0') + ".0";
        else out = digits.substr(0, size_t(at)) + "." + digits.substr(size_t(at));
    } else {
        out = digits.substr(0, 1);
        if (digits.size() > 1) out += "." + digits.substr(1);
        char eb[16];
        std::snprintf(eb, sizeof eb, "e%c%02d", exp < 0 ? '-' : '+', exp < 0 ? -exp : exp);
        out += eb;
    }
    return (neg ? "-" : "") + out;
}

std::string fd_number(const std::string& t) {                                     // a JSON number as Python writes it
    if (t.find_first_of(".eE") != std::string::npos) return fd_float(std::strtod(t.c_str(), nullptr));
    std::string d = t;
    bool neg = !d.empty() && d[0] == '-';
    if (neg || (!d.empty() && d[0] == '+')) d = d.substr(1);
    size_t nz = d.find_first_not_of('0');
    d = nz == std::string::npos ? "0" : d.substr(nz);
    return (neg && d != "0" ? "-" : "") + d;
}

void fd_quote(const std::string& s, std::string& out) {
    out += '"';
    for (size_t i = 0; i < s.size();) {
        unsigned c = fd_next(s, i, true);
        switch (c) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\n': out += "\\n"; break;
            case '\r': out += "\\r"; break;
            case '\t': out += "\\t"; break;
            case '\b': out += "\\b"; break;
            case '\f': out += "\\f"; break;
            default: {
                char b[16];
                if (c >= 0x20 && c < 0x7F) out += char(c);
                else if (c < 0x10000) { std::snprintf(b, sizeof b, "\\u%04x", c); out += b; }
                else {
                    unsigned v = c - 0x10000;
                    std::snprintf(b, sizeof b, "\\u%04x\\u%04x", 0xD800 + (v >> 10), 0xDC00 + (v & 0x3FF));
                    out += b;
                }
            }
        }
    }
    out += '"';
}

void fd_dump_to(const Json& j, bool sorted, std::string& out) {
    switch (j.kind) {
        case Json::Null: out += "null"; return;
        case Json::Bool: out += j.b ? "true" : "false"; return;
        case Json::Num: out += fd_number(j.str); return;
        case Json::Str: fd_quote(j.str, out); return;
        case Json::Arr:
            out += '[';
            for (size_t i = 0; i < j.arr.size(); ++i) { if (i) out += ", "; fd_dump_to(j.arr[i], sorted, out); }
            out += ']';
            return;
        default: {
            std::vector<const std::pair<std::string, Json>*> items;
            for (auto& kv : j.obj) items.push_back(&kv);
            if (sorted) std::stable_sort(items.begin(), items.end(), [](auto a, auto b) { return a->first < b->first; });
            out += '{';
            for (size_t i = 0; i < items.size(); ++i) {
                if (i) out += ", ";
                fd_quote(items[i]->first, out);
                out += ": ";
                fd_dump_to(items[i]->second, sorted, out);
            }
            out += '}';
        }
    }
}

std::string fd_dumps(const Json& j, bool sorted = false) {                       // json.dumps(j[, sort_keys=True])
    std::string out;
    fd_dump_to(j, sorted, out);
    return out;
}

std::string fd_str(const Json& j) { return py::str_of(j); }                     // str(value), as an f-string writes it

std::string fd_or(const Json& j, const std::string& fallback = "") {               // str(value or fallback)
    return j.truthy() ? fd_str(j) : fallback;
}

Json fd_parse(const std::string& text) {                                          // json.loads: nothing may follow
    kit::Reader r(text);
    Json v = r.value();
    r.ws();
    if (r.i != text.size()) throw 0;
    return v;
}

bool fd_read_json(const fs::path& p, Json& out) {                                // json.loads(p.read_text()) or False
    bool ok = false;
    std::string text = kit::read_file(p, &ok);
    if (!ok) return false;
    try { out = fd_parse(text); return true; } catch (...) { return false; }
}

Json& fd_slot(Json& obj, const std::string& key, Json fallback) {                 // dict.setdefault(key, fallback)
    for (auto& kv : obj.obj) if (kv.first == key) return kv.second;
    obj.obj.emplace_back(key, std::move(fallback));
    return obj.obj.back().second;
}

Json fd_plus_one(const Json& n) {                                                 // n + 1 for an int or a float
    if (n.kind != Json::Num) throw 0;
    if (n.str.find_first_of(".eE") != std::string::npos) return Json(std::strtod(n.str.c_str(), nullptr) + 1);
    return Json(std::stoll(n.str) + 1);
}

std::string fd_session(const Json& ev) {          // re.sub(r"[^A-Za-z0-9_-]", "", str(sid or ""))[:80] or "none"
    std::string out;
    for (char c : fd_or(ev["session_id"]))
        if (std::isalnum(static_cast<unsigned char>(c)) || c == '_' || c == '-') out += c;
    out = out.substr(0, 80);
    return out.empty() ? "none" : out;
}

std::string fd_normcase(const std::string& p) {                                   // os.path.normcase
#ifdef _WIN32
    std::string out = p;
    for (char& c : out) { if (c == '/') c = '\\'; else if (c >= 'A' && c <= 'Z') c = char(c - 'A' + 'a'); }
    return out;
#else
    return p;
#endif
}

bool fd_stat(const fs::path& p, double& mtime, long long& size) {                // os.stat: follows links
#ifdef _WIN32
    struct _stat64 st;
    if (_wstat64(p.wstring().c_str(), &st) != 0) return false;
    mtime = double(st.st_mtime);
#else
    struct stat st;
    if (::stat(p.c_str(), &st) != 0) return false;
#if defined(__APPLE__)
    mtime = double(st.st_mtimespec.tv_sec) + double(st.st_mtimespec.tv_nsec) * 1e-9;
#else
    mtime = double(st.st_mtim.tv_sec) + double(st.st_mtim.tv_nsec) * 1e-9;
#endif
#endif
    size = static_cast<long long>(st.st_size);
    return true;
}

double fd_now() {
    using namespace std::chrono;
    return duration<double>(system_clock::now().time_since_epoch()).count();
}

Json fd_said(const std::string& event, const Json& output) {
    Json h = Json::object();
    h.set("hookEventName", event);
    h.set("updatedToolOutput", output);
    Json out = Json::object();
    out.set("hookSpecificOutput", h);
    return out;
}

}  // namespace

// ---- find/coupling/coupling.git ----------------------------------------------------------------------------
namespace {
std::vector<std::string> fd_nonempty_lines(const std::string& block) {
    std::vector<std::string> out;
    for (auto& line : fd_splitlines(block)) if (!line.empty()) out.push_back(line);
    return out;
}

Json coupling_table(const fs::path& top, const std::string& head) {
    Json have = kit::load(top, "coupling-git.json");
    if (!have.is_obj()) throw 0;
    if (fd_is(have["head"], head.c_str()) && have.has("commits")) return have["commits"];
    std::string out = kit::git(top, "log -300 --name-only --no-renames --format=%x00");
    Json commits = Json::array();
    size_t from = 0;
    while (true) {
        size_t at = out.find('\0', from);
        std::vector<std::string> c = fd_nonempty_lines(out.substr(from, at == std::string::npos ? std::string::npos : at - from));
        if (!c.empty() && c.size() <= 30) {
            Json one = Json::array();
            for (auto& f : c) one.arr.push_back(f);
            commits.arr.push_back(one);
        }
        if (at == std::string::npos) break;
        from = at + 1;
    }
    Json table = Json::object();
    table.set("head", head);
    table.set("commits", commits);
    kit::save(top, "coupling-git.json", table);
    return commits;
}
}  // namespace

GHM_HOOK(coupling_git) {
    const Json& ask = ev["tool_input"];
    Json given = ask.is_obj() ? ask["file_path"] : Json();
    fs::path top = kit::root(ev);
    std::string head = kit::strip(kit::git(top, "rev-parse HEAD"));
    if (!given.truthy() || head.empty() || !given.is_str()) return Json();
    bool inside = false;
    std::string path = kit::rel_to(fs::path(given.str), top, &inside);
    if (!inside) return Json();
    Json seen = kit::load(top, "coupling-seen.json");
    if (!seen.is_obj()) return Json();
    Json& mine = fd_slot(seen, fd_or(ev["session_id"], "-"), Json::array());
    if (mine.kind != Json::Arr) return Json();
    for (auto& f : mine.arr) if (fd_is(f, path.c_str())) return Json();
    mine.arr.push_back(path);
    while (seen.obj.size() > 20) seen.obj.erase(seen.obj.begin());
    kit::save(top, "coupling-seen.json", seen);
    Json commits = coupling_table(top, head);
    if (commits.kind != Json::Arr) throw 0;
    size_t total = 0;
    std::vector<std::pair<std::string, long long>> count;
    for (auto& c : commits.arr) {
        bool has = false;
        for (auto& f : c.arr) if (fd_is(f, path.c_str())) has = true;
        if (!has) continue;
        ++total;
        for (auto& f : c.arr) {
            auto it = std::find_if(count.begin(), count.end(), [&](auto& kv) { return kv.first == f.str; });
            if (it == count.end()) count.emplace_back(f.str, 1);
            else ++it->second;
        }
    }
    std::vector<std::pair<long long, std::string>> best;
    for (auto& kv : count)
        if (kv.first != path && kv.second >= 3 && double(kv.second) >= 0.5 * double(total)) best.emplace_back(kv.second, kv.first);
    std::sort(best.begin(), best.end(), [](auto& a, auto& b) { return a.first != b.first ? a.first > b.first : a.second < b.second; });
    if (best.size() > 3) best.resize(3);
    if (best.empty()) return Json();
    std::vector<std::string> lines;
    for (auto& [n, f] : best)
        lines.push_back("[coupling] " + path + " usually changes with " + f + " (" + std::to_string(n) + "/" +
                        std::to_string(total) + " commits)");
    return kit::context("PostToolUse", kit::join(lines, "\n"));
}

// ---- find/recent/recent.files ------------------------------------------------------------------------------
namespace {
void recent_walk(const fs::path& here, const std::string& rel, std::vector<std::pair<double, std::string>>& found, size_t& left) {
    static const std::set<std::string> skip = {".git", "node_modules", "graphify-out", "__pycache__"};
    std::error_code e;
    fs::directory_iterator it(here, e), end;
    if (e) return;
    std::vector<std::string> dirs, names;
    for (; it != end; it.increment(e)) {
        if (e) break;
        std::error_code e2;
        (it->is_directory(e2) ? dirs : names).push_back(it->path().filename().string());
    }
    std::sort(names.begin(), names.end());                       // name order, as the Python walks: the limit cuts both alike
    std::sort(dirs.begin(), dirs.end());
    for (auto& name : names) {
        if (!left) return;
        --left;
        double mtime;
        long long size;
        if (fd_stat(here / name, mtime, size)) found.emplace_back(mtime, rel == "." ? name : rel + "/" + name);
    }
    for (auto& d : dirs) {
        if (!left) return;
        std::string at = rel + "/" + d;
        at.erase(0, at.find_first_not_of("./") == std::string::npos ? at.size() : at.find_first_not_of("./"));
        if (skip.count(d) || at == "scratch/out") continue;
        std::error_code e3;
        if (fs::is_symlink(fs::symlink_status(here / d, e3))) continue;
        recent_walk(here / d, rel == "." ? d : rel + "/" + d, found, left);
    }
}

std::string recent_ago(double secs) {
    const std::pair<const char*, double> units[] = {{"d", 86400}, {"h", 3600}, {"min", 60}};
    for (auto& [unit, size] : units)
        if (secs >= size) return std::to_string(static_cast<long long>(std::floor(secs / size))) + unit + " ago";
    return "just now";
}

std::string recent_hot(const fs::path& top) {                    // the files in 2 or more of the last 10 commits
    std::map<std::string, int> seen;
    for (auto& row : fd_nonempty_lines(kit::git(top, "log -10 --name-only --format=format:"))) {
        std::string name = kit::strip(row);
        std::error_code e;
        if (!name.empty() && fs::is_regular_file(top / name, e)) ++seen[name];
    }
    std::vector<std::pair<int, std::string>> hot;
    for (auto& [f, n] : seen) if (n >= 2) hot.emplace_back(n, f);
    std::sort(hot.begin(), hot.end(), [](auto& a, auto& b) { return a.first != b.first ? a.first > b.first : a.second < b.second; });
    if (hot.size() > 6) hot.resize(6);
    std::vector<std::string> said;
    for (auto& [n, f] : hot) said.push_back(f + " (" + std::to_string(n) + ")");
    return said.empty() ? "" : "\n[recent] in 2+ of the last 10 commits (likeliest to change next): " + kit::join(said, ", ");
}
}  // namespace

GHM_HOOK(recent_files) {
    fs::path top = kit::root(ev);
    double now = fd_now();
    std::vector<std::pair<double, std::string>> rows;
    size_t left = 20000;
    recent_walk(top, ".", rows, left);
    std::sort(rows.begin(), rows.end(), [](auto& a, auto& b) { return a.first != b.first ? a.first > b.first : a.second > b.second; });
    if (rows.size() > 6) rows.resize(6);
    if (rows.empty()) return Json();
    std::string text = "[recent] where you left off, last modified:";
    for (auto& [t, f] : rows) text += "\n  " + recent_ago(now - t) + "  " + f;
    text += recent_hot(top);
    return kit::context("SessionStart", text);
}

// ---- find/reads/reads.once ---------------------------------------------------------------------------------
namespace {
#ifndef _WIN32
std::string ro_fsdecode(const std::string& b) {              // os.fsdecode on POSIX: a byte that is not UTF-8 is
    std::string out;                                            // the lone surrogate U+DC00 + byte, as parse keeps one
    auto tail = [&](size_t i) { return i < b.size() && (static_cast<unsigned char>(b[i]) & 0xC0) == 0x80; };
    for (size_t i = 0; i < b.size();) {
        unsigned char c = static_cast<unsigned char>(b[i]), d = i + 1 < b.size() ? static_cast<unsigned char>(b[i + 1]) : 0;
        size_t len = 0;
        if (c < 0x80) len = 1;
        else if (c >= 0xC2 && c <= 0xDF && tail(i + 1)) len = 2;
        else if (c >= 0xE0 && c <= 0xEF && tail(i + 1) && tail(i + 2) && !(c == 0xE0 && d < 0xA0) && !(c == 0xED && d > 0x9F)) len = 3;
        else if (c >= 0xF0 && c <= 0xF4 && tail(i + 1) && tail(i + 2) && tail(i + 3) && !(c == 0xF0 && d < 0x90) &&
                 !(c == 0xF4 && d > 0x8F)) len = 4;
        if (len) { out.append(b, i, len); i += len; continue; }
        out += char(0xED);
        out += char(0xB0 | (c >> 6));
        out += char(0x80 | (c & 0x3F));
        ++i;
    }
    return out;
}
#endif

std::string ro_realpath(const std::string& given) {                               // os.path.realpath
#ifdef _WIN32
    fs::path p = fs::u8path(given);
    return (given.find('\0') != std::string::npos ? fs::absolute(p).lexically_normal() : kit::resolve(p)).u8string();
#else
    if (kit::unencodable(given)) throw 0;                      // os.lstat's ValueError: the hook fails, nothing kept
    return ro_fsdecode(kit::resolve(given).string());          // "" and "." are the working folder, "a.txt/" is a.txt
#endif
}

std::vector<std::u32string> ro_lines(const std::u32string& u) {                  // str.splitlines(keepends=True)
    std::vector<std::u32string> out;
    std::u32string line;
    for (size_t i = 0; i < u.size(); ++i) {
        line += u[i];
        if (!fd_break(u[i])) continue;
        if (u[i] == '\r' && i + 1 < u.size() && u[i + 1] == '\n') line += u[++i];
        out.push_back(line);
        line.clear();
    }
    if (!line.empty()) out.push_back(line);
    return out;
}

std::string ro_range(size_t start, size_t stop) {                                // difflib._format_range_unified
    size_t begin = start + 1, length = stop - start;
    if (length == 1) return std::to_string(begin);
    if (!length) --begin;
    return std::to_string(begin) + "," + std::to_string(length);
}

// difflib.unified_diff(old, new, "last read", "now", n=3) and the hook's own gate on it ("" when the diff is empty or
// moves more than 3 lines, counted as the hook counts them): SequenceMatcher ported step for step (no isjunk,
// autojunk on), so native and Python give the same bytes, not merely an equally valid diff. A shortcut (prefix and
// suffix trimmed) disagreed with difflib on repetitive files in the 2026-12-18 fuzz; this port is the only safe one.
struct RoMatch { size_t i, j, k; };

RoMatch ro_longest(const std::vector<int>& a, const std::vector<int>& b,
                   const std::unordered_map<int, std::vector<size_t>>& b2j, size_t alo, size_t ahi, size_t blo, size_t bhi) {
    size_t besti = alo, bestj = blo, bestsize = 0;
    std::unordered_map<size_t, size_t> j2len, next;
    static const std::vector<size_t> nothing;
    for (size_t i = alo; i < ahi; ++i) {
        next.clear();
        auto found = b2j.find(a[i]);
        for (size_t j : found == b2j.end() ? nothing : found->second) {
            if (j < blo) continue;
            if (j >= bhi) break;
            auto was = j ? j2len.find(j - 1) : j2len.end();
            size_t k = next[j] = (was == j2len.end() ? 0 : was->second) + 1;
            if (k > bestsize) { besti = i - k + 1; bestj = j - k + 1; bestsize = k; }
        }
        std::swap(j2len, next);
    }
    while (besti > alo && bestj > blo && a[besti - 1] == b[bestj - 1]) { --besti; --bestj; ++bestsize; }
    while (besti + bestsize < ahi && bestj + bestsize < bhi && a[besti + bestsize] == b[bestj + bestsize]) ++bestsize;
    return {besti, bestj, bestsize};
}

struct RoCode { char tag; size_t i1, i2, j1, j2; };          // e(qual), r(eplace), d(elete), i(nsert)

std::string ro_small_diff(const std::u32string& was, const std::u32string& now) {
    std::vector<std::u32string> la = ro_lines(was), lb = ro_lines(now);
    std::map<std::u32string, int> ids;
    std::vector<int> a, b;
    for (auto& x : la) a.push_back(ids.emplace(x, static_cast<int>(ids.size())).first->second);
    for (auto& x : lb) b.push_back(ids.emplace(x, static_cast<int>(ids.size())).first->second);
    std::unordered_map<int, std::vector<size_t>> b2j;
    for (size_t j = 0; j < b.size(); ++j) b2j[b[j]].push_back(j);
    if (b.size() >= 200) {                                    // autojunk: popular lines are not matched on
        size_t ntest = b.size() / 100 + 1;
        for (auto it = b2j.begin(); it != b2j.end();) it = it->second.size() > ntest ? b2j.erase(it) : std::next(it);
    }
    std::vector<RoMatch> blocks;
    std::vector<std::array<size_t, 4>> queue{{0, a.size(), 0, b.size()}};
    while (!queue.empty()) {
        auto [alo, ahi, blo, bhi] = queue.back();
        queue.pop_back();
        RoMatch m = ro_longest(a, b, b2j, alo, ahi, blo, bhi);
        if (!m.k) continue;
        blocks.push_back(m);
        if (alo < m.i && blo < m.j) queue.push_back({alo, m.i, blo, m.j});
        if (m.i + m.k < ahi && m.j + m.k < bhi) queue.push_back({m.i + m.k, ahi, m.j + m.k, bhi});
    }
    std::sort(blocks.begin(), blocks.end(), [](auto& x, auto& y) { return std::tie(x.i, x.j, x.k) < std::tie(y.i, y.j, y.k); });
    std::vector<RoMatch> joined;
    size_t i1 = 0, j1 = 0, k1 = 0;
    for (auto& m : blocks) {
        if (i1 + k1 == m.i && j1 + k1 == m.j) { k1 += m.k; continue; }
        if (k1) joined.push_back({i1, j1, k1});
        i1 = m.i; j1 = m.j; k1 = m.k;
    }
    if (k1) joined.push_back({i1, j1, k1});
    joined.push_back({a.size(), b.size(), 0});
    std::vector<RoCode> codes;
    size_t i = 0, j = 0;
    for (auto& m : joined) {
        char tag = i < m.i && j < m.j ? 'r' : i < m.i ? 'd' : j < m.j ? 'i' : 0;
        if (tag) codes.push_back({tag, i, m.i, j, m.j});
        i = m.i + m.k; j = m.j + m.k;
        if (m.k) codes.push_back({'e', m.i, i, m.j, j});
    }
    const size_t n = 3;                                       // get_grouped_opcodes(3)
    if (codes.empty()) codes.push_back({'e', 0, 1, 0, 1});
    if (codes.front().tag == 'e') { auto& c = codes.front(); c.i1 = std::max(c.i1, c.i2 < n ? 0 : c.i2 - n); c.j1 = std::max(c.j1, c.j2 < n ? 0 : c.j2 - n); }
    if (codes.back().tag == 'e') { auto& c = codes.back(); c.i2 = std::min(c.i2, c.i1 + n); c.j2 = std::min(c.j2, c.j1 + n); }
    std::vector<std::vector<RoCode>> groups;
    std::vector<RoCode> group;
    for (RoCode c : codes) {
        if (c.tag == 'e' && c.i2 - c.i1 > n + n) {
            group.push_back({'e', c.i1, std::min(c.i2, c.i1 + n), c.j1, std::min(c.j2, c.j1 + n)});
            groups.push_back(group);
            group.clear();
            c.i1 = std::max(c.i1, c.i2 - n); c.j1 = std::max(c.j1, c.j2 - n);
        }
        group.push_back(c);
    }
    if (!group.empty() && !(group.size() == 1 && group[0].tag == 'e')) groups.push_back(group);
    if (groups.empty()) return "";
    std::u32string out = U"--- last read\n+++ now\n";
    size_t moved = 0;
    auto put = [&](char32_t sign, const std::u32string& line) {
        std::u32string row = sign + line;
        if (sign != U' ' && row.compare(0, 3, U"+++") != 0 && row.compare(0, 3, U"---") != 0) ++moved;
        out += row;
    };
    for (auto& g : groups) {
        out += fd_u32("@@ -" + ro_range(g.front().i1, g.back().i2) + " +" + ro_range(g.front().j1, g.back().j2) + " @@\n");
        for (auto& c : g) {
            if (c.tag == 'e') { for (size_t x = c.i1; x < c.i2; ++x) put(U' ', la[x]); continue; }
            if (c.tag == 'r' || c.tag == 'd') for (size_t x = c.i1; x < c.i2; ++x) put(U'-', la[x]);
            if (c.tag == 'r' || c.tag == 'i') for (size_t x = c.j1; x < c.j2; ++x) put(U'+', lb[x]);
        }
    }
    return moved <= 3 ? fd_u8(out) : "";
}
}  // namespace

GHM_HOOK(read_once) {
    const Json& event = ev["hook_event_name"];
    fs::path ledger = kit::temp_dir() / "ghm-read-once" / fd_session(ev);
    if (fd_is(event, "PreCompact") || fd_is(event, "SessionStart")) {
        if (fd_is(event, "PreCompact") || fd_is(ev["source"], "compact") || fd_is(ev["source"], "clear")) {
            std::error_code e;
            fs::remove(ledger, e);
        }
        return Json();
    }
    const Json& out = ev["tool_response"];
    Json ask = ev["tool_input"].truthy() ? ev["tool_input"] : Json::object();
    if (!fd_is(ev["tool_name"], "Read") || !out.is_obj() || !fd_is(out["type"], "text")) return Json();
    const Json& file = out["file"];
    if (!file.is_obj() || !file["content"].is_str()) return Json();
    if (!ask.is_obj()) return Json();
    const std::string& text = file["content"].str;
    Json key_list = Json::array();
    key_list.arr.push_back(fd_or(ev["agent_id"]));
    key_list.arr.push_back(fd_normcase(ro_realpath(fd_str(file["filePath"].truthy() ? file["filePath"] : ask["file_path"]))));
    key_list.arr.push_back(ask["offset"]);
    key_list.arr.push_back(ask["limit"]);
    std::string key = fd_dumps(key_list);
    std::string digest = kit::sha256(kit::encoded(text)).substr(0, 20);     // text.encode("utf-8", "replace")
    Json seen = Json::object();
    if (fd_read_json(ledger, seen) && !seen.is_obj()) throw 0;
    if (!seen.is_obj()) seen = Json::object();
    Json before = seen[key];
    if (before.truthy() && !before.is_obj()) throw 0;
    Json entry = Json::object();
    entry.set("sha", digest);
    entry.set("n", fd_plus_one(before.has("n") ? before["n"] : Json(0)));
    std::u32string wide = fd_u32(text);
    if (wide.size() < 40000) entry.set("text", text);
    seen.set(key, entry);
    kit::write_file(ledger, fd_dumps(seen));
    if (!before.truthy()) return Json();
    if (!before.has("sha")) throw 0;
    if (!fd_is(before["sha"], digest.c_str()) && before.has("text") && before["text"].is_str() &&
        kit::encoded(text).size() >= 400) {
        std::string diff = ro_small_diff(fd_u32(before["text"].str), wide);
        if (!diff.empty()) {
            Json changed_file = file;
            changed_file.set("content", "[read.once: changed since you last read it; only the change follows. If you need "
                                        "the whole file, Read it again with offset 1.]\n" + diff);
            Json changed = out;
            changed.set("file", changed_file);
            return fd_said("PostToolUse", changed);
        }
    }
    if (!fd_is(before["sha"], digest.c_str()) || kit::encoded(text).size() < 400) return Json();
    std::string note = "[read.once: unchanged since you last read it in this context (" +
                       (file.has("numLines") ? fd_str(file["numLines"]) : std::string("?")) +
                       " lines, the same bytes); use that copy. If it is not in your context, Read it again with offset 1.]";
    Json changed_file = file;
    changed_file.set("content", note);
    Json changed = out;
    changed.set("file", changed_file);
    return fd_said("PostToolUse", changed);
}

// ---- find/reads/reads.search -------------------------------------------------------------------------------
GHM_HOOK(read_search) {
    const Json& event = ev["hook_event_name"];
    const Json& tool = ev["tool_name"];
    const Json& out = ev["tool_response"];
    fs::path state = kit::temp_dir() / "ghm-read-search" / fd_session(ev);
    if (fd_is(event, "PreCompact") ||
        (fd_is(event, "SessionStart") && (fd_is(ev["source"], "compact") || fd_is(ev["source"], "clear")))) {
        std::error_code e;
        fs::remove(state, e);
        return Json();
    }
    if (!fd_is(event, "PostToolUse") || !(fd_is(tool, "Glob") || fd_is(tool, "Grep")) || !out.is_obj()) return Json();
    Json kept = out;
    kept.erase("durationMs");
    std::string answer = fd_dumps(kept, true);
    if (answer.size() < 400) return Json();
    Json key_list = Json::array();
    key_list.arr.push_back(fd_or(ev["agent_id"]));
    key_list.arr.push_back(tool);
    key_list.arr.push_back(ev["tool_input"].truthy() ? ev["tool_input"] : Json::object());
    std::string key = fd_dumps(key_list, true);
    std::string digest = kit::sha256(answer).substr(0, 20);
    Json seen = Json::object();
    if (fd_read_json(state, seen) && !seen.is_obj()) throw 0;
    if (!seen.is_obj()) seen = Json::object();
    Json count = fd_plus_one(seen.has("count") ? seen["count"] : Json(0));
    seen.set("count", count);
    Json& asks = fd_slot(seen, "asks", Json::object());
    if (!asks.is_obj()) throw 0;
    Json was = asks[key];
    Json pair = Json::array();
    pair.arr.push_back(digest);
    pair.arr.push_back(count);
    asks.set(key, pair);
    kit::write_file(state, fd_dumps(seen));
    if (!was.truthy()) return Json();
    if (was.kind != Json::Arr || was.arr.size() < 2) throw 0;
    if (!fd_is(was.arr[0], digest.c_str())) return Json();
    if (was.arr[1].kind != Json::Num || count.str.find_first_of(".eE") != std::string::npos ||
        was.arr[1].str.find_first_of(".eE") != std::string::npos) throw 0;
    long long ago = std::stoll(count.str) - std::stoll(was.arr[1].str);
    const Json& names = out["filenames"];
    long long listed;
    if (!names.truthy()) listed = 0;
    else if (names.kind == Json::Arr) listed = static_cast<long long>(names.arr.size());
    else if (names.kind == Json::Obj) listed = static_cast<long long>(names.obj.size());
    else if (names.kind == Json::Str) listed = static_cast<long long>(fd_len(names.str));
    else throw 0;
    std::string files = out.has("numFiles") ? fd_str(out["numFiles"]) : std::to_string(listed);
    std::string note = "[reads.search: this " + tool.str + " gave exactly this answer (" + files + " files) " +
                       std::to_string(ago) + " search" + (ago > 1 ? "es" : "") +
                       " ago in this context: nothing changed. Use that copy. If it is not in your context, ask again "
                       "with another head_limit.]";
    Json changed = out;
    if (out.has("filenames")) {
        Json one = Json::array();
        one.arr.push_back(note);
        changed.set("filenames", one);
    }
    if (out["content"].is_str()) changed.set("content", note);
    return fd_said("PostToolUse", changed);
}

// ---- find/recall/recall.again ------------------------------------------------------------------------------
namespace {
const std::set<std::string>& again_common() {
    static const std::set<std::string> common = [] {
        std::set<std::string> s;
        for (auto& w : kit::words("this that with from have what when where which there their them they then than will "
                                  "would could should about into your just like make some more also only very want need "
                                  "please lets file files code"))
            s.insert(w);
        return s;
    }();
    return common;
}

std::set<std::string> again_words(const std::string& text) {      // price_tag.words: [a-z][a-z0-9_]{3,} in text.lower()
    std::set<std::string> out;
    std::string low = fd_lower(text);
    auto inside = [](char c) { return (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_'; };
    for (size_t i = 0; i < low.size();) {
        if (!inside(low[i])) { ++i; continue; }
        size_t end = i;
        while (end < low.size() && inside(low[end])) ++end;
        size_t start = i;
        while (start < end && !(low[start] >= 'a' && low[start] <= 'z')) ++start;
        if (end - start >= 4) {
            std::string w = low.substr(start, end - start);
            if (!again_common().count(w)) out.insert(w);
        }
        i = end;
    }
    return out;
}

std::string again_first_prompt(const fs::path& path) {            // price_tag.first_prompt
    bool ok = false;
    std::string raw = kit::read_file(path, &ok);
    if (!ok) return "";
    for (auto& line : fd_file_lines(raw)) {
        if (line.find("\"user\"") == std::string::npos) continue;
        Json event;
        try { event = fd_parse(line); } catch (...) { continue; }
        if (!event.is_obj()) throw 0;
        Json content;
        if (fd_is(event["type"], "user")) {
            const Json& message = event["message"];
            if (message.truthy() && !message.is_obj()) throw 0;
            content = message["content"];
        }
        if (content.kind == Json::Arr) {
            std::vector<std::string> texts;
            for (auto& part : content.arr) {
                if (!part.is_obj() || !fd_is(part["type"], "text")) continue;
                if (!part.has("text")) { texts.push_back(""); continue; }
                if (!part["text"].is_str()) throw 0;
                texts.push_back(part["text"].str);
            }
            content = Json(kit::join(texts, " "));
        }
        if (content.is_str() && !fd_strip(content.str).empty() && !event["isMeta"].truthy() &&
            fd_strip(content.str, true, false).rfind("<", 0) != 0)
            return fd_strip(content.str);
    }
    return "";
}

Json again_outcome(const fs::path& path) {
    Json seen = Json::object();
    seen.set("prompt", again_first_prompt(path));
    seen.set("date", "");
    seen.set("files", Json::array());
    seen.set("answer", "");
    bool ok = false;
    std::string raw = kit::read_file(path, &ok);
    if (!ok) return seen;
    std::string date, answer;
    Json files = Json::array();
    static const std::set<std::string> edits = {"Edit", "Write", "MultiEdit", "NotebookEdit"};
    for (auto& line : fd_file_lines(raw)) {
        if (line.find("\"assistant\"") == std::string::npos && date.empty()) continue;
        Json event;
        try { event = fd_parse(line); } catch (...) { continue; }
        if (!event.is_obj()) throw 0;
        if (date.empty()) date = kit::cut_chars(fd_or(event["timestamp"]), 10);
        if (!fd_is(event["type"], "assistant")) continue;
        const Json& message = event["message"];
        if (message.truthy() && !message.is_obj()) throw 0;
        const Json& parts = message["content"];
        if (parts.kind != Json::Arr) continue;
        for (auto& part : parts.arr) {
            if (!part.is_obj()) continue;
            if (fd_is(part["type"], "text")) {
                if (part.has("text") && !part["text"].is_str()) throw 0;
                if (!fd_strip(part["text"].str).empty()) { answer = fd_strip(part["text"].str); continue; }
            }
            if (fd_is(part["type"], "tool_use") && part["name"].is_str() && edits.count(part["name"].str)) {
                const Json& input = part["input"];
                if (input.truthy() && !input.is_obj()) throw 0;
                std::string name = input["file_path"].truthy() ? fd_str(input["file_path"]) : fd_or(input["notebook_path"]);
                bool have = false;
                for (auto& f : files.arr) if (f.str == name) have = true;
                if (!name.empty() && !have) files.arr.push_back(name);
            }
        }
    }
    seen.set("date", date);
    seen.set("files", files);
    seen.set("answer", answer);
    return seen;
}

struct PyPath {                         // pathlib's view of a path: its parts, its name, its parent
    bool absolute = false;
    std::vector<std::string> parts;
    explicit PyPath(const std::string& s) {
#ifdef _WIN32
        const std::string seps = "/\\";
#else
        const std::string seps = "/";
#endif
        absolute = !s.empty() && seps.find(s[0]) != std::string::npos;
        std::string part;
        for (size_t i = 0; i <= s.size(); ++i) {
            if (i == s.size() || seps.find(s[i]) != std::string::npos) {
                if (!part.empty() && part != ".") parts.push_back(part);
                part.clear();
            } else part += s[i];
        }
    }
    std::string name() const { return parts.empty() ? "" : parts.back(); }
    std::string stem() const {
        std::string n = name();
        size_t i = n.rfind('.');
        return i != std::string::npos && i > 0 && i < n.size() - 1 ? n.substr(0, i) : n;
    }
    std::string parent() const {
        std::vector<std::string> up(parts.begin(), parts.empty() ? parts.end() : parts.end() - 1);
#ifdef _WIN32
        std::string by = "\\";
#else
        std::string by = "/";
#endif
        std::string out = (absolute ? by : "") + kit::join(up, by);
        return out.empty() ? "." : out;
    }
};

std::vector<Json> again_earlier(const fs::path& folder, const std::string& folder_text, const std::string& skip,
                                const fs::path& home) {
    std::string slug;
    for (char32_t c : fd_u32(folder_text))
        slug += (c < 0x80 && (std::isalnum(int(c)) || c == '_' || c == '-')) ? char(c) : '-';
    if (slug.size() > 120) slug = slug.substr(slug.size() - 120);
    fs::path cache_path = home / (slug + ".json");
    Json cache;
    if (!fd_read_json(cache_path, cache) || !cache.is_obj()) cache = Json::object();
    Json fresh = Json::object();
    std::error_code e;
    fs::directory_iterator it(folder, e), end;
    for (; !e && it != end; it.increment(e)) {
        std::string name = it->path().filename().string();
        if (name.size() < 6 || name.compare(name.size() - 6, 6, ".jsonl") != 0) continue;
        if (PyPath(name).stem() == skip) continue;
        double mtime;
        long long size;
        if (!fd_stat(it->path(), mtime, size)) throw 0;
        const Json& had = cache[name];
        bool same = had.kind == Json::Arr && !had.arr.empty() && had.arr[0].kind == Json::Arr && had.arr[0].arr.size() == 2 &&
                    had.arr[0].arr[0].kind == Json::Num && had.arr[0].arr[1].kind == Json::Num &&
                    had.arr[0].arr[0].num() == double(size) && had.arr[0].arr[1].num() == mtime;
        if (same) { fresh.set(name, had); continue; }
        Json mark = Json::array();
        mark.arr.push_back(Json(size));
        mark.arr.push_back(Json(mtime));
        Json entry = Json::array();
        entry.arr.push_back(mark);
        entry.arr.push_back(again_outcome(it->path()));
        fresh.set(name, entry);
    }
    kit::write_file(cache_path, fd_dumps(fresh));
    std::vector<Json> found;
    for (auto& [name, entry] : fresh.obj) {
        if (entry.kind != Json::Arr || entry.arr.size() != 2 || !entry.arr[1].is_obj()) throw 0;
        Json seen = entry.arr[1];
        if (!seen.has("prompt") || !seen.has("answer")) throw 0;
        if (!seen["prompt"].truthy() || !seen["answer"].truthy()) continue;
        seen.set("session", name.substr(0, name.size() - 6));
        found.push_back(seen);
    }
    return found;
}

std::string again_told(const std::vector<Json>& hits) {
    std::vector<std::string> blocks;
    for (auto& seen : hits) {
        std::vector<std::string> names;
        const auto& all = seen["files"].arr;
        for (size_t i = all.size() > 6 ? all.size() - 6 : 0; i < all.size(); ++i) names.push_back(all[i].str);
        std::string files = kit::join(names, ", ");
        if (files.empty()) files = "none";
        std::string answer = seen["answer"].str;
        if (fd_len(answer) > 900) answer = fd_strip(kit::cut_chars(answer, 900), false, true) + " \xE2\x80\xA6(cut)";
        std::string date = seen["date"].truthy() ? fd_str(seen["date"]) : "no date";
        blocks.push_back("session " + seen["session"].str + " (" + date + "), asked: " +
                         kit::cut_chars(kit::join(fd_split(seen["prompt"].str), " "), 160) + "\n  files it edited: " +
                         files + "\n  its last answer: " + answer);
    }
    return "[recall.again: an earlier session here was asked much the same. What it left, as it was then:\n" +
           kit::join(blocks, "\n") +
           "\nCheck it fits this request and is still true (files may have changed since), then build on it rather "
           "than redo it; say to the owner that it was asked before.]";
}
}  // namespace

GHM_HOOK(again) {          // prints plain text, not JSON, as again.py does
    PyPath transcript(fd_or(ev["transcript_path"]));
    std::error_code e;
    if (!fd_is(ev["hook_event_name"], "UserPromptSubmit") || transcript.name().empty() ||
        !fs::is_directory(transcript.parent(), e))
        return Json();
    // as again.py: ~/.claude/ghm-again when ~/.claude is a folder (private to the owner), else the temp folder
#ifdef _WIN32
    const char* user_home = std::getenv("USERPROFILE");
#else
    const char* user_home = std::getenv("HOME");     // unset: the account's home, as Python's Path.home() reads it
    if (!user_home) { const struct passwd* pw = getpwuid(getuid()); user_home = pw ? pw->pw_dir : nullptr; }
#endif
    fs::path claude_dir = user_home && *user_home ? fs::path(user_home) / ".claude" : fs::path();
    fs::path home = (!claude_dir.empty() && fs::is_directory(claude_dir, e) ? claude_dir : kit::temp_dir()) / "ghm-again";
    fs::path flag = home / "asked" / fd_session(ev);
    if (fs::exists(flag, e)) return Json();
    kit::write_file(flag, "");
    std::set<std::string> mine = again_words(fd_or(ev["prompt"]));
    struct Row { double score; std::string date; Json seen; };
    std::vector<Row> scored;
    for (auto& seen : again_earlier(transcript.parent(), transcript.parent(), transcript.stem(), home)) {
        if (!seen["prompt"].is_str()) throw 0;
        std::set<std::string> theirs = again_words(seen["prompt"].str);
        size_t common = 0;
        for (auto& w : mine) common += theirs.count(w);
        if (!theirs.empty() && common >= 4 && double(common) >= 0.7 * double(std::min(mine.size(), theirs.size())))
            scored.push_back({double(common) / double(std::max(mine.size(), theirs.size())), seen["date"].str, seen});
    }
    std::stable_sort(scored.begin(), scored.end(), [](const Row& a, const Row& b) {
        return a.score != b.score ? a.score > b.score : a.date > b.date;
    });
    if (scored.empty()) return Json();
    std::vector<Json> hits;
    for (size_t i = 0; i < scored.size() && i < 2; ++i) hits.push_back(scored[i].seen);
    std::cout << again_told(hits) << "\n";
    return Json();
}

// ---- remember/memory/memory.errors -------------------------------------------------------------------------
namespace {
const std::regex& atlas_names() {
    static const std::regex names("error|exception|fatal|fail|denied|not found|no such|cannot|can't|unable|refused|invalid|"
                                  "undefined|unknown|missing|traceback|err!|panic", std::regex::icase);
    return names;
}

std::string atlas_collapse(const std::string& s) {                 // re.sub(r"\s+", " ", s)
    std::u32string u = fd_u32(s), out;
    for (size_t i = 0; i < u.size(); ++i) {
        if (!fd_space(u[i])) { out += u[i]; continue; }
        while (i + 1 < u.size() && fd_space(u[i + 1])) ++i;
        out += U' ';
    }
    return fd_u8(out);
}

std::pair<std::string, std::string> atlas_signature(const std::string& error) {
    std::vector<std::string> lines, named;
    for (auto& line : fd_splitlines(error)) {
        std::string s = fd_strip(line);
        if (!s.empty()) lines.push_back(s);
    }
    for (auto& line : lines)
        if (std::regex_search(line, atlas_names()) && line.rfind("File \"", 0) != 0 && line.rfind("at ", 0) != 0)
            named.push_back(line);
    std::string line = kit::cut_chars(!named.empty() ? named.back() : !lines.empty() ? lines.back() : "", 300);
    py::Cps cps = py::decode(line);                  // no letter in any script ([^\W\d_]): output, not an error
    if (std::none_of(cps.begin(), cps.end(), [](int32_t c) { return py::word(c) && !py::digit(c) && c != '_'; }))
        return {"", ""};
    static const std::regex quoted(R"((['"`]).*?\1)");
    static const std::regex pathlike(R"(([A-Za-z]:)?[\w.~-]*[/\\][\w./\\~-]+)");
    static const std::regex number(R"(0x[0-9a-fA-F]+|\b[0-9a-f]{7,}\b|\d+(\.\d+)*)");
    std::string blur = py::sub(quoted, line, "Q");          // \w \d \b as Python's re reads them
    blur = py::sub(pathlike, blur, "P");
    blur = py::sub(number, blur, "N");
    return {line, py::lower(fd_strip(atlas_collapse(blur)))};
}

std::string atlas_program(const std::string& command) {
    static const std::regex cd(R"(^\s*cd\s+[^;&|]+?\s*&&\s*)");
    std::string body = std::regex_replace(fd_strip(command), cd, "", std::regex_constants::format_first_only);
    std::vector<std::string> words;
    for (auto& w : fd_split(body))
        if (w.find('=') == std::string::npos && w != "sudo" && w != "env" && w != "rtk") words.push_back(w);
    static const std::set<std::string> runners = {"python", "python3", "py", "npx", "uv", "node"};
    if (words.size() > 1 && runners.count(words[0])) return words[0] + " " + words[1];
    return words.empty() ? "" : words[0];
}

std::set<std::string> atlas_programs(const std::string& command) {
    std::vector<std::string> parts(1);
    for (size_t i = 0; i < command.size(); ++i) {
        if ((command.compare(i, 2, "&&") == 0) || (command.compare(i, 2, "||") == 0)) { parts.emplace_back(); ++i; }
        else if (command[i] == ';') parts.emplace_back();
        else parts.back() += command[i];
    }
    std::set<std::string> out;
    for (auto& part : parts) {
        if (fd_strip(part).empty()) continue;
        std::string p = atlas_program(part);
        if (!p.empty()) out.insert(p);
    }
    return out;
}

std::vector<Json> atlas_load(const fs::path& path) {
    std::vector<Json> out;
    bool ok = false;
    std::string text = kit::read_file(path, &ok);
    if (!ok) return out;
    if (fd_clean(text) != text) throw 0;                           // read_text: not UTF-8 raises
    for (auto& line : fd_splitlines(text)) {
        try { out.push_back(fd_parse(line)); } catch (...) {}
    }
    return out;
}

const Json* atlas_known(const std::vector<Json>& entries, const std::set<std::string>& sigs) {
    for (auto it = entries.rbegin(); it != entries.rend(); ++it) {
        if (!it->is_obj()) throw 0;
        const Json& sig = (*it)["sig"];
        if (sig.is_str() && sigs.count(sig.str)) return &*it;
    }
    return nullptr;
}

std::string atlas_cut(const Json& known, const char* key, size_t n) {
    if (!known.has(key)) return "";
    if (!known[key].is_str()) throw 0;
    return kit::cut_chars(known[key].str, n);
}

Json atlas_note(const Json& known, const std::string& event) {
    std::vector<std::string> edits;
    const Json& list = known["edits"];
    if (list.truthy()) {
        if (list.kind != Json::Arr) throw 0;
        for (auto& f : list.arr) { if (!f.is_str()) throw 0; edits.push_back(f.str); }
    }
    std::string named = kit::join(edits, ", ");
    if (named.empty()) named = "no file";
    std::string note = "[memory.errors: this error was met here on " +
                       (known.has("date") ? fd_str(known["date"]) : std::string("?")) + ": " +
                       atlas_cut(known, "line", 200) + "\n  then edited: " + named + "\n  then passed: " +
                       atlas_cut(known, "fix", 300) + "\n  A lead, not a cure: check it fits before you follow it.]";
    return kit::context(event, note);
}
}  // namespace

GHM_HOOK(error_atlas) {
    const Json& event = ev["hook_event_name"];
    const Json& tool = ev["tool_name"];
    Json ask = ev["tool_input"].truthy() ? ev["tool_input"] : Json::object();
    fs::path state = kit::temp_dir() / "ghm-error-atlas" / fd_session(ev);
    Json pending = Json::object();
    if (!fd_read_json(state, pending) || !pending.truthy()) pending = Json::object();
    bool odd = !pending.is_obj();                                  // a list or a number: dict methods raise on it
    auto keep = [&](const Json& value) { kit::write_file(state, fd_dumps(value)); };
    if ((fd_is(tool, "Edit") || fd_is(tool, "Write") || fd_is(tool, "MultiEdit")) && fd_is(event, "PostToolUse")) {
        if (pending.truthy()) {
            if (odd || !ask.is_obj()) throw 0;
            std::set<std::string> names;
            if (pending.has("edits")) {
                if (pending["edits"].kind != Json::Arr) throw 0;
                for (auto& f : pending["edits"].arr) { if (!f.is_str()) throw 0; names.insert(f.str); }
            }
            names.insert(fd_or(ask["file_path"]));
            names.erase("");
            Json edits = Json::array();
            for (auto& f : names) if (edits.arr.size() < 20) edits.arr.push_back(f);
            pending.set("edits", edits);
            keep(pending);
        }
        return Json();
    }
    if (!(fd_is(tool, "Bash") || fd_is(tool, "PowerShell"))) return Json();
    if (!ask.is_obj()) throw 0;
    std::string command = fd_or(ask["command"]);
    std::string root = kit::getenv_or("CLAUDE_PROJECT_DIR", "");
    if (root.empty() && ev["cwd"].truthy() && !ev["cwd"].is_str()) throw 0;     // Path(5): TypeError
    if (root.empty()) root = ev["cwd"].truthy() ? fd_str(ev["cwd"]) : ".";
    fs::path path = fs::path(root) / ".claude" / "error-atlas.jsonl";
    if (fd_is(event, "PostToolUseFailure") && !ev["is_interrupt"].truthy()) {
        auto [line, sig] = atlas_signature(fd_or(ev["error"]));
        if (sig.empty()) return Json();
        Json value = Json::object();
        value.set("sig", sig);
        value.set("line", line);
        value.set("program", atlas_program(command));
        value.set("command", kit::cut_chars(command, 300));
        value.set("edits", Json::array());
        keep(value);
        std::vector<Json> entries = atlas_load(path);
        const Json* known = atlas_known(entries, {sig});
        return known ? atlas_note(*known, "PostToolUseFailure") : Json();
    }
    if (fd_is(event, "PostToolUse") && !pending.truthy()) {
        const Json& response = ev["tool_response"];
        std::string output;
        if (!response.truthy()) output = "\n";
        else if (response.is_obj()) output = fd_or(response["stdout"]) + "\n" + fd_or(response["stderr"]);
        else output = fd_str(response);
        std::vector<std::string> lines = fd_splitlines(output);
        std::set<std::string> sigs;
        for (size_t i = lines.size() > 200 ? lines.size() - 200 : 0; i < lines.size(); ++i)
            if (std::regex_search(lines[i], atlas_names())) sigs.insert(atlas_signature(lines[i]).second);
        if (sigs.empty()) return Json();
        std::vector<Json> entries = atlas_load(path);
        const Json* known = atlas_known(entries, sigs);
        return known ? atlas_note(*known, "PostToolUse") : Json();
    }
    if (fd_is(event, "PostToolUse") && odd) throw 0;
    if (fd_is(event, "PostToolUse") && pending.truthy() && pending["program"].is_str() &&
        atlas_programs(command).count(pending["program"].str)) {
        for (const char* k : {"sig", "line", "command"}) if (!pending.has(k)) throw 0;
        std::vector<Json> entries;
        for (auto& entry : atlas_load(path)) {
            if (!entry.is_obj()) throw 0;
            if (!(entry["sig"].kind == pending["sig"].kind && fd_dumps(entry["sig"]) == fd_dumps(pending["sig"])) ||
                !entry.has("sig"))
                entries.push_back(entry);
        }
        char day[16];
        std::time_t now = std::time(nullptr);
        std::strftime(day, sizeof day, "%Y-%m-%d", std::localtime(&now));
        Json entry = Json::object();
        entry.set("sig", pending["sig"]);
        entry.set("line", pending["line"]);
        entry.set("failed", pending["command"]);
        entry.set("edits", pending.has("edits") ? pending["edits"] : Json::array());
        entry.set("fix", kit::cut_chars(command, 300));
        entry.set("date", std::string(day));
        entries.push_back(entry);
        std::string text;
        for (size_t i = entries.size() > 500 ? entries.size() - 500 : 0; i < entries.size(); ++i) text += fd_dumps(entries[i]) + "\n";
        kit::write_file(path, text);
        std::error_code e;
        fs::remove(state, e);
    }
    return Json();
}
