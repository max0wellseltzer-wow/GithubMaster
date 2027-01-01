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
using View = std::u32string_view;                     // a Str, or a piece of one that is not copied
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
    {U"sudo", U"ugCDhpr"}, {U"doas", U"uC"}, {U"nice", U"n"}, {U"timeout", U"sk"}, {U"xargs", U"IiEeLlnPsda"},
    {U"env", U"uC"}, {U"ionice", U"cnp"}, {U"stdbuf", U""}, {U"setsid", U""}, {U"nohup", U""}, {U"command", U""},
    {U"builtin", U""}, {U"exec", U"a"}, {U"chronic", U""}, {U"unbuffer", U""}, {U"time", U"f"}, {U"watch", U"nd"},
    {U"busybox", U""}, {U"flock", U"wE"}, {U"wsl", U"du"}};
const std::vector<Str> NAMES = {U"rm", U"rmdir", U"unlink", U"git", U"env", U"printenv", U"cat", U"head", U"tail",
                                U"less", U"more", U"bash", U"sh", U"zsh", U"dash", U"eval", U"find", U"xargs",
                                U"declare", U"typeset", U"set", U"export", U"sudo", U"python3", U"python"};

// ---- str, as Python has it ---------------------------------------------------------------------------------
Str to_str(const std::string& s) { Str out; for (int32_t c : py::decode(s)) out += char32_t(c); return out; }
std::string to_utf8(const Str& s) { std::string out; for (char32_t c : s) kit::Reader::utf8(out, unsigned(c)); return out; }
bool space(char32_t c) { return py::space(int32_t(c)); }
bool word(char32_t c) { return py::word(int32_t(c)); }
bool letter(char32_t c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z'); }
bool digit(char32_t c) { return py::digit(int32_t(c)); }
bool in(const Str& set, char32_t c) { return set.find(c) != Str::npos; }
bool in(const std::vector<Str>& set, const Str& w) { return std::find(set.begin(), set.end(), w) != set.end(); }
bool starts(View t, size_t i, View p) { return i <= t.size() && t.compare(i, p.size(), p) == 0; }
bool starts(View t, View p) { return starts(t, 0, p); }

Str slice(View t, size_t a, size_t b = Str::npos) {                       // t[a:b]
    a = std::min(a, t.size());
    b = std::min(b, t.size());
    return a < b ? Str(t.substr(a, b - a)) : Str();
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

size_t ifs_at(View t, size_t i) {                      // how long a ${IFS} or $IFS\b at t[i] is, or 0
    if (starts(t, i, U"${IFS}")) return 6;
    return starts(t, i, U"$IFS") && !(i + 4 < t.size() && word(t[i + 4])) ? 4 : 0;
}

Str no_ifs(View t) {                                   // re.sub(r"\$\{IFS\}|\$IFS\b", " ", t)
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
        if (++i < n && fmt[i] == U'%') { out += U'%'; ++i; continue; }    // %% only: % % and %2% are no format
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

bool b64bytes(const Str& text, std::string& bytes) {   // base64.b64decode(text)
    static const std::string abc = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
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
    return quad != 1 && !(quad && quad + pads < 4);                        // Incorrect padding
}

bool b64decode(const Str& text, Str& out) {            // base64.b64decode(text).decode("utf-8", "replace")
    std::string bytes;
    if (!b64bytes(text, bytes)) return false;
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
        const Str f = unescape(argv[1]);                // escapes are read in the format and in what %b prints, never in a %s
        auto flagged = [](const Str& s, size_t j) {    // just past the -?\d* of a % directive
            if (j < s.size() && s[j] == U'-') ++j;
            while (j < s.size() && digit(s[j])) ++j;
            return j;
        };
        Str fmt, kinds;
        const Str single = replaced(f, U"%%", U"");
        for (size_t i = 0; i < single.size(); ++i) {
            size_t j = single[i] == U'%' ? flagged(single, i + 1) : single.size();
            if (j < single.size() && letter(single[j])) { kinds += single[j]; i = j; }
        }
        for (size_t i = 0; i < f.size();) {
            size_t j = f[i] == U'%' ? flagged(f, i + 1) : f.size();
            if (j < f.size() && f[j] == U'b') { fmt += f.substr(i, j - i) + U's'; i = j + 1; }
            else fmt += f[i++];
        }
        Words args = tail(argv, 2);
        for (size_t k = 0; k < args.size() && k < kinds.size(); ++k) if (kinds[k] == U'b') args[k] = unescape(args[k]);
        Str text = fmt;
        if (!args.empty() && !format(fmt, args, text)) text = fmt + U" " + join(args, U" ");
        return text;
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
size_t close(View text, size_t j) {                    // _close: just after the ) that closes a ( opened before j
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

const int ANSI_DEEP = 900;                             // "$( "$( ... nested past Python's own stack: RecursionError there

Str ansi_c(View text, int depth = 0) {                 // _ansi_c: $'\x72m' is rm; c=rm${IFS}-rf holds "rm -rf"
    if (depth > ANSI_DEEP) throw Unreadable();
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
                    out += text.substr(i, eq + 1 - i);
                    out += shlex_quote(no_ifs(text.substr(eq + 1, j - eq - 1)));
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
            if (starts(text, i, U"$(") && !starts(text, i, U"$((")) {       // "$( ... )": quotes start afresh in there
                size_t end = close(text, i + 2);
                out += U"$(" + ansi_c(end - 1 > i + 2 ? text.substr(i + 2, end - i - 3) : View(), depth + 1);
                out += text[end - 1];
                i = end;
                continue;
            }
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
                out += shlex_quote(unescape(Str(text.substr(i + 2, j - i - 2))));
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
    Str here(const Str& code) const {                  // _here: known(), for code the same shell runs (eval, trap)
        const Str text = known(code);
        Words parts;                                   // "...", '...', \x, a run of anything else, or one character
        for (size_t i = 0; i < text.size();) {
            size_t j = i + 1;
            if (text[i] == U'"') {
                while (j < text.size() && text[j] != U'"') j += text[j] == U'\\' ? 2 : 1;
                j = j < text.size() ? j + 1 : i + 1;
            } else if (text[i] == U'\'') {
                j = text.find(U'\'', j);
                j = j == Str::npos ? i + 1 : j + 1;
            } else if (text[i] == U'\\') j = std::min(i + 2, text.size());
            else j = std::min(text.find_first_of(U"\"'\\", j), text.size());
            parts.push_back(text.substr(i, j - i));
            i = j;
        }
        Words own;                                     // names a later shell's code, in single quotes, may set itself
        for (auto& part : parts) {
            if (part[0] != U'\'') continue;
            for (size_t i = 1; i < part.size(); ++i) {
                if (!(letter(part[i]) || part[i] == U'_') || word(part[i - 1]) || part[i - 1] == U'$' || part[i - 1] == U'{') continue;
                size_t j = i;
                while (j < part.size() && word(part[j])) ++j;
                own.push_back(part.substr(i, j - i));
                i = j - 1;
            }
        }
        Pairs others;
        for (auto& kv : assigned) if (!in(own, kv.first)) others.push_back(kv);
        Str out;
        for (auto& part : parts) out += vars_in(part, part[0] == U'\'' ? others : assigned);
        return out;
    }
    const Str* value(const Str& name) const {
        for (auto& kv : assigned) if (kv.first == name) return &kv.second;
        return nullptr;
    }
    size_t default_at(const Str& w, size_t i, Str& said) const {   // _DEFAULT at w[i]: where it ends (0: none), and its word
        size_t a = i + 2, b = a;
        if (!starts(w, i, U"${")) return 0;
        while (b < w.size() && word(w[b])) ++b;
        size_t c = b + (b < w.size() && w[b] == U':');
        if (b == a || c >= w.size() || (w[c] != U'-' && w[c] != U'=')) return 0;
        size_t end = w.find_first_of(U"{}", c + 1);
        if (end == Str::npos || w[end] != U'}') return 0;
        const Str* set = value(w.substr(a, b - a));
        said = set && !set->empty() ? *set : w.substr(c + 1, end - c - 1);
        return end + 1;
    }
    Str defaults(const Str& w) const {                 // _DEFAULT.sub: ${x:-rm} is rm, when nothing set x
        Str out, said;
        for (size_t i = 0; i < w.size();) {
            size_t end = default_at(w, i, said);
            if (end) { out += said; i = end; } else out += w[i++];
        }
        return out;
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
    for (size_t k = 0; k < raw.size(); ++k) {          // the command word itself: ${_x:-rm} and $(echo rm) are rm
        const Str w = raw[k], said = w.find(U'$') != Str::npos ? state.defaults(state.known(w)) : w;
        if (said != w) {
            Words cut = split(said);
            if (cut.empty()) cut = {said};
            raw.erase(raw.begin() + k);
            raw.insert(raw.begin() + k, cut.begin(), cut.end());
        }
        if (!takes(base(w)) && !starts(w, U"-") && !all_digits(w) && !assign(w)) break;
    }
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
    Words rest = tail(argv, 1);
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
    if (name == U"eval") { run(state.here(join(rest, U" ")), slashes, depth + 1, feed, found); return Printed(); }
    if (name == U"trap" && rest.size() > 1) {          // trap 'rm -rf ~' EXIT: the text runs when the shell ends
        const Str& code = rest[rest[0] == U"--" ? 1 : 0];
        if (!starts(code, U"-")) run(state.here(code), slashes, depth + 1, Printed(), found);
        return Printed();
    }
    if (name == U"read" && feed) {                     // read -r c <<< 'rm -rf ~'; eval "$c"
        Words into;
        for (auto& w : rest)
            if (!w.empty() && (letter(w[0]) || w[0] == U'_') && std::all_of(w.begin(), w.end(), word)) into.push_back(w);
        if (into.empty()) into = {U"REPLY"};
        const Str said = strip(*feed), line = said.substr(0, said.find(U'\n'));
        for (size_t k = 0, i = 0; k < into.size(); ++k) {   // .split(None, len(into) - 1): the last name takes the rest
            while (i < line.size() && space(line[i])) ++i;
            if (i >= line.size()) break;
            size_t j = i;
            while (j < line.size() && (k + 1 == into.size() || !space(line[j]))) ++j;
            state.set(into[k], line.substr(i, j - i));
            i = j;
        }
        return Printed();
    }
    if (name == U"printf" && rest.size() > 2 && rest[0] == U"-v") {        // printf -v c '%s' 'rm -rf ~'; eval "$c"
        Words said = tail(rest, 2);
        said.insert(said.begin(), U"printf");
        state.set(rest[1], stdout_of(said, Printed()).value_or(Str()));
        return Printed();
    }
    if ((name == U"source" || name == U".") && !rest.empty()) {            // source <(echo ...)
        if (starts(rest[0], U"<(")) proc(rest[0]);
        found.push_back(argv);
        return Printed();
    }
    if (name == U"git") {
        Str verb;
        if (!rest.empty() && state.default_at(rest[0], 0, verb) == rest[0].size() && !rest[0].empty()) argv[1] = rest[0] = verb;   // git ${_x:-push}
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

// ---- PowerShell, read as the same work in a POSIX shell -----------------------------------------------------
// posix() and the _ps_ functions of hookkit.py, each under its name there. A statement is a pipeline of commands; a
// command is a list of words, redirects and groups.
struct PsPart { Str text; char32_t how; bool operator==(const PsPart& o) const { return how == o.how && text == o.text; } };
using PsWord = std::vector<PsPart>;                    // how: ' plain, " read for variables, 0 bare
struct PsItem;
using PsCmd = std::vector<PsItem>;
using PsPipe = std::vector<PsCmd>;
struct PsItem {                                        // kind: 'w' a word, '>' and 'a' (>>) a redirect, '(' and '{' a group
    char kind;
    PsWord word;
    std::vector<PsPipe> inner;
};
using PsWords = std::vector<PsWord>;
struct PsHeld { bool code; Str text; PsWords words; };                     // what a variable holds: code to fetch, or words
using PsKnown = std::map<Str, PsHeld>;
struct PsValue { bool list; bool on; PsWords words; };
using PsNamed = std::vector<std::pair<Str, PsValue>>;
const int PS_DEEP = 100;

const std::vector<std::pair<Str, std::vector<Str>>> PS_NAMES = {
    {U"rm", {U"remove-item", U"ri", U"rm", U"del", U"erase", U"rd", U"rmdir"}}, {U"mv", {U"move-item", U"mi", U"mv", U"move"}},
    {U"cp", {U"copy-item", U"cpi", U"cp", U"copy"}}, {U"cat", {U"get-content", U"gc", U"cat", U"type"}},
    {U"ls", {U"get-childitem", U"gci", U"dir", U"ls"}}, {U"item", {U"get-item", U"gi"}},
    {U"cd", {U"set-location", U"sl", U"cd", U"chdir", U"push-location", U"pushd"}},
    {U"echo", {U"write-output", U"write-host", U"echo", U"write"}},
    {U"curl", {U"invoke-webrequest", U"iwr", U"invoke-restmethod", U"irm", U"curl", U"wget", U"start-bitstransfer"}},
    {U"iex", {U"invoke-expression", U"iex"}}, {U"kill", {U"stop-process", U"spps", U"kill"}}, {U"stop", {U"stop-service", U"spsv"}},
    {U"grep", {U"select-string", U"sls"}},
    {U"tee", {U"set-content", U"sc", U"out-file", U"add-content", U"ac", U"tee-object", U"tee", U"clear-content", U"clc"}},
    {U"start", {U"start-process", U"saps", U"start"}}};
const std::vector<Str> PS_SWITCH = {U"recurse", U"force", U"passthru", U"nonewline", U"append", U"whatif", U"confirm", U"verbose", U"raw",
                                    U"wait", U"usebasicparsing", U"file", U"directory", U"hidden", U"name", U"useb", U"nonewwindow",
                                    U"asbytestream", U"quiet", U"simplematch", U"casesensitive"};
const std::vector<Str> PS_NO_PROGRAM = {U"if", U"else", U"elseif", U"foreach", U"for", U"while", U"do", U"try", U"catch", U"finally",
                                        U"switch", U"function", U"param", U"return", U"until", U"in"};

Str lower(const Str& s) { return to_str(py::lower(to_utf8(s))); }
size_t words_end(const Str& t, size_t i) { while (i < t.size() && word(t[i])) ++i; return i; }
size_t spaces_end(const Str& t, size_t i) { while (i < t.size() && space(t[i])) ++i; return i; }
bool like(const Str& t, size_t i, const char* s, size_t* end = nullptr) {   // s at t[i], as re.IGNORECASE compares
    for (; *s; ++s, ++i) if (i >= t.size() || py::fold(int32_t(t[i])) != py::fold(*s)) return false;
    if (end) *end = i;
    return true;
}
Str undollared(const Str& t) { return !t.empty() && t.back() == U'\n' ? t.substr(0, t.size() - 1) : t; }   // where re's $ matches
Str lined(const std::vector<Str>& all, const Str& sep) {                  // sep.join(x for x in all if x)
    Words some;
    for (auto& x : all) if (!x.empty()) some.push_back(x);
    return join(some, sep);
}

struct PsVar { size_t end; Str name; bool env; };      // env: ${x}, ${env:x} or $env:x, not a bare $x
bool ps_variable(const Str& t, size_t i, PsVar& got) { // _PS_VARIABLE at t[i]
    if (i >= t.size() || t[i] != U'$') return false;
    size_t a = i + 1, b;
    if (a < t.size() && t[a] == U'{') {
        ++a;
        like(t, a, "env:", &a);
        b = words_end(t, a);
        if (b == a || b >= t.size() || t[b] != U'}') return false;
        got = {b + 1, t.substr(a, b - a), true};
        return true;
    }
    size_t e;
    if (like(t, a, "env:", &e) && (b = words_end(t, e)) > e) { got = {b, t.substr(e, b - e), true}; return true; }
    b = words_end(t, a);
    got = {b, t.substr(a, b - a), false};
    return b > a;
}

Str ps_text(const Str& given, bool live) {
    Str text = given, out;
    if (live) {                                        // `$ is a dollar sign, not a variable: \x02 until the end
        for (size_t i = 0; i < text.size(); ++i) {
            if (text[i] != U'`' || i + 1 >= text.size()) { out += text[i]; continue; }
            char32_t c = text[++i];
            if (c != U'0') out += c == U'n' ? U'\n' : c == U't' ? U'\t' : c == U'$' ? U'\x02' : c;
        }
        text.swap(out);
        out.clear();
        for (size_t i = 0; i < text.size();) {
            PsVar v;
            if (!ps_variable(text, i, v)) { out += text[i++]; continue; }
            out += U'\0';
            out += to_str(py::lower(to_utf8(v.name))) == U"userprofile" ? Str(U"HOME") : v.name;
            out += U'\x01';
            i = v.end;
        }
        text.swap(out);
        out.clear();
    }
    for (size_t i = 0; i < text.size();) {             // these step into single quotes, never behind a backslash
        if (!in(U"\"$`\\\x02", text[i])) { out += text[i++]; continue; }
        out += U"\"'";
        for (; i < text.size() && in(U"\"$`\\\x02", text[i]); ++i) out += text[i] == U'\x02' ? U'$' : text[i];
        out += U"'\"";
    }
    text.swap(out);
    out.clear();
    for (size_t i = 0; i < text.size(); ++i) {
        size_t e = text[i] == U'\0' ? words_end(text, i + 1) : i;
        if (text[i] == U'\0' && e > i + 1 && e < text.size() && text[e] == U'\x01') { out += U"${" + text.substr(i + 1, e - i - 1) + U"}"; i = e; }
        else out += text[i];
    }
    return out;
}

PsWord ps_word(const Str& text, size_t& i) {
    PsWord parts;
    Str bare;
    auto flush = [&] { if (!bare.empty()) parts.push_back({bare, 0}); bare.clear(); };
    while (i < text.size()) {
        char32_t ch = text[i];
        size_t shut;
        if (ch == U'\'' || ch == U'"') {
            size_t j = i + 1;
            Str got;
            while (j < text.size()) {
                if (text[j] == ch && j + 1 < text.size() && text[j + 1] == ch) { got += ch; j += 2; }
                else if (ch == U'"' && text[j] == U'`' && j + 1 < text.size()) { got += text.substr(j, 2); j += 2; }
                else if (text[j] == ch) break;
                else got += text[j++];
            }
            flush();
            parts.push_back({got, ch});
            i = j + 1;
        } else if (ch == U'`' && i + 1 < text.size() && text[i + 1] != U'\r' && text[i + 1] != U'\n') {
            bare += text.substr(i, 2);
            i += 2;
        } else if (starts(text, i, U"${") && (shut = text.find(U'}', i)) != Str::npos) {
            bare += text.substr(i, shut + 1 - i);
            i = shut + 1;
        } else if (in(U" \t\r\n;|&(){}<>", ch)) break;
        else { bare += ch; ++i; }
    }
    flush();
    return parts;
}

Str ps_plain(const PsWord& w) { Str out; for (auto& p : w) out += p.text; return out; }
Str ps_plain(const PsItem& p) { return p.kind == 'w' ? ps_plain(p.word) : Str(); }
PsWord ps_one(const Str& text, char32_t how = 0) {     // a word of one part (made in steps: newer GCCs take nested braces for a dangling pointer)
    PsWord w;
    w.push_back(PsPart{text, how});
    return w;
}
PsItem ps_item(const Str& text, char32_t how = 0) { return {'w', ps_one(text, how), {}}; }

std::vector<PsPipe> ps_read(const Str& text, size_t& i, char32_t shut = 0, int depth = 0) {   // i: where it starts, then ends
    if (depth > PS_DEEP) throw Unreadable();
    std::vector<PsPipe> statements;
    PsPipe pipe;
    PsCmd cmd;
    bool called = false;
    auto end = [&](bool whole) {
        if (!cmd.empty()) pipe.push_back(std::move(cmd));
        cmd.clear();
        if (whole && !pipe.empty()) { statements.push_back(std::move(pipe)); pipe.clear(); }
    };
    auto at = [&](size_t k) { return k < text.size() ? text[k] : U'\0'; };
    auto newline = [&](size_t k) { return at(k) == U'\n' ? k + 1 : at(k) == U'\r' && at(k + 1) == U'\n' ? k + 2 : size_t(0); };
    while (i < text.size()) {
        char32_t c = text[i];
        size_t k = i, e;
        if (c == U' ' || c == U'\t' || c == U'\r') { ++i; continue; }
        if (c == U'`' && (e = newline(i + 1))) { i = e; continue; }
        if (c == U'<' && at(i + 1) == U'#' && (e = text.find(U"#>", i + 2)) != Str::npos) { i = e + 2; continue; }
        if (c == U'#') { i = std::min(text.find(U'\n', i), text.size()); continue; }
        if (c == U'@' && (at(i + 1) == U'\'' || at(i + 1) == U'"')) {      // @' a here-string '@
            char32_t q = at(i + 1);
            for (k = i + 2; at(k) == U' ' || at(k) == U'\t';) ++k;
            size_t from = newline(k), to = Str::npos;
            for (size_t b = from; from && b < text.size() && to == Str::npos; ++b)
                if ((e = newline(b)) && at(e) == q && at(e + 1) == U'@') to = b;
            if (to != Str::npos) { cmd.push_back(ps_item(text.substr(from, to - from), q)); i = e + 2; continue; }
            k = i;
        }
        if (c == U'*' || digit(c)) ++k;                                    // 2>&1, *> f
        if (at(k) == U'>') {
            bool add = at(k + 1) == U'>';
            k += add ? 2 : 1;
            if (at(k) == U'&' && k + 1 < text.size() && digit(text[k + 1])) { i = k + 2; continue; }
            while (at(k) == U' ' || at(k) == U'\t') ++k;
            i = k;
            PsWord w = ps_word(text, i);
            if (!w.empty()) cmd.push_back({add ? 'a' : '>', w, {}});
            continue;
        }
        bool twice = (c == U'|' || c == U'&') && at(i + 1) == c;
        bool opens = ((c == U'$' || c == U'@') && at(i + 1) == U'(') || (c == U'@' && at(i + 1) == U'{');
        if (twice || opens || in(U"|;\n&(){}", c)) {
            i += twice || opens ? 2 : 1;
            char32_t last = text[i - 1];
            if (last == U'(' || last == U'{') {
                PsItem group{last == U'{' && !opens ? '{' : '(', {}, {}};
                group.inner = ps_read(text, i, last == U'{' ? U'}' : U')', depth + 1);
                cmd.push_back(std::move(group));
                if (at(i) == U'.' && (e = words_end(text, i + 1)) > i + 1) i = starts(text, e, U"()") ? e + 2 : e;   // (irm URL).Content
            } else if (c == U')' || c == U'}') {
                if (c == shut) break;
            } else if (c == U'&' && !twice && cmd.empty()) called = true;  // & 'git' push: the call operator
            else end(twice || c != U'|');
            continue;
        }
        size_t from = i;
        PsWord w = ps_word(text, i);
        if (cmd.empty() && !w.empty() && w[0].how && !called) cmd.push_back(ps_item(U"echo"));   // a string alone is printed
        if (!w.empty()) cmd.push_back(called && cmd.empty() ? ps_item(ps_plain(w)) : PsItem{'w', w, {}});
        called = false;
        i = std::max(i, from + 1);
    }
    end(true);
    return statements;
}

Str ps_quoted(const PsWord& w, bool path = false) {
    Str out;
    for (auto& p : w) out += ps_text(path ? replaced(p.text, U"\\", U"/") : p.text, p.how != U'\'');
    bool safe = !out.empty() && std::all_of(out.begin(), out.end(), [](char32_t c) { return word(c) || in(U"./:@%+=~*?-", c); });
    return safe ? out : U"\"" + out + U"\"";
}

PsWords ps_list(const PsWord& w) {                     // a,b,'c' is three words
    PsWords out(1), some;
    for (auto& p : w) {
        Words pieces = p.how ? Words{p.text} : split(p.text, U',');
        for (size_t k = 0; k < pieces.size(); ++k) {
            if (k) out.emplace_back();
            if (!pieces[k].empty()) out.back().push_back({pieces[k], p.how});
        }
    }
    for (auto& x : out) if (!x.empty()) some.push_back(x);
    return some;
}

void more(PsWords& to, const PsWords& from) { to.insert(to.end(), from.begin(), from.end()); }
PsWords plus(PsWords a, const PsWords& b) { more(a, b); return a; }
PsWords cut(const PsWords& w, size_t a, size_t b = Str::npos) {           // w[a:b]
    b = std::min(b, w.size());
    return a < b ? PsWords(w.begin() + a, w.begin() + b) : PsWords();
}

void ps_args(const PsCmd& cmd, size_t i, PsNamed& named, PsWords& plain) {
    auto put = [&](const Str& name, PsValue v) {
        for (auto& kv : named) if (kv.first == name) { kv.second = std::move(v); return; }
        named.emplace_back(name, std::move(v));
    };
    while (i < cmd.size()) {
        const PsItem& p = cmd[i++];
        if (p.kind != 'w') continue;
        Str t = ps_plain(p), value;
        size_t e = 0;
        bool flag = !p.word[0].how && t.size() > 1 && t[0] == U'-' && letter(t[1]);
        if (flag) {                                    // -([A-Za-z]\w*)(?::(.*))?$
            e = words_end(t, 1);
            if (e < t.size() && t[e] == U':') value = t.substr(e + 1);
            else flag = e == t.size() || (t[e] == U'\n' && e + 1 == t.size());
        }
        if (!flag) { more(plain, ps_list(p.word)); continue; }
        Str name = lower(t.substr(1, e - 1));
        auto sw = std::find_if(PS_SWITCH.begin(), PS_SWITCH.end(), [&](const Str& s) { return starts(s, name); });
        if ((sw != PS_SWITCH.end() && name != U"f" && name != U"n") || name == U"fo" || name == U"f")
            put(sw != PS_SWITCH.end() ? *sw : name, {false, lower(value) != U"$false", {}});
        else if (!value.empty()) put(name, {true, false, PsWords(1, ps_one(value))});
        else if (i < cmd.size() && cmd[i].kind == 'w') put(name, {true, false, ps_list(cmd[i++].word)});
    }
}

PsWords ps_named(const PsNamed& named, std::initializer_list<const char32_t*> names) {
    for (auto& kv : named)
        if (kv.second.list && std::any_of(names.begin(), names.end(), [&](const char32_t* n) { return starts(Str(n), kv.first); })) return kv.second.words;
    return {};
}
bool ps_on(const PsNamed& named, const Str& name) {    // named.get(name), as a condition
    for (auto& kv : named) if (kv.first == name) return kv.second.list ? !kv.second.words.empty() : kv.second.on;
    return false;
}

PsWords ps_array(const PsCmd& rest) {
    if (rest.size() != 1) return {};
    if (rest[0].kind == 'w') return ps_list(rest[0].word);
    PsWords out;
    if (rest[0].kind != '(') return out;
    const PsWord echo = ps_one(U"echo");
    for (auto& pipe : rest[0].inner) {
        if (pipe.size() != 1 || pipe[0][0].kind != 'w' || !(pipe[0][0].word == echo)) return {};
        for (auto& p : pipe[0]) if (p.kind != 'w') return {};
        for (size_t k = 1; k < pipe[0].size(); ++k) more(out, ps_list(pipe[0][k].word));
    }
    return out;
}

PsWords ps_program(const PsCmd& given) {
    const PsCmd& cmd = given.size() == 1 && given[0].kind == '(' && given[0].inner.size() == 1 && given[0].inner[0].size() == 1
                           ? given[0].inner[0][0] : given;
    if (cmd.size() < 2 || cmd[1].kind != 'w' || starts(ps_plain(cmd[1]), U"-")) return {};
    Str name = lower(ps_plain(cmd[0]));
    return name == U"get-command" || name == U"gcm" ? PsWords{cmd[1].word} : PsWords{};
}

const PsHeld* ps_held(const PsKnown& known, const Str& name) { auto it = known.find(name); return it == known.end() ? nullptr : &it->second; }

Str ps_live(const PsWord& w, const PsKnown& known) {
    Str out;
    for (auto& p : w)
        for (size_t i = 0; i < p.text.size();) {
            PsVar v;
            if (p.how == U'\'' || !ps_variable(p.text, i, v)) { out += p.text[i++]; continue; }
            const PsHeld* got = p.text[i + 1] == U'{' || !v.env ? ps_held(known, lower(v.name)) : nullptr;
            out += got && !got->code && got->words.size() == 1 ? ps_plain(got->words[0]) : p.text.substr(i, v.end - i);
            i = v.end;
        }
    return out;
}

PsCmd ps_filled(PsCmd cmd, const PsKnown& known) {
    if (cmd.size() > 1 && cmd[0].kind == 'w' && cmd[0].word == ps_one(U"return") && cmd[1].kind == 'w' && !cmd[1].word[0].how) cmd.erase(cmd.begin());
    if (cmd.size() > 1 && cmd[0].kind != 'w') {
        PsWords named = ps_program({cmd[0]});
        if (!named.empty()) cmd[0] = {'w', named[0], {}};
    }
    PsCmd out;
    for (size_t k = 0; k < cmd.size(); ++k) {
        const PsItem& p = cmd[k];
        const PsHeld* held = nullptr;
        if (p.kind == 'w' && p.word.size() == 1 && !p.word[0].how) {
            const Str& t = p.word[0].text;
            if (t.size() > 1 && (t[0] == U'$' || t[0] == U'@') && words_end(t, 1) == t.size()) held = ps_held(known, lower(t.substr(1)));
        }
        Str next = k == 0 && cmd.size() > 1 ? ps_plain(cmd[1]) : Str();
        bool runs = !next.empty() && (letter(next[0]) || next[0] == U'.' || undollared(next) == U"-C" || undollared(next) == U"-c");
        if (held && !held->code && (held->words.size() > 1 || runs)) for (auto& w : held->words) out.push_back({'w', w, {}});
        else out.push_back(p);
    }
    return out;
}

bool ps_unreadable(const PsWord& w, const PsKnown& known) {
    for (auto& p : w) {
        if (p.how == U'\'') continue;
        if (p.text.find(U"$_") != Str::npos) return true;
        for (size_t i = 0; i < p.text.size();) {
            PsVar v;
            if (!ps_variable(p.text, i, v)) { ++i; continue; }
            Str name = lower(v.name);
            if (!v.env && name != U"home" && name != U"pwd" && !ps_held(known, name)) return true;
            i = v.end;
        }
    }
    return false;
}

Str ps_verb(const Str& name) {
    for (auto& kv : PS_NAMES) if (in(kv.second, name)) return kv.first;
    return Str();
}
bool ps_env(const Str& t, size_t& at) {                // (?i)env:[\\/]?
    if (!like(t, 0, "env:", &at)) return false;
    if (at < t.size() && (t[at] == U'\\' || t[at] == U'/')) ++at;
    return true;
}
bool ps_path(const Str& t) {                           // .\x, C:\x, ~\x, dir\x, on one line
    size_t k = 0;
    while (k < t.size() && (word(t[k]) || t[k] == U'.' || t[k] == U'-')) ++k;
    if (!k && !t.empty() && t[0] == U'~') k = 1;
    if (k == 1 && letter(t[0]) && t.size() > 1 && t[1] == U':') k = 2;
    return k && k < t.size() && t[k] == U'\\' && undollared(t).find_first_of(U"\r\n", k) == Str::npos;
}

Str posix(const Str& command, int depth = 0);
Str ps_pipe(const PsPipe& pipe, PsKnown& known, bool kept = false);

Str ps_command(PsCmd cmd, const PsPipe& pipe, size_t place, PsKnown& known, Words& first) {   // `before` is pipe[:place]; what runs before it: first
    cmd = ps_filled(std::move(cmd), known);
    Words out, said;
    std::vector<Str> held(cmd.size());
    for (auto& p : cmd) {
        if (p.kind != 'w') continue;
        for (auto& part : p.word) {                    // "... $(irm URL) ..."
            if (part.how != U'"') continue;
            for (size_t at = part.text.find(U"$("); at != Str::npos; at = part.text.find(U"$(", at)) {
                at += 2;
                for (auto& s : ps_read(part.text, at, U')')) first.push_back(ps_pipe(s, known, true));
            }
        }
    }
    said = first;
    for (size_t k = 0; k < cmd.size(); ++k) {          // ( ... ) and { ... }: what they hold runs too
        if (cmd[k].kind != '(' && cmd[k].kind != '{') continue;
        Words inner;
        for (auto& s : cmd[k].inner) inner.push_back(ps_pipe(s, known, cmd[k].kind == '('));
        first.insert(first.end(), inner.begin(), inner.end());
        if (cmd[k].kind == '(' && cmd[0].kind == 'w') { Str all = lined(inner, U"\n"); held[k] = U"$(" + (all.empty() ? Str(U":") : all) + U")"; }
        else said.insert(said.end(), inner.begin(), inner.end());
    }
    size_t spot = cmd.size();
    PsCmd words;
    for (size_t k = 0; k < cmd.size(); ++k) {
        if (cmd[k].kind == 'w') { if (words.empty()) spot = k; words.push_back(cmd[k]); }
        if (cmd[k].kind == '>' || cmd[k].kind == 'a')
            out.push_back((cmd[k].kind == 'a' ? U">> " : U"> ") + (lower(ps_plain(cmd[k].word)) == U"$null" ? Str(U"/dev/null") : ps_quoted(cmd[k].word, true)));
    }
    auto line = [&](Words w) { w.insert(w.end(), out.begin(), out.end()); return join(w, U" "); };
    if (words.empty()) return out.empty() ? Str() : line({U":"});
    Str name = ps_plain(words[0]);
    if (words.size() == 1 && !name.empty() && name[0] == U'$') {           // \$\{?env:(\w+)\}?: a variable alone is printed
        size_t a = name.size() > 1 && name[1] == U'{' ? 2 : 1, b = 0;
        if (like(name, a, "env:", &a) && (b = words_end(name, a)) > a && (b == name.size() || (name[b] == U'}' && b + 1 == name.size())))
            return line({U"echo \"${" + name.substr(a, b - a) + U"}\""});
    }
    Str low = lower(name);
    if ((low == U"foreach-object" || low == U"foreach" || low == U"%") && place)   // X | % { Remove-Item $_ } is X | Remove-Item
        for (auto& part : cmd) {
            if (part.kind != '{') continue;
            for (auto& s : part.inner) {
                if (s.size() != 1 || s[0][0].kind != 'w' || ps_verb(lower(ps_plain(s[0][0]))) != U"rm") continue;
                PsCmd rest;
                bool any = false;
                for (size_t k = 0; k < s[0].size(); ++k) {
                    bool each = ps_plain(s[0][k]).find(U"$_") != Str::npos;
                    any = any || (k && each);
                    if (!each) rest.push_back(s[0][k]);
                }
                Words unused;
                if (any) return ps_command(rest, pipe, place, known, unused);
            }
        }
    size_t cwd = 0;
    if ((like(name, 0, "$PWD", &cwd) || like(name, 0, "$PSScriptRoot", &cwd)) && cwd < name.size() && (name[cwd] == U'\\' || name[cwd] == U'/')) {
        name = U"./" + name.substr(cwd + 1);           // & "$PWD\x.ps1"
        words[0] = cmd[spot] = ps_item(name, U'\'');
        low = lower(name);
    }
    if (starts(name, U"$") || in(PS_NO_PROGRAM, low)) return Str();
    if (name == U".") {                                // . .\x.ps1 reads a script into this session
        Words all = {U"."};
        for (size_t k = 1; k < words.size(); ++k) all.push_back(ps_quoted(words[k].word, true));
        return all.size() > 1 ? join(all, U" ") : Str();
    }
    Str verb = ps_verb(lower(base(replaced(name, U"\\", U"/"))));
    if (verb.empty()) {
        if (low == U"measure-object" || low == U"measure") return U"wc -l";
        Words typed;
        for (size_t k = 0; k < cmd.size(); ++k) {
            Str w = cmd[k].kind == 'w' ? ps_quoted(cmd[k].word, ps_path(ps_plain(cmd[k]))) : held[k];
            if (!w.empty()) typed.push_back(w);
        }
        first = said;                                  // git push origin (git branch --show-current): a $(...)
        return line(typed);
    }
    PsNamed named;
    PsWords plain;
    ps_args(words, 1, named, plain);
    PsWords paths = ps_named(named, {U"path", U"literalpath", U"filepath"});
    auto quoted = [&](Words& to, const PsWords& from) { for (auto& w : from) to.push_back(ps_quoted(w)); };
    auto keep = [&](Words& to, const PsWords& from) { for (auto& w : from) if (!ps_unreadable(w, known)) to.push_back(ps_quoted(w, true)); };
    if (ps_on(named, U"whatif")) return Str();         // a dry run does nothing
    PsWords all = plus(paths, plain);
    Str one = all.empty() ? Str() : ps_plain(all[0]);
    size_t at = 0;
    Words said_ = {verb};
    if (verb == U"rm") {
        PsWords aim;
        bool deep = ps_on(named, U"recurse");
        auto slash = [](const PsWord& w) { Str t = ps_plain(w); return t.size() == 2 && t[0] == U'/' && letter(t[1]); };   // cmd's rd /s /q
        for (auto& w : plain) deep = deep || (slash(w) && lower(ps_plain(w)) == U"/s");
        for (size_t k = 0; k < all.size(); ++k) {
            Str t = ps_plain(all[k]);
            bool drive = like(t, 0, "env:") || like(t, 0, "variable:") || like(t, 0, "function:") || like(t, 0, "alias:") ||
                         (like(t, 0, "hk") && t.size() > 4 && word(t[2]) && word(t[3]) && t[4] == U':');
            if (!drive && (k < paths.size() || !slash(all[k]))) aim.push_back(all[k]);
        }
        const PsCmd* source = nullptr;
        bool only = false;
        for (size_t k = 0; k < place; ++k) {
            Str b = lower(ps_plain(pipe[k][0]));
            if (!source && ps_verb(b) == U"ls") source = &pipe[k];
            b = undollared(b);
            only = only || (pipe[k][0].kind == 'w' && (b == U"where-object" || b == U"where" || b == U"?" || b == U"select-object" || b == U"select"));
        }
        if (source && aim.empty()) {                   // Get-ChildItem X | Remove-Item
            PsNamed got;
            PsWords where;
            ps_args(*source, 1, got, where);
            PsWords narrow = ps_named(got, {U"filter", U"include"}), folder = ps_named(got, {U"path", U"literalpath"});
            if (narrow.empty()) narrow = cut(where, 1, 2);
            if (folder.empty()) folder = cut(where, 0, 1);
            if (folder.empty()) folder.push_back(ps_one(U"."));
            Words find = {U"find"};
            keep(find, cut(folder, 0, 1));
            if (find.size() == 1) return Str();
            if (!narrow.empty()) { find.push_back(U"-name"); find.push_back(ps_quoted(narrow[0])); }
            else if (only) { find.push_back(U"-newer"); find.push_back(U"x"); }
            else if (!deep && !ps_on(got, U"recurse")) { find.push_back(U"-maxdepth"); find.push_back(U"1"); }
            find.push_back(U"-delete");
            return join(find, U" ");
        }
        if (deep) said_.push_back(U"-r");
        if (ps_on(named, U"force")) said_.push_back(U"-f");
        size_t was = said_.size();
        keep(said_, aim);
        return said_.size() > was ? join(said_, U" ") : Str();
    }
    if (verb == U"mv" || verb == U"cp") { keep(said_, all); keep(said_, ps_named(named, {U"destination"})); return join(said_, U" "); }
    if (verb == U"ls" || verb == U"item") {
        Str rest = ps_env(one, at) ? undollared(one.substr(at)) : Str();
        if (at && rest.find(U'\n') == Str::npos) return line({rest.empty() || rest == U"*" ? Str(U"env") : U"printenv " + ps_quoted(ps_one(rest))});
        said_ = {U"ls"};
        keep(said_, all);
        return line(said_);
    }
    if (verb == U"cat" && ps_env(one, at)) {
        Str rest = undollared(one.substr(at));
        if (!rest.empty() && words_end(rest, 0) == rest.size()) return U"printenv " + rest;
    }
    if (verb == U"grep") {
        quoted(said_, plus(ps_named(named, {U"pattern"}), cut(plain, 0, 1)));
        keep(said_, plus(cut(plain, 1), paths));
        return line(said_);
    }
    if (verb == U"tee") {
        bool add = low == U"add-content" || low == U"ac" || ps_on(named, U"append");
        Words aim;
        keep(aim, paths.empty() ? cut(plain, 0, 1) : paths);
        if (place) { if (add) said_.push_back(U"-a"); said_.insert(said_.end(), aim.begin(), aim.end()); return join(said_, U" "); }
        PsWords value = ps_named(named, {U"value", U"inputobject"});
        said_ = {U"echo"};
        quoted(said_, value.empty() ? cut(plain, paths.empty() ? 1 : 0) : value);
        said_.push_back(add ? U">>" : U">");
        said_.insert(said_.end(), aim.begin(), aim.end());
        return aim.empty() ? Str() : join(said_, U" ");
    }
    if (verb == U"curl") {
        PsWords saved = ps_named(named, {U"outfile", U"destination", U"o"});
        quoted(said_, plus(ps_named(named, {U"uri", U"source"}), plain));
        if (saved.empty()) return line(said_);
        said_.push_back(U"-o");
        keep(said_, saved);
        return join(said_, U" ");
    }
    if (verb == U"kill") {
        PsWords who = ps_named(named, {U"name", U"processname"});
        for (auto& kv : named) if (kv.first == U"name" && !kv.second.list && kv.second.on) who = plain;
        said_ = {who.empty() ? Str(U"kill") : Str(U"pkill")};
        quoted(said_, who.empty() ? plus(ps_named(named, {U"id"}), plain) : who);
        return join(said_, U" ");
    }
    if (verb == U"stop") {
        said_.clear();
        for (auto& w : plus(plain, ps_named(named, {U"name"}))) said_.push_back(U"systemctl stop " + ps_quoted(w));
        return join(said_, U"\n");
    }
    if (verb == U"start") {                            // one string is split as Windows does
        PsWords run = ps_named(named, {U"filepath"});
        said_.clear();
        quoted(said_, cut(run.empty() ? plain : run, 0, 1));
        for (auto& w : plus(ps_named(named, {U"argumentlist", U"args"}), cut(plain, 1))) {
            Str t = ps_plain(w);
            for (size_t i = spaces_end(t, 0); i < t.size(); i = spaces_end(t, i)) {
                size_t e = t[i] == U'"' ? t.find(U'"', i + 1) : Str::npos;
                if (e == Str::npos) for (e = i; e < t.size() && !space(t[e]);) ++e; else ++e;
                Str g = t.substr(i, e - i);
                size_t a = g.find_first_not_of(U'"');
                said_.push_back(ps_quoted(ps_one(a == Str::npos ? Str() : g.substr(a, g.find_last_not_of(U'"') + 1 - a))));
                i = e;
            }
        }
        return join(said_, U" ");
    }
    if (verb == U"iex") {
        PsWords code = ps_named(named, {U"command"});
        if (code.empty()) code = plain;
        if (!code.empty()) {
            Str var = ps_plain(code[0]);
            const PsHeld* got = ps_held(known, lower(var.substr(std::min(var.find_first_not_of(U'$'), var.size()))));
            if (got && got->code) first.push_back(got->text);              // $s = irm URL; iex $s
            else if (got) code = got->words;                               // $s = 'git push'; iex $s
        }
        if (!first.empty()) { Str runs = U"eval \"$(" + lined(first, U" ; ") + U")\""; first.clear(); return runs; }
        Str text;
        for (auto& w : code) text += ps_live(w, known);
        return code.empty() ? Str(U"bash") : posix(text);
    }
    if (verb == U"cat" || verb == U"cd") keep(said_, all); else quoted(said_, plain);
    return line(said_);
}

Str ps_pipe(const PsPipe& pipe, PsKnown& known, bool kept) {
    const PsCmd& cmd = pipe[0];
    std::vector<const PsItem*> head;
    for (auto& p : cmd) if (p.kind == 'w') head.push_back(&p);
    Str started = cmd[0].kind == 'w' ? ps_plain(cmd[0]) : Str(), var, op, tail_;
    if (starts(started, U"$")) {                       // \$(?:env:)?(\w+)(\+?=)?(.*)$
        size_t a = 1, e;
        if (like(started, 1, "env:", &e) && words_end(started, e) > e) a = e;
        size_t b = words_end(started, a);
        var = started.substr(a, b - a);
        if (starts(started, b, U"+=")) op = U"+="; else if (starts(started, b, U"=")) op = U"=";
        tail_ = started.substr(b + op.size());
    }
    Str second = head.size() > 1 ? ps_plain(*head[1]) : Str();
    if (!var.empty() && (!op.empty() || second == U"=" || second == U"+=")) {
        PsCmd rest;
        if (!tail_.empty()) {                          // $x='text', no spaces
            PsWord glued = cmd[0].word;
            glued[0].text = slice(glued[0].text, started.size() - tail_.size());
            glued.erase(std::remove_if(glued.begin(), glued.end(), [](const PsPart& p) { return p.text.empty(); }), glued.end());
            rest.push_back({'w', glued, {}});
        }
        for (size_t k = op.empty() ? 2 : 1; k < cmd.size(); ++k) rest.push_back(cmd[k]);
        Str key = lower(var);
        bool env = lower(started).find(U"env:") != Str::npos;
        auto ran_ = [&] { if (rest.empty()) return Str(); PsPipe p = pipe; p[0] = rest; return ps_pipe(p, known, true); };
        if (op == U"+=" || second == U"+=") {
            bool had = ps_held(known, key) != nullptr;
            PsHeld old = had ? known[key] : PsHeld{true, U"", {}};
            known.erase(key);
            PsWords extra = pipe.size() == 1 ? ps_array(rest) : PsWords();
            if (!old.code && !old.words.empty() && !extra.empty() && !env) {                    // $a += 'main'
                if (old.words.size() > 1) more(old.words, extra);
                else old.words[0].insert(old.words[0].end(), extra[0].begin(), extra[0].end());
                known[key] = old;
                return old.words.size() == 1 ? var + U"=" + ps_quoted(old.words[0]) : Str();
            }
            return lined({ran_(), had ? var + U"=\"${_}\"" : Str()}, U"\n");                    // what it holds now is not known
        }
        if (pipe.size() == 1 && rest.size() == 1 && rest[0].kind == 'w') {
            Str t = ps_plain(rest[0]);
            size_t dots = 0;
            while (dots < 2 && dots < t.size() && t[dots] == U'.') ++dots;
            bool runs = !t.empty() && (letter(t[0]) || (dots < t.size() && (t[dots] == U'\\' || t[dots] == U'/')));
            if (rest[0].word[0].how || !runs) {
                if (env || ps_unreadable(rest[0].word, known)) return Str();
                known[key] = {false, U"", ps_array(rest)};
                return var + U"=" + ps_quoted(rest[0].word);
            }
        }
        if (pipe.size() == 1) {                        // $a = @('push', 'origin'); git @a
            PsWords held;
            if (!rest.empty() && (rest[0].kind != 'w' || ps_list(rest[0].word).size() > 1)) held = ps_array(rest);
            if (held.empty()) held = ps_program(rest);
            if (!held.empty()) { known[key] = {false, U"", held}; return Str(); }
        }
        Str ran = ran_();
        if (starts(ran, U"git ") && ran.find(U'\n') == Str::npos && !env) return var + U"=$(" + ran + U")";
        if (starts(ran, U"curl ") && ran.find(U" -o ") == Str::npos) known[key] = {true, ran, {}};
        return ran;
    }
    if (kept && pipe.size() == 1 && cmd.size() == 1 && starts(started, U"$")) return Str();
    Words first, runs;
    for (size_t k = 0; k < pipe.size(); ++k) {
        Words ahead;
        Str text = ps_command(pipe[k], pipe, k, known, ahead);
        first.insert(first.end(), ahead.begin(), ahead.end());
        if (!text.empty()) runs.push_back(text);
    }
    if (!runs.empty()) first.push_back(join(runs, U" | "));
    return lined(first, U"\n");
}

Str utf16(const std::string& b) {                      // b.decode("utf-16-le", "replace")
    Str out;
    auto unit = [&](size_t i) { return char32_t(static_cast<unsigned char>(b[i]) | static_cast<unsigned char>(b[i + 1]) << 8); };
    size_t i = 0;
    for (; i + 1 < b.size(); i += 2) {
        char32_t c = unit(i);
        if (c >= 0xD800 && c < 0xDC00 && i + 3 < b.size() && unit(i + 2) >= 0xDC00 && unit(i + 2) < 0xE000) {
            out += 0x10000 + ((c - 0xD800) << 10) + (unit(i + 2) - 0xDC00);
            i += 2;
        } else if (c >= 0xD800 && c < 0xDC00 && i + 3 >= b.size()) { out += U'\xFFFD'; return out; }   // cut short: one sign for the rest
        else out += c >= 0xD800 && c < 0xE000 ? U'\xFFFD' : c;
    }
    return i < b.size() ? out + U'\xFFFD' : out;
}

Str ps_nested(const Words& argv) {
    if (argv.empty()) return Str();
    Str name = lower(base(replaced(argv[0], U"\\", U"/")));
    if (name.size() >= 4 && name.compare(name.size() - 4, 4, U".exe") == 0) name.resize(name.size() - 4);
    bool cmd = name == U"cmd";
    if (!cmd && name != U"pwsh" && name != U"powershell") return Str();
    for (size_t i = 1; i < argv.size(); ++i) {
        Str flag = lower(argv[i]);
        if (cmd) { if (in({U"/c", U"/k", U"//c", U"//k"}, flag)) return join(argv, U" ", i + 1); continue; }
        if (flag.size() > 1 && starts(Str(U"-command"), flag)) return join(argv, U" ", i + 1);
        if (flag == U"-e" || flag == U"-ec" || (starts(flag, U"-en") && words_end(flag, 1) == flag.size())) {
            std::string bytes;
            return i + 1 < argv.size() && b64bytes(argv[i + 1], bytes) ? utf16(bytes) : Str();
        }
        if ((flag.size() > 1 && starts(Str(U"-file"), flag)) || (flag.size() >= 4 && flag.compare(flag.size() - 4, 4, U".ps1") == 0)) return Str();
        if (!starts(flag, U"-")) return join(argv, U" ", i);               // powershell "git push": the text alone is -Command
        for (const char32_t* p : {U"-ex", U"-ep", U"-w", U"-v", U"-inp", U"-o", U"-config", U"-cus", U"-se", U"-ps"})
            if (starts(flag, Str(p))) { ++i; break; }                      // these take a value
    }
    return Str();
}

// The .NET calls posix() puts in words. Each reader answers where its match at t[i] ends (0: none) and what to put there.
Str ps_calls(Str text) {
    size_t e = 0;
    auto at = [&](size_t k) { return k < text.size() ? text[k] : U'\0'; };
    auto type = [&](size_t i, const char* space_, std::initializer_list<const char*> names) {      // \[(?:System\.)?A|B
        if (at(i) != U'[') return false;
        ++i;
        like(text, i, space_, &i);
        for (const char* n : names) if (like(text, i, n, &e)) return true;
        return false;
    };
    auto first_arg = [&](Str& arg) {                   // \s*([^,)]+)[^)]*\)
        size_t a = spaces_end(text, e), b = std::min(text.find_first_of(U",)", a), text.size()), shut = text.find(U')', b);
        if (a == b && a > e) --a;
        if (a == b || shut == Str::npos) return false;
        arg = text.substr(a, b - a);
        e = shut + 1;
        return true;
    };
    auto quote = [&](size_t k) { return at(k) == U'\'' || at(k) == U'"'; };
    auto pass = [&](const std::function<bool(size_t, Str&)>& reads) {
        Str out, put;
        for (size_t i = 0; i < text.size();) {
            if (reads(i, put)) { out += put; i = e; } else out += text[i++];
        }
        text.swap(out);
    };
    pass([&](size_t i, Str& put) {
        if (!type(i, "System.", {"Environment]::GetEnvironmentVariables("}) || (e = text.find(U')', e)) == Str::npos) return false;
        ++e;
        put = U" Get-ChildItem Env: ";
        return true;
    });
    pass([&](size_t i, Str& put) {
        if (!type(i, "System.", {"Environment]::GetEnvironmentVariable("})) return false;
        size_t a = spaces_end(text, e) + 1, b = words_end(text, a);
        if (!quote(a - 1) || b == a || !quote(b) || (e = text.find(U')', b)) == Str::npos) return false;
        ++e;
        put = U" $env:" + text.substr(a, b - a) + U" ";
        return true;
    });
    pass([&](size_t i, Str& put) {
        if (at(i) != U'(' || !like(text, spaces_end(text, i + 1), "New-Object", &e)) return false;
        size_t a = spaces_end(text, e);
        if (a == e) return false;
        like(text, a, "System.", &a);
        if (!like(text, a, "Net.WebClient", &a) || at(a = spaces_end(text, a)) != U')') return false;
        if (!like(text, a, ").DownloadString(", &e) && !like(text, a, ").DownloadData(", &e)) return false;
        a = spaces_end(text, e);
        size_t b = quote(a) ? text.find_first_of(U"'\"", a + 1) : at(a) == U'$' ? words_end(text, a + 1) : a;
        if (b == Str::npos || b <= a + (quote(a) ? 0 : 1)) return false;
        b += quote(a) ? 1 : 0;
        e = spaces_end(text, b);
        if (at(e) != U')') return false;
        ++e;
        put = U"(irm " + text.substr(a, b - a) + U")";
        return true;
    });
    pass([&](size_t i, Str& put) {
        if (at(i) != U'&') return false;
        size_t a = spaces_end(text, i + 1);
        if (at(a) == U'(') a = spaces_end(text, a + 1);
        put = U"iex (";
        return type(a, "System.Management.Automation.", {"scriptblock]::Create("});
    });
    pass([&](size_t i, Str& put) {
        Str arg;
        if (!type(i, "System.", {"IO.Directory]::Delete(", "IO.File]::Delete("}) || !first_arg(arg)) return false;
        put = U" Remove-Item -Recurse " + arg + U" ";
        return true;
    });
    pass([&](size_t i, Str& put) {
        Str arg;
        if (type(i, "System.", {"IO.File]::ReadAll"})) {
            size_t b = words_end(text, e);
            if (b == e || at(b) != U'(') return false;
            e = b + 1;
        } else if (!type(i, "System.", {"IO.File]::ReadLines(", "IO.File]::OpenText("})) return false;
        if (!first_arg(arg)) return false;
        put = U" Get-Content " + arg + U" ";
        return true;
    });
    return text;
}

std::vector<Words> commands_of(Str text, bool slashes);

Str posix(const Str& command, int depth) {
    Str text = ps_calls(command);
    Words lines;
    try {
        PsKnown known;
        size_t i = 0;
        for (auto& pipe : ps_read(text, i)) lines.push_back(ps_pipe(pipe, known));
    } catch (const Unreadable&) {
        return command;
    }
    lines = {lined(lines, U"\n")};
    if (depth < 4)
        for (auto& argv : commands_of(lines[0], false)) { Str code = ps_nested(argv); if (!code.empty()) lines.push_back(posix(code, depth + 1)); }
    return join(lines, U"\n");
}

bool ps_inside(const Str& t) {                         // _PS_INSIDE, or cmd /c
    for (size_t i = 0; i < t.size(); ++i) {
        size_t e;
        if (like(t, i, "cmd", &e) && (i == 0 || !word(t[i - 1]))) {        // \bcmd(?:\.exe)?\s+/{1,2}[ck]\b
            like(t, e, ".exe", &e);
            size_t a = spaces_end(t, e);
            if (a > e && a < t.size() && t[a] == U'/') {
                a += starts(t, a, U"//") ? 2 : 1;
                if ((like(t, a, "c") || like(t, a, "k")) && !(a + 1 < t.size() && word(t[a + 1]))) return true;
            }
        }
        if ((like(t, i, "pwsh", &e) || like(t, i, "powershell", &e)) && (i == 0 || space(t[i - 1]) || in(U";&|(/\\", t[i - 1]))) {
            like(t, e, ".exe", &e);
            if (e < t.size() && (t[e] == U'\'' || t[e] == U'"')) ++e;
            if (e < t.size() && space(t[e])) return true;
        }
    }
    return false;
}

std::vector<Words> commands_of(Str text, bool slashes) {                  // commands()
    std::vector<Words> found;
    text.erase(std::remove(text.begin(), text.end(), U'\0'), text.end());   // NUL is our marker; bash drops it too
    try {
        run(text, slashes, 0, Printed(), found);
    } catch (const Unreadable&) {
        found = {{OPAQUE}};
    }
    return found;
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
    std::vector<std::vector<std::string>> out;
    for (auto& argv : commands_of(to_str(command), slashes)) {
        out.emplace_back();
        for (auto& w : argv) out.back().push_back(to_utf8(w));
    }
    return out;
}

std::string posix(const std::string& command) { return to_utf8(::posix(to_str(command))); }

std::vector<std::pair<std::string, bool>> lines(const Json& ev) {
    std::string line = command(ev), tool = ev["tool_name"].kind == Json::Str ? ev["tool_name"].str : "";
    bool shell = ev["tool_input"].is_obj();
    if (tool == "PowerShell") return {{shell ? posix(line) : line, false}};
#ifdef _WIN32
    const bool slashes = true;                         // os.name == "nt"
#else
    const bool slashes = false;
#endif
    std::vector<std::pair<std::string, bool>> out = {{line, slashes}};
    Str text = to_str(line);
    if (shell && (tool == "Bash" || tool == "Monitor") && ps_inside(text)) {   // as_bash: what Bash hands to pwsh or cmd
        Words more;
        for (auto& argv : commands_of(text, false)) { Str code = ps_nested(argv); if (!code.empty()) more.push_back(::posix(code)); }
        if (!more.empty()) out.push_back({to_utf8(::join(more, U"\n")), false});
    }
    return out;
}

}  // namespace kit
