// kit.commands of loadout/kits/hookkit.py in C++: every simple command a shell line runs, as the guards judge it.
// That file is the rule and its comments the documentation: each function here is the one of that name there, step
// for step, with Python's shlex, unicode_escape, % formatting, b64decode and fnmatch read as CPython 3.13 has them.
// Text is code points (Python's str), so an index here is an index there. Written by hand.
//
// Not as Python: \N{NAME} in an echo or $'...' is left as written (no table of names), str.isdigit() is \d, and
// printf %r takes most characters past Latin-1 as printable. base64 with text after its padding is read as Python 3.13.18 does (the padding
// counts only at the end); Pythons before that fix stop at the first complete padding.

#include "hookkit.hpp"

#include <climits>
#include <optional>

namespace {

using Str = std::u32string;
using Words = std::vector<Str>;
using Printed = std::optional<Str>;                    // what a command prints, when it can be known here
struct Tok { bool op; Str text; };
struct Unreadable {};                                  // Python's RecursionError

const Str OPS = U";&|()<>\n";
const Str OPAQUE = U"<code that cannot be read here>";
const int DEPTH = 12;
const std::vector<Str> KEYWORDS = {U"{", U"}", U"!", U"then", U"do", U"else", U"elif", U"if", U"while", U"until",
                                   U"done", U"fi", U"coproc", U"esac"};
const std::vector<Str> SHELLS = {U"bash", U"sh", U"zsh", U"dash", U"ksh", U"ash", U"mksh", U"rbash", U"fish", U"tcsh",
                                 U"csh", U"yash", U"posh"};
const std::vector<Str> SHELL_TAKES = {U"-o", U"+o", U"-O", U"+O", U"--rcfile", U"--init-file"};
const std::vector<std::pair<Str, Str>> WRAPPER_TAKES = {
    {U"sudo", U"ugCDhpr"}, {U"doas", U"uC"}, {U"nice", U"n"}, {U"timeout", U"sk"}, {U"xargs", U"IiEeLlnPsd"},
    {U"env", U"uC"}, {U"ionice", U"cnp"}, {U"stdbuf", U""}, {U"setsid", U""}, {U"nohup", U""}, {U"command", U""},
    {U"builtin", U""}, {U"exec", U"a"}, {U"chronic", U""}, {U"unbuffer", U""}, {U"time", U"f"}, {U"watch", U"nd"},
    {U"busybox", U""}, {U"flock", U"wE"}};
const std::vector<Str> NAMES = {U"rm", U"rmdir", U"unlink", U"git", U"env", U"printenv", U"cat", U"head", U"tail",
                                U"less", U"more", U"bash", U"sh", U"zsh", U"dash", U"eval", U"find", U"xargs",
                                U"declare", U"typeset", U"set", U"export", U"sudo", U"python3", U"python"};

// ---- str, as Python has it ---------------------------------------------------------------------------------
Str to_str(const std::string& s) { Str out; for (int32_t c : py::decode(s)) out += char32_t(c); return out; }
std::string to_utf8(const Str& s) { std::string out; for (char32_t c : s) kit::Reader::utf8(out, unsigned(c)); return out; }
bool space(char32_t c) { return py::space(int32_t(c)); }
bool word(char32_t c) { return py::word(int32_t(c)); }
bool digit(char32_t c) { return py::digit(int32_t(c)); }
bool in(const Str& set, char32_t c) { return set.find(c) != Str::npos; }
bool in(const std::vector<Str>& set, const Str& w) { return std::find(set.begin(), set.end(), w) != set.end(); }
bool starts(const Str& t, size_t i, const Str& p) { return i <= t.size() && t.compare(i, p.size(), p) == 0; }
bool starts(const Str& t, const Str& p) { return starts(t, 0, p); }

Str slice(const Str& t, size_t a, size_t b = Str::npos) {                 // t[a:b]
    a = std::min(a, t.size());
    b = std::min(b, t.size());
    return a < b ? t.substr(a, b - a) : Str();
}

Str replaced(const Str& s, const Str& a, const Str& b) {                  // s.replace(a, b)
    Str out;
    size_t i = 0;
    for (size_t k; (k = s.find(a, i)) != Str::npos; i = k + a.size()) { out.append(s, i, k - i); out += b; }
    return out.append(s, i, Str::npos);
}

Words split(const Str& s) {                                               // s.split()
    Words out;
    for (size_t i = 0; i < s.size();) {
        while (i < s.size() && space(s[i])) ++i;
        size_t j = i;
        while (j < s.size() && !space(s[j])) ++j;
        if (j > i) out.push_back(s.substr(i, j - i));
        i = j;
    }
    return out;
}

Words split(const Str& s, char32_t sep) {                                 // s.split(sep)
    Words out(1);
    for (char32_t c : s) if (c == sep) out.emplace_back(); else out.back() += c;
    return out;
}

Str join(const Words& words, const Str& sep, size_t from = 0) {          // sep.join(words[from:])
    Str out;
    for (size_t i = from; i < words.size(); ++i) { if (i > from) out += sep; out += words[i]; }
    return out;
}

Str strip(const Str& s) {                                                 // s.strip()
    size_t a = 0, b = s.size();
    while (a < b && space(s[a])) ++a;
    while (b > a && space(s[b - 1])) --b;
    return s.substr(a, b - a);
}

Str base(const Str& w) { size_t k = w.rfind(U'/'); return k == Str::npos ? w : w.substr(k + 1); }   // rsplit("/", 1)[-1]
Words tail(const Words& w, size_t from) { return from < w.size() ? Words(w.begin() + from, w.end()) : Words(); }
bool all_digits(const Str& w) { return !w.empty() && std::all_of(w.begin(), w.end(), digit); }      // w.isdigit()

const Str* takes(const Str& head) {                    // _WRAPPER_TAKES.get(head)
    for (auto& kv : WRAPPER_TAKES) if (kv.first == head) return &kv.second;
    return nullptr;
}

bool assign(const Str& w) {                                               // _ASSIGN: ^[A-Za-z_]\w*=
    if (w.empty() || !((w[0] >= 'A' && w[0] <= 'Z') || (w[0] >= 'a' && w[0] <= 'z') || w[0] == '_')) return false;
    size_t i = 1;
    while (i < w.size() && word(w[i])) ++i;
    return i < w.size() && w[i] == '=';
}

bool wrapperish(const Str& w) {                        // a wrapper, a flag, a number or VAR=x: no command yet
    return takes(base(w)) || starts(w, U"-") || all_digits(w) || assign(w);
}

size_t ifs_at(const Str& t, size_t i) {                // how long a ${IFS} or $IFS\b at t[i] is, or 0
    if (starts(t, i, U"${IFS}")) return 6;
    return starts(t, i, U"$IFS") && !(i + 4 < t.size() && word(t[i + 4])) ? 4 : 0;
}

Str no_ifs(const Str& t) {                             // re.sub(r"\$\{IFS\}|\$IFS\b", " ", t)
    Str out;
    for (size_t i = 0; i < t.size();) {
        size_t n = ifs_at(t, i);
        if (n) { out += U' '; i += n; } else out += t[i++];
    }
    return out;
}

// ---- shlex -------------------------------------------------------------------------------------------------
// shlex.shlex(text, posix=True) with whitespace_split on: read_token's states, one token a turn. Python raises
// ValueError on an open quote or a last backslash: false here, with the tokens before it in out. With `letters`,
// whitespace_split is off: a character that is none of them (nor punctuation, a quote, a backslash) is a token alone.
bool lex(const Str& text, const Str& punctuation, const Str& whitespace, bool comments, std::vector<Tok>& out,
         const Str* letters = nullptr) {
    out.clear();
    std::vector<char32_t> pushed;
    size_t at = 0;
    char32_t state = U' ';
    auto line = [&] { size_t k = text.find(U'\n', at); at = k == Str::npos ? text.size() : k + 1; };
    while (state != 0) {
        Str token;
        bool quoted = false;
        char32_t escaped_from = U' ';
        while (true) {
            bool eof = false;
            char32_t c = 0;
            if (!pushed.empty()) { c = pushed.back(); pushed.pop_back(); }
            else if (at < text.size()) c = text[at++];
            else eof = true;
            if (state == U' ') {
                if (eof) { state = 0; break; }
                if (in(whitespace, c)) { if (!token.empty() || quoted) break; continue; }
                if (comments && c == U'#') line();
                else if (c == U'\\') { escaped_from = U'a'; state = c; }
                else if (in(punctuation, c)) { token = c; state = U'c'; }
                else if (c == U'\'' || c == U'"') state = c;
                else if (letters && !in(*letters, c)) { token = c; break; }
                else { token = c; state = U'a'; }
            } else if (state == U'\'' || state == U'"') {
                quoted = true;
                if (eof) return false;                                     // No closing quotation
                if (c == state) state = U'a';
                else if (c == U'\\' && state == U'"') { escaped_from = state; state = c; }
                else token += c;
            } else if (state == U'\\') {
                if (eof) return false;                                     // No escaped character
                if (escaped_from == U'"' && c != U'\\' && c != U'"') token += U'\\';
                token += c;
                state = escaped_from;
            } else {                                                       // 'a' in a word, 'c' in operators
                if (eof) { state = 0; break; }
                if (in(whitespace, c)) { state = U' '; if (!token.empty() || quoted) break; continue; }
                if (comments && c == U'#') { line(); state = U' '; if (!token.empty() || quoted) break; continue; }
                if (state == U'c') {
                    if (in(punctuation, c)) token += c;
                    else { pushed.push_back(c); state = U' '; break; }
                } else if (c == U'\'' || c == U'"') state = c;
                else if (c == U'\\') { escaped_from = U'a'; state = c; }
                else if (letters ? in(*letters, c) : !in(punctuation, c)) token += c;
                else { pushed.push_back(c); state = U' '; if (!token.empty() || quoted) break; continue; }
            }
        }
        if (token.empty() && !quoted) break;                               // None: the end
        bool op = !punctuation.empty() && !token.empty() &&
                  std::all_of(token.begin(), token.end(), [&](char32_t c) { return in(punctuation, c); });
        out.push_back({op, token});
    }
    return true;
}

bool shlex_split(const Str& s, Words& words) {         // shlex.split(s); false where it raises
    std::vector<Tok> toks;
    words.clear();
    if (!lex(s, U"", U" \t\r\n", false, toks)) return false;
    for (auto& t : toks) words.push_back(t.text);
    return true;
}

Str shlex_quote(const Str& s) {                        // shlex.quote(s)
    if (s.empty()) return U"''";
    bool safe = true;
    for (char32_t c : s) safe = safe && c < 128 && (std::isalnum(int(c)) || in(Str(U"_@%+=:,./-"), c));
    return safe ? s : U"'" + replaced(s, U"'", U"'\"'\"'") + U"'";
}

std::vector<Tok> tokens(const Str& text) {             // _tokens: an open quote or a last backslash is closed
    Str cut = text;
    while (!cut.empty() && cut.back() == U'\\') cut.pop_back();
    std::vector<Tok> out;
    for (const Str& attempt : {text, cut, text + U'"', text + U'\'', cut + U'"', cut + U'\''})
        if (lex(attempt, OPS, U" \t\r", true, out)) return out;
    out.clear();
    for (auto& w : split(text)) out.push_back({false, w});
    return out;
}

// ---- what a command prints ---------------------------------------------------------------------------------
Str unescape(const Str& text) {                        // _unescape: latin-1 with backslashreplace, then unicode_escape
    std::string b;
    char buf[16];
    for (char32_t c : text) {
        if (c < 256) { b += char(c); continue; }
        std::snprintf(buf, sizeof buf, c < 0x10000 ? "\\u%04x" : "\\U%08x", unsigned(c));
        b += buf;
    }
    Str out;
    for (size_t i = 0, n = b.size(); i < n;) {
        unsigned char c = static_cast<unsigned char>(b[i++]);
        if (c != '\\') { out += char32_t(c); continue; }
        if (i >= n) return text;                                           // \ at end of string
        c = static_cast<unsigned char>(b[i++]);
        auto octal = [&](size_t k) { return k < n && b[k] >= '0' && b[k] <= '7'; };
        size_t count = c == 'x' ? 2 : c == 'u' ? 4 : c == 'U' ? 8 : 0;
        if (count) {
            char32_t v = 0;
            for (; count; --count, ++i) {
                unsigned char h = i < n ? static_cast<unsigned char>(b[i]) : 0;
                if (!std::isxdigit(h)) return text;                        // truncated escape
                v = v * 16 + char32_t(std::isdigit(h) ? h - '0' : (h | 32) - 'a' + 10);
            }
            if (v > 0x10FFFF) return text;
            out += v;
            continue;
        }
        switch (c) {
            case '\n': break;
            case '\\': case '\'': case '"': out += char32_t(c); break;
            case 'a': out += U'\a'; break;  case 'b': out += U'\b'; break;  case 'f': out += U'\f'; break;
            case 'n': out += U'\n'; break;  case 'r': out += U'\r'; break;  case 't': out += U'\t'; break;
            case 'v': out += U'\v'; break;
            case 'N': return text;                                         // a name: no table here
            default:
                if (c >= '0' && c <= '7') {
                    char32_t v = char32_t(c - '0');
                    if (octal(i)) { v = v * 8 + char32_t(b[i++] - '0'); if (octal(i)) v = v * 8 + char32_t(b[i++] - '0'); }
                    out += v;
                } else { out += U'\\'; out += char32_t(c); }
        }
    }
    return out;
}

Str repr(const Str& s, bool ascii) {                   // repr(s) or ascii(s)
    char32_t quote = s.find(U'\'') != Str::npos && s.find(U'"') == Str::npos ? U'"' : U'\'';
    Str out(1, quote);
    char buf[16];
    for (char32_t c : s) {
        bool hidden = c < 32 || c == 127 || (c >= 128 && (ascii || c <= 160 || c == 173 || space(c) ||
                      (c >= 0x200B && c <= 0x200F) || (c >= 0x202A && c <= 0x202E) || (c >= 0x2060 && c <= 0x206F) ||
                      (c >= 0xD800 && c <= 0xF8FF) || c == 0xFEFF || (c & 0xFFFE) == 0xFFFE));
        if (c == quote || c == U'\\') { out += U'\\'; out += c; }
        else if (c == U'\t') out += U"\\t";
        else if (c == U'\n') out += U"\\n";
        else if (c == U'\r') out += U"\\r";
        else if (!hidden) out += c;
        else {
            std::snprintf(buf, sizeof buf, c < 256 ? "\\x%02x" : c < 0x10000 ? "\\u%04x" : "\\U%08x", unsigned(c));
            for (char* p = buf; *p; ++p) out += char32_t(*p);
        }
    }
    return out + quote;
}

bool format(const Str& fmt, const Words& args, Str& out) {   // fmt % tuple(args); false where Python raises
    out.clear();
    size_t next = 0, n = fmt.size();
    for (size_t i = 0; i < n;) {
        if (fmt[i] != U'%') { out += fmt[i++]; continue; }
        ++i;
        bool left = false, more = false;
        long long width = -1, prec = -1;
        if (i < n && fmt[i] == U'(') return false;                         // format requires a mapping
        for (; i < n && in(Str(U"-+ #0"), fmt[i]); ++i) {
            left = left || fmt[i] == U'-';
            more = more || fmt[i] == U'+' || fmt[i] == U' ';
        }
        auto number = [&](long long& v) {
            if (i < n && fmt[i] == U'*') return false;                     // * wants int
            if (i >= n || fmt[i] < U'0' || fmt[i] > U'9') return true;
            for (v = 0; i < n && fmt[i] >= U'0' && fmt[i] <= U'9'; ++i) {
                if (v > (LLONG_MAX - 9) / 10) return false;                // width too big
                v = v * 10 + (fmt[i] - U'0');
            }
            return true;
        };
        if (!number(width)) return false;
        if (i < n && fmt[i] == U'.') { ++i; prec = 0; if (!number(prec)) return false; }
        if (i < n && (fmt[i] == U'h' || fmt[i] == U'l' || fmt[i] == U'L')) ++i;
        if (i >= n) return false;                                          // incomplete format
        char32_t kind = fmt[i++];
        if (kind == U'%') { out += U'%'; continue; }
        if (next >= args.size()) return false;                             // not enough arguments
        const Str& arg = args[next++];
        Str text;
        if (kind == U's') text = arg;
        else if (kind == U'r' || kind == U'a') text = repr(arg, kind == U'a');
        else if (kind == U'c' && arg.size() == 1) text = arg;
        else return false;                                                 // a number wanted, or no such format
        long long len = (long long)text.size();
        if ((width == -1 || width <= len) && (prec == -1 || prec >= len) && !more) { out += text; continue; }
        if (kind != U'c' && prec >= 0 && len > prec) { text.resize(size_t(prec)); len = prec; }
        if (width - len > (1 << 28)) return false;                         // more than is worth holding
        Str pad(size_t(std::max(0LL, width - len)), U' ');
        out += left ? text + pad : pad + text;
    }
    return next == args.size();                                            // not all arguments converted
}

bool b64decode(const Str& text, Str& out) {            // base64.b64decode(text).decode("utf-8", "replace")
    static const std::string abc = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    std::string bytes;
    int quad = 0, pads = 0;
    unsigned left = 0;
    for (char32_t c : text) {
        if (c > 127) return false;                                         // only ASCII characters
        if (c == U'=') { ++pads; continue; }                               // padding counts only at the very end
        size_t v = c ? abc.find(char(c)) : std::string::npos;
        if (v == std::string::npos) continue;
        pads = 0;
        if (quad == 0) left = unsigned(v);
        else if (quad == 1) { bytes += char(left << 2 | v >> 4); left = v & 15; }
        else if (quad == 2) { bytes += char(left << 4 | v >> 2); left = v & 3; }
        else bytes += char(left << 6 | v);
        quad = (quad + 1) % 4;
    }
    if (quad == 1 || (quad && quad + pads < 4)) return false;              // Incorrect padding
    out = to_str(bytes);
    return true;
}

Str tr_set(const Str& spec) {                          // _tr_set: 'a-cx' -> 'abcx'
    Str out;
    for (size_t i = 0; i < spec.size();) {
        if (i + 2 < spec.size() && spec[i + 1] == U'-' && spec[i] <= spec[i + 2]) {
            for (char32_t c = spec[i]; c <= spec[i + 2]; ++c) out += c;
            i += 3;
        } else out += spec[i++];
    }
    return out;
}

Printed stdout_of(const Words& argv, const Printed& given) {   // _stdout_of
    const Str name = argv.empty() ? Str() : argv[0];
    if (name == U"echo") {                             // bash's echo reads \x escapes only after -e
        Words said;
        bool e = false;
        for (size_t i = 1; i < argv.size(); ++i) {
            e = e || argv[i] == U"-e";
            if (argv[i] != U"-n" && argv[i] != U"-e" && argv[i] != U"-E") said.push_back(argv[i]);
        }
        return (e ? unescape(join(said, U" ")) : join(said, U" ")) + U"\n";
    }
    if (name == U"rev" && argv.size() == 1 && given) {  // rev <<< '~ fr- mr' prints rm -rf ~
        Str in_ = *given, out;
        if (in_.empty() || in_.back() != U'\n') in_ += U'\n';
        Words lines = split(in_, U'\n');
        lines.pop_back();
        for (auto& line : lines) out += Str(line.rbegin(), line.rend()) + U"\n";
        return out;
    }
    if (name == U"tr" && given) {                        // tr 'A-Za-z' 'N-ZA-Mn-za-m': rot13
        Words sets;
        Str flags;
        for (size_t i = 1; i < argv.size(); ++i)
            if (starts(argv[i], U"-")) flags += argv[i].substr(1); else sets.push_back(tr_set(argv[i]));
        if (flags == U"d" && sets.size() == 1) {
            Str out;
            for (char32_t c : *given) if (sets[0].find(c) == Str::npos) out += c;
            return out;
        }
        if (flags.empty() && sets.size() == 2 && !sets[1].empty()) {
            Str to = sets[1];
            while (to.size() < sets[0].size()) to += sets[1].back();
            std::vector<std::pair<char32_t, char32_t>> map;     // str.maketrans: a later pair of one char wins
            for (size_t k = 0; k < sets[0].size(); ++k) {
                bool seen = false;
                for (auto& kv : map) if (kv.first == sets[0][k]) { kv.second = to[k]; seen = true; }
                if (!seen) map.emplace_back(sets[0][k], to[k]);
            }
            Str out;
            for (char32_t c : *given) {
                char32_t put = c;
                for (auto& kv : map) if (kv.first == c) put = kv.second;
                out += put;
            }
            return out;
        }
    }
    if (name == U"printf" && argv.size() > 1) {
        Str fmt;                                                           // %b prints its argument with escapes read
        const Str& f = argv[1];
        for (size_t i = 0; i < f.size();) {
            size_t j = i + 1;
            if (f[i] == U'%') {
                if (j < f.size() && f[j] == U'-') ++j;
                while (j < f.size() && digit(f[j])) ++j;
            }
            if (f[i] == U'%' && j < f.size() && f[j] == U'b') { fmt += f.substr(i, j - i) + U's'; i = j + 1; }
            else fmt += f[i++];
        }
        Words args = tail(argv, 2);
        Str text = fmt;
        if (!args.empty() && !format(fmt, args, text)) text = fmt + U" " + join(args, U" ");
        return unescape(text);
    }
    if (name == U"base64" && given) {
        bool decode = false;
        for (size_t i = 1; i < argv.size(); ++i) decode = decode || argv[i] == U"-d" || argv[i] == U"--decode" || argv[i] == U"-D";
        Str out;
        if (decode) return b64decode(join(split(*given), U""), out) ? Printed(out) : Printed();
    }
    if ((name == U"cat" || name == U"tee") && argv.size() == 1) return given;
    return Printed();
}

// ---- the line, before it is cut into words -----------------------------------------------------------------
size_t close(const Str& text, size_t j) {              // _close: just after the ) that closes a ( opened before j
    int depth = 1;
    bool single = false, dbl = false;
    while (j < text.size()) {
        char32_t c = text[j];
        if (c == U'\\' && !single) { j += 2; continue; }
        if (c == U'\'' && !dbl) single = !single;
        else if (c == U'"' && !single) dbl = !dbl;
        else if (!single && !dbl && (c == U'(' || c == U')')) {
            depth += c == U'(' ? 1 : -1;
            if (depth == 0) return j + 1;
        }
        ++j;
    }
    return text.size();
}

Str marker(char kind, size_t n) {                      // the word that stands for a $(...) or <(...)
    Str out(1, U'\0');
    out += char32_t(kind);
    for (char c : std::to_string(n)) out += char32_t(c);
    return out + U'\0';
}

Str substitutions(const Str& text, Words& subs, bool sums = false) {   // _substitutions
    Str out;
    size_t i = 0;
    bool single = false, dbl = false;
    size_t braces = 0;
    while (i < text.size()) {
        char32_t ch = text[i];
        if (ch == U'\\' && !single) { out += slice(text, i, i + 2); i += 2; continue; }   // \$( and \` are literals
        if (ch == U'\'' && !dbl) single = !single;
        else if (ch == U'"' && !single) dbl = !dbl;
        if (single) { out += ch; ++i; continue; }
        if (ch == U'#' && !dbl && !sums && !braces && (i == 0 || Str(U" \t\n;&|()`").find(text[i - 1]) != Str::npos)) {
            size_t end = std::min(text.find(U'\n', i), text.size());   // a comment opens nothing
            out += slice(text, i, end);
            i = end;
            continue;
        }
        if (starts(text, i, U"${")) ++braces;          // ${x/ #/y}: no comment
        else if (ch == U'}' && braces) --braces;
        if (starts(text, i, U"$((")) {
            if (sums) { i += 3; continue; }            // walked over, not entered
            size_t end = close(text, i + 2);
            substitutions(slice(text, i + 3, end - 2), subs, true);
            out += U'0';
            i = end;
            continue;
        }
        if (starts(text, i, U"$(") || ((starts(text, i, U"<(") || starts(text, i, U">(")) && !dbl)) {
            size_t end = close(text, i + 2);
            subs.push_back(slice(text, i + 2, end - 1));
            out += marker(ch == U'$' ? 'S' : 'P', subs.size() - 1);
            i = end;
            continue;
        }
        if (ch == U'`') {
            size_t end = i + 1;
            while (end < text.size() && text[end] != U'`') end += text[end] == U'\\' ? 2 : 1;
            subs.push_back(replaced(slice(text, i + 1, end), U"\\`", U"`"));
            out += marker('S', subs.size() - 1);
            i = end + 1;
            continue;
        }
        out += ch;
        ++i;
    }
    return out;
}

Str blank(Str line) {                                  // _blank: quoted text and $((...)) made spaces
    for (size_t i = 0; i < line.size(); ++i) {         // \$\(\((?:[^()]|\([^()]*\))*\)\)
        if (!starts(line, i, U"$((")) continue;
        size_t j = i + 3;
        while (j < line.size() && line[j] != U')') {
            if (line[j] != U'(') { ++j; continue; }
            size_t k = line.find_first_of(U"()", j + 1);
            if (k == Str::npos || line[k] != U')') break;
            j = k + 1;
        }
        if (!starts(line, j, U"))")) continue;
        std::fill(line.begin() + i, line.begin() + j + 2, U' ');
        i = j + 1;
    }
    for (size_t i = 0; i < line.size(); ++i) {         // '[^']*'|"(?:[^"\\]|\\.)*"
        size_t j = i + 1;
        if (line[i] == U'\'') j = line.find(U'\'', i + 1);
        else if (line[i] == U'"') {
            while (j < line.size() && line[j] != U'"') {
                if (line[j] != U'\\') { ++j; continue; }
                if (j + 1 >= line.size() || line[j + 1] == U'\n') { j = Str::npos; break; }
                j += 2;
            }
            if (j != Str::npos && j >= line.size()) j = Str::npos;
        } else continue;
        if (j == Str::npos) continue;
        std::fill(line.begin() + i, line.begin() + j + 1, U' ');
        i = j;
    }
    return line;
}

Str heredocs(const Str& command, Words& bodies) {      // _heredocs: the bodies taken out, each one a command's stdin
    Words lines = split(command, U'\n'), kept;
    size_t i = 0;
    while (i < lines.size()) {
        const Str& line = lines[i];
        kept.push_back(line);
        Str open = blank(line);
        Words delims;                                  // (?<!<)<<-?\s*(['"]?)([\w.-]+)\1
        auto name_end = [&](size_t k) {
            while (k < line.size() && (word(line[k]) || line[k] == U'.' || line[k] == U'-')) ++k;
            return k;
        };
        for (size_t p = 0; p < line.size();) {
            size_t from = p++;
            if (!starts(line, from, U"<<") || (from && line[from - 1] == U'<')) continue;
            size_t dash = from + 2, k = dash + (dash < line.size() && line[dash] == U'-');
            while (k < line.size() && space(line[k])) ++k;
            char32_t q = k < line.size() && (line[k] == U'\'' || line[k] == U'"') ? line[k] : 0;
            size_t a = k + (q ? 1 : 0), b = name_end(a), end = 0;
            if (b > a && (!q || (b < line.size() && line[b] == q))) end = b + (q ? 1 : 0);
            else if (dash < line.size() && line[dash] == U'-') { a = dash; b = name_end(a); end = b; }   // the - is the name's
            if (!end) continue;
            if (open[from] == U'<' && !starts(line, from, U"<<<")) delims.push_back(line.substr(a, b - a));
            p = end;
        }
        ++i;
        for (const Str& delim : delims) {
            Words body;
            while (i < lines.size() && strip(lines[i]) != delim) body.push_back(lines[i++]);
            ++i;
            bodies.push_back(join(body, U"\n"));
        }
    }
    return join(kept, U"\n");
}

Str ansi_c(const Str& text) {                          // _ansi_c: $'\x72m' is rm; c=rm${IFS}-rf holds "rm -rf"
    Str out;
    size_t i = 0, escaped = Str::npos;
    char32_t quote = 0;
    bool start = true;
    const Str stops = U";&|()'\"`$<>";
    while (i < text.size()) {
        char32_t ch = text[i];
        if (!quote && start && ((ch >= 'A' && ch <= 'Z') || (ch >= 'a' && ch <= 'z') || ch == '_')) {   // _IFS_ASSIGN
            size_t eq = i + 1;
            while (eq < text.size() && word(text[eq])) ++eq;
            if (eq < text.size() && text[eq] == U'=') {
                size_t j = eq + 1;
                bool ifs = false;
                while (j < text.size()) {
                    size_t n = ifs_at(text, j);
                    if (n) { ifs = true; j += n; }
                    else if (!space(text[j]) && !in(stops, text[j])) ++j;
                    else break;
                }
                if (ifs) {
                    out += text.substr(i, eq + 1 - i) + shlex_quote(no_ifs(text.substr(eq + 1, j - eq - 1)));
                    i = j;
                    start = false;
                    continue;
                }
            }
        }
        if (!quote && ch == U'#') {
            if (i == 0 || (in(Str(U" \t\n;&|()`"), text[i - 1]) && escaped != i)) {
                size_t end = text.find(U'\n', i);
                if (end == Str::npos) end = text.size();
                out += text.substr(i, end - i);        // a comment: its quotes open nothing; shlex eats the
                if (end < text.size()) out += U'\n';   // newline after it, so give it one more
                i = end;
                continue;
            }
            out += U"\\#";                             // echo a#b: a # inside a word starts no comment
            ++i;
            continue;
        }
        if (!quote && ch != U' ' && ch != U'\t') start = in(Str(U";&|(\n`"), ch);
        if (quote == U'\'') { if (ch == U'\'') quote = 0; }
        else if (quote == U'"') {
            if (ch == U'\\') { out += slice(text, i, i + 2); i += 2; continue; }
            if (ch == U'"') quote = 0;
        } else if (ch == U'\\') {
            out += slice(text, i, i + 2);
            i += 2;
            if (i - 1 < text.size() && (text[i - 1] == U' ' || text[i - 1] == U'\t')) escaped = i;   // `a\ #b`
            continue;
        } else if (ch == U'$' && i + 1 < text.size() && text[i + 1] == U'\'') {
            size_t j = i + 2;                          // \$'((?:[^'\\]|\\.)*)'
            while (j < text.size() && text[j] != U'\'') {
                if (text[j] != U'\\') { ++j; continue; }
                if (j + 1 >= text.size() || text[j + 1] == U'\n') { j = text.size(); break; }
                j += 2;
            }
            if (j < text.size()) {
                out += shlex_quote(unescape(text.substr(i + 2, j - i - 2)));
                i = j + 1;
                continue;
            }
        } else if (ch == U'\'' || ch == U'"') quote = ch;
        out += ch;
        ++i;
    }
    return out;
}

// ---- one simple command ------------------------------------------------------------------------------------
bool glob_fits(const Str& pat, size_t p, const Str& name, size_t s) {   // fnmatch.fnmatchcase(name, pat)
    for (; p < pat.size(); ++p, ++s) {
        char32_t c = pat[p];
        if (c == U'*') {
            for (size_t k = s; k <= name.size(); ++k) if (glob_fits(pat, p + 1, name, k)) return true;
            return false;
        }
        if (s >= name.size()) return false;
        if (c == U'?') continue;
        size_t j = p + 1;
        if (c == U'[') {
            if (j < pat.size() && pat[j] == U'!') ++j;
            if (j < pat.size() && pat[j] == U']') ++j;
            while (j < pat.size() && pat[j] != U']') ++j;
        }
        if (c != U'[' || j >= pat.size()) { if (name[s] != c) return false; continue; }
        bool negate = pat[p + 1] == U'!';
        size_t i = p + (negate ? 2 : 1), k = i + 1;
        Words chunks;                                  // translate(): the set cut at each range's hyphen
        while ((k = k < j ? pat.find(U'-', k) : Str::npos) < j) {
            chunks.push_back(pat.substr(i, k - i));
            i = k + 1;
            k += 3;
        }
        if (i < j) chunks.push_back(pat.substr(i, j - i));
        else if (!chunks.empty()) chunks.back() += U'-';
        for (size_t m = chunks.size(); m-- > 1;)       // an empty range (b-a) is taken out
            if (chunks[m - 1].back() > chunks[m][0]) {
                chunks[m - 1] = chunks[m - 1].substr(0, chunks[m - 1].size() - 1) + chunks[m].substr(1);
                chunks.erase(chunks.begin() + m);
            }
        bool hit = false;
        for (size_t m = 0; m < chunks.size(); ++m) {
            hit = hit || in(chunks[m], name[s]);
            if (m + 1 < chunks.size() && !chunks[m].empty() && !chunks[m + 1].empty())
                hit = hit || (chunks[m].back() <= name[s] && name[s] <= chunks[m + 1][0]);
        }
        if (hit == negate) return false;
        p = j;
    }
    return s == name.size();
}

Words unwrap(Words argv) {                             // _unwrap: VAR=x, keywords and wrappers dropped
    while (!argv.empty()) {
        Str head = base(argv[0]);
        if (in(KEYWORDS, argv[0]) || assign(argv[0])) { argv.erase(argv.begin()); continue; }
        const Str* valued = takes(head);
        if (!valued) break;
        if (head == U"flock") {                        // flock [-o] LOCK -c 'cmd': the -c text is a shell line
            auto given = std::find_if(argv.begin(), argv.end(), [](const Str& a) { return a == U"-c" || a == U"--command"; });
            if (given != argv.end()) {
                argv = {U"sh", U"-c", given + 1 != argv.end() ? *(given + 1) : Str()};
                break;
            }
        }
        size_t i = 1;
        bool cut = false;
        Str value;
        while (i < argv.size() && starts(argv[i], U"-") && argv[i] != U"-") {
            const Str& flag = argv[i];
            if (head == U"env" && (starts(flag, U"-S") || flag == U"--split-string" || starts(flag, U"--split-string="))) {
                size_t eq = flag.find(U'=');
                bool glued = flag.size() > 2 && flag[1] == U'S';
                value = eq != Str::npos ? flag.substr(eq + 1) : glued ? flag.substr(2) : i + 1 < argv.size() ? argv[i + 1] : Str();
                i += glued || eq != Str::npos ? 1 : 2;
                cut = true;
                break;
            }
            i += flag.size() == 2 && in(*valued, flag[1]) ? 2 : 1;
        }
        if (cut) {                                     // env -S 'cmd args': the string is the command
            Words front, rest = tail(argv, i);
            if (!shlex_split(value, front)) front = split(value);
            front.insert(front.end(), rest.begin(), rest.end());
            argv = front;
            continue;
        }
        if ((head == U"timeout" || head == U"flock") && i < argv.size()) ++i;   // the duration
        while (head == U"env" && i < argv.size() && assign(argv[i])) ++i;
        if (i >= argv.size()) break;                   // `env` alone is env itself, not a wrapper
        argv = tail(argv, i);
    }
    if (argv.empty()) return argv;
    Str name = base(argv[0]);
    if (name.find_first_of(U"*?[") != Str::npos) {     // /bin/r[m] is rm when only rm fits
        std::vector<Str> fits;
        for (auto& n : NAMES) if (glob_fits(name, 0, n, 0)) fits.push_back(n);
        if (fits.size() == 1) name = fits[0];
    }
    argv[0] = name;
    return argv;
}

using Pairs = std::vector<std::pair<Str, Str>>;

Str vars_in(const Str& w, const Pairs& values) {       // re.sub(r"\$\{(\w+)\}|\$(\w+)", values.get(name, as written), w)
    Str out;
    for (size_t i = 0; i < w.size();) {
        size_t a = 0, b = 0, end = 0;
        if (w[i] == U'$' && i + 1 < w.size() && w[i + 1] == U'{') {
            a = b = i + 2;
            while (b < w.size() && word(w[b])) ++b;
            end = b > a && b < w.size() && w[b] == U'}' ? b + 1 : 0;
        }
        if (w[i] == U'$' && !end) {
            a = b = i + 1;
            while (b < w.size() && word(w[b])) ++b;
            end = b > a ? b : 0;
        }
        if (!end) { out += w[i++]; continue; }
        const Str name = w.substr(a, b - a);
        const Str* value = nullptr;
        for (auto& kv : values) if (kv.first == name) value = &kv.second;
        out += value ? *value : w.substr(i, end - i);
        i = end;
    }
    return out;
}

Pairs set_before(const Str& t) {   // dict(re.findall(r"(?:^|[;&|\n]\s*)([A-Za-z_]\w*)=([^\s;&|()<>'\"`$\\]*)(?=\s*[;&|\n])", t))
    Pairs out;
    const Str seps = U";&|\n", stops = U";&|()<>'\"`$\\";
    for (size_t p = 0; p <= t.size(); ++p) {
        size_t i = p;
        if (p > 0) {
            if (!in(seps, t[p - 1])) continue;
            while (i < t.size() && space(t[i])) ++i;
            if (i > p && i < t.size() && !(t[i] == U'_' || (t[i] < 128 && std::isalpha(int(t[i]))))) continue;
        }
        size_t j = i;
        if (j >= t.size() || !(t[j] == U'_' || (t[j] < 128 && std::isalpha(int(t[j]))))) continue;
        while (j < t.size() && word(t[j])) ++j;
        if (j >= t.size() || t[j] != U'=') continue;
        size_t v = j + 1, e = v;
        while (e < t.size() && !space(t[e]) && !in(stops, t[e])) ++e;
        size_t k = e;
        bool ok = false;
        while (k < t.size() && space(t[k])) { ok = ok || t[k] == U'\n'; ++k; }
        ok = ok || (k < t.size() && in(seps, t[k]));
        if (!ok) continue;
        const Str name = t.substr(i, j - i), value = t.substr(v, e - v);
        bool seen = false;
        for (auto& kv : out) if (kv.first == name) { kv.second = value; seen = true; }
        if (!seen) out.emplace_back(name, value);
    }
    return out;
}

struct State {
    std::vector<std::pair<Str, Str>> assigned;         // c=rm; for d in ~
    std::vector<std::pair<Str, Printed>> procs;        // <(...) and what it prints
    std::vector<std::pair<Str, Str>> subs;             // $(...) whose output is known, and that output
    Str known(Str code) const {                        // _known: each such $(...) put in as its output
        for (auto& kv : subs) {
            Str out = kv.second;
            while (!out.empty() && out.back() == U'\n') out.pop_back();
            code = replaced(code, kv.first, out);
        }
        return code;
    }
    void set(const Str& name, const Str& value) {
        for (auto& kv : assigned) if (kv.first == name) { kv.second = value; return; }
        assigned.emplace_back(name, value);
    }
    const Printed* proc(const Str& key) const {        // the last one of that text, as a dict keeps it
        const Printed* found = nullptr;
        for (auto& kv : procs) if (kv.first == key) found = &kv.second;
        return found;
    }
};

Printed run(const Str& command, bool slashes, int depth, const Printed& given, std::vector<Words>& found);

Printed finish(Words raw, std::vector<Words>& found, State& state, Printed given, const Printed& herestr,
               bool slashes, int depth, bool piped) {   // _finish: one simple command into found
    while (!raw.empty() && in(KEYWORDS, raw[0])) raw.erase(raw.begin());
    if (!raw.empty() && std::all_of(raw.begin(), raw.end(), assign)) {
        for (auto& w : raw) state.set(w.substr(0, w.find(U'=')), w.substr(w.find(U'=') + 1));
        return Printed();
    }
    if (!raw.empty() && raw[0] == U"for" && raw.size() > 2 && raw[2] == U"in") {
        state.set(raw[1], join(raw, U" ", 3));         // for d in ~; do rm -rf $d
        return Printed();
    }
    if (!raw.empty() && raw[0] == U"function") raw = tail(raw, 2);
    if (!raw.empty() && (raw[0] == U"case" || raw[0] == U"for" || raw[0] == U"select")) return Printed();
    while (!raw.empty() && in(KEYWORDS, raw[0])) raw.erase(raw.begin());
    for (auto& w : raw) {                              // \$\{?(\w+)\}? is the word: what was assigned to it
        size_t a = w.size() > 1 && w[0] == U'$' ? (w[1] == U'{' ? 2 : 1) : 0, b = a;
        while (a && b < w.size() && word(w[b])) ++b;
        if (!a || b == a || !(b == w.size() || (b + 1 == w.size() && w[b] == U'}'))) continue;
        Str name = w.substr(a, b - a);
        for (auto& kv : state.assigned) if (kv.first == name) { w = kv.second; break; }
    }
    if (!raw.empty() && raw[0].find(U'$') != Str::npos)   // a=r; ${a}m, $a$b: known pieces of the command word put in
        raw[0] = vars_in(raw[0], state.assigned);
    size_t at = Str::npos;
    for (size_t k = 0; k < raw.size() && at == Str::npos; ++k)
        if (base(raw[k]) == U"xargs" && std::all_of(raw.begin(), raw.begin() + k, [](const Str& w) { return wrapperish(base(w)); })) at = k;
    if (at != Str::npos && given && !unwrap(raw).empty()) {                // echo ~ | sudo xargs rm -rf
        bool null = false;
        for (size_t k = at + 1; k < raw.size(); ++k) null = null || raw[k] == U"-0" || raw[k] == U"--null";
        Words words;
        if (!null) words = split(*given);
        else if (given->find(U'\0') == Str::npos) {
            Str one = *given;
            while (!one.empty() && one.back() == U'\n') one.pop_back();
            words = {one};
        } else {
            for (auto& w : split(*given, U'\0')) if (!strip(w).empty()) words.push_back(w);
        }
        raw.insert(raw.end(), words.begin(), words.end());
        given.reset();
    }
    if (!raw.empty() && raw[0].size() >= 3 && raw[0][0] == U'{' && raw[0].back() == U'}' &&
        raw[0].find(U',') != Str::npos && raw[0].find_first_of(U"{}", 1) == raw[0].size() - 1) {
        Words cut = split(raw[0].substr(1, raw[0].size() - 2), U',');      // {rm,-rf,x} is rm -rf x
        cut.insert(cut.end(), raw.begin() + 1, raw.end());
        raw = cut;
    }
    if (!raw.empty() && raw[0].find(U' ') != Str::npos && !split(raw[0]).empty() &&
        std::any_of(state.assigned.begin(), state.assigned.end(), [&](auto& kv) { return kv.second == raw[0]; })) {
        Words cut = split(raw[0]);
        cut.insert(cut.end(), raw.begin() + 1, raw.end());
        raw = cut;
    }
    Words argv = unwrap(raw);
    if (argv.empty()) return Printed();
    if (argv[0].find(U'$') != Str::npos) {             // r${x}m is rm when x is unset; $c alone cannot be read
        const Str& w = argv[0];
        Str bare;                                      // \$\{\w*\}|\$\w+|\$\([^)]*\) taken out
        for (size_t i = 0; i < w.size();) {
            size_t j = i + 2, end = 0;
            bool dollar = w[i] == U'$', more = i + 1 < w.size();
            if (dollar && more && w[i + 1] == U'{') {
                while (j < w.size() && word(w[j])) ++j;
                if (j < w.size() && w[j] == U'}') end = j + 1;
            }
            if (dollar && !end) {
                for (j = i + 1; j < w.size() && word(w[j]);) ++j;
                if (j > i + 1) end = j;
            }
            if (dollar && !end && more && w[i + 1] == U'(') {
                j = w.find(U')', i + 2);
                if (j != Str::npos) end = j + 1;
            }
            if (end) i = end; else bare += w[i++];
        }
        if (!in(NAMES, bare) && !in(SHELLS, bare)) { found.push_back({OPAQUE}); return Printed(); }
        argv[0] = bare;
    }
    const Str name = argv[0];
    const Words rest = tail(argv, 1);
    const Printed feed = herestr ? herestr : given;
    auto proc = [&](const Str& key) {                  // run what a <(...) prints
        const Printed* out = state.proc(key);
        if (out && *out) run(**out, slashes, depth + 1, Printed(), found); else found.push_back({OPAQUE});
    };
    if (in(SHELLS, name)) {
        Printed code;
        size_t j = 0;
        bool reads_stdin = false;
        while (j < rest.size()) {
            const Str& a = rest[j];
            if (in(SHELL_TAKES, a)) { j += 2; continue; }
            if (a == U"--") { ++j; break; }
            if (a.size() < 2 || (a[0] != U'-' && a[0] != U'+')) break;
            bool longer = starts(a, U"--");
            if (!longer && a.find(U'c', 1) != Str::npos) { code = j + 1 < rest.size() ? rest[j + 1] : Str(); break; }
            reads_stdin = reads_stdin || (!longer && a.find(U's', 1) != Str::npos);
            ++j;
        }
        Words files = code ? Words() : tail(rest, j);
        if (code) run(state.known(*code), slashes, depth + 1, feed, found);
        else if (!files.empty() && starts(files[0], U"<(") && !reads_stdin) proc(files[0]);
        else if (files.empty() || reads_stdin || (files.size() == 1 && files[0] == U"-")) {
            if (feed) run(*feed, slashes, depth + 1, Printed(), found);
            else if (piped) found.push_back({OPAQUE});                     // curl ... | bash
        }
        return Printed();
    }
    if (name == U"eval") { run(state.known(join(rest, U" ")), slashes, depth + 1, feed, found); return Printed(); }
    if ((name == U"source" || name == U".") && !rest.empty()) {            // source <(echo ...)
        if (starts(rest[0], U"<(")) proc(rest[0]);
        found.push_back(argv);
        return Printed();
    }
    if (name == U"git") {
        std::vector<std::pair<Str, Str>> aliases;
        size_t k = 0;
        while (k < rest.size() && starts(rest[k], U"-")) {
            if (rest[k] == U"-c" && k + 1 < rest.size()) {
                size_t eq = rest[k + 1].find(U'=');
                Str key = slice(rest[k + 1], 0, eq);
                if (starts(key, U"alias.")) aliases.emplace_back(key.substr(6), eq == Str::npos ? Str() : rest[k + 1].substr(eq + 1));
            }
            k += rest[k] == U"-c" || rest[k] == U"-C" || rest[k] == U"--git-dir" || rest[k] == U"--work-tree" ? 2 : 1;
        }
        const Str* value = nullptr;
        if (k < rest.size()) for (auto& kv : aliases) if (kv.first == rest[k]) value = &kv.second;
        if (value && starts(*value, U"!")) { run(value->substr(1), slashes, depth + 1, feed, found); return Printed(); }
        Words cut;
        if (value && shlex_split(*value, cut)) {
            argv = {U"git"};
            argv.insert(argv.end(), cut.begin(), cut.end());
            argv.insert(argv.end(), rest.begin() + k + 1, rest.end());
        }
    }
    if (name == U"find") {
        for (size_t k = 0; k < rest.size(); ++k) {
            if (rest[k] != U"-exec" && rest[k] != U"-execdir" && rest[k] != U"-ok" && rest[k] != U"-okdir") continue;
            size_t end = k + 1;
            while (end < rest.size() && rest[end] != U";" && rest[end] != U"+") ++end;
            if (end > k + 1) found.push_back(unwrap(Words(rest.begin() + k + 1, rest.begin() + end)));
            k = end;
        }
    }
    found.push_back(argv);
    return stdout_of(argv, feed);
}

Printed run(const Str& command, bool slashes, int depth, const Printed& given, std::vector<Words>& found) {   // _run
    if (depth > DEPTH) { found.push_back({OPAQUE}); return Printed(); }
    if (command.empty()) return Printed();
    Words bodies, subs;
    Str text = replaced(heredocs(command, bodies), U"\\\n", U"");
    text = no_ifs(ansi_c(text));
    text.erase(std::remove(text.begin(), text.end(), U'\0'), text.end());   // $'\x00' decodes to our marker
    if (slashes) std::replace(text.begin(), text.end(), U'\\', U'/');
    text = substitutions(text, subs);
    State state;
    const Pairs before = set_before(text);
    for (auto& inner : subs) {                         // $(...) and <(...) run too, seeing c=echo set before them
        Printed printed = run(vars_in(inner, before), slashes, depth + 1, Printed(), found);
        state.procs.emplace_back(U"<(" + inner + U")", printed);
        if (!printed) continue;
        bool seen = false;                             // a dict: the last output of one text wins
        for (auto& kv : state.subs) if (kv.first == U"$(" + inner + U")") { kv.second = *printed; seen = true; }
        if (!seen) state.subs.emplace_back(U"$(" + inner + U")", *printed);
    }
    std::vector<Tok> toks = tokens(text);
    for (auto& t : toks) {                             // keep: a marker back to the $(...) or <(...) it stands for
        if (t.op || t.text.find(U'\0') == Str::npos) continue;
        const Str& w = t.text;
        Str out;
        for (size_t i = 0; i < w.size();) {
            size_t j = i + 2;
            bool mark = w[i] == U'\0' && i + 1 < w.size() && (w[i + 1] == U'S' || w[i + 1] == U'P');
            while (mark && j < w.size() && w[j] >= U'0' && w[j] <= U'9') ++j;
            if (!mark || j == i + 2 || j >= w.size() || w[j] != U'\0') { out += w[i++]; continue; }
            size_t n = 0;
            for (size_t k = i + 2; k < j; ++k) n = n * 10 + (w[k] - U'0');
            if (n >= subs.size()) throw Unreadable();
            out += (w[i + 1] == U'P' ? U"<(" : U"$(") + subs[n] + U")";
            i = j + 1;
        }
        t.text = out;
    }
    toks.push_back({true, U";"});
    Words argv;
    Printed printed, stdin_ = given, herestr;
    bool piped = bool(given);
    size_t body = 0;
    for (size_t i = 0; i < toks.size();) {
        if (!toks[i].op) { argv.push_back(toks[i++].text); continue; }
        const Str& op = toks[i].text;
        if (op == U"(" && !argv.empty() && std::all_of(argv.begin(), argv.end(), wrapperish)) argv.clear();   // env (cmd)
        if (op.find_first_of(U"<>") != Str::npos && op.find_first_of(U"\n;") == Str::npos) {
            bool has_next = i + 1 < toks.size() && !toks[i + 1].op;
            if (!argv.empty() && all_digits(argv.back()) && op[0] != U'<') argv.pop_back();   // 2>/dev/null
            if (op == U"<<<" && has_next) herestr = toks[i + 1].text;
            else if (starts(op, U"<<")) herestr = body < bodies.size() ? bodies[body++] : Str();   // a heredoc is stdin
            else if (op == U"<" && has_next) argv.push_back(toks[i + 1].text);                     // cat < .env
            i += has_next ? 2 : 1;
            continue;
        }
        printed = finish(argv, found, state, piped ? stdin_ : Printed(), herestr, slashes, depth, piped);
        stdin_ = printed;
        Str bare = strip(op);
        piped = bare == U"|" || bare == U"|&";
        argv.clear();
        herestr.reset();
        ++i;
    }
    return printed;
}

// ---- the line as typed (mainpush.refuse) ------------------------------------------------------------------
Str code_of(Str text) {                                // code_of: a heredoc fed to cat or tee is taken out, code stays
    static const std::vector<Str> WRAPS = {U"sudo", U"env", U"nohup", U"time", U"command", U"exec", U"nice", U"timeout", U"xargs", U"doas"};
    static const std::vector<Str> RUNNERS = {U"python", U"python3", U"py", U"node", U"deno", U"bun", U"ruby", U"perl", U"php", U"bash",
                                             U"sh", U"zsh", U"dash", U"pwsh", U"ssh"};
    auto words_at = [&](const Str& t, size_t k) { size_t e = k; while (e < t.size() && word(t[e])) ++e; return e; };
    for (size_t at = 0;;) {
        size_t i = text.find(U"<<", at), a = 0, b = 0, end = 0;          // <<-?\s*['"]?(\w+)['"]?
        for (; i != Str::npos; i = text.find(U"<<", i + 1)) {
            a = i + 2;
            if (a < text.size() && text[a] == U'-') ++a;
            while (a < text.size() && space(text[a])) ++a;
            if (a < text.size() && in(U"'\"", text[a])) ++a;
            b = words_at(text, a);
            if (b > a) break;
        }
        if (i == Str::npos) return text;
        end = b + (b < text.size() && in(U"'\"", text[b]) ? 1 : 0);
        Str mark = text.substr(a, b - a), head = text.substr(0, end), last = text.substr(0, i);
        size_t from = last.rfind(U'\n');
        if (from != Str::npos) last = last.substr(from + 1);
        size_t piece = 0;                              // re.split(r"&&|\|\||[;|(]", last)[-1]
        for (size_t k = 0; k < last.size(); ++k) {
            if (starts(last, k, U"&&")) piece = ++k + 1;
            else if (in(U";|(", last[k])) piece = k + 1;
        }
        Words simple = split(last.substr(piece)), rest = split(text.substr(end), U'\n');
        size_t s = 0;
        for (; s < simple.size(); ++s) {
            size_t w = words_at(simple[s], 0);
            if (!in(WRAPS, simple[s]) && simple[s][0] != U'-' && !(w && w < simple[s].size() && simple[s][w] == U'=')) break;
        }
        bool runs = s < simple.size() && in(RUNNERS, base(simple[s]));
        const Str& first = rest[0];                    // \|\s*(?:\S+/)?(\w+): cat <<'E' | python3, the body is code
        for (size_t bar = first.find(U'|'); bar != Str::npos; bar = first.find(U'|', bar + 1)) {
            size_t k = bar + 1, stop;
            while (k < first.size() && space(first[k])) ++k;
            for (stop = k; stop < first.size() && !space(first[stop]);) ++stop;
            size_t name = k;
            for (size_t c = stop; c-- > k + 1;) if (first[c] == U'/' && words_at(first, c + 1) > c + 1) { name = c + 1; break; }
            size_t e = words_at(first, name);
            if (e == name) continue;
            runs = runs || in(RUNNERS, first.substr(name, e - name));
            break;
        }
        size_t closes = 1;
        while (closes < rest.size() && strip(rest[closes]) != mark) ++closes;
        Str kept = head + first + U"\n";
        if (runs) kept += join(Words(rest.begin() + 1, rest.begin() + closes), U"\n") + U"\n";
        at = kept.size();
        text = kept + join(rest, U"\n", closes);
    }
}
}  // namespace

namespace kit {

std::vector<std::vector<std::string>> typed(const std::string& command) {
    static const std::vector<Str> BEFORE = {U"sudo", U"env", U"command", U"exec", U"nohup", U"time", U"nice", U"then", U"do", U"else", U"!"};
    static const Str LETTERS = [] {
        Str s = U"_~-./*?=";
        for (char32_t c = 0; c < 256; ++c) if (c < 128 ? std::isalnum(int(c)) != 0 : c >= 0xC0 && c != 0xD7 && c != 0xF7) s += c;
        return s;
    }();
    std::vector<Tok> toks;
    lex(replaced(code_of(to_str(command)), U"\n", U" ; "), U"();<>|&", U" \t\r\n", false, toks, &LETTERS);
    std::vector<std::vector<std::string>> out(1);
    bool leading = true;                               // sudo, VAR=x and the like before the program
    for (auto& t : toks) {
        if (t.op) { if (!out.back().empty()) out.emplace_back(); leading = true; continue; }
        if (leading && (assign(t.text) || in(BEFORE, t.text))) continue;
        leading = false;
        out.back().push_back(to_utf8(t.text));
    }
    if (out.back().empty()) out.pop_back();
    return out;
}

bool fits(const std::string& name, const std::string& pattern) { return glob_fits(to_str(pattern), 0, to_str(name), 0); }

const char* const OPAQUE = "<code that cannot be read here>";

std::vector<std::vector<std::string>> commands(const std::string& command, bool slashes) {
    std::vector<Words> found;
    Str text = to_str(command);
    text.erase(std::remove(text.begin(), text.end(), U'\0'), text.end());   // NUL is our marker; bash drops it too
    try {
        ::run(text, slashes, 0, Printed(), found);
    } catch (const Unreadable&) {
        found = {{::OPAQUE}};
    }
    std::vector<std::vector<std::string>> out;
    for (auto& argv : found) {
        out.emplace_back();
        for (auto& w : argv) out.back().push_back(to_utf8(w));
    }
    return out;
}

}  // namespace kit
