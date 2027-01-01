// deckx: Deck's native block engine. One-word verbs that answer in one call what a session otherwise does in a
// streak of looks (ls, grep, cat, sed -n). Same bytes as the Python twin deck/blocks.py (tests/test_blocks.py).
//   deckx find WORDS... [--in DIR] | outline FILE | show FILE NAME | map [DIR]
// Hardware: find reads files on every core (std::thread); files are read once, whole, into one buffer each.
// Build: deck x build  (g++/clang++ -std=c++17 -pthread, or cl /std:c++17; no libraries). Exit 2 = bad use.
#include <algorithm>
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <set>
#include <string>
#include <thread>
#include <vector>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#include <windows.h>
#include <shellapi.h>
#endif

namespace fs = std::filesystem;
typedef std::string B;  // bytes

static const size_t MAX_FILE = 1000000;
static const size_t FIND_CAP = 40, OUTLINE_CAP = 200, SHOW_CAP = 400, MAP_CAP = 80;
static const char* SKIP_DIRS[] = {"node_modules", "__pycache__", "graphify-out", "archived", "venv", "dist",
                                  "build", "target"};
static const char* PY_HEADS[] = {"def ", "async def ", "class "};
static const char* BRACE_HEADS[] = {"function ", "class ", "struct ", "fn ", "pub fn ", "func ", "export function ",
                                    "export class ", "export default function ", "async function ", "impl ",
                                    "pub struct ", "enum ", "pub enum ", "interface ", "export interface ", "trait ",
                                    "pub trait ", "namespace "};
static const char* CONTROL[] = {"if", "for", "while", "switch", "else", "return", "do", "catch", "try"};
static const char* BRACE_EXT[] = {".c", ".cc", ".cpp", ".h", ".hpp", ".js", ".ts", ".tsx", ".jsx", ".rs", ".go",
                                  ".java", ".cs"};

static B lower(B s) {
    for (auto& c : s)
        if (c >= 'A' && c <= 'Z') c = char(c - 'A' + 'a');
    return s;
}
static bool starts(const B& s, const char* p) { return s.compare(0, strlen(p), p) == 0; }
static bool ends(const B& s, const B& p) { return s.size() >= p.size() && s.compare(s.size() - p.size(), p.size(), p) == 0; }
static bool ws(char c) { return c == ' ' || c == '\t'; }
static B lstrip(const B& s) { size_t i = 0; while (i < s.size() && ws(s[i])) i++; return s.substr(i); }
static B rstrip(const B& s) { size_t n = s.size(); while (n && ws(s[n - 1])) n--; return s.substr(0, n); }
static B strip(const B& s) { return rstrip(lstrip(s)); }
static int indent(const B& s) { int i = 0; while (i < (int)s.size() && ws(s[i])) i++; return i; }
static bool idch(char c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_'; }
static B num(long long n) { return std::to_string(n); }

static B u8(const fs::path& p) {
    auto s = p.u8string();
    return B(s.begin(), s.end());
}

struct File { B rel; fs::path abs; };

#ifdef _WIN32
#define POPEN _popen
#define PCLOSE _pclose
#else
#define POPEN popen
#define PCLOSE pclose
#endif

// In a git work tree: the files git would show (tracked, or new and not ignored) and their folders. As blocks.tracked.
struct Only { bool on = false; std::set<B> files, dirs; };

static Only tracked(const B& root) {
    Only o;
    B q;
    for (char c : root) { if (c == '"') q += '\\'; q += c; }
    B cmd = "git -C \"" + q + "\" ls-files -z --cached --others --exclude-standard";
#ifdef _WIN32
    cmd += " 2>NUL";
    FILE* p = POPEN(cmd.c_str(), "rb");
#else
    cmd += " 2>/dev/null";
    FILE* p = POPEN(cmd.c_str(), "r");
#endif
    if (!p) return o;
    B all;
    char buf[65536];
    size_t n;
    while ((n = fread(buf, 1, sizeof buf, p)) > 0) all.append(buf, n);
    if (PCLOSE(p) != 0) return o;
    o.on = true;
    size_t i = 0;
    while (i < all.size()) {
        size_t j = all.find('\0', i);
        if (j == B::npos) j = all.size();
        if (j > i) {
            B f = all.substr(i, j - i);
            o.files.insert(f);
            for (size_t k = f.find('/'); k != B::npos; k = f.find('/', k + 1)) o.dirs.insert(f.substr(0, k));
        }
        i = j + 1;
    }
    return o;
}

static void walk(const fs::path& d, const B& rel, std::vector<File>& out, const Only& only) {
    // directory_entry carries the type and size from the directory read itself (FindNextFile on Windows), so a name
    // costs no extra system call; a name git does not show is dropped before anything is asked about it.
    std::vector<std::pair<B, fs::directory_entry>> names;
    std::error_code ec;
    for (fs::directory_iterator it(d, ec), end; !ec && it != end; it.increment(ec))
        names.push_back({u8(it->path().filename()), *it});
    std::sort(names.begin(), names.end(), [](const auto& a, const auto& b) { return a.first < b.first; });
    for (auto& [n, e] : names) {
        B r = rel.empty() ? n : rel + "/" + n;
        if (only.on && !only.files.count(r) && !only.dirs.count(r)) continue;
        std::error_code e1, e2;
        if (e.is_directory(e1) && !e.is_symlink(e2)) {
            if (n[0] == '.') continue;
            bool skip = false;
            for (auto s : SKIP_DIRS) skip = skip || n == s;
            if (only.on && !only.dirs.count(r)) skip = true;
            if (!skip) walk(e.path(), r, out, only);
        } else if (e.is_regular_file(e1)) {
            if (only.on && !only.files.count(r)) continue;
            out.push_back({r, e.path()});
        }
    }
}

static bool readf(const fs::path& p, B& b) {  // false: unreadable, too big or binary
    std::error_code ec;
    auto sz = fs::file_size(p, ec);
    if (ec || sz > MAX_FILE) return false;
#ifdef _WIN32
    FILE* f = _wfopen(p.c_str(), L"rb");
#else
    FILE* f = fopen(p.c_str(), "rb");
#endif
    if (!f) return false;
    b.assign(size_t(sz), '\0');
    size_t got = sz ? fread(&b[0], 1, size_t(sz), f) : 0;
    fclose(f);
    b.resize(got);
    return memchr(b.data(), 0, std::min<size_t>(b.size(), 4096)) == nullptr;
}

static std::vector<B> lines(const B& b) {
    std::vector<B> out;
    size_t i = 0;
    while (i <= b.size()) {
        size_t j = b.find('\n', i);
        if (j == B::npos) j = b.size();
        out.push_back(b.substr(i, j - i));
        i = j + 1;
    }
    if (!out.empty() && out.back().empty()) out.pop_back();
    for (auto& l : out)
        if (!l.empty() && l.back() == '\r') l.pop_back();
    return out;
}

static B kind(const B& path) {
    size_t sl = path.find_last_of("/\\");
    B base = sl == B::npos ? path : path.substr(sl + 1);
    size_t lead = 0;
    while (lead < base.size() && base[lead] == '.') lead++;
    size_t dot = base.rfind('.');
    if (dot == B::npos || dot < lead) return "";
    B e = lower(base.substr(dot));
    if (e == ".py") return "py";
    if (e == ".md") return "md";
    for (auto x : BRACE_EXT)
        if (e == x) return "brace";
    return "";
}

static int head(const B& k, const B& ln) {
    B s = lstrip(ln);
    if (k == "py") {
        for (auto h : PY_HEADS)
            if (starts(s, h)) return indent(ln);
        return -1;
    }
    if (k == "md") {
        size_t n = 0;
        while (n < s.size() && s[n] == '#') n++;
        return (indent(ln) == 0 && n >= 1 && n <= 6 && n < s.size() && s[n] == ' ') ? int(n - 1) * 2 : -1;
    }
    if (k == "brace") {
        B t = rstrip(ln);
        if (ends(t, ";")) return -1;
        for (auto h : BRACE_HEADS)
            if (starts(s, h)) return indent(ln);
        if (indent(ln) == 0 && ln.find('(') != B::npos && ends(t, "{") && !starts(s, "#") && !starts(s, "//") &&
            !starts(s, "}")) {
            B pre = s.substr(0, s.find('('));
            B first = lstrip(pre);
            size_t e = 0;
            while (e < first.size() && !(first[e] == ' ' || first[e] == '\t' || first[e] == '\n' || first[e] == '\r' ||
                                         first[e] == '\v' || first[e] == '\f'))
                e++;
            first = first.substr(0, e);
            if (first.empty()) return -1;
            for (auto c : CONTROL)
                if (first == c) return -1;
            return 0;
        }
    }
    return -1;
}

static B capped(std::vector<B>& rows, size_t cap, const B& empty) {
    size_t more = rows.size() > cap ? rows.size() - cap : 0;
    if (more) { rows.resize(cap); rows.push_back("... " + num(more) + " more"); }
    if (rows.empty()) return empty;
    B o;
    for (size_t i = 0; i < rows.size(); i++) { if (i) o += '\n'; o += rows[i]; }
    return o;
}

static B do_find(std::vector<B> words, const B& root) {
    std::vector<B> ws_;
    for (auto& w : words)
        if (!w.empty()) ws_.push_back(lower(w));
    if (ws_.empty()) return "deck x find: give words";
    std::vector<File> files;
    walk(fs::u8path(root), "", files, tracked(root));
    std::vector<B> names;
    for (auto& f : files) {
        B lr = lower(f.rel);
        bool all = true;
        for (auto& w : ws_) all = all && lr.find(w) != B::npos;
        if (all) names.push_back(f.rel);
    }
    std::vector<std::vector<B>> defs(files.size()), hits(files.size());
    std::atomic<size_t> next(0);
    auto work = [&]() {
        B b;
        for (size_t i; (i = next++) < files.size();) {
            if (!readf(files[i].abs, b)) continue;
            B lb = lower(b);
            bool all = true;
            for (auto& w : ws_) all = all && lb.find(w) != B::npos;
            if (!all) continue;
            B k = kind(files[i].rel);
            auto ls = lines(b);
            for (size_t n = 0; n < ls.size(); n++) {
                B lo = lower(ls[n]);
                bool a = true;
                for (auto& w : ws_) a = a && lo.find(w) != B::npos;
                if (!a) continue;
                B row = files[i].rel + ":" + num(n + 1) + ": " + strip(ls[n]).substr(0, 160);
                (!k.empty() && head(k, ls[n]) >= 0 ? defs[i] : hits[i]).push_back(row);
            }
        }
    };
    unsigned nt = std::max(1u, std::min(8u, std::thread::hardware_concurrency()));
    if (const char* t = getenv("DECKX_THREADS")) nt = std::max(1, std::min(16, atoi(t)));  // 1 on a spinning disk
    std::vector<std::thread> pool;
    for (unsigned t = 1; t < nt; t++) pool.emplace_back(work);
    work();
    for (auto& t : pool) t.join();
    std::vector<B> rows(names.begin(), names.begin() + std::min<size_t>(10, names.size()));
    for (auto& d : defs) rows.insert(rows.end(), d.begin(), d.end());
    for (auto& h : hits) rows.insert(rows.end(), h.begin(), h.end());
    return capped(rows, FIND_CAP, "none");
}

static B do_outline(const B& path) {
    B b;
    if (!readf(fs::u8path(path), b)) return "deck x outline: cannot read " + path;
    B k = kind(path);
    auto ls = lines(b);
    if (k.empty()) return "deck x outline: no outline for this file type (" + num(ls.size()) + " lines)";
    std::vector<B> rows;
    for (size_t i = 0; i < ls.size(); i++) {
        int d = head(k, ls[i]);
        if (d >= 0) rows.push_back("L" + num(i + 1) + " " + B(d, ' ') + strip(ls[i]).substr(0, 120));
    }
    return capped(rows, OUTLINE_CAP, "none");
}

static bool names_(const B& ln, const B& name) {
    for (size_t i = ln.find(name); i != B::npos; i = ln.find(name, i + 1)) {
        bool a = i > 0 && idch(ln[i - 1]);
        size_t z = i + name.size();
        bool b = z < ln.size() && idch(ln[z]);
        if (!a && !b) return true;
    }
    return false;
}

static size_t count(const B& s, char c) { return size_t(std::count(s.begin(), s.end(), c)); }

static B do_show(const B& path, const B& name) {
    B b;
    if (!readf(fs::u8path(path), b)) return "deck x show: cannot read " + path;
    B k = kind(path);
    auto ls = lines(b);
    long start = -1;
    for (size_t i = 0; i < ls.size() && !k.empty(); i++)
        if (head(k, ls[i]) >= 0 && names_(ls[i], name)) { start = long(i); break; }
    if (start < 0) return "deck x show: no definition of " + name + " in " + path;
    size_t end = size_t(start) + 1, n = ls.size();
    if (k == "py") {
        int d = indent(ls[start]);
        while (end < n && (strip(ls[end]).empty() || indent(ls[end]) > d)) end++;
        while (end > size_t(start) + 1 && strip(ls[end - 1]).empty()) end--;
    } else if (k == "md") {
        int d = head(k, ls[start]);
        while (end < n) { int h = head(k, ls[end]); if (h >= 0 && h <= d) break; end++; }
    } else {
        long depth = 0;
        bool opened = false;
        size_t j = size_t(start);
        while (j < n && j < size_t(start) + 2000) {
            depth += long(count(ls[j], '{')) - long(count(ls[j], '}'));
            opened = opened || ls[j].find('{') != B::npos;
            j++;
            if (opened && depth <= 0) break;
            if (!opened && j - size_t(start) >= 50) { j = size_t(start) + 1; break; }
        }
        end = j;
    }
    std::vector<B> rows;
    for (size_t i = size_t(start); i < end; i++) rows.push_back(num(i + 1) + ": " + ls[i].substr(0, 400));
    return capped(rows, SHOW_CAP, "");
}

static size_t count_lines(const B& b) { return count(b, '\n') + (!b.empty() && b.back() != '\n' ? 1 : 0); }

static B do_map(const B& root) {
    std::vector<File> files;
    walk(fs::u8path(root), "", files, tracked(root));
    std::vector<std::pair<B, std::pair<long long, long long>>> dirs;  // kept sorted by name at the end
    std::vector<std::pair<B, long long>> top;
    auto add = [&](const B& d, long long lines_) {
        for (auto& x : dirs)
            if (x.first == d) { x.second.first++; x.second.second += lines_; return; }
        dirs.push_back({d, {1, lines_}});
    };
    B b;
    for (auto& f : files) {
        bool ok = readf(f.abs, b);
        long long n = ok ? (long long)count_lines(b) : 0;
        std::vector<B> parts;
        size_t i = 0;
        for (size_t j; (j = f.rel.find('/', i)) != B::npos; i = j + 1) parts.push_back(f.rel.substr(i, j - i));
        parts.push_back(f.rel.substr(i));
        if (parts.size() == 1) top.push_back({f.rel, ok ? n : -1});
        for (size_t depth = 1; depth <= 2; depth++)
            if (parts.size() > depth) {
                B d = parts[0];
                for (size_t k = 1; k < depth; k++) d += "/" + parts[k];
                add(d, n);
            }
    }
    std::sort(dirs.begin(), dirs.end(), [](const auto& a, const auto& b) { return a.first < b.first; });
    std::vector<B> rows;
    for (auto& d : dirs)
        rows.push_back(d.first + "/  " + num(d.second.first) + " files, " + num(d.second.second) + " lines");
    for (auto& t : top) rows.push_back(t.first + (t.second < 0 ? B("  binary or big") : "  " + num(t.second) + " lines"));
    return capped(rows, MAP_CAP, "empty");
}

int main(int argc, char** argv) {
    std::vector<B> a(argv + 1, argv + argc);
#ifdef _WIN32
    {  // argv is in the ANSI code page on Windows: take the UTF-16 command line and make every argument UTF-8
        int n = 0;
        LPWSTR* w = CommandLineToArgvW(GetCommandLineW(), &n);
        if (w) {
            a.clear();
            for (int i = 1; i < n; i++) {
                int len = WideCharToMultiByte(CP_UTF8, 0, w[i], -1, nullptr, 0, nullptr, nullptr);
                B s(len > 0 ? len - 1 : 0, '\0');
                if (len > 1) WideCharToMultiByte(CP_UTF8, 0, w[i], -1, &s[0], len, nullptr, nullptr);
                a.push_back(s);
            }
            LocalFree(w);
        }
    }
#endif
    if (a.empty()) { fputs("deckx find|outline|show|map\n", stderr); return 2; }
    B v = a[0], out;
    if (v == "find") {
        B root = ".";
        std::vector<B> words;
        for (size_t i = 1; i < a.size(); i++) {
            if (a[i] == "--in") { root = i + 1 < a.size() ? a[i + 1] : "."; i++; }
            else words.push_back(a[i]);
        }
        out = do_find(words, root);
    } else if (v == "outline" && a.size() >= 2) out = do_outline(a[1]);
    else if (v == "show" && a.size() >= 3) out = do_show(a[1], a[2]);
    else if (v == "map") out = do_map(a.size() >= 2 ? a[1] : ".");
    else return 2;
    out += '\n';
#ifdef _WIN32
    _setmode(_fileno(stdout), _O_BINARY);  // the Python twin's bytes: \n, never \r\n
#endif
    fwrite(out.data(), 1, out.size(), stdout);
    return 0;
}
