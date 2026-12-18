// hookkit.hpp: kits/hookkit.py for C++. What every native hook needs: read the event, run git, find the checkout
// and its git folder, keep small JSON state there, and answer in the shapes Claude Code reads. C++17, standard
// library only. Written by hand; see README.md beside it.
//
// A native hook does exactly what its Python file does (the Python file is the rule, and parity.py proves the
// two agree). Like hookkit.run, a failure is silent: exit 0, nothing printed.

#pragma once

#include <algorithm>
#include <charconv>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <functional>
#include <iostream>
#include <iterator>
#include <map>
#include <regex>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#ifndef _WIN32
extern char** environ;                                        // POSIX: the process's variables (unistd.h may not declare it)
#endif

namespace fs = std::filesystem;

namespace kit { struct Json; }
namespace py { std::string str_of(const kit::Json& j); }   // str(j), j not "": repr of lists and dicts (guide.cpp)

namespace kit {

// ---- JSON ---------------------------------------------------------------------------------------------------
struct Json {
    enum Kind { Null, Bool, Num, Str, Arr, Obj } kind = Null;
    std::string str;                       // a string's text, or a number as written
    bool b = false;
    std::vector<Json> arr;
    std::vector<std::pair<std::string, Json>> obj;      // in order, as Python's dict keeps it

    Json() = default;
    Json(const char* s) : kind(Str), str(s) {}
    Json(std::string s) : kind(Str), str(std::move(s)) {}
    Json(bool v) : kind(Bool), b(v) {}
    Json(int v) : kind(Num), str(std::to_string(v)) {}
    Json(long long v) : kind(Num), str(std::to_string(v)) {}
    Json(double v) : kind(Num) {                                   // repr(float): shortest form that reads back
        char buf[64];
        auto done = std::to_chars(buf, buf + sizeof buf, v);
        str.assign(buf, done.ptr);
        if (str.find_first_of(".eEn") == std::string::npos) str += ".0";
    }
    static Json object() { Json j; j.kind = Obj; return j; }
    static Json array() { Json j; j.kind = Arr; return j; }

    const Json& operator[](const std::string& k) const {
        static const Json none;
        if (kind == Obj) for (auto& kv : obj) if (kv.first == k) return kv.second;
        return none;
    }
    Json& set(const std::string& k, Json v) {
        if (kind != Obj) { *this = object(); }
        for (auto& kv : obj) if (kv.first == k) { kv.second = std::move(v); return kv.second; }
        obj.emplace_back(k, std::move(v));
        return obj.back().second;
    }
    void erase(const std::string& k) {
        obj.erase(std::remove_if(obj.begin(), obj.end(), [&](auto& kv) { return kv.first == k; }), obj.end());
    }
    bool has(const std::string& k) const { for (auto& kv : obj) if (kv.first == k) return true; return false; }
    bool is_str() const { return kind == Str; }
    bool is_obj() const { return kind == Obj; }
    bool truthy() const {
        switch (kind) {
            case Null: return false; case Bool: return b; case Num: return num() != 0;
            case Str: return !str.empty(); case Arr: return !arr.empty(); default: return !obj.empty();
        }
    }
    double num() const { return kind == Num ? std::strtod(str.c_str(), nullptr) : 0; }   // 1e400: inf, as float()
    std::string text() const {               // str(value or "") as the Python hooks write it
        if (!truthy()) return "";
        return kind == Str ? str : py::str_of(*this);
    }
};

struct Reader {
    const std::string& s;
    size_t i = 0;
    explicit Reader(const std::string& text) : s(text) {}
    void ws() { while (i < s.size() && (s[i] == ' ' || s[i] == '\n' || s[i] == '\r' || s[i] == '\t')) ++i; }
    char peek() { if (i >= s.size()) throw 0; return s[i]; }
    static void utf8(std::string& out, unsigned c) {
        if (c < 0x80) out += char(c);
        else if (c < 0x800) { out += char(0xC0 | c >> 6); out += char(0x80 | (c & 0x3F)); }
        else if (c < 0x10000) { out += char(0xE0 | c >> 12); out += char(0x80 | (c >> 6 & 0x3F)); out += char(0x80 | (c & 0x3F)); }
        else { out += char(0xF0 | c >> 18); out += char(0x80 | (c >> 12 & 0x3F)); out += char(0x80 | (c >> 6 & 0x3F)); out += char(0x80 | (c & 0x3F)); }
    }
    unsigned hex4() {
        if (i + 4 > s.size()) throw 0;
        unsigned c = std::stoul(s.substr(i, 4), nullptr, 16);
        i += 4;
        return c;
    }
    std::string string() {
        std::string out;
        ++i;
        while (i < s.size() && s[i] != '"') {
            char c = s[i++];
            if (c != '\\') { out += c; continue; }
            if (i >= s.size()) throw 0;
            char e = s[i++];
            switch (e) {
                case 'n': out += '\n'; break;  case 't': out += '\t'; break;  case 'r': out += '\r'; break;
                case 'b': out += '\b'; break;  case 'f': out += '\f'; break;
                case 'u': {
                    unsigned c1 = hex4();
                    if (c1 >= 0xD800 && c1 < 0xDC00 && i + 6 <= s.size() && s[i] == '\\' && s[i + 1] == 'u') {
                        i += 2;
                        unsigned c2 = hex4();
                        if (c2 >= 0xDC00 && c2 < 0xE000) c1 = 0x10000 + ((c1 - 0xD800) << 10) + (c2 - 0xDC00);
                        else i -= 6;                 // not a low surrogate: json.loads keeps both, one at a time
                    }
                    utf8(out, c1);                   // a lone surrogate: three bytes (ED A0..BF ..), as surrogatepass
                    break;
                }
                default: out += e;
            }
        }
        if (i >= s.size()) throw 0;
        ++i;
        return out;
    }
    Json value() {
        ws();
        Json v;
        char c = peek();
        if (c == '{') {
            v.kind = Json::Obj; ++i; ws();
            if (peek() == '}') { ++i; return v; }
            while (true) {
                ws();
                if (peek() != '"') throw 0;
                std::string k = string();
                ws(); if (peek() != ':') throw 0; ++i;
                Json item = value();
                v.set(k, std::move(item));
                ws();
                if (peek() == ',') { ++i; continue; }
                if (peek() != '}') throw 0;
                ++i;
                return v;
            }
        }
        if (c == '[') {
            v.kind = Json::Arr; ++i; ws();
            if (peek() == ']') { ++i; return v; }
            while (true) {
                v.arr.push_back(value());
                ws();
                if (peek() == ',') { ++i; continue; }
                if (peek() != ']') throw 0;
                ++i;
                return v;
            }
        }
        if (c == '"') { v.kind = Json::Str; v.str = string(); return v; }
        if (s.compare(i, 4, "true") == 0) { v.kind = Json::Bool; v.b = true; i += 4; return v; }
        if (s.compare(i, 5, "false") == 0) { v.kind = Json::Bool; i += 5; return v; }
        if (s.compare(i, 4, "null") == 0) { i += 4; return v; }
        v.kind = Json::Num;
        for (const char* word : {"NaN", "Infinity", "-Infinity"})          // json.loads reads these three too
            if (s.compare(i, std::strlen(word), word) == 0) { v.str = word; i += std::strlen(word); return v; }
        while (i < s.size() && std::string("+-0123456789.eE").find(s[i]) != std::string::npos) v.str += s[i++];
        if (v.str.empty()) throw 0;
        return v;
    }
};

inline Json parse(const std::string& text) {
    Reader r(text);
    Json v = r.value();
    return v;
}

inline std::string quote(const std::string& s) {        // json.dumps of a string (ensure_ascii=False)
    std::string out = "\"";
    for (size_t i = 0; i < s.size(); ++i) {
        unsigned char c = static_cast<unsigned char>(s[i]);
        if (c == 0xED && i + 2 < s.size() && (static_cast<unsigned char>(s[i + 1]) & 0xE0) == 0xA0) {
            unsigned u = 0xD000 | (static_cast<unsigned char>(s[i + 1]) & 0x3F) << 6 | (static_cast<unsigned char>(s[i + 2]) & 0x3F);
            char b[8];                                 // a lone surrogate, written as json.dumps writes it: \udXXX
            std::snprintf(b, sizeof b, "\\u%04x", u);
            out += b;
            i += 2;
        } else if (c == '"' || c == '\\') { out += '\\'; out += char(c); }
        else if (c == '\n') out += "\\n";
        else if (c == '\r') out += "\\r";
        else if (c == '\t') out += "\\t";
        else if (c < 0x20) { char b[8]; std::snprintf(b, sizeof b, "\\u%04x", c); out += b; }
        else out += char(c);
    }
    return out + "\"";
}

inline std::string dump(const Json& j) {
    switch (j.kind) {
        case Json::Null: return "null";
        case Json::Bool: return j.b ? "true" : "false";
        case Json::Num: return j.str;
        case Json::Str: return quote(j.str);
        case Json::Arr: {
            std::string out = "[";
            for (size_t i = 0; i < j.arr.size(); ++i) out += (i ? ", " : "") + dump(j.arr[i]);
            return out + "]";
        }
        default: {
            std::string out = "{";
            for (size_t i = 0; i < j.obj.size(); ++i) out += (i ? ", " : "") + quote(j.obj[i].first) + ": " + dump(j.obj[i].second);
            return out + "}";
        }
    }
}

// ---- answers, in the shapes hookkit.py gives --------------------------------------------------------------
inline Json context(const std::string& event, const std::string& text) {
    Json h = Json::object();
    h.set("hookEventName", event);
    h.set("additionalContext", text);
    Json out = Json::object();
    out.set("hookSpecificOutput", h);
    return out;
}
inline Json deny(const std::string& text) {
    Json h = Json::object();
    h.set("hookEventName", "PreToolUse");
    h.set("permissionDecision", "deny");
    h.set("permissionDecisionReason", text);
    Json out = Json::object();
    out.set("hookSpecificOutput", h);
    return out;
}
inline Json block(const std::string& text) {
    Json out = Json::object();
    out.set("decision", "block");
    out.set("reason", text);
    return out;
}

// ---- the event --------------------------------------------------------------------------------------------
inline std::string command(const Json& ev) { return ev["tool_input"]["command"].text(); }
// hookkit.py's from_person: a machine-delivered prompt (task notice, GitHub wake, helper's report, system reminder)
// is no person's words, and its blocks are taken out of a person's prompt.
inline std::string from_person(std::string text) {
    static const char* heads[] = {"[SYSTEM NOTIFICATION", "[Subagent hand-back]"};
    static const std::string space = " \t\r\n\f\v";
    static const char* tags[] = {"task-notification", "wake", "agent-message", "system-reminder", "webhook-payload"};
    size_t lead = text.find_first_not_of(space);
    for (const char* h : heads)
        if (lead != std::string::npos && text.compare(lead, std::char_traits<char>::length(h), h) == 0) return "";
    for (const char* tag : tags) {
        std::string open = std::string("<") + tag, close = std::string("</") + tag + ">";
        while (true) {                       // hookkit.py's _block: the name then '>' or a space, then its close
            size_t start = std::string::npos, end = std::string::npos, at = 0;
            while ((start = text.find(open, at)) != std::string::npos) {
                size_t next = start + open.size();
                if (next < text.size() && (text[next] == '>' || space.find(text[next]) != std::string::npos)) {
                    end = text.find(close, start + 1);
                    break;
                }
                at = start + 1;
            }
            if (start == std::string::npos || end == std::string::npos) break;
            text.erase(start, end + close.size() - start);
        }
    }
    return text;
}

inline std::string prompt(const Json& ev) { return from_person(ev["prompt"].text()); }

// ---- running programs ---------------------------------------------------------------------------------------
#ifdef _WIN32
inline const char* QUIET = " 2>nul";
inline std::string arg(const std::string& s) {               // one argument for cmd.exe
    std::string out = "\"";
    for (char c : s) if (c != '"') out += c;
    return out + "\"";
}
#else
inline const char* QUIET = " 2>/dev/null";
inline std::string arg(const std::string& s) {               // one argument for sh
    std::string out = "'";
    for (char c : s) out += c == '\'' ? std::string("'\\''") : std::string(1, c);
    return out + "'";
}
#endif

inline std::string run(const std::string& line) {            // a command's stdout, "" when it cannot run
    std::string out;
#ifdef _WIN32
    FILE* p = _popen(line.c_str(), "rb");
#else
    FILE* p = popen(line.c_str(), "r");
#endif
    if (!p) return out;
    char buf[4096];
    while (size_t n = fread(buf, 1, sizeof buf, p)) out.append(buf, n);
#ifdef _WIN32
    _pclose(p);
#else
    pclose(p);
#endif
    return out;
}

inline std::string strip(std::string s) {
    size_t a = s.find_first_not_of(" \t\r\n"), b = s.find_last_not_of(" \t\r\n");
    return a == std::string::npos ? "" : s.substr(a, b - a + 1);
}

// git in `top`. Like hookkit.git, git's own GIT_* variables are not passed on: from a git hook they would point
// at another repo. (unsetenv here is this process only.)
inline std::string git(const fs::path& top, const std::string& args) {
    static bool cleaned = false;
    if (!cleaned) {
        cleaned = true;
#ifndef _WIN32
        std::vector<std::string> drop;
        for (char** e = ::environ; *e; ++e) if (std::string(*e).rfind("GIT_", 0) == 0) drop.push_back(std::string(*e).substr(0, std::string(*e).find('=')));
        for (auto& name : drop) unsetenv(name.c_str());
#endif
    }
    return run("git -C " + arg(top.string()) + " " + args + QUIET);
}

inline std::string pathlib(const std::string& s) {         // str(Path(s)) on POSIX: no empty or "." parts, no "/" at
#ifdef _WIN32                                                // the end ("a.txt/" is a.txt); "" is "."
    return s;
#else
    std::string out = s.rfind("//", 0) == 0 && s.rfind("///", 0) != 0 ? "//" : s.rfind("/", 0) == 0 ? "/" : "";
    size_t lead = out.size();
    std::string part;
    for (size_t i = 0; i <= s.size(); ++i) {
        if (i < s.size() && s[i] != '/') { part += s[i]; continue; }
        if (!part.empty() && part != ".") out += (out.size() > lead ? "/" : "") + part;
        part.clear();
    }
    return out.empty() ? "." : out;
#endif
}

inline bool lone_at(const std::string& s, size_t i) {      // a lone surrogate (ED A0..BF xx, as parse keeps it) at i
    return (unsigned char)s[i] == 0xED && i + 2 < s.size() && (s[i + 1] & 0xE0) == 0xA0;
}

inline std::string encoded(const std::string& s, bool strict = false) {   // str.encode("utf-8", "replace"): a lone
    std::string out;                                                      // surrogate is "?"; strict: it raises
    for (size_t i = 0; i < s.size(); ++i) {
        if (!lone_at(s, i)) { out += s[i]; continue; }
        if (strict) throw std::invalid_argument("surrogates not allowed");
        out += '?';
        i += 2;
    }
    return out;
}

inline std::string fs_bytes(const std::string& s) {         // os.fsencode: a lone surrogate (as parse keeps it)
    std::string out;                                         // U+DC80..DCFF is the byte it stands for; others raise
    for (size_t i = 0; i < s.size(); ++i) {
        if (lone_at(s, i)) {
            int cp = 0xD000 | ((s[i + 1] & 0x3F) << 6) | (s[i + 2] & 0x3F);
            if (cp < 0xDC80 || cp > 0xDCFF) throw std::invalid_argument("surrogates not allowed");
            out += char(cp & 0xFF);
            i += 2;
        } else if (s[i] == '\0') {
            throw std::invalid_argument("embedded null byte");          // os.fspath's ValueError
        } else {
            out += s[i];
        }
    }
    return out;
}

inline bool has_surrogate(const std::string& s) {           // str.encode("utf-8") raises: it holds a lone surrogate
    for (size_t i = 0; i < s.size(); ++i) if (lone_at(s, i)) return true;
    return false;
}

inline bool unencodable(const std::string& path) {          // os.fsencode raises: a NUL; on POSIX a surrogate outside
#ifdef _WIN32                                                // \udc80..\udcff (Windows passes any on as UTF-16)
    return path.find('\0') != std::string::npos;
#else
    try { fs_bytes(path); return false; } catch (const std::invalid_argument&) { return true; }
#endif
}

inline fs::path resolve(const fs::path& given) {             // Path.resolve(): absolute, links followed, need not exist
    std::error_code e;
#ifdef _WIN32
    const fs::path& p = given;
#else
    fs::path p = fs_bytes(given.string());
#endif
    if (p.empty()) {                                           // Path("").resolve(): the working folder
        fs::path here = fs::current_path(e);
        return e ? fs::path() : resolve(here);
    }
    fs::path got = fs::weakly_canonical(fs::absolute(p, e), e);
    if (e) got = fs::absolute(p).lexically_normal();
    if (!got.has_filename() && got.has_relative_path()) got = got.parent_path();    // no trailing slash, as Python
    return got;
}

inline fs::path root(const Json& ev) {                       // the checkout the session works in
    // Path(cwd).resolve() raises (the hook fails, no answer) for a cwd that is not a str, holds a NUL, or that the
    // system cannot be handed
    if (ev["cwd"].truthy() && !ev["cwd"].is_str()) throw 0;
    std::string cwd = ev["cwd"].text();
    if (unencodable(cwd)) throw 0;
    if (cwd.empty()) { const char* d = std::getenv("CLAUDE_PROJECT_DIR"); cwd = d ? d : "."; }
    fs::path start = resolve(cwd);
    std::string top = strip(git(start, "rev-parse --show-toplevel"));
    return top.empty() ? start : fs::path(top);
}

inline fs::path home(const fs::path& top) {                  // the checkout's git folder, or .claude/ with no git
    std::string found = strip(git(top, "rev-parse --absolute-git-dir"));
    return found.empty() ? top / ".claude" : fs::path(found);
}

inline std::string read_file(const fs::path& p, bool* ok = nullptr) {    // a folder is no file (Python: OSError)
    std::error_code e;
    std::ifstream f(p, std::ios::binary);
    if (ok) *ok = false;
    if (!f || fs::is_directory(p, e)) return std::string();
    try {
        std::string text((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
        if (ok) *ok = true;
        return text;
    } catch (...) {                                  // libstdc++ throws where read() fails
        return std::string();
    }
}

inline bool write_file(const fs::path& p, const std::string& text) {
    std::error_code e;
    fs::create_directories(p.parent_path(), e);
    std::ofstream f(p, std::ios::binary);
    f << text;
    return bool(f);
}

inline Json load(const fs::path& top, const std::string& name) {     // hookkit.load: {} when missing or broken
    bool ok = false;
    std::string text = read_file(home(top) / name, &ok);
    if (!ok) return Json::object();
    try { Json j = parse(text); return j.kind == Json::Null ? Json::object() : j; } catch (...) { return Json::object(); }
}

inline void save(const fs::path& top, const std::string& name, const Json& value) {
    write_file(home(top) / name, dump(value));
}

inline std::string rel_to(const fs::path& path, const fs::path& top, bool* inside) {   // relative_to().as_posix()
    fs::path a, b;
    try {
        a = resolve(path), b = resolve(top);
    } catch (const std::invalid_argument&) {               // a path Python cannot encode: its ValueError, caught
        *inside = false;
        return "";
    }
    auto ai = a.begin(), bi = b.begin();
    for (; bi != b.end(); ++ai, ++bi) if (ai == a.end() || *ai != *bi) { *inside = false; return ""; }
    fs::path rest;
    for (; ai != a.end(); ++ai) if (!ai->empty()) rest /= *ai;   // "a.py/" ends in an empty part: pathlib has none
    *inside = true;
    return rest.generic_string().empty() ? "." : rest.generic_string();
}

// ---- splitting commands ------------------------------------------------------------------------------------
inline std::vector<std::string> parts(const std::string& command) {   // re.split(r"&&|\|\||[;|\n]", command)
    std::vector<std::string> out(1);
    for (size_t i = 0; i < command.size(); ++i) {
        char c = command[i];
        if ((c == '&' || c == '|') && i + 1 < command.size() && command[i + 1] == c) { out.emplace_back(); ++i; }
        else if (c == ';' || c == '|' || c == '\n') out.emplace_back();
        else out.back() += c;
    }
    return out;
}

inline bool shsplit(const std::string& s, std::vector<std::string>& words) {   // shlex.split; false where it raises
    words.clear();
    std::string w;
    bool in = false;
    for (size_t i = 0; i < s.size(); ++i) {
        char c = s[i];
        if (c == ' ' || c == '\t' || c == '\n' || c == '\r') { if (in) { words.push_back(w); w.clear(); in = false; } continue; }
        if (c == '#' && !in) break;
        in = true;
        if (c == '\'') {
            size_t j = s.find('\'', i + 1);
            if (j == std::string::npos) return false;
            w += s.substr(i + 1, j - i - 1); i = j;
        } else if (c == '"') {
            ++i;
            while (i < s.size() && s[i] != '"') {
                if (s[i] == '\\' && i + 1 < s.size() && std::string("\\\"$`\n").find(s[i + 1]) != std::string::npos) ++i;
                w += s[i++];
            }
            if (i >= s.size()) return false;
        } else if (c == '\\') {
            if (i + 1 >= s.size()) return false;
            w += s[++i];
        } else {
            w += c;
        }
    }
    if (in) words.push_back(w);
    return true;
}

inline std::string getenv_or(const char* name, const std::string& fallback) {   // os.environ.get(name) or fallback
#ifdef _WIN32
    std::wstring wide(name, name + std::strlen(name));            // the variable as UTF-8, as Python reads it, not
    const wchar_t* w = _wgetenv(wide.c_str());                    // in the console's code page
    if (!w || !*w) return fallback;
    std::string out;
    for (size_t i = 0; w[i]; ++i) {
        unsigned c = static_cast<unsigned>(w[i]);
        if (c >= 0xD800 && c < 0xDC00 && w[i + 1] >= 0xDC00 && w[i + 1] < 0xE000)
            c = 0x10000 + ((c - 0xD800) << 10) + (static_cast<unsigned>(w[++i]) - 0xDC00);
        if (c < 0x80) out += char(c);
        else if (c < 0x800) { out += char(0xC0 | c >> 6); out += char(0x80 | (c & 0x3F)); }
        else if (c < 0x10000) { out += char(0xE0 | c >> 12); out += char(0x80 | (c >> 6 & 0x3F)); out += char(0x80 | (c & 0x3F)); }
        else { out += char(0xF0 | c >> 18); out += char(0x80 | (c >> 12 & 0x3F)); out += char(0x80 | (c >> 6 & 0x3F));
               out += char(0x80 | (c & 0x3F)); }
    }
    return out;
#else
    const char* v = std::getenv(name);
    return v && *v ? v : fallback;
#endif
}

inline void setenv_to(const char* name, const std::string& value) {    // this process and what it runs, only
#ifdef _WIN32
    _putenv_s(name, value.c_str());
#else
    ::setenv(name, value.c_str(), 1);
#endif
}

inline void unsetenv_of(const char* name) {
#ifdef _WIN32
    _putenv_s(name, "");
#else
    ::unsetenv(name);
#endif
}

inline fs::path temp_dir() {                                  // tempfile.gettempdir(): TMPDIR, TEMP, TMP, then the system's
    for (const char* name : {"TMPDIR", "TEMP", "TMP"}) {
        const char* v = std::getenv(name);
        std::error_code e;
        if (v && *v && fs::is_directory(v, e)) return fs::path(v);
    }
    std::error_code e;
    fs::path p = fs::temp_directory_path(e);
    return e ? fs::path(".") : p;
}

inline std::vector<std::string> words(const std::string& s) {           // str.split(): runs of whitespace
    std::vector<std::string> out;
    std::istringstream in(s);
    for (std::string w; in >> w;) out.push_back(w);
    return out;
}

inline std::string join(const std::vector<std::string>& w, const std::string& by = " ") {
    std::string out;
    for (size_t i = 0; i < w.size(); ++i) out += (i ? by : "") + w[i];
    return out;
}

inline std::string cut_chars(const std::string& s, size_t n) {          // s[:n] in characters, not bytes (UTF-8)
    size_t at = 0, count = 0;
    while (at < s.size() && count < n) {
        unsigned char c = static_cast<unsigned char>(s[at]);
        at += c < 0x80 ? 1 : c < 0xE0 ? 2 : c < 0xF0 ? 3 : 4;
        ++count;
    }
    return s.substr(0, std::min(at, s.size()));
}

inline std::string session_file(const Json& ev) {     // re.sub(r"[^A-Za-z0-9_-]", "", session_id)[:80] or "none"
    std::string out;
    for (char c : ev["session_id"].text())
        if (std::isalnum(static_cast<unsigned char>(c)) || c == '_' || c == '-') out += c;
    out = out.substr(0, 80);
    return out.empty() ? "none" : out;
}

// ---- hashes: hashlib.sha1 / sha256 hexdigest, for fingerprints only ------------------------------------------
namespace hash_detail {
inline uint32_t rotl(uint32_t x, int n) { return (x << n) | (x >> (32 - n)); }
inline uint32_t rotr(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
inline std::string padded(const std::string& data) {
    std::string m = data;
    uint64_t bits = uint64_t(data.size()) * 8;
    m += char(0x80);
    while (m.size() % 64 != 56) m += char(0);
    for (int i = 7; i >= 0; --i) m += char((bits >> (8 * i)) & 0xff);
    return m;
}
inline uint32_t word_at(const std::string& m, size_t i) {
    return uint32_t(uint8_t(m[i])) << 24 | uint32_t(uint8_t(m[i + 1])) << 16 | uint32_t(uint8_t(m[i + 2])) << 8 |
           uint32_t(uint8_t(m[i + 3]));
}
inline std::string hex(const uint32_t* h, int n) {
    static const char* d = "0123456789abcdef";
    std::string out;
    for (int i = 0; i < n; ++i) for (int s = 28; s >= 0; s -= 4) out += d[(h[i] >> s) & 0xf];
    return out;
}
}  // namespace hash_detail

inline std::string sha1(const std::string& data) {
    using namespace hash_detail;
    uint32_t h[5] = {0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0};
    std::string m = padded(data);
    for (size_t at = 0; at < m.size(); at += 64) {
        uint32_t w[80];
        for (int i = 0; i < 16; ++i) w[i] = word_at(m, at + 4 * i);
        for (int i = 16; i < 80; ++i) w[i] = rotl(w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16], 1);
        uint32_t a = h[0], b = h[1], c = h[2], d = h[3], e = h[4];
        for (int i = 0; i < 80; ++i) {
            uint32_t f, k;
            if (i < 20) { f = (b & c) | (~b & d); k = 0x5A827999; }
            else if (i < 40) { f = b ^ c ^ d; k = 0x6ED9EBA1; }
            else if (i < 60) { f = (b & c) | (b & d) | (c & d); k = 0x8F1BBCDC; }
            else { f = b ^ c ^ d; k = 0xCA62C1D6; }
            uint32_t t = rotl(a, 5) + f + e + k + w[i];
            e = d; d = c; c = rotl(b, 30); b = a; a = t;
        }
        h[0] += a; h[1] += b; h[2] += c; h[3] += d; h[4] += e;
    }
    return hex(h, 5);
}

inline std::string sha256(const std::string& data) {
    using namespace hash_detail;
    static const uint32_t k[64] = {
        0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98,
        0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786,
        0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8,
        0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
        0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819,
        0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a,
        0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7,
        0xc67178f2};
    uint32_t h[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
    std::string m = padded(data);
    for (size_t at = 0; at < m.size(); at += 64) {
        uint32_t w[64];
        for (int i = 0; i < 16; ++i) w[i] = word_at(m, at + 4 * i);
        for (int i = 16; i < 64; ++i) {
            uint32_t s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >> 3);
            uint32_t s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16] + s0 + w[i - 7] + s1;
        }
        uint32_t a = h[0], b = h[1], c = h[2], d = h[3], e = h[4], f = h[5], g = h[6], hh = h[7];
        for (int i = 0; i < 64; ++i) {
            uint32_t t1 = hh + (rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)) + ((e & f) ^ (~e & g)) + k[i] + w[i];
            uint32_t t2 = (rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)) + ((a & b) ^ (a & c) ^ (b & c));
            hh = g; g = f; f = e; e = d + t1; d = c; c = b; b = a; a = t1 + t2;
        }
        h[0] += a; h[1] += b; h[2] += c; h[3] += d; h[4] += e; h[5] += f; h[6] += g; h[7] += hh;
    }
    return hex(h, 8);
}

// ---- the registry: ghm <name> runs the hook ported from <name>.py -------------------------------------------
using Hook = std::function<Json(const Json&, const std::vector<std::string>&)>;
inline std::map<std::string, Hook>& hooks() { static std::map<std::string, Hook> all; return all; }
struct Register { Register(const char* name, Hook h) { hooks()[name] = std::move(h); } };

// hookkit.py's commands(): every simple command a shell line runs, each an argv with wrappers dropped and argv[0] a
// bare name; {OPAQUE} for code that cannot be read. In shell.cpp.
extern const char* const OPAQUE;
std::vector<std::vector<std::string>> commands(const std::string& command, bool slashes = false);

}  // namespace kit

// Python 3.13's Unicode, for a port that reads text as `re` and `str` do. The tables and these are in guide.cpp.
namespace py {
using Cps = std::vector<int32_t>;        // a str: its code points
Cps decode(const std::string& s);        // bytes.decode("utf-8", errors="replace")
bool word(int32_t c);                    // \w
bool space(int32_t c);                   // \s
bool digit(int32_t c);                   // \d
int32_t fold(int32_t c);                 // what re.IGNORECASE compares
std::string encode(const Cps& cps);      // str.encode("utf-8")
std::string lower(const std::string& s); // str.lower(), but a last capital sigma becomes the usual small one
std::string strip(const std::string& s, bool right = true);   // str.strip() / str.lstrip()
std::vector<std::string> split(const std::string& s);         // str.split()
std::string shadow(const std::string& s);   // one ASCII character a code point, of its class to re: \d 0, \w Z, \s
                                            // a space, else ~; a std::regex with ASCII literals then matches as re does
std::string sub(const std::regex& re, const std::string& text, const std::string& repl);   // re.sub, on shadow()
bool search(const std::regex& re, const std::string& text, std::vector<std::string>* groups);  // re.search, on shadow()
bool to_int(const std::string& s, long long* out);            // int(s): false where int() raises ValueError
bool isdigit(const std::string& s);                           // str.isdigit(): \d, and digits such as ² that int() refuses
}  // namespace py

#define GHM_HOOK(name) \
    static kit::Json name##_reply(const kit::Json& ev, const std::vector<std::string>& args); \
    static kit::Register name##_registered(#name, name##_reply); \
    static kit::Json name##_reply([[maybe_unused]] const kit::Json& ev, [[maybe_unused]] const std::vector<std::string>& args)
