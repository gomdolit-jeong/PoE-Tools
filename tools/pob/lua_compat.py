"""PoB 원본에서 pob-web의 Lua 실행기가 못 읽는 확장 문법을 일반 Lua 5.2 문법으로 바꿉니다.

PoB(PoE2 v0.24.0부터, PoE1 v2.69.0부터)는 LuaJIT에 문법을 덧붙인 실행기를 쓰고, 그 문법을 코드에 씁니다.
pob-web의 Lua(5.2 기반)는 복합 대입(+= 등)만 지원해서, 나머지가 든 파일을 읽지 못하고 PoB가 시작되지 않습니다.
  - continue                → goto continue_N 과, 그 반복문 끝(end 바로 앞)의 ::continue_N::
  - a?.b / a?[k] / a?.:m()  → (a and a.b) / (a and a[k]) / (a and a:m())   (뒤에 이어지는 .c 등도 괄호 안에 함께 넣습니다)
  - |x, y| -> 식            → function(x, y) return 식 end
  - const a, b = 식         → local a, b = 식          (PoE2 v0.27.0부터)
--compound를 주면 복합 대입(x += e → x = x + (e))도 바꿉니다. 일반 Lua 5.2로 문법 검사를 할 때만 씁니다.

사용법: python lua_compat.py <PoB 저장소 폴더> [--compound]
바꾼 파일 수와 바꾼 곳 수를 출력합니다. 해석하지 못한 파일은 건드리지 않고 경고만 합니다.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

KEYWORDS = {
    "and", "break", "do", "else", "elseif", "end", "false", "for", "function", "goto", "if", "in",
    "local", "nil", "not", "or", "repeat", "return", "then", "true", "until", "while",
}
# 길이가 긴 것부터 맞춥니다.
OPERATORS = sorted(
    ["...", "..=", "..", "==", "~=", "<=", ">=", "::", "+=", "-=", "*=", "/=", "%=", "^=",
     "+", "-", "*", "/", "%", "^", "#", "<", ">", "=", "(", ")", "{", "}", "[", "]", ";", ":", ",", ".", "?", "|", "&", "~"],
    key=len, reverse=True,
)
COMPOUND = {"+=", "-=", "*=", "/=", "%=", "^=", "..="}
BINARY = {"+", "-", "*", "/", "%", "^", "..", "==", "~=", "<", "<=", ">", ">=", "and", "or"}
NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
NUMBER = re.compile(r"0[xX][0-9a-fA-F.]*(?:[pP][+-]?\d+)?(?:[uU]?[lL][lL]|[iI])?|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?(?:[uU]?[lL][lL]|[iI])?")
LONG_OPEN = re.compile(r"\[(=*)\[")


@dataclass
class Tok:
    kind: str   # name, keyword, op, number, string
    text: str
    start: int
    end: int


class LexError(Exception):
    pass


def tokenize(src: str) -> list[Tok]:
    """주석은 빼고 토큰만 돌려줍니다."""
    toks: list[Tok] = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c in " \t\r\n\f\v":
            i += 1
            continue
        if src.startswith("--", i):
            m = LONG_OPEN.match(src, i + 2)
            if m:
                close = "]" + m.group(1) + "]"
                j = src.find(close, m.end())
                if j < 0:
                    raise LexError(f"닫히지 않은 긴 주석 ({i})")
                i = j + len(close)
            else:
                j = src.find("\n", i)
                i = n if j < 0 else j + 1
            continue
        m = LONG_OPEN.match(src, i)
        if m:
            close = "]" + m.group(1) + "]"
            j = src.find(close, m.end())
            if j < 0:
                raise LexError(f"닫히지 않은 긴 문자열 ({i})")
            toks.append(Tok("string", src[i:j + len(close)], i, j + len(close)))
            i = j + len(close)
            continue
        if c in "\"'":
            j = i + 1
            while j < n and src[j] != c:
                if src.startswith("\\z", j):
                    # \z 는 뒤의 공백과 줄바꿈을 건너뜁니다.
                    j += 2
                    while j < n and src[j] in " \t\r\n\f\v":
                        j += 1
                elif src[j] == "\\":
                    j += 2
                elif src[j] == "\n":
                    raise LexError(f"줄이 바뀐 문자열 ({i})")
                else:
                    j += 1
            if j >= n:
                raise LexError(f"닫히지 않은 문자열 ({i})")
            toks.append(Tok("string", src[i:j + 1], i, j + 1))
            i = j + 1
            continue
        if c.isdigit() or (c == "." and i + 1 < n and src[i + 1].isdigit()):
            m = NUMBER.match(src, i)
            toks.append(Tok("number", m.group(0), i, m.end()))
            i = m.end()
            continue
        m = NAME.match(src, i)
        if m:
            word = m.group(0)
            toks.append(Tok("keyword" if word in KEYWORDS else "name", word, i, m.end()))
            i = m.end()
            continue
        for op in OPERATORS:
            if src.startswith(op, i):
                toks.append(Tok("op", op, i, i + len(op)))
                i += len(op)
                break
        else:
            raise LexError(f"알 수 없는 글자 {c!r} ({i})")
    return toks


def apply_edits(src: str, edits: list[tuple[int, int, str]]) -> str:
    """(시작, 끝, 새 글) 목록을 뒤에서부터 적용합니다. 같은 자리에 넣는 글은 넣은 순서대로 붙습니다."""
    out = src
    for start, end, text in sorted(edits, key=lambda e: (e[0], e[1]), reverse=True):
        out = out[:start] + text + out[end:]
    return out


def match_back(toks: list[Tok], k: int) -> int:
    """toks[k]가 닫는 괄호일 때 짝이 되는 여는 괄호의 위치."""
    pair = {")": "(", "]": "[", "}": "{"}
    close, open_ = toks[k].text, pair[toks[k].text]
    depth = 0
    for j in range(k, -1, -1):
        if toks[j].kind == "op" and toks[j].text == close:
            depth += 1
        elif toks[j].kind == "op" and toks[j].text == open_:
            depth -= 1
            if depth == 0:
                return j
    raise LexError("짝이 없는 괄호")


def match_forward(toks: list[Tok], k: int) -> int:
    pair = {"(": ")", "[": "]", "{": "}"}
    open_, close = toks[k].text, pair[toks[k].text]
    depth = 0
    for j in range(k, len(toks)):
        if toks[j].kind == "op" and toks[j].text == open_:
            depth += 1
        elif toks[j].kind == "op" and toks[j].text == close:
            depth -= 1
            if depth == 0:
                return j
    raise LexError("짝이 없는 괄호")


def ends_expression(t: Tok) -> bool:
    return t.kind in ("name", "string", "number") or (t.kind == "op" and t.text in (")", "]", "}")) \
        or (t.kind == "keyword" and t.text in ("nil", "true", "false"))


def prefix_start(toks: list[Tok], k: int) -> int:
    """toks[k] 바로 앞에서 끝나는 접미식(a.b[c]:d(e) 등)의 첫 토큰 위치."""
    j = k - 1
    while True:
        t = toks[j]
        if t.kind == "op" and t.text in (")", "]"):
            o = match_back(toks, j)
            if t.text == "]" and o > 1 and toks[o - 1].text == "." and toks[o - 2].text == "?":
                j = o - 3          # 앞의 a?.[k]
                continue
            if o > 0 and ends_expression(toks[o - 1]) and toks[o - 1].kind != "number":
                j = o - 1          # 호출 f(...) 이나 색인 a[...]
                continue
            if t.text == ")":
                return o           # 괄호 식 (...)
            raise LexError("앞 식이 없는 색인")
        if t.kind == "string" and j > 0 and ends_expression(toks[j - 1]) and toks[j - 1].kind not in ("string", "number"):
            j -= 1                 # 문자열 인자 호출 f"..."
            continue
        if t.kind == "name":
            if j > 0 and toks[j - 1].kind == "op" and toks[j - 1].text in (".", ":"):
                j -= 2
                # 앞의 a?.b 처럼 ? 가 끼어 있으면 그것도 같은 식입니다.
                if j >= 0 and toks[j].kind == "op" and toks[j].text == "?":
                    j -= 1
                continue
            return j
        if t.kind == "op" and t.text == "?":
            j -= 1
            continue
        raise LexError(f"식의 시작을 찾지 못함: {t.text!r}")


def suffix_end(toks: list[Tok], k: int) -> int:
    """toks[k]부터 이어지는 접미(.b, [c], :d(e), (f), ?.g)의 마지막 토큰 위치. 없으면 k-1."""
    j = k
    last = k - 1
    while j < len(toks):
        t = toks[j]
        if t.kind == "op" and t.text == "?":
            j += 1
            if j + 1 < len(toks) and toks[j].text == "." and toks[j + 1].text in ("[", ":"):
                j += 1     # ?.[k] 이나 ?.:m()
            continue
        if t.kind == "op" and t.text in (".", ":") and j + 1 < len(toks) and toks[j + 1].kind == "name":
            last = j + 1
            j += 2
            continue
        if t.kind == "op" and t.text in ("[", "("):
            # 줄이 바뀐 뒤의 ( 는 새 문장일 수 있지만, PoB 코드의 ?. 뒤에는 그런 경우가 없습니다.
            last = match_forward(toks, j)
            j = last + 1
            continue
        if t.kind == "string" and last >= k:
            last = j
            j += 1
            continue
        break
    return last


def convert_continue_and_lambda(src: str) -> tuple[str, int]:
    toks = tokenize(src)
    edits: list[tuple[int, int, str]] = []
    count = 0
    # 블록 쌓기: [종류, 라벨 이름 또는 None]. 종류: function, if, do, loop, loop-wait(do 대기), repeat
    stack: list[list] = []
    label_no = 0
    i = 0
    while i < len(toks):
        t = toks[i]
        prev = toks[i - 1] if i > 0 else None
        after_dot = prev is not None and prev.kind == "op" and prev.text in (".", ":")
        if t.kind == "keyword":
            w = t.text
            if w == "function":
                stack.append(["function", None])
            elif w == "if":
                stack.append(["if", None])
            elif w in ("for", "while"):
                stack.append(["loop-wait", None])
            elif w == "do":
                if stack and stack[-1][0] == "loop-wait":
                    stack[-1][0] = "loop"
                else:
                    stack.append(["do", None])
            elif w == "repeat":
                stack.append(["repeat", None])
            elif w in ("end", "until"):
                if not stack:
                    raise LexError("짝이 없는 end")
                kind, label = stack.pop()
                if label:
                    if kind == "repeat":
                        # until 식이 반복문 안의 local을 쓸 수 있어 라벨을 넣을 수 없습니다.
                        raise LexError("repeat 안의 continue")
                    edits.append((t.start, t.start, f"::{label}:: "))
        elif t.kind == "name" and t.text == "continue" and not after_dot \
                and not (prev is not None and (prev.text == "goto" or prev.text == "::")):
            # goto continue / ::continue:: 처럼 라벨 이름으로 쓴 것은 그대로 둡니다.
            for entry in reversed(stack):
                if entry[0] == "function":
                    entry = None
                    break
                if entry[0] in ("loop", "repeat"):
                    break
            else:
                entry = None
            if entry is None:
                raise LexError("반복문 밖의 continue")
            if not entry[1]:
                label_no += 1
                entry[1] = f"continue_{label_no}"
            edits.append((t.start, t.end, f"goto {entry[1]}"))
            count += 1
        elif t.kind == "op" and t.text == "|":
            # |인자| -> 식  ⇒  function(인자) return 식 end
            j = i + 1
            while j < len(toks) and not (toks[j].kind == "op" and toks[j].text == "|"):
                j += 1
            if j + 2 >= len(toks) or toks[j + 1].text != "-" or toks[j + 2].text != ">":
                raise LexError("| 뒤에 -> 가 없음")
            params = src[toks[i].end:toks[j].start].strip()
            body = j + 3
            k = body
            while k < len(toks):
                u = toks[k]
                if u.kind == "op" and u.text in ("(", "[", "{"):
                    k = match_forward(toks, k) + 1
                    continue
                if (u.kind == "op" and u.text in (")", "]", "}", ",", ";")) or (u.kind == "keyword" and u.text in ("end", "else", "elseif", "until", "then", "do")):
                    break
                k += 1
            if k == body:
                raise LexError("-> 뒤에 식이 없음")
            edits.append((t.start, toks[body].start, f"function({params}) return "))
            edits.append((toks[k - 1].end, toks[k - 1].end, " end"))
            count += 1
            i = k
            continue
        i += 1
    if stack:
        raise LexError("닫히지 않은 블록")
    return apply_edits(src, edits), count


def convert_safe_navigation(src: str) -> tuple[str, int]:
    """a?.b.c → (a and a.b.c). 맨 앞의 ? 하나씩 바꾸고 다시 읽습니다 (a?.b?.c 처럼 겹친 것도 풀립니다)."""
    count = 0
    while True:
        toks = tokenize(src)
        q = next((k for k, t in enumerate(toks) if t.kind == "op" and t.text == "?"), None)
        if q is None:
            return src, count
        if q + 1 >= len(toks) or toks[q + 1].text not in (".", "["):
            raise LexError("?. 이나 ?[ 가 아닌 ?")
        # a?.[k] 는 a?[k] 와, a?.:m() 은 a?:m() 과 같습니다 (. 을 빼고 [k]·:m() 부터 이어 붙입니다).
        first = q + 2 if toks[q + 1].text == "." and q + 2 < len(toks) and toks[q + 2].text in ("[", ":") else q + 1
        start = prefix_start(toks, q)
        last = suffix_end(toks, first)
        if last < first:
            raise LexError("? 뒤에 이어지는 식이 없음")
        prefix = src[toks[start].start:toks[q].start]
        rest = src[toks[first].start:toks[last].end]
        src = src[:toks[start].start] + f"({prefix} and {prefix}{rest})" + src[toks[last].end:]
        count += 1


def convert_compound(src: str) -> tuple[str, int]:
    """x += e → x = x + (e). 문법 검사용이라 식의 끝은 줄 끝(괄호가 닫히고 연산자로 끝나지 않을 때)이나 end 등으로 봅니다."""
    toks = tokenize(src)
    edits: list[tuple[int, int, str]] = []
    count = 0
    for k, t in enumerate(toks):
        if not (t.kind == "op" and t.text in COMPOUND):
            continue
        start = prefix_start(toks, k)
        lhs = src[toks[start].start:t.start].rstrip()
        j = k + 1
        depth = 0
        while j < len(toks):
            u = toks[j]
            if u.kind == "op" and u.text in ("(", "[", "{"):
                depth += 1
            elif u.kind == "op" and u.text in (")", "]", "}"):
                depth -= 1
            elif depth == 0 and ((u.kind == "keyword" and u.text in ("end", "else", "elseif", "until")) or u.text == ";"):
                break
            nxt = toks[j + 1] if j + 1 < len(toks) else None
            if depth == 0 and nxt is not None and "\n" in src[u.end:nxt.start] and u.text not in BINARY:
                j += 1
                break
            j += 1
        op = t.text[:-1]
        edits.append((t.start, toks[k + 1].start, f"= {lhs} {op} ("))
        edits.append((toks[j - 1].end, toks[j - 1].end, ")"))
        count += 1
    return apply_edits(src, edits), count


def convert_const(src: str) -> tuple[str, int]:
    """const x = 식 → local x = 식. const라는 이름의 변수는 그대로 두게, 같은 줄에서 바로 뒤에 이름이나 function이 올 때만 바꿉니다."""
    toks = tokenize(src)
    edits = []
    for k in range(len(toks) - 1):
        t, nxt = toks[k], toks[k + 1]
        if t.kind != "name" or t.text != "const" or "\n" in src[t.end:nxt.start]:
            continue
        if nxt.kind == "name" or (nxt.kind == "keyword" and nxt.text == "function"):
            edits.append((t.start, t.end, "local"))
    return apply_edits(src, edits), len(edits)


def convert(src: str, compound: bool = False) -> tuple[str, int]:
    total = 0
    src, n = convert_const(src)
    total += n
    src, n = convert_continue_and_lambda(src)
    total += n
    src, n = convert_safe_navigation(src)
    total += n
    if compound:
        src, n = convert_compound(src)
        total += n
    return src, total


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    root = Path(sys.argv[1])
    compound = "--compound" in sys.argv[2:]
    files = places = 0
    for path in sorted(root.rglob("*.lua")):
        raw = path.read_bytes()
        enc = "utf-8"
        try:
            text = raw.decode(enc)
        except UnicodeDecodeError:
            enc = "latin-1"
            text = raw.decode(enc)
        # 확장 문법이 없을 파일은 읽지 않고 넘어갑니다 (빠르게, 그리고 해석 실패로 경고가 나지 않게).
        if not re.search(r"\bcontinue\b|\bconst\s+\w|\?[.\[]|\|[\w\s,.]*\|\s*->" + (r"|[-+*/%^.]=" if compound else ""), text):
            continue
        try:
            new, n = convert(text, compound)
        except (LexError, RecursionError) as e:
            print(f"경고: {path.relative_to(root)} 을(를) 바꾸지 못했습니다: {e}")
            continue
        if n:
            path.write_bytes(new.encode(enc))
            files += 1
            places += n
    print(f"Lua 확장 문법 변환: 파일 {files}개, {places}곳")
    return 0


if __name__ == "__main__":
    sys.exit(main())
