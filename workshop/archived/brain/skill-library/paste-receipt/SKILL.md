---
name: paste-receipt
description: When Max pastes text or drops a file in the inbox, the first line of the reply says exactly what arrived - characters, lines, first and last line, a short hash - and any sign it was cut (a pasted-text placeholder instead of the text, a trailing [truncated] or "...", an unclosed code fence, fewer lines than he said). Ships paste_receipt.py. Use this whenever a prompt carries pasted content, names a file Max put in the inbox, or Max asks "have you not been getting my text when I paste it?", "did you even read what I gave the inbox file?", "it's not letting me paste".
---
# paste-receipt

## The problem
Max cannot see what reached Claude, so he doubts every answer built on a paste. e4e41a0f 10-10T06:04 "Hold on so
have you not been getting my text when I past it?"; 085faced 10-07T14:58 "did you even directly read what I gave
the inbox file?"; e4e41a0f 10-09T03:22 "Its not letting me paste". Each cost one wasted exchange. A one-line
receipt at the top of the reply settles it before he has to ask.

## Procedure
1. Pasted text in the prompt: write it to a scratch file (or pipe it) and run the tool; for an inbox file, run it on
   the file. Read the whole file before relying on it.
2. Put the RECEIVED line first in the reply, unchanged.
3. A strong sign (PLACEHOLDER, MARKER, FENCE, EXPECT): say what is missing and ask Max to resend that part (or attach
   it as a file) before building on it. A placeholder means the content itself never arrived.
4. WEAK only: mention it in a few words and go on.
5. If Max said how long it was ("80 lines", "ends with my signature"), pass `--expect-lines` / `--expect-end`.

## Usage
```
python paste_receipt.py C:\Autotrade\inbox\paste.txt --expect-lines 80
RECEIVED: 1,643 chars, 21 lines, sha256 c158e83ea73d; first: '# Build spec, wave 2: ...'; last: 'Group directories: ...'; truncation: EXPECT: 21 lines, expected 80     # exit 1
python paste_receipt.py --selftest
```
Reads stdin when no file is given. Exit 0 nothing seen, 1 a strong sign, 2 bad args. Key-shaped strings are masked
in the receipt; reads only.

## Proof
`--selftest`: 9 checks (clean paste, placeholder, trailing markers, unclosed fence, expected lines/end, WEAK mid-word
ending (long text only), masking and 70-character cut, empty paste, a CRLF file through main). Planted 6, caught 5
on the first run; the survivor (WEAK firing on short text) got a test and the rerun caught 6 of 6.

Pairs with prove-the-read, read-as-brief, literal-execution, receipt-report.
