// route.nerve: the lace's first layer, native. Rust standard library only, no unsafe, one file.
//
//     rustc -O -o lace-nerve nerve.rs          (nerve.py build does this; install.py calls it)
//     <event JSON on stdin> | lace-nerve       prints what `python -S -B nerve.py --hook` would print
//
// THE ONE RULE. This program never answers a prompt. For each hook event it does one of two things:
//   silent  exit 0, print nothing: ONLY when it has shown that the Python hook (reflex.py's reply) would print
//           nothing and change no file;
//   defer   run `python -S -B <nerve.py beside this program> --hook` with the same bytes on stdin and pass its
//           stdout, stderr and exit code through.
// Anything unusual defers. So a bug here can cost the 50 ms it was built to save; it can change an answer only by
// being silent when Python would speak, and nerve.py's selftest hunts exactly that (the differential).
//
// Why each silent step is sound is written beside it, against reflex.py (route.reflex) as of 2026-12-04:
//   reply(): not UserPromptSubmit -> None | folder gone -> None | load_table (refusals go to stderr) |
//            "claude:" -> None | squash(prompt) in a row's say -> block | starts with "/" -> None |
//            toll(): marker file -> unlink (and maybe None) | the last main-chain assistant row in the last 256 KB of
//            a regular transcript file: unreadable time or usage -> None; over 60 min old AND over 150,000 prompt
//            tokens -> block, write marker | else None.
// LACE_NERVE_TRACE=1 writes `silent` or `defer:<reason>` to stderr (tests only: it changes stderr).
// LACE_NERVE_PYTHON names the interpreter (default: python).

use std::env;
use std::fs::{self, File};
use std::io::{self, Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};
use std::process::{exit, Command, Stdio};
use std::time::{SystemTime, UNIX_EPOCH};

const TAIL_BYTES: u64 = 256 * 1024; // reflex.py TAIL_BYTES
const IDLE_SECONDS: i64 = 60 * 60; // reflex.py IDLE_SECONDS
const MARGIN: i64 = 120; // silent only when clearly younger than the idle limit; the edge is Python's to judge
const BIG_PROMPT: u128 = 150_000; // reflex.py BIG_PROMPT
const MAX_DEPTH: usize = 64;

// ------------------------------------------------------------------ a strict JSON reader
// Strict on purpose: everything it accepts, Python's json.loads accepts with the same value. What it rejects
// (NaN, a lone surrogate, deep nesting, anything odd) defers, so Python decides.

enum J {
    Null,
    Bool(bool),
    Num(String),
    Str(String),
    Arr,
    Obj(Vec<(String, J)>),
}

struct Reader<'a> {
    s: &'a [u8],
    i: usize,
}

impl<'a> Reader<'a> {
    fn ws(&mut self) {
        while self.i < self.s.len() && matches!(self.s[self.i], b' ' | b'\t' | b'\n' | b'\r') {
            self.i += 1;
        }
    }

    fn lit(&mut self, word: &[u8]) -> bool {
        if self.s[self.i..].starts_with(word) {
            self.i += word.len();
            true
        } else {
            false
        }
    }

    fn hex4(&mut self) -> Option<u32> {
        if self.i + 4 > self.s.len() {
            return None;
        }
        let mut v = 0u32;
        for k in 0..4 {
            v = v * 16 + (self.s[self.i + k] as char).to_digit(16)?;
        }
        self.i += 4;
        Some(v)
    }

    fn string(&mut self) -> Option<String> {
        // at the opening quote
        self.i += 1;
        let mut out: Vec<u8> = Vec::new();
        loop {
            let b = *self.s.get(self.i)?;
            self.i += 1;
            match b {
                b'"' => break,
                b'\\' => {
                    let e = *self.s.get(self.i)?;
                    self.i += 1;
                    let ch: char = match e {
                        b'"' => '"',
                        b'\\' => '\\',
                        b'/' => '/',
                        b'b' => '\u{8}',
                        b'f' => '\u{c}',
                        b'n' => '\n',
                        b'r' => '\r',
                        b't' => '\t',
                        b'u' => {
                            let hi = self.hex4()?;
                            if (0xD800..0xDC00).contains(&hi) {
                                if !self.lit(b"\\u") {
                                    return None; // a lone surrogate: Python keeps it, this reader does not: defer
                                }
                                let lo = self.hex4()?;
                                if !(0xDC00..0xE000).contains(&lo) {
                                    return None;
                                }
                                char::from_u32(0x10000 + ((hi - 0xD800) << 10) + (lo - 0xDC00))?
                            } else {
                                char::from_u32(hi)? // None for a lone low surrogate
                            }
                        }
                        _ => return None,
                    };
                    let mut buf = [0u8; 4];
                    out.extend_from_slice(ch.encode_utf8(&mut buf).as_bytes());
                }
                0..=0x1f => return None, // a raw control character: Python refuses it too
                _ => out.push(b),
            }
        }
        String::from_utf8(out).ok() // the input was checked as UTF-8 before reading
    }

    fn number(&mut self) -> Option<String> {
        let start = self.i;
        if self.s.get(self.i) == Some(&b'-') {
            self.i += 1;
        }
        match self.s.get(self.i)? {
            b'0' => self.i += 1,
            b'1'..=b'9' => {
                while matches!(self.s.get(self.i), Some(b'0'..=b'9')) {
                    self.i += 1;
                }
            }
            _ => return None,
        }
        if self.s.get(self.i) == Some(&b'.') {
            self.i += 1;
            if !matches!(self.s.get(self.i), Some(b'0'..=b'9')) {
                return None;
            }
            while matches!(self.s.get(self.i), Some(b'0'..=b'9')) {
                self.i += 1;
            }
        }
        if matches!(self.s.get(self.i), Some(b'e') | Some(b'E')) {
            self.i += 1;
            if matches!(self.s.get(self.i), Some(b'+') | Some(b'-')) {
                self.i += 1;
            }
            if !matches!(self.s.get(self.i), Some(b'0'..=b'9')) {
                return None;
            }
            while matches!(self.s.get(self.i), Some(b'0'..=b'9')) {
                self.i += 1;
            }
        }
        Some(String::from_utf8_lossy(&self.s[start..self.i]).into_owned())
    }

    fn value(&mut self, depth: usize) -> Option<J> {
        if depth > MAX_DEPTH {
            return None;
        }
        self.ws();
        match *self.s.get(self.i)? {
            b'{' => {
                self.i += 1;
                let mut pairs = Vec::new();
                self.ws();
                if self.s.get(self.i) == Some(&b'}') {
                    self.i += 1;
                    return Some(J::Obj(pairs));
                }
                loop {
                    self.ws();
                    if self.s.get(self.i) != Some(&b'"') {
                        return None;
                    }
                    let key = self.string()?;
                    self.ws();
                    if self.s.get(self.i) != Some(&b':') {
                        return None;
                    }
                    self.i += 1;
                    let v = self.value(depth + 1)?;
                    pairs.push((key, v));
                    self.ws();
                    match self.s.get(self.i)? {
                        b',' => self.i += 1,
                        b'}' => {
                            self.i += 1;
                            return Some(J::Obj(pairs));
                        }
                        _ => return None,
                    }
                }
            }
            b'[' => {
                self.i += 1;
                self.ws();
                if self.s.get(self.i) == Some(&b']') {
                    self.i += 1;
                    return Some(J::Arr);
                }
                loop {
                    self.value(depth + 1)?; // checked, not kept: no rule here reads a list
                    self.ws();
                    match self.s.get(self.i)? {
                        b',' => self.i += 1,
                        b']' => {
                            self.i += 1;
                            return Some(J::Arr);
                        }
                        _ => return None,
                    }
                }
            }
            b'"' => self.string().map(J::Str),
            b't' => self.lit(b"true").then_some(J::Bool(true)),
            b'f' => self.lit(b"false").then_some(J::Bool(false)),
            b'n' => self.lit(b"null").then_some(J::Null),
            _ => self.number().map(J::Num),
        }
    }
}

fn parse(bytes: &[u8]) -> Option<J> {
    std::str::from_utf8(bytes).ok()?;
    let mut r = Reader { s: bytes, i: 0 };
    let v = r.value(0)?;
    r.ws();
    (r.i == bytes.len()).then_some(v)
}

/// The value of `key`; the LAST one when a key is written twice, as Python's dict keeps it.
fn get<'a>(obj: &'a J, key: &str) -> Option<&'a J> {
    match obj {
        J::Obj(pairs) => pairs.iter().rev().find(|(k, _)| k == key).map(|(_, v)| v),
        _ => None,
    }
}

/// `str(ev.get(key) or "")` for the shapes this program understands; anything else defers.
fn text_field<'a>(ev: &'a J, key: &str) -> Result<&'a str, &'static str> {
    match get(ev, key) {
        None | Some(J::Null) | Some(J::Bool(false)) => Ok(""),
        Some(J::Str(s)) => Ok(s.as_str()),
        _ => Err("field-type"),
    }
}

// ------------------------------------------------------------------ Python's view of ASCII text

/// Python's str.isspace for ASCII: tab, newline, vertical tab, form feed, return, 0x1c to 0x1f, space.
fn py_space(b: u8) -> bool {
    matches!(b, 9..=13 | 28..=32)
}

/// reflex.squash for ASCII text: lowercase, spaces collapsed, ONE final ? . ! dropped, then ONE final "please".
fn squash(text: &str) -> String {
    let lower = text.to_ascii_lowercase();
    let words: Vec<&[u8]> = lower.as_bytes().split(|b| py_space(*b)).filter(|w| !w.is_empty()).collect();
    let mut s: Vec<u8> = words.join(&b' ');
    let trim = |s: &mut Vec<u8>| {
        while s.last() == Some(&b' ') {
            s.pop();
        }
    };
    if matches!(s.last(), Some(b'?') | Some(b'.') | Some(b'!')) {
        s.pop();
        trim(&mut s);
    }
    if s == b"please" {
        return String::new();
    }
    if s.ends_with(b" please") || s.ends_with(b",please") {
        s.truncate(s.len() - 6);
        trim(&mut s);
        if s.last() == Some(&b',') {
            s.pop();
        }
        trim(&mut s);
    }
    String::from_utf8_lossy(&s).into_owned()
}

// ------------------------------------------------------------------ the compiled table (written by nerve.py compile)

struct Table {
    top: String,
    marker: String,
    reflexes: Option<(u64, u128)>, // size and modification time (ns) of .claude/reflexes.json; None: it was absent
    refused: u64,
    phrases: Vec<String>,
}

fn here() -> Option<PathBuf> {
    env::current_exe().ok()?.parent().map(Path::to_path_buf)
}

fn read_nerve_table(dir: &Path) -> Option<Table> {
    let text = fs::read_to_string(dir.join("lace-nerve.tab")).ok()?;
    let mut lines = text.split('\n');
    if lines.next()? != "lace-nerve 1" {
        return None;
    }
    let (mut top, mut marker, mut reflexes, mut refused, mut phrases, mut seen_table) = (None, None, None, None, Vec::new(), false);
    for line in lines {
        if line.is_empty() {
            continue;
        }
        let (kind, rest) = line.split_once('\t')?;
        match kind {
            "top" => top = Some(rest.to_string()),
            "marker" => marker = Some(rest.to_string()),
            "table" => {
                seen_table = true;
                if rest != "absent" {
                    let (size, mtime) = rest.split_once('\t')?;
                    reflexes = Some((size.parse().ok()?, mtime.parse().ok()?));
                }
            }
            "refused" => refused = Some(rest.parse().ok()?),
            "phrase" => phrases.push(rest.to_string()),
            _ => return None,
        }
    }
    if !seen_table {
        return None;
    }
    Some(Table { top: top?, marker: marker?, reflexes, refused: refused?, phrases })
}

fn stat_ns(path: &Path) -> Option<(u64, u128)> {
    let meta = fs::metadata(path).ok()?;
    Some((meta.len(), meta.modified().ok()?.duration_since(UNIX_EPOCH).ok()?.as_nanos()))
}

// ------------------------------------------------------------------ the idle toll: can it fire?

fn contains(hay: &[u8], needle: &[u8]) -> bool {
    hay.windows(needle.len()).any(|w| w == needle)
}

fn days_from_civil(y: i64, m: i64, d: i64) -> i64 {
    let y = if m <= 2 { y - 1 } else { y };
    let era = if y >= 0 { y } else { y - 399 } / 400;
    let yoe = y - era * 400;
    let doy = (153 * (if m > 2 { m - 3 } else { m + 9 }) + 2) / 5 + d - 1;
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    era * 146097 + doe - 719468
}

/// Seconds since 1970 for the ONE timestamp shape Claude Code writes and every Python 3.10+ reads the same way:
/// YYYY-MM-DDTHH:MM:SS, then nothing or .fff or .ffffff, then Z or +00:00. Any other shape: None (defer).
fn canonical_time(t: &str) -> Option<i64> {
    let b = t.as_bytes();
    if b.len() < 20 || !t.is_ascii() {
        return None;
    }
    let num = |from: usize, to: usize| -> Option<i64> {
        b[from..to].iter().all(u8::is_ascii_digit).then(|| b[from..to].iter().fold(0i64, |a, c| a * 10 + (c - b'0') as i64))
    };
    if b[4] != b'-' || b[7] != b'-' || b[10] != b'T' || b[13] != b':' || b[16] != b':' {
        return None;
    }
    let (y, mo, d, h, mi, s) = (num(0, 4)?, num(5, 7)?, num(8, 10)?, num(11, 13)?, num(14, 16)?, num(17, 19)?);
    let mut rest = &b[19..];
    if rest.first() == Some(&b'.') {
        let digits = rest[1..].iter().take_while(|c| c.is_ascii_digit()).count();
        if digits != 3 && digits != 6 {
            return None;
        }
        rest = &rest[1 + digits..];
    }
    if rest != b"Z" && rest != b"+00:00" {
        return None;
    }
    let leap = (y % 4 == 0 && y % 100 != 0) || y % 400 == 0;
    let month_days = [31, if leap { 29 } else { 28 }, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    if !(1970..=9999).contains(&y) || !(1..=12).contains(&mo) || d < 1 || d > month_days[(mo - 1) as usize] || h > 23 || mi > 59 || s > 59 {
        return None;
    }
    Some(days_from_civil(y, mo, d) * 86400 + h * 3600 + mi * 60 + s)
}

/// Ok: reflex.toll would return None and touch no file. Err: Python must look.
fn toll_cannot_fire(ev: &J, table: &Table) -> Result<(), &'static str> {
    if fs::symlink_metadata(&table.marker).is_ok() {
        return Err("marker"); // toll() unlinks it: a change of state, Python's to make
    }
    let path = text_field(ev, "transcript_path")?;
    if path.is_empty() {
        return Ok(()); // Path("") is the folder ".": open() fails, last_assistant returns None
    }
    if path.ends_with('/') || path.ends_with('\\') {
        return Err("transcript-slash"); // pathlib drops a trailing slash, the system does not
    }
    match fs::metadata(path) {
        Ok(meta) if meta.is_file() => {}
        _ => return Ok(()), // not a regular file (missing, a folder, a pipe, a device): last_assistant returns None
    }
    let mut file = match File::open(path) {
        Ok(f) => f,
        Err(_) => return Ok(()), // OSError in last_assistant: None
    };
    let size = match file.metadata() {
        Ok(m) => m.len(),
        Err(_) => return Err("transcript-stat"),
    };
    let mut tail = Vec::new();
    if file.seek(SeekFrom::Start(size.saturating_sub(TAIL_BYTES))).is_err() || file.take(TAIL_BYTES).read_to_end(&mut tail).is_err() {
        return Err("transcript-read");
    }
    // Python decodes the tail (bad bytes replaced) and splits it on "\n" only, as this does.
    let mut lines: Vec<&[u8]> = tail.split(|b| *b == b'\n').collect();
    if size > TAIL_BYTES {
        lines.remove(0); // the cut first line, as raw[1:]
    }
    let now = SystemTime::now().duration_since(UNIX_EPOCH).map_err(|_| "clock")?.as_secs() as i64;
    for line in lines.iter().rev() {
        // A row whose message.role is "assistant" holds those bytes, or an escape (a backslash) that spells them.
        if !contains(line, b"assistant") && !line.contains(&b'\\') {
            continue;
        }
        let row = parse(line).ok_or("row-json")?; // Python may skip it or not: its call
        let msg = match get(&row, "message") {
            Some(m @ J::Obj(_)) => m,
            _ => continue, // KeyError or TypeError in last_assistant: the row is skipped
        };
        match get(msg, "role") {
            Some(J::Str(role)) if role == "assistant" => {}
            _ => continue,
        }
        match get(&row, "isSidechain") {
            None | Some(J::Null) | Some(J::Bool(false)) => {}
            Some(J::Bool(true)) => continue,
            _ => return Err("sidechain-type"),
        }
        // From here the row IS the session's newest word: whatever cannot be read means "no toll" in Python
        // (return None), never "look at an older row".
        let mut tokens: u128 = 0;
        if let Some(usage @ J::Obj(_)) = get(msg, "usage") {
            for key in ["input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"] {
                match get(usage, key) {
                    None | Some(J::Null) => {}
                    Some(J::Num(n)) if n.bytes().all(|c| c.is_ascii_digit()) && n.len() <= 30 => {
                        tokens += n.parse::<u128>().map_err(|_| "usage")?;
                    }
                    Some(J::Num(n)) if n.contains(['.', 'e', 'E']) => return Ok(()), // a float: not an int, None
                    Some(J::Num(_)) => return Err("usage"), // a negative or a very long whole number: Python adds it up
                    _ => return Ok(()), // text, true/false, a list: not an int, None
                }
            }
        }
        let then = match get(&row, "timestamp") {
            Some(J::Str(t)) => canonical_time(t).ok_or("timestamp")?, // another spelling may or may not parse: Python's call
            _ => return Ok(()), // absent or not text: None
        };
        if tokens <= BIG_PROMPT || now - then < IDLE_SECONDS - MARGIN {
            return Ok(()); // seen[1] <= BIG_PROMPT or seen[0] <= IDLE_SECONDS: toll() returns None
        }
        return Err("idle");
    }
    Ok(()) // no assistant row in the tail: last_assistant returns None
}

// ------------------------------------------------------------------ decide

/// Ok: silent is proven right. Err(reason): defer.
fn decide(input: &[u8]) -> Result<(), &'static str> {
    if input.is_empty() {
        return Ok(()); // hookkit.event: "" or "{}" -> {} -> reply returns None
    }
    if !input.is_ascii() {
        return Err("non-ascii"); // Python decodes stdin by the machine's setting and lowercases by Unicode rules
    }
    let ev = parse(input).ok_or("json")?;
    if !matches!(ev, J::Obj(_)) {
        return Ok(()); // valid JSON that is not an object: hookkit.event gives {}
    }
    match get(&ev, "hook_event_name") {
        Some(J::Str(name)) if name == "UserPromptSubmit" => {}
        _ => return Ok(()), // reply's first line, before the table is read
    }
    let table = read_nerve_table(&here().ok_or("exe")?).ok_or("no-table")?;
    match get(&ev, "cwd") {
        Some(J::Str(cwd)) if *cwd == table.top => {}
        _ => return Err("cwd"), // another folder or a worktree: hookkit.root asks git, so Python does
    }
    if fs::symlink_metadata(Path::new(&table.top).join(".git")).is_err() {
        return Err("no-git");
    }
    if stat_ns(&Path::new(&table.top).join(".claude").join("reflexes.json")) != table.reflexes {
        return Err("stale");
    }
    if table.refused > 0 {
        return Err("refused-rows"); // each refusal is a stderr line on every prompt, and a refused row can turn good
    }
    let prompt = text_field(&ev, "prompt")?;
    if !prompt.is_ascii() {
        return Err("non-ascii");
    }
    let trimmed: &[u8] = {
        let b = prompt.as_bytes();
        let from = b.iter().position(|c| !py_space(*c)).unwrap_or(b.len());
        let to = b.iter().rposition(|c| !py_space(*c)).map(|i| i + 1).unwrap_or(from);
        &b[from..to]
    };
    if trimmed.len() >= 7 && trimmed[..7].eq_ignore_ascii_case(b"claude:") {
        return Ok(()); // the escape hatch: no phrase, no toll, no state
    }
    let want = squash(prompt);
    if !want.is_empty() && table.phrases.iter().any(|p| *p == want) {
        return Err("phrase");
    }
    if trimmed.first() == Some(&b'/') {
        return Ok(()); // a slash command is never tolled (text.lstrip().startswith("/"))
    }
    toll_cannot_fire(&ev, &table)
}

fn defer(input: &[u8]) -> ! {
    let Some(dir) = here() else { exit(0) };
    let python = env::var("LACE_NERVE_PYTHON").unwrap_or_else(|_| "python".to_string());
    let child = Command::new(python).args(["-S", "-B"]).arg(dir.join("nerve.py")).arg("--hook").stdin(Stdio::piped()).spawn();
    let Ok(mut child) = child else { exit(0) }; // no interpreter: the prompt goes to the model, as when any hook is missing
    if let Some(mut stdin) = child.stdin.take() {
        let _ = stdin.write_all(input);
    }
    exit(child.wait().ok().and_then(|s| s.code()).unwrap_or(0))
}

fn main() {
    let mut input = Vec::new();
    if io::stdin().read_to_end(&mut input).is_err() {
        exit(0);
    }
    std::panic::set_hook(Box::new(|_| {}));
    let verdict = std::panic::catch_unwind(|| decide(&input)).unwrap_or(Err("panic"));
    let trace = env::var_os("LACE_NERVE_TRACE").is_some();
    match verdict {
        Ok(()) => {
            if trace {
                eprintln!("silent");
            }
            exit(0)
        }
        Err(why) => {
            if trace {
                eprintln!("defer:{why}");
            }
            defer(&input)
        }
    }
}
