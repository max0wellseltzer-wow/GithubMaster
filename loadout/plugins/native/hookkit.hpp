// hookkit.hpp: kits/hookkit.py for C++. What every native hook needs: read the event, run git, find the checkout
// and its git folder, keep small JSON state there, and answer in the shapes Claude Code reads. C++17, standard
// library only. Written by hand; see README.md beside it.
//
// A native hook does exactly what its Python file does (the Python file is the rule, and parity.py proves the
// two agree). Like hookkit.run, a failure is silent: exit 0, nothing printed.

#pragma once

#include <cctype>
#include <random>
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
#include <memory>
#include <regex>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>

#ifndef _WIN32
extern "C" char** environ;                                    // POSIX: the process's variables (unistd.h may not declare it)
#else
extern "C" __declspec(dllimport) unsigned long __stdcall GetLongPathNameW(const wchar_t*, wchar_t*, unsigned long);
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

    // Where a key is in obj; obj.size() when it is not there. A small object is looked through; a big one keeps an
    // index (key -> place), made when it is first asked and added to by set(). Every key was looked for by going
    // through all the keys before it: an event of 100,000 keys held a native hook for 23.7 s where hookkit.py takes
    // 0.13 s (attack round 13). The index is made again whenever its size is not obj's (erase, or code that adds to
    // obj itself), so it never answers for a list it was not made from. It is kept behind a pointer that only a big
    // object fills: held in every value it cost each one 56 bytes, and an event of a million small values took half
    // as much memory again (81 MB against 54 MB, measured after round 13's fix). A copy does not take the index
    // along (it makes its own when asked); a move does.
    struct Index {
        std::unique_ptr<std::unordered_map<std::string, size_t>> map;
        Index() = default;
        Index(const Index&) {}
        Index(Index&&) noexcept = default;
        Index& operator=(const Index&) { map.reset(); return *this; }
        Index& operator=(Index&&) noexcept = default;
    };
    mutable Index index;
    static_assert(sizeof(Index) <= sizeof(void*), "the index of a big object costs every other value one pointer, no more");
    size_t find(const std::string& k) const {
        if (obj.size() < 32) {
            for (size_t n = 0; n < obj.size(); ++n) if (obj[n].first == k) return n;
            return obj.size();
        }
        if (!index.map) index.map = std::make_unique<std::unordered_map<std::string, size_t>>();
        auto& where = *index.map;
        if (where.size() != obj.size()) {
            where.clear();
            for (size_t n = 0; n < obj.size(); ++n) where.emplace(obj[n].first, n);
        }
        auto it = where.find(k);
        return it == where.end() || it->second >= obj.size() || obj[it->second].first != k ? obj.size() : it->second;
    }
    const Json& operator[](const std::string& k) const {
        static const Json none;
        size_t n = kind == Obj ? find(k) : obj.size();
        return kind == Obj && n < obj.size() ? obj[n].second : none;
    }
    Json& set(const std::string& k, Json v) {
        if (kind != Obj) { *this = object(); }
        size_t n = find(k);
        if (n < obj.size()) { obj[n].second = std::move(v); return obj[n].second; }
        obj.emplace_back(k, std::move(v));
        if (index.map && index.map->size() + 1 == obj.size() && obj.size() > 32) index.map->emplace(k, obj.size() - 1);    // in step: one more
        return obj.back().second;
    }
    void erase(const std::string& k) {
        obj.erase(std::remove_if(obj.begin(), obj.end(), [&](auto& kv) { return kv.first == k; }), obj.end());
        index.map.reset();
    }
    bool has(const std::string& k) const { return find(k) < obj.size(); }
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

// Levels of nesting read from an event or a state file: hookkit.py MAX_NEST. value() calls itself once per level,
// so text nested a few hundred thousand deep ended the program with a signal instead of an answer (found 2026-12-04
// through a CI run on Python 3.14, where json.loads no longer stops at such text by itself).
const int MAX_NEST = 900;
// Digits of a whole number json.loads reads: Python's int() refuses a longer one (sys.int_max_str_digits, 4300 as
// shipped), and the event is then {} there. A number with a fraction or an exponent is a float and has no such bound.
const size_t MAX_INT_DIGITS = 4300;

struct Reader {
    const std::string& s;
    size_t i = 0;
    int depth = 0;
    struct Level {                           // one more level while it lives; more than MAX_NEST is unreadable text
        int& d;
        explicit Level(int& depth) : d(depth) { if (++d > MAX_NEST) { --d; throw 0; } }
        ~Level() { --d; }
    };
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
        for (size_t k = i; k < i + 4; ++k)           // four hex digits and nothing else, as json.loads reads it: stoul
            if (!std::isxdigit(static_cast<unsigned char>(s[k]))) throw 0;      // alone takes " 1a" and "+1a2" too
        unsigned c = std::stoul(s.substr(i, 4), nullptr, 16);
        i += 4;
        return c;
    }
    std::string string() {
        std::string out;
        ++i;
        while (i < s.size() && s[i] != '"') {
            char c = s[i++];
            if (static_cast<unsigned char>(c) < 0x20) throw 0;      // a raw control character: json.loads refuses it
            if (c != '\\') { out += c; continue; }
            if (i >= s.size()) throw 0;
            char e = s[i++];
            switch (e) {
                case 'n': out += '\n'; break;  case 't': out += '\t'; break;  case 'r': out += '\r'; break;
                case 'b': out += '\b'; break;  case 'f': out += '\f'; break;
                case '"': case '\\': case '/': out += e; break;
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
                default: throw 0;                   // no such escape ("\x41" was read as "x41"; json.loads refuses it)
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
            Level level(depth);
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
            Level level(depth);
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
        v.kind = Json::Num;                  // a number as json.loads reads one, no more and no less (attack round 8: any
        size_t from = i;                     // run of +-0123456789.eE was taken, so `-`, `01` and `1.` were numbers here
        auto digits = [&] { size_t at = i; while (i < s.size() && s[i] >= '0' && s[i] <= '9') ++i; return i - at; };
        if (s.compare(i, 3, "NaN") == 0) { i += 3; v.str = "NaN"; return v; }       // and the three words Python's reader
        if (s.compare(i, 8, "Infinity") == 0) { i += 8; v.str = "Infinity"; return v; }       // takes beyond the standard
        if (s.compare(i, 9, "-Infinity") == 0) { i += 9; v.str = "-Infinity"; return v; }
        if (i < s.size() && s[i] == '-') ++i;
        if (i < s.size() && s[i] == '0') ++i;                      // a lone 0, or 1-9 and then digits: no leading zero
        else if (digits() == 0) throw 0;
        bool whole = true;
        if (i < s.size() && s[i] == '.') { ++i; whole = false; if (digits() == 0) throw 0; }
        if (i < s.size() && (s[i] == 'e' || s[i] == 'E')) {
            ++i; whole = false;
            if (i < s.size() && (s[i] == '+' || s[i] == '-')) ++i;
            if (digits() == 0) throw 0;
        }
        v.str = s.substr(from, i - from);
        if (whole && v.str.size() - (v.str[0] == '-') > MAX_INT_DIGITS) throw 0;    // int() of more digits is an error there
        return v;
    }
};

// True when `text` is UTF-8 as Python's strict decoder reads it: no stray or missing continuation byte, no longer
// form of a shorter character, no half of a surrogate pair, nothing past U+10FFFF. An event comes in on stdin and
// Python decodes it before json.loads sees it (in a UTF-8 locale: any other byte is an error there and the event is
// {}); a state file is decoded the same way by hookkit.load. Bytes that are not UTF-8 were acted on here as they
// came (attack round 8).
inline bool utf8_ok(const std::string& text) {
    size_t i = 0, n = text.size();
    auto cont = [&](size_t at) { return at < n && (static_cast<unsigned char>(text[at]) & 0xC0) == 0x80; };
    while (i < n) {
        unsigned char c = static_cast<unsigned char>(text[i]);
        if (c < 0x80) { ++i; continue; }
        unsigned char next = i + 1 < n ? static_cast<unsigned char>(text[i + 1]) : 0;
        if (c >= 0xC2 && c <= 0xDF) { if (!cont(i + 1)) return false; i += 2; }
        else if (c >= 0xE0 && c <= 0xEF) {
            if (!cont(i + 1) || !cont(i + 2) || (c == 0xE0 && next < 0xA0) || (c == 0xED && next > 0x9F)) return false;
            i += 3;
        }
        else if (c >= 0xF0 && c <= 0xF4) {
            if (!cont(i + 1) || !cont(i + 2) || !cont(i + 3) || (c == 0xF0 && next < 0x90) || (c == 0xF4 && next > 0x8F)) return false;
            i += 4;
        }
        else return false;
    }
    return true;
}

inline Json parse(const std::string& text) {          // json.loads: one value, and nothing but blank space after it
    Reader r(text);
    Json v = r.value();
    r.ws();
    if (r.i != text.size()) throw 0;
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
// hookkit.py's _cut: text without its <tag ...>...</tag> blocks, the first cut again and again until none is left.
// One pass, as there: what is kept is collected, and after a cut only its last open.size() bytes are searched again.
inline std::string cut_blocks(const std::string& text, const std::string& tag) {
    static const std::string space = " \t\r\n\f\v";
    const std::string open = "<" + tag, close = "</" + tag + ">";
    auto ends_name = [&](const std::string& s, size_t i) {     // the name then '>' or a space
        return i < s.size() && (s[i] == '>' || space.find(s[i]) != std::string::npos);
    };
    std::string kept;
    size_t at = 0;
    while (true) {
        size_t seam = std::min(kept.size(), open.size()), base = kept.size() - seam, start = std::string::npos;
        std::string head = kept.substr(base) + text.substr(at, open.size() + 1);
        for (size_t p = 0; p < seam && start == std::string::npos; ++p)
            if (head.compare(p, open.size(), open) == 0 && ends_name(head, p + open.size())) start = p;
        size_t end;
        if (start != std::string::npos) {                      // an opening tag the last cut joined together
            if ((end = text.find(close, at)) == std::string::npos) break;
            kept.resize(base + start);
        } else {
            start = text.find(open, at);
            while (start != std::string::npos && !ends_name(text, start + open.size())) start = text.find(open, start + 1);
            end = start == std::string::npos ? start : text.find(close, start + 1);
            if (end == std::string::npos) break;               // no block, or an opening tag that is never closed
            kept.append(text, at, start - at);
        }
        at = end + close.size();
    }
    return kept.append(text, at, std::string::npos);
}

// hookkit.py's from_person: a machine-delivered prompt (task notice, GitHub wake, helper's report, system reminder)
// is no person's words, and its blocks are taken out of a person's prompt.
static const char* tags[] = {"task-notification", "wake", "agent-message", "system-reminder", "webhook-payload"};
// hookkit.py's machine_left: the text still holds a machine tag, opening or closing, in any case of the letters A to Z
// (bytes are lowered one by one, so no other character changes). The name ends at '>', a space or the end of the text.
inline bool machine_left(const std::string& text) {
    static const std::string space = " \t\r\n\f\v";
    std::string low = text;
    for (char& c : low) if (c >= 'A' && c <= 'Z') c = char(c - 'A' + 'a');
    for (const char* tag : tags)
        for (const std::string& mark : {std::string("<") + tag, std::string("</") + tag})
            for (size_t at = low.find(mark); at != std::string::npos; at = low.find(mark, at + 1)) {
                size_t next = at + mark.size();
                if (next == low.size() || low[next] == '>' || space.find(low[next]) != std::string::npos) return true;
            }
    return false;
}
inline std::string from_person(std::string text) {
    static const char* heads[] = {"[SYSTEM NOTIFICATION", "[Subagent hand-back]"};
    static const std::string space = " \t\r\n\f\v";
    auto headed = [&](const std::string& t) {
        size_t lead = t.find_first_not_of(space);
        for (const char* h : heads)
            if (lead != std::string::npos && t.compare(lead, std::char_traits<char>::length(h), h) == 0) return true;
        return false;
    };
    if (headed(text)) return "";
    for (const char* tag : tags) text = cut_blocks(text, tag);
    // what is left is a person's words only when nothing machine is left in it (hookkit.py from_person, round 7)
    return headed(text) || machine_left(text) ? "" : text;
}

inline std::string prompt(const Json& ev) {            // hookkit.prompt: a prompt that is not text is no prompt
    const Json& said = ev["prompt"];
    return said.kind == Json::Str ? from_person(said.str) : "";
}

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
    // A line that holds a NUL is never handed to the shell: popen reads it as C text, which ends there, inside the quotes
    // around a folder's name, and the shell then printed "Unterminated quoted string" for an event whose cwd held one
    // (attack round 12; the Python kit raises on such a folder and its hook ends in silence).
    if (line.find('\0') != std::string::npos) return out;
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

// hookkit.named: the path git printed is its answer less the ONE line feed git puts after it. strip() took a folder
// name's own last space with it: a checkout in `proj ` was read as its neighbour `proj`, and state was written into
// the neighbour's git folder (attack round 15). A carriage return before that line feed is part of the name, as it is
// to git: with it dropped, a checkout in `proj<CR>` was read as its neighbour `proj` (attack round 16). On Windows
// alone it goes too: no file name there holds one, and a pipe may.
inline std::string named(std::string s) {
    if (!s.empty() && s.back() == '\n') {
        s.pop_back();
#ifdef _WIN32
        if (!s.empty() && s.back() == '\r') s.pop_back();
#endif
    }
    return s;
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
    return run("git -c core.quotepath=false -C " + arg(top.string()) + " " + args + QUIET);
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

#ifdef _WIN32
inline fs::path long_names(const fs::path& p) {              // a short name (RUNNER~1) is the long one (runneradmin), as Python and git
    std::wstring full(32768, L'\0');                          // say it; the part that does not exist yet stays as written
    for (fs::path is = p, rest;; rest = rest.empty() ? is.filename() : is.filename() / rest, is = is.parent_path()) {
        unsigned long n = GetLongPathNameW(is.c_str(), full.data(), 32768);
        if (n && n < 32768) return rest.empty() ? fs::path(full.substr(0, n)) : full.substr(0, n) / rest;
        if (!is.has_relative_path()) return p;
    }
}
#endif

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
#ifdef _WIN32
    got = long_names(got);
#endif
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
    std::string top = named(git(start, "rev-parse --show-toplevel"));
    return top.empty() ? start : fs::path(top);
}

inline fs::path home(const fs::path& top) {                  // the checkout's git folder, or .claude/ with no git
    std::string found = named(git(top, "rev-parse --absolute-git-dir"));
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

const std::uintmax_t MAX_STATE = 16u * 1024u * 1024u;          // hookkit.MAX_STATE: bytes of one state file that are ever read

// hookkit.load: {} when missing or broken. As hookkit.state_bytes: only a plain file of its own (not a link, a pipe or a
// device: a clone or an archive can carry anything at a name in .claude/, where the state sits when git names no folder)
// and never one over MAX_STATE bytes. The kind and size are asked before the file is opened; the Python side asks
// the open file itself, which this portable code cannot.
// hookkit.own_home: where the state folder is a LINK (git names none and an archive carried `.claude` as one) there is
// no state: nothing is read, nothing written. Nor where its parent folder is missing (attack round 10: an event whose
// cwd did not exist made the folders above it).
inline bool own_home(const fs::path& where) {
    std::error_code e;
    if (fs::symlink_status(where, e).type() == fs::file_type::symlink) return false;
    return fs::is_directory(where.parent_path(), e);
}

inline Json load(const fs::path& top, const std::string& name) {
    if (!own_home(home(top))) return Json::object();
    fs::path p = home(top) / name;
    std::error_code e;
    if (fs::symlink_status(p, e).type() != fs::file_type::regular || e) return Json::object();
    std::uintmax_t size = fs::file_size(p, e);
    if (e || size > MAX_STATE) return Json::object();
    bool ok = false;
    std::string text = read_file(p, &ok);
    if (!ok) return Json::object();
    if (!utf8_ok(text)) return Json::object();           // hookkit.load decodes strictly: bytes that are not UTF-8 are no store
    try { Json j = parse(text); return j.is_obj() ? j : Json::object(); } catch (...) { return Json::object(); }   // another kind
}                                                                                  // of JSON is the default, as in hookkit.load

// hookkit.save / hookkit.put: written whole to a new file beside it, then moved into place: never through a link
// someone left at the name, never into a pipe.
inline void save(const fs::path& top, const std::string& name, const Json& value) {
    if (!own_home(home(top))) return;
    fs::path p = home(top) / name, fresh = p;
    std::random_device seed;
    fresh += "." + std::to_string(seed()) + std::to_string(seed()) + ".tmp";
    std::error_code e;
    if (!write_file(fresh, dump(value))) { fs::remove(fresh, e); return; }
    fs::rename(fresh, p, e);
    if (e) fs::remove(fresh, e);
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
std::vector<std::vector<std::string>> typed(const std::string& command);     // mainpush_refuse.py's typed(): paths kept
std::string posix(const std::string& command);                               // a PowerShell line in Bash words
std::vector<std::pair<std::string, bool>> lines(const Json& ev);             // mainpush_refuse.py's lines(), through as_bash()
bool fits(const std::string& name, const std::string& pattern);              // fnmatch.fnmatchcase(name, pattern)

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
