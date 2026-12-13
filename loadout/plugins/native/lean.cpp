// ghm-lean's hooks in C++: each GHM_HOOK(name) does what loadout/kits/.../<name>.py does; that file is the rule
// and parity.py (cases_lean.py) proves the two agree. Written by hand; see README.md.
//
// Ported first: the hooks that run on every tool call, where Python's ~40 ms start is paid most often.
//   watch_silence  PostToolUse, every tool: a session silent to the owner for 5 minutes is told to say one line.

#include "hookkit.hpp"

#include <chrono>
#include <cmath>
#include <ctime>
#include <fstream>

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

std::string py_str(const Json& v) {                               // str(value) for a dict key
    if (v.kind == Json::Null) return "None";
    if (v.kind == Json::Str) return v.str;
    if (v.kind == Json::Bool) return v.b ? "True" : "False";
    if (v.kind == Json::Num) return v.str;
    raise();                                                      // a list or dict as a session id: not met
}

}  // namespace

// ---- kits/watch/watch/watch.silence --------------------------------------------------------------------------
GHM_HOOK(watch_silence) {
    if (!args.empty() && args[0] == "--selftest") return Json();
    std::string path = py_str(ev["transcript_path"]);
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
                            !entry["isMeta"].truthy();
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
