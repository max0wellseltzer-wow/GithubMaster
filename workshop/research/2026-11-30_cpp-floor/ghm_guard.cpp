// ghm_guard: three of ghm-guard's PreToolUse guards (mainpush.refuse, envdump.refuse, bigwrite.cap) in one
// native program, as a proof that a C++ floor gives the same answers faster. Written by hand; C++17, standard
// library only, one file.
//
//   g++ -O2 -std=c++17 -o ghm_guard ghm_guard.cpp          (Windows: the same with MinGW, or cl /O2 /std:c++17)
//   ghm_guard < event.json                                   prints a deny like the Python hooks, or nothing
//
// Same rules as the Python files (loadout/guards/<name>/<name>.<variant>/*.py), read there. Like hookkit.run,
// any failure is silent: exit 0, nothing printed, the session goes on as if the guard were not there.
// compare.py runs both on the same events and times them.

#include <cstdio>
#include <iostream>
#include <iterator>
#include <map>
#include <memory>
#include <regex>
#include <string>
#include <vector>

// ---- the smallest JSON reader that reads a hook event -----------------------------------------------------
struct Json {
    enum Kind { Null, Bool, Num, Str, Arr, Obj } kind = Null;
    std::string str;
    bool b = false;
    std::vector<Json> arr;
    std::map<std::string, Json> obj;
    const Json& operator[](const std::string& k) const {
        static const Json none;
        auto it = obj.find(k);
        return kind == Obj && it != obj.end() ? it->second : none;
    }
};

struct Reader {
    const std::string& s;
    size_t i = 0;
    explicit Reader(const std::string& text) : s(text) {}
    void ws() { while (i < s.size() && (s[i] == ' ' || s[i] == '\n' || s[i] == '\r' || s[i] == '\t')) ++i; }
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
        ++i;                                                   // the opening quote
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
                        c1 = 0x10000 + ((c1 - 0xD800) << 10) + (c2 - 0xDC00);
                    }
                    utf8(out, c1);
                    break;
                }
                default: out += e;                              // \" \\ \/
            }
        }
        if (i >= s.size()) throw 0;
        ++i;
        return out;
    }
    Json value() {
        ws();
        if (i >= s.size()) throw 0;
        Json v;
        char c = s[i];
        if (c == '{') {
            v.kind = Json::Obj; ++i; ws();
            if (s[i] == '}') { ++i; return v; }
            while (true) {
                ws();
                std::string k = string();
                ws(); if (s[i++] != ':') throw 0;
                v.obj[k] = value();
                ws();
                if (s[i] == ',') { ++i; continue; }
                if (s[i++] != '}') throw 0;
                return v;
            }
        }
        if (c == '[') {
            v.kind = Json::Arr; ++i; ws();
            if (s[i] == ']') { ++i; return v; }
            while (true) {
                v.arr.push_back(value());
                ws();
                if (s[i] == ',') { ++i; continue; }
                if (s[i++] != ']') throw 0;
                return v;
            }
        }
        if (c == '"') { v.kind = Json::Str; v.str = string(); return v; }
        if (s.compare(i, 4, "true") == 0) { v.kind = Json::Bool; v.b = true; i += 4; return v; }
        if (s.compare(i, 5, "false") == 0) { v.kind = Json::Bool; i += 5; return v; }
        if (s.compare(i, 4, "null") == 0) { i += 4; return v; }
        v.kind = Json::Num;
        while (i < s.size() && std::string("+-0123456789.eE").find(s[i]) != std::string::npos) v.str += s[i++];
        if (v.str.empty()) throw 0;
        return v;
    }
};

std::string quote(const std::string& s) {                    // a JSON string, as json.dumps writes it
    std::string out = "\"";
    for (unsigned char c : s) {
        if (c == '"' || c == '\\') { out += '\\'; out += char(c); }
        else if (c == '\n') out += "\\n";
        else if (c < 0x20) { char b[8]; std::snprintf(b, sizeof b, "\\u%04x", c); out += b; }
        else out += char(c);
    }
    return out + "\"";
}

std::string deny(const std::string& why) {
    return "{\"hookSpecificOutput\": {\"hookEventName\": \"PreToolUse\", \"permissionDecision\": \"deny\", "
           "\"permissionDecisionReason\": " + quote(why) + "}}";
}

// ---- what hookkit gives the Python guards -----------------------------------------------------------------
std::vector<std::string> parts(const std::string& command) {   // re.split(r"&&|\|\||[;|\n]", command)
    std::vector<std::string> out(1);
    for (size_t i = 0; i < command.size(); ++i) {
        char c = command[i];
        if ((c == '&' || c == '|') && i + 1 < command.size() && command[i + 1] == c) { out.emplace_back(); ++i; }
        else if (c == ';' || c == '|' || c == '\n') out.emplace_back();
        else out.back() += c;
    }
    return out;
}

bool shsplit(const std::string& s, std::vector<std::string>& words) {   // shlex.split: false where it raises
    words.clear();
    std::string w;
    bool in = false;
    for (size_t i = 0; i < s.size(); ++i) {
        char c = s[i];
        if (c == ' ' || c == '\t' || c == '\n' || c == '\r') { if (in) { words.push_back(w); w.clear(); in = false; } continue; }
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
        } else if (c == '#' && w.empty()) {
            break;                                             // a comment
        } else {
            w += c;
        }
    }
    if (in) words.push_back(w);
    return true;
}

std::string run(const std::string& line) {                   // a command's stdout ("" when it cannot run)
    std::string out;
#ifdef _WIN32
    FILE* p = _popen(line.c_str(), "r");
#else
    FILE* p = popen(line.c_str(), "r");
#endif
    if (!p) return out;
    char buf[512];
    while (size_t n = fread(buf, 1, sizeof buf, p)) out.append(buf, n);
#ifdef _WIN32
    _pclose(p);
#else
    pclose(p);
#endif
    while (!out.empty() && (out.back() == '\n' || out.back() == '\r')) out.pop_back();
    return out;
}

#ifdef _WIN32                                                 // popen runs cmd.exe on Windows, sh elsewhere
const char* const QUIET = " 2>nul";
std::string shq(const std::string& s) {                      // one argument for cmd.exe
    std::string out = "\"";
    for (char c : s) if (c != '"') out += c;                  // a Windows path holds no quote
    return out + "\"";
}
#else
const char* const QUIET = " 2>/dev/null";
std::string shq(const std::string& s) {                      // one argument for sh
    std::string out = "'";
    for (char c : s) out += c == '\'' ? std::string("'\\''") : std::string(1, c);
    return out + "'";
}
#endif

std::string top_of(const std::string& cwd) {                 // hookkit.root: git's top, else the folder
    std::string top = run("git -C " + shq(cwd.empty() ? "." : cwd) + " rev-parse --show-toplevel" + QUIET);
    return top.empty() ? cwd : top;
}

// ---- mainpush.refuse ----------------------------------------------------------------------------------------
std::string mainpush(const Json& ev) {
    std::string top;
    for (const std::string& part : parts(ev["tool_input"]["command"].str)) {
        std::vector<std::string> w;
        if (!shsplit(part, w) || w.empty() || w[0] != "git") continue;
        size_t i = 1;
        std::string where;
        while (i < w.size() && !w[i].empty() && w[i][0] == '-') {
            if (w[i] == "-C" && i + 1 < w.size()) where = w[i + 1];
            bool takes = w[i] == "-C" || w[i] == "-c" || w[i] == "--git-dir" || w[i] == "--work-tree";
            i += takes ? 2 : 1;
        }
        if (i >= w.size() || w[i] != "push") continue;
        std::vector<std::string> args;
        for (size_t j = i + 1; j < w.size(); ++j) if (w[j].empty() || w[j][0] != '-') args.push_back(w[j]);
        if (top.empty()) top = top_of(ev["cwd"].str);
        std::string dir = where.empty() ? top : (where[0] == '/' ? where : top + "/" + where);
        auto branch = [&] { return run("git -C " + shq(dir) + " rev-parse --abbrev-ref HEAD" + QUIET); };
        std::vector<std::string> names;
        for (size_t j = 1; j < args.size(); ++j) {
            std::string t = args[j];
            if (!t.empty() && t[0] == '+') t = t.substr(1);
            size_t colon = t.rfind(':');
            if (colon != std::string::npos) t = t.substr(colon + 1);
            if (t.rfind("refs/heads/", 0) == 0) t = t.substr(11);
            names.push_back(t == "HEAD" ? branch() : t);
        }
        if (names.empty()) names.push_back(branch());
        for (const auto& n : names)
            if (n == "main" || n == "master")
                return deny("[mainpush.refuse] Pushing to main or master is refused. Push a branch and open a pull request.");
    }
    return "";
}

// ---- envdump.refuse -----------------------------------------------------------------------------------------
std::string envdump(const Json& ev) {
    static const std::regex secret("TOKEN|KEY|SECRET|PASS", std::regex::icase);
    static const std::regex dotenv(R"((^|/)\.env(\.(?!example$|sample$|template$)[\w.-]+)?$)");
    static const std::regex variable(R"(\$\{?(\w+))");
    for (std::string part : parts(ev["tool_input"]["command"].str)) {
        size_t a = part.find_first_not_of(" \t\r\n"), b = part.find_last_not_of(" \t\r\n");
        part = a == std::string::npos ? "" : part.substr(a, b - a + 1);
        std::vector<std::string> w;
        if (!shsplit(part, w) || w.empty()) continue;
        std::string head = w[0], found;
        std::vector<std::string> flags, names;
        for (size_t i = 1; i < w.size(); ++i) (!w[i].empty() && w[i][0] == '-' ? flags : names).push_back(w[i]);
        auto any_secret = [&] { for (auto& n : names) if (std::regex_search(n, secret)) return true; return false; };
        auto has = [&](const char* f) { for (auto& x : flags) if (x == f) return true; return false; };
        if (head == "env" && names.empty()) found = "the whole environment";
        else if (head == "printenv" && (names.empty() || any_secret())) found = "the environment";
        else if ((head == "set" && w.size() == 1) || (head == "export" && has("-p"))) found = "the shell's variables";
        else if (head == "cat" || head == "less" || head == "more" || head == "head" || head == "tail") {
            for (auto& n : names) if (std::regex_search(n, dotenv)) found = "a .env file";
        } else if (head == "echo" || head == "printf") {
            for (std::sregex_iterator m(part.begin(), part.end(), variable), end; m != end; ++m)
                if (std::regex_search((*m)[1].str(), secret)) found = "a secret variable";
        }
        if (!found.empty())
            return deny("[envdump.refuse] That would print " + found + " into the transcript. Test whether a variable "
                        "is set without showing it (`[ -n \"$NAME\" ] && echo set`), or name one harmless variable.");
    }
    return "";
}

// ---- bigwrite.cap -------------------------------------------------------------------------------------------
std::string bigwrite(const Json& ev) {
    const Json& content = ev["tool_input"]["content"];
    if (content.kind != Json::Str) return "";
    const char* why = content.str.size() > 1000000 ? "over 1,000,000 bytes"
                    : content.str.find('\0') != std::string::npos ? "with NUL bytes" : "";
    if (!*why) return "";
    std::string top = top_of(ev["cwd"].str), path = ev["tool_input"]["file_path"].str;
    std::string full = !path.empty() && path[0] == '/' ? path : top + "/" + path;
    for (const char* free : {"/scratch/", "/data/"})
        if (full.rfind(top + free, 0) == 0) return "";
    return deny(std::string("[bigwrite.cap] Content ") + why + " is not written into the repo's files. Put it in "
                "scratch/ or data/ (generate it with a script, or write a pointer).");
}

int main() {
    try {
        std::string text((std::istreambuf_iterator<char>(std::cin)), std::istreambuf_iterator<char>());
        Reader r(text);
        Json ev = r.value();
        if (ev.kind != Json::Obj) return 0;
        const std::string& tool = ev["tool_name"].str;
        std::string answer;
        if (tool == "Bash") answer = mainpush(ev);
        if (answer.empty() && tool == "Bash") answer = envdump(ev);
        if (answer.empty() && tool == "Write") answer = bigwrite(ev);
        if (!answer.empty()) std::cout << answer << "\n";
    } catch (...) {
    }
    return 0;
}
