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
//            the prompt is hookkit.prompt(ev): the text without machine-delivered blocks, "" for a machine notice |
//            nothing a person typed -> None (never answered, never tolled) |
//            "claude:" -> None | squash(prompt) in a row's say -> block | starts with "/" -> None |
//            toll(): a marker file -> maybe unlink | the last main-chain assistant row in the last 256 KB of a
//            regular transcript file: a line that is not JSON and may be that row, or an unreadable time or usage
//            -> None; over 60 min old AND over 150,000 prompt tokens -> block, write marker | else None.
// Three rules keep the proof small (each was learned from an attacker, 2026-12-04):
//   1. This reader accepts LESS than Python's json.loads, never more: what it reads, Python reads the same way;
//      what it cannot read, Python decides. nerve.py's selftest fuzzes exactly that (the probe build below).
//   2. The table holds the BYTES of .claude/reflexes.json and is compared byte for byte, not by size and time.
//      nerve.py writes no table at all when a row's fate depends on anything but those bytes (a refused row, an
//      ls or python row): with no table every prompt is handed off.
//   3. A path is used only when pathlib would not rewrite it (no "." part, no doubled or trailing slash).
// LACE_NERVE_TRACE=1 (exactly 1) writes `silent` or `defer:<reason>` to stderr (tests only: it changes stderr).
// Not defended: someone who can write in .claude/hooks/ or the git folder (they can replace the hook itself).
// Not compared: what the interpreter itself prints when told to (PYTHONVERBOSE and the like): that is not the hook's output.
// LACE_NERVE_PYTHON names the interpreter (default: python).

#![cfg_attr(lace_probe, allow(dead_code, unused_imports))]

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
// hookkit.from_person: tags of text the harness delivers as a prompt that no person typed. Python's hook reads the
// prompt without such blocks. Copied from hookkit.py; nerve.py's selftest fails when the two lists differ.
const MACHINE_TAGS: [&str; 5] = ["task-notification", "wake", "agent-message", "system-reminder", "webhook-payload"];
const MAX_NUMBER: usize = 300; // Python refuses a whole number of more than 4300 digits; a longer one here: defer
const MAX_TAB: u64 = 1024 * 1024; // lace-nerve.tab: the hex of a reflexes.json of MAX_REFLEX_FILE bytes is 128 KiB
const MAX_REFLEX_FILE: u64 = 64 * 1024; // reflex.py MAX_TABLE: a bigger reflexes.json is refused there, with a line
const MAX_GIT_CONFIG: u64 = 64 * 1024; // nerve.py MAX_GIT_CONFIG: a bigger git config is not read, and then nothing is proven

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
        String::from_utf8(out).ok() // bytes that are not UTF-8 can only sit inside a string: refused here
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
        if self.i - start > MAX_NUMBER {
            return None;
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
    markers: Vec<String>,
    reflexes: Option<Vec<u8>>, // the bytes of .claude/reflexes.json when the table was written; None: it could not be read
    phrases: Vec<String>,
}

fn here() -> Option<PathBuf> {
    env::current_exe().ok()?.parent().map(Path::to_path_buf)
}

fn unhex(text: &str) -> Option<Vec<u8>> {
    let b = text.as_bytes();
    if b.len() % 2 != 0 {
        return None;
    }
    b.chunks(2).map(|p| Some(((p[0] as char).to_digit(16)? * 16 + (p[1] as char).to_digit(16)?) as u8)).collect()
}

/// FNV-1a, 64 bits: nerve.py's seal(). Not a defence against a person (who can write the sum too): it tells a
/// table that is whole from one cut short or changed by a copy, a restore or a disk.
fn fnv(data: &[u8]) -> u64 {
    data.iter().fold(0xcbf2_9ce4_8422_2325, |h, b| (h ^ u64::from(*b)).wrapping_mul(0x0000_0100_0000_01b3))
}

fn read_nerve_table(dir: &Path) -> Option<Table> {
    let path = dir.join("lace-nerve.tab");
    if !fs::symlink_metadata(&path).ok()?.is_file() {
        return None; // a link, a folder, a pipe (never opened: a pipe would hang)
    }
    let mut data = Vec::new();
    File::open(&path).ok()?.take(MAX_TAB + 1).read_to_end(&mut data).ok()?;
    if data.len() as u64 > MAX_TAB {
        return None;
    }
    let whole = String::from_utf8(data).ok()?;
    // the last line is `end<TAB><sum of every byte before it>`: a table without it, or with another sum, is no table
    let cut = whole.rfind("end\t")?;
    if !(whole[..cut].ends_with('\n') && whole[cut + 4..] == format!("{:016x}\n", fnv(whole[..cut].as_bytes()))) {
        return None;
    }
    let text = &whole[..cut];
    let mut lines = text.split('\n');
    if lines.next()? != "lace-nerve 4" {
        return None;
    }
    let (mut top, mut markers, mut reflexes, mut phrases, mut seen_table) = (None, Vec::new(), None, Vec::new(), false);
    for line in lines {
        if line.is_empty() {
            continue;
        }
        let (kind, rest) = line.split_once('\t')?;
        match kind {
            "top" => top = Some(rest.to_string()),
            "marker" => markers.push(rest.to_string()),
            "table" => {
                seen_table = true;
                if rest != "absent" {
                    reflexes = Some(unhex(rest.strip_prefix("hex\t")?)?);
                }
            }
            "phrase" => phrases.push(rest.to_string()),
            _ => return None,
        }
    }
    if !seen_table || markers.is_empty() {
        return None;
    }
    Some(Table { top: top?, markers, reflexes, phrases })
}

/// The file's bytes as reflex.table_bytes would get them; None when Python finds no table and says nothing (the
/// path is not there or cannot be opened). What Python refuses WITH a line on stderr is an Err here: a path that
/// is there and is not a regular file (a folder, a pipe, a device; never opened, a pipe would hang), a file over
/// MAX_REFLEX_FILE bytes.
fn reflex_bytes(path: &Path) -> Result<Option<Vec<u8>>, &'static str> {
    match fs::metadata(path) {
        Err(_) => return Ok(None), // os.stat raises OSError: no table, no line
        Ok(meta) if !meta.is_file() => return Err("reflex-file-kind"),
        Ok(_) => {}
    }
    match File::open(path) {
        Err(_) => Ok(None),
        Ok(file) => {
            let mut data = Vec::new();
            match file.take(MAX_REFLEX_FILE + 1).read_to_end(&mut data) {
                Ok(_) if data.len() as u64 <= MAX_REFLEX_FILE => Ok(Some(data)),
                Ok(_) => Err("reflex-file-big"),
                Err(_) => Ok(None), // OSError while reading: no table, no line
            }
        }
    }
}

/// pathlib keeps this path as written: nothing to drop or fold. Any other path is Python's to read.
fn plain_path(path: &str) -> bool {
    if path.contains('\\') || path.contains('\0') {
        return false;
    }
    let body = path.strip_prefix('/').unwrap_or(path);
    !body.is_empty() && body.split('/').all(|part| !part.is_empty() && part != ".")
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
    let path = text_field(ev, "transcript_path")?;
    // Each session has a marker of its own: the table's marker name with a sum of the transcript's path in it
    // (reflex.marker_name; the same FNV-1a over the same bytes, since a path that is not plain text never gets here: a
    // lone surrogate is no JSON this reader takes). toll() may unlink THIS session's marker: a change of state,
    // Python's to make. Another session's marker is never touched by a prompt that is let through (reflex.sweep runs
    // only when a toll is shown, which is never silent). The table lists both places a marker can be: the git
    // folder, and .claude/ for when git cannot name its folder. A table name that does not end .json: Python's call.
    let own = format!("-{:016x}.json", fnv(path.as_bytes()));
    if table.markers.iter().any(|m| m.strip_suffix(".json").map_or(true, |stem| fs::symlink_metadata(format!("{stem}{own}")).is_ok())) {
        return Err("marker");
    }
    if path.is_empty() {
        return Ok(()); // Path("") is the folder ".": not a file, last_assistant returns None
    }
    if !plain_path(path) {
        return Err("transcript-path"); // pathlib would read another spelling of it than the system does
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

/// True only when git is sure to take <top>/.git as this checkout's own git folder, so hookkit.root gives `top`.
/// Measured with git 2.43 (2026-12-04): a `.git` FILE (a worktree, a submodule) either works or makes git stop with
/// an error, and then hookkit falls back to this same folder. A `.git` FOLDER that git does not accept (HEAD, objects,
/// refs or commondir damaged) makes git look in the folders ABOVE, where another repo's table may answer the prompt
/// (an attacker's nested-repo finding). So a folder must be shown acceptable by rules stricter than git's own:
/// HEAD is a plain file that starts `ref: refs/` or is 40 or 64 hex digits, objects/ and refs/ can be entered,
/// and there is no commondir. Anything else: defer.
fn git_folder_sure(top: &Path) -> bool {
    let dot = top.join(".git");
    let Ok(meta) = fs::symlink_metadata(&dot) else { return false };
    if meta.is_file() {
        return true;
    }
    if !meta.is_dir() || fs::symlink_metadata(dot.join("commondir")).is_ok() {
        return false;
    }
    let enter = |name: &str| fs::metadata(dot.join(name).join(".")).is_ok(); // stat of "x/." needs x to be a folder one may enter
    if !enter("objects") || !enter("refs") {
        return false;
    }
    match fs::symlink_metadata(dot.join("HEAD")) {
        Ok(m) if m.is_file() => {}
        _ => return false,
    }
    let mut head = Vec::new();
    let Ok(file) = File::open(dot.join("HEAD")) else { return false };
    if file.take(256).read_to_end(&mut head).is_err() {
        return false;
    }
    let hex = |n: usize| head.len() >= n && head[..n].iter().all(u8::is_ascii_hexdigit) && (head.len() == n || head[n] == b'\n');
    head.starts_with(b"ref: refs/") || hex(40) || hex(64)
}

/// True only when the table lists the place hookkit.home(top) gives NOW. The table's marker places were written
/// from the git folder as it was then; `git init --separate-git-dir`, or a `.git` file edited, moves it afterwards
/// with no byte of reflexes.json changed (an attacker's finding, round 6). So the folder is found again on every
/// prompt: <top>/.git when that is a folder, else the path in the `.git` file's one `gitdir: ` line. It must be
/// there, and with every link resolved it must be the folder one of the table's markers lies in. The fallback
/// place (<top>/.claude, where a marker lives when git cannot name its folder) must be listed as written.
fn marker_places_hold(top: &Path, table: &Table) -> bool {
    let fallback = top.join(".claude");
    if !table.markers.iter().any(|m| Path::new(m).parent() == Some(fallback.as_path())) {
        return false;
    }
    let Some(now) = git_folder_now(top) else { return false };
    let Ok(real) = fs::canonicalize(&now) else { return false };
    table.markers.iter().any(|m| Path::new(m).parent().and_then(|dir| fs::canonicalize(dir).ok()).is_some_and(|dir| dir == real))
}

/// The folder git takes as this checkout's git folder NOW: <top>/.git when that is a folder, else the path in the
/// `.git` file's one `gitdir: ` line. None when neither can be read so.
fn git_folder_now(top: &Path) -> Option<PathBuf> {
    let dot = top.join(".git");
    let meta = fs::symlink_metadata(&dot).ok()?;
    if meta.is_dir() {
        return Some(dot);
    }
    let mut line = Vec::new();
    let file = File::open(&dot).ok()?;
    if file.take(4097).read_to_end(&mut line).is_err() || line.len() > 4096 {
        return None;
    }
    while matches!(line.last(), Some(b'\n' | b'\r')) {
        line.pop();
    }
    let text = std::str::from_utf8(&line).ok()?;
    let named = text.strip_prefix("gitdir: ")?;
    if named.is_empty() || named.contains(['\n', '\r', '\0']) {
        return None;
    }
    Some(top.join(named)) // an absolute path replaces top, as git reads it
}

/// True only when nothing in the git folder's own config can make git name ANOTHER folder as the checkout.
/// core.worktree in <git folder>/config, or in its config.worktree, does: `git rev-parse --show-toplevel` then gives
/// that folder, hookkit.root with it, and Python reads THAT folder's reflexes.json while this program compared
/// <top>'s (an attacker's finding, round 8: set after the table was written, a phrase only the other table held
/// was passed in silence). Measured with git 2.43: the key given by -c, by ~/.gitconfig, by an included file or by
/// an included file does not move it. The common config of a linked worktree does not either, UNTIL
/// extensions.worktreeConfig is true there: then core.worktree in the main repository's config moves every linked
/// worktree (asked of git 2.43 on 2026-12-05 with twelve places for the key; attack round 17 set the two keys
/// after the table was written, and the program stayed silent on a phrase only the other folder's table held). So
/// where the git folder holds a `commondir` (a linked worktree), the folder it names is read by the same rule.
/// Stricter than git, like git_folder_sure: either file holding the word `worktree` as a key could be written
/// (key_named_worktree), or being no regular file, or over MAX_GIT_CONFIG bytes, or a commondir that cannot be
/// read as one line: defer. A file that is not there says nothing. nerve.py unsure() is the same rule at the time
/// the table is written.
fn config_keeps_top(git: &Path) -> bool {
    let Some(common) = commondir_names(git) else { return false };
    config_names_no_worktree(git) && common.map_or(true, |folder| config_names_no_worktree(&folder))
}

/// The folder a git folder's `commondir` file names (Some(Some)), Some(None) where it has no such file, None where
/// the file cannot be read as git reads it: a regular file of at most 4,096 bytes, one line, every LF and CR at its
/// end dropped, the rest a path from the git folder (an absolute one replaces it).
fn commondir_names(git: &Path) -> Option<Option<PathBuf>> {
    let path = git.join("commondir");
    if fs::symlink_metadata(&path).is_err_and(|e| e.kind() == std::io::ErrorKind::NotFound) {
        return Some(None);
    }
    match fs::metadata(&path) {
        Ok(meta) if meta.is_file() && meta.len() <= 4096 => {}
        _ => return None,
    }
    let mut line = Vec::new();
    let file = File::open(&path).ok()?;
    if file.take(4097).read_to_end(&mut line).is_err() || line.len() > 4096 {
        return None;
    }
    while matches!(line.last(), Some(b'\n' | b'\r')) {
        line.pop();
    }
    let named = std::str::from_utf8(&line).ok()?;
    if named.is_empty() || named.contains(['\n', '\r', '\0']) {
        return None;
    }
    Some(Some(git.join(named)))
}

fn config_names_no_worktree(git: &Path) -> bool {
    for name in ["config", "config.worktree"] {
        let path = git.join(name);
        if fs::symlink_metadata(&path).is_err_and(|e| e.kind() == std::io::ErrorKind::NotFound) {
            continue;
        }
        match fs::metadata(&path) {
            Ok(meta) if meta.is_file() && meta.len() <= MAX_GIT_CONFIG => {}
            _ => return false, // a folder, a pipe (never opened: it would hang), a link to nowhere, too big
        }
        let mut data = Vec::new();
        let Ok(file) = File::open(&path) else { return false };
        if file.take(MAX_GIT_CONFIG + 1).read_to_end(&mut data).is_err() || data.len() as u64 > MAX_GIT_CONFIG {
            return false;
        }
        if key_named_worktree(&data) {
            return false;
        }
    }
    true
}

/// True when a git config's bytes may set a key named `worktree`: the word, in any letter case, then spaces and tabs,
/// then `=`, a line end (LF or CR) or the end of the file. That is every way git's parser ends a key's name (git 2.43
/// config.c get_value: the name, then spaces and tabs, then `=` or the line's end), so it takes MORE than git: the
/// section is not looked at, nor whether the word stands in a comment or a value. It no longer takes the word inside a
/// longer one: `[branch "worktree-x"]`, a remote url under `/worktrees/`, `worktreeConfig` are no key of that name, and
/// the word anywhere had switched the program off in every such checkout (found 2026-12-04, installing into a clone
/// whose remote url held the word). nerve.py sets_worktree is the same rule, and both are run on the same cases.
fn key_named_worktree(data: &[u8]) -> bool {
    let low = data.to_ascii_lowercase();
    let word = b"worktree";
    let mut at = 0;
    while at + word.len() <= low.len() {
        if &low[at..at + word.len()] == word {
            let mut next = at + word.len();
            while next < low.len() && (low[next] == b' ' || low[next] == b'\t') {
                next += 1;
            }
            if next == low.len() || low[next] == b'=' || low[next] == b'\n' || low[next] == b'\r' {
                return true;
            }
        }
        at += 1;
    }
    false
}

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
    if !git_folder_sure(Path::new(&table.top)) {
        return Err("git-folder");
    }
    if !plain_path(&table.top) {
        return Err("top-path");
    }
    if !marker_places_hold(Path::new(&table.top), &table) {
        return Err("git-moved");
    }
    if !git_folder_now(Path::new(&table.top)).is_some_and(|git| config_keeps_top(&git)) {
        return Err("git-config"); // git may name another folder as the checkout: whose table Python reads is not proven
    }
    if reflex_bytes(&Path::new(&table.top).join(".claude").join("reflexes.json"))? != table.reflexes {
        return Err("stale"); // byte for byte: every row of this table was judged from exactly these bytes
    }
    let prompt = text_field(&ev, "prompt")?;
    if !prompt.is_ascii() {
        return Err("non-ascii");
    }
    // reply reads hookkit.from_person(prompt). It cuts a block out only where the prompt holds "<" + a machine tag:
    // then a phrase may stand in what is left, and Python, which cuts, decides. (Its other case, a prompt that
    // starts with a machine head, leaves no text at all, and reply returns None at once. Here such a prompt matches
    // no phrase and the toll check below may still hand it off: slower, never wrong.)
    if MACHINE_TAGS.iter().any(|tag| prompt.contains(&format!("<{tag}"))) {
        return Err("machine-text");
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
    // ETXTBSY (26 on Linux and macOS): the interpreter's file is still open for writing somewhere, as when it was
    // written a moment ago and a process forked meanwhile holds the handle (a just-installed shim, a busy CI box).
    // It passes in milliseconds; read as "no interpreter" it dropped the prompt's hook in silence. Tried again.
    let mut tries = 0;
    let child = loop {
        let got = Command::new(&python).args(["-S", "-B"]).arg(dir.join("nerve.py")).arg("--hook").stdin(Stdio::piped()).spawn();
        match got {
            Err(e) if e.raw_os_error() == Some(26) && cfg!(unix) && tries < 50 => {
                tries += 1;
                std::thread::sleep(std::time::Duration::from_millis(20));
            }
            other => break other,
        }
    };
    let mut child = match child {
        Ok(child) => child,
        Err(e) if e.kind() == io::ErrorKind::NotFound => exit(0), // no interpreter: the prompt goes to the model, as when any hook is missing
        Err(_) => exit(1), // an interpreter there that cannot start: a hook's plain error, never a silent pass
    };
    if let Some(mut stdin) = child.stdin.take() {
        let _ = stdin.write_all(input);
    }
    // 126 and 127 are the wired line's sign that THIS program could not be started, and the line then runs the
    // Python hook itself. An interpreter that ends so (a `python` that is a broken shim) had the hook run twice
    // (attack round 18): its failure is passed on as 1, a hook's plain error. So is 2: Claude Code reads a hook's 2
    // as "block this prompt", the Python hook never ends 2 by itself (it blocks with its JSON answer), and python
    // ends 2 when nerve.py is not there, so with the file gone every prompt handed off was refused (round 19).
    let code = child.wait().ok().and_then(|s| s.code()).unwrap_or(1); // killed by a signal: an error, not a pass
    exit(if code == 126 || code == 127 || code == 2 { 1 } else { code })
}

// ------------------------------------------------------------------ the probe (tests only, built with --cfg lace_probe)
// One answer line per input line; the first byte picks the question. nerve.py's selftest feeds it thousands of
// damaged lines and checks rule 1: whatever this program reads, Python reads the same.
//   J<bytes>          the JSON reader: `-` or the value written back as JSON (lists as [], the last of a twice-written key)
//   S<JSON string>    squash(): `-` (not ASCII, not a string) or the result as a JSON string
//   T<JSON string>    canonical_time(): `-` or the seconds
//   P<JSON string>    plain_path(): 1 or 0

#[cfg(lace_probe)]
fn quote(text: &str, out: &mut String) {
    out.push('"');
    for c in text.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            ' '..='~' => out.push(c),
            _ => {
                let mut units = [0u16; 2];
                for u in c.encode_utf16(&mut units) {
                    out.push_str(&format!("\\u{:04x}", u));
                }
            }
        }
    }
    out.push('"');
}

#[cfg(lace_probe)]
fn show(v: &J, out: &mut String) {
    match v {
        J::Null => out.push_str("null"),
        J::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
        J::Num(n) => out.push_str(n),
        J::Str(s) => quote(s, out),
        J::Arr => out.push_str("[]"),
        J::Obj(pairs) => {
            out.push('{');
            let mut first = true;
            for (n, (k, val)) in pairs.iter().enumerate() {
                if pairs[n + 1..].iter().any(|(later, _)| later == k) {
                    continue;
                }
                if !first {
                    out.push(',');
                }
                first = false;
                quote(k, out);
                out.push(':');
                show(val, out);
            }
            out.push('}');
        }
    }
}

#[cfg(lace_probe)]
fn main() {
    let mut input = Vec::new();
    let _ = io::stdin().read_to_end(&mut input);
    let mut out = String::new();
    for line in input.split(|b| *b == b'\n') {
        if line.is_empty() {
            continue;
        }
        let text = match parse(&line[1..]) {
            Some(J::Str(s)) => Some(s),
            _ => None,
        };
        match (line[0], text) {
            (b'J', _) => match parse(&line[1..]) {
                Some(v) => show(&v, &mut out),
                None => out.push('-'),
            },
            (b'S', Some(t)) if t.is_ascii() => quote(&squash(&t), &mut out),
            (b'T', Some(t)) => match canonical_time(&t) {
                Some(secs) => out.push_str(&secs.to_string()),
                None => out.push('-'),
            },
            (b'P', Some(t)) => out.push(if plain_path(&t) { '1' } else { '0' }),
            _ => out.push('-'),
        }
        out.push('\n');
    }
    let _ = io::stdout().write_all(out.as_bytes());
}

#[cfg(not(lace_probe))]
fn main() {
    let mut input = Vec::new();
    if io::stdin().read_to_end(&mut input).is_err() {
        exit(0);
    }
    std::panic::set_hook(Box::new(|_| {}));
    let verdict = std::panic::catch_unwind(|| decide(&input)).unwrap_or(Err("panic"));
    let trace = env::var_os("LACE_NERVE_TRACE").is_some_and(|v| v == "1");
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
