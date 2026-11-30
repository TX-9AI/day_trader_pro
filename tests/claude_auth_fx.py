"""
day_trader_pro/tests/claude_auth_fx.py  v1.0  (a fixture, not a check: the suite runs check_*.py / test_*.py only)
v1.0  2026-11-30  dtp r590 / AUTH.1 — the fakes the claude-auth gates share (tests/check_claude_auth.py and the AUTH
      checks in check_saturday_brief S50-S51, check_nightly_review N19-N20, check_daily_recap R38-R39).
  - TOKEN: a FAKE OAuth token made per run (never a real one; no gate ever reads SSM: the wrappers fetch only through
    the stub named by CLAUDE_AUTH_AWS, or, with an injected claude and no CLAUDE_AUTH_AWS, not at all).
  - fakes(d): d/aws - a stub `aws`: argv to d/aws_args, then by d/aws_mode (ok | wrapped | fail | empty | none | junk)
    prints the token from d/aws_token (a file, so no environment carries it), the token wrapped over two lines with
    an indent, nothing with rc 255 and the token on STDERR (an error text the wrapper must never repeat), an empty
    line, "None", or a value with a character no token has. d/claude - a stub claude: appends "SET=yes|no SHA=<12>"
    (the sha256 of CLAUDE_CODE_OAUTH_TOKEN, never the value) to d/claude_calls, then writes "SMOKE OK fake" / "# fake"
    to the first "to exactly this path: X" in its arguments, or execs $FAKE_AUTH_INNER (a checker's own fake) when set.
    d/probe - a stub for any other child (a post command): appends SET=yes|no to d/probe_calls.
  - leaks(roots, texts): every file under roots (but the fixture's own aws_token) and every text that holds the token
    or a 24-character piece of its secret part.
"""
import hashlib
import os
import secrets

TOKEN = "sk-ant-oat01-FAKE" + secrets.token_hex(24) + "-fxAA"
PIECE = TOKEN[17:41]


def sha12(s):
    return hashlib.sha256(s.encode()).hexdigest()[:12]


def _w(p, text, mode=0o755):
    with open(p, "w") as fh:
        fh.write(text)
    os.chmod(p, mode)


def fakes(d, mode="ok"):
    os.makedirs(d, exist_ok=True)
    _w(os.path.join(d, "aws_token"), TOKEN, 0o600)
    _w(os.path.join(d, "aws_mode"), mode + "\n", 0o644)
    _w(os.path.join(d, "aws"), "#!/bin/bash\n"
       'D="$(dirname "$(readlink -f "$0")")"\n'
       'printf "%s\\n" "$*" >> "$D/aws_args"\n'
       'm="$(cat "$D/aws_mode")"; t="$(cat "$D/aws_token")"\n'
       'case "$m" in\n'
       '  ok) printf "%s\\n" "$t" ;;\n'
       '  wrapped) printf "%s\\n  %s\\n" "${t:0:40}" "${t:40}" ;;\n'
       '  fail) printf "An error occurred (AccessDeniedException) %s\\n" "$t" >&2; exit 255 ;;\n'
       '  empty) printf "\\n" ;;\n'
       '  none) printf "None\\n" ;;\n'
       '  junk) printf "%s!\\n" "$t" ;;\n'
       'esac\n')
    _w(os.path.join(d, "claude"), "#!/bin/bash\n"
       'D="$(dirname "$(readlink -f "$0")")"\n'
       'printf "SET=%s SHA=%s\\n" "${CLAUDE_CODE_OAUTH_TOKEN:+yes}" '
       '"$(printf %s "${CLAUDE_CODE_OAUTH_TOKEN:-}" | sha256sum | cut -c1-12)" | sed "s/SET= /SET=no /" '
       '>> "$D/claude_calls"\n'
       '[ -n "${FAKE_AUTH_INNER:-}" ] && exec "$FAKE_AUTH_INNER" "$@"\n'
       'out="$(printf "%s" "$*" | sed -n "s/.*to exactly this path: \\([^ ]*\\).*/\\1/p" | head -1)"\n'
       'case "$*" in *"SMOKE OK"*) body="SMOKE OK fake" ;; *) body="# fake" ;; esac\n'
       '[ -n "$out" ] && printf "%s\\n" "$body" > "$out"\n'
       'exit 0\n')
    _w(os.path.join(d, "probe"), "#!/bin/bash\n"
       'D="$(dirname "$(readlink -f "$0")")"\n'
       'printf "SET=%s\\n" "${CLAUDE_CODE_OAUTH_TOKEN:+yes}" | sed "s/SET=$/SET=no/" >> "$D/probe_calls"\n'
       'exit 0\n')
    return {"aws": os.path.join(d, "aws"), "claude": os.path.join(d, "claude"), "probe": os.path.join(d, "probe")}


def set_mode(d, mode):
    _w(os.path.join(d, "aws_mode"), mode + "\n", 0o644)


def lines(d, name):
    p = os.path.join(d, name)
    return open(p).read().splitlines() if os.path.exists(p) else []


def reset(d, *names):
    for n in names:
        p = os.path.join(d, n)
        if os.path.exists(p):
            os.remove(p)


def leaks(roots, texts=()):
    bad = []
    for i, t in enumerate(texts):
        if t and (TOKEN in t or PIECE in t):
            bad.append("text#%d" % i)
    for root in roots:
        for dp, _dn, fn in os.walk(root):
            for f in fn:
                p = os.path.join(dp, f)
                if f == "aws_token" or os.path.islink(p):
                    continue
                try:
                    b = open(p, "rb").read()
                except OSError:
                    continue
                if TOKEN.encode() in b or PIECE.encode() in b:
                    bad.append(p)
    return bad
