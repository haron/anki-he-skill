#!/usr/bin/env python3
"""Look words up on pealim.com: lemma with nikud, stress, root, part of speech, meaning.

anki-he tool pealim WORD ...        search (inflected forms work: חלוקים → חָלוּק, תהיה → לִהְיוֹת)
anki-he tool pealim --check NID ... compare Hebrew nikud and IPA stress of notes with pealim
anki-he tool pealim --check new     same for notes added/changed in the last day
anki-he tool pealim --root WORD ... all pealim words of WORD's root; ✓ = already in the collection
anki-he tool pealim --links         check verb links (← line) of verbal nouns: verb exists, same root

Output per result: lemma, transcription (stressed vowel in CAPS), root, part of speech,
meaning, and the matched forms. --check prints OK / DIFF lines; a DIFF is a hint to look,
not a verdict (spelling style, qamats katan and phrases differ legitimately).
Pages are cached in DATA/work/pealim/ (gitignored, never committed: pealim's content is theirs).
One request at a time with a pause. If the host is unreachable (network allowlist), says so
and exits 2 — the skill then works as without it.
"""

import hashlib
import html
import re
import sys
import time
import unicodedata
from pathlib import Path

import requests
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import COL_PATH, MODEL, WORK

BASE = "https://www.pealim.com"
CACHE = WORK / "pealim"
UA = {"User-Agent": "Mozilla/5.0 (hebrew-anki lookup)"}
_last = 0.0


class Unreachable(Exception):
    pass


def get(path: str) -> BeautifulSoup:
    global _last
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / (hashlib.sha1(path.encode()).hexdigest()[:16] + ".html")
    if f.exists():
        return BeautifulSoup(f.read_text(), "html.parser")
    time.sleep(max(0.0, 1.5 - (time.time() - _last)))
    try:
        r = requests.get(BASE + path, headers=UA, timeout=20)
    except requests.RequestException as e:
        raise Unreachable(str(e).splitlines()[0]) from e
    _last = time.time()
    if r.status_code in (403, 407) and "pealim" not in r.text[:2000].lower():
        raise Unreachable(f"HTTP {r.status_code} (network allowlist?)")
    r.raise_for_status()
    f.write_text(r.text)
    return BeautifulSoup(r.text, "html.parser")


def text(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)) if el else ""


def translit(el) -> str:
    """Cyrillic transcription with the stressed vowel (<b>) in caps."""
    if not el:
        return ""
    for b in el.find_all("b"):
        b.replace_with(b.get_text().upper())
    return el.get_text("", strip=True)


def search(word: str) -> list[dict]:
    soup = get("/ru/search/?q=" + requests.utils.quote(word))
    out = []
    for res in soup.select(".verb-search-result"):
        a = res.select_one(".verb-search-lemma a")
        item = {
            "lemma": text(res.select_one(".verb-search-lemma .menukad")),
            "url": a["href"] if a else "",
            "root": text(res.select_one(".verb-search-root a")),
            "pos": text(res.select_one(".verb-search-binyan")).replace("Часть речи: ", ""),
            "meaning": text(res.select_one(".verb-search-meaning")),
            "forms": [],
        }
        for f in res.select(".vf-search-result"):
            item["forms"].append(
                (
                    text(f.select_one(".menukad")),
                    translit(f.select_one(".transcription")),
                    text(f.select_one(".vf-search-tpgn")),
                )
            )
        out.append(item)
    return out


def lemma_translit(url: str) -> str:
    soup = get(url)
    for sel in ("#INF-L .transcription", "#s .transcription", "#ms-a .transcription", ".transcription"):
        el = soup.select_one(sel)
        if el:
            return translit(el)
    return ""


# --- comparison helpers -------------------------------------------------------------------

POINTS = {
    "\u05b7": "a",
    "\u05b8": "a",
    "\u05b2": "a",  # patah, qamats, hataf patah
    "\u05b6": "e",
    "\u05b5": "e",
    "\u05b1": "e",  # segol, tsere, hataf segol
    "\u05b4": "i",
    "\u05b9": "o",
    "\u05ba": "o",
    "\u05c7": "o",
    "\u05b3": "o",  # holam, qamats katan, hataf qamats
    "\u05bb": "u",
}


def signature(word: str) -> str:
    """Consonant skeleton without matres (ו/י) + vowel classes: ktiv male/haser compare equal."""
    s = unicodedata.normalize("NFD", html.unescape(re.sub(r"<[^>]+>", "", word)))
    s = s.replace("\u05bc\u05b0", "\u05bc")  # ignore sheva
    out = []
    chars = list(s)
    i = 0
    while i < len(chars):
        ch = chars[i]
        nxt = chars[i + 1] if i + 1 < len(chars) else ""
        after = chars[i + 2] if i + 2 < len(chars) else ""
        if ch == "ו" and nxt in ("\u05bc", "\u05b9") and not ("\u05b0" <= after <= "\u05c7"):
            out.append("u" if nxt == "\u05bc" else "o")  # shuruk / holam male
            i += 2
            continue
        if ch in "וי" and not ("\u05b0" <= nxt <= "\u05c7" and nxt != "\u05bc"):
            pass  # mater lectionis
        elif "\u05d0" <= ch <= "\u05ea":
            out.append({"ך": "כ", "ם": "מ", "ן": "נ", "ף": "פ", "ץ": "צ"}.get(ch, ch))
        elif ch in POINTS:
            out.append(POINTS[ch])
        i += 1
    return "".join(out)


def stress_ipa(ipa: str) -> int | None:
    """Vowel letters after the stressed one (0 = stress on the last vowel), from IPA.
    Counting letters, not syllables, makes furtive patach match on both sides (noˈgea ~ ногЕа)."""
    w = ipa.strip().split()[-1] if ipa.strip() else ""
    if not re.search(r"[aeiouə]", w):
        return None
    if "ˈ" not in w:
        return 0 if len(re.findall(r"[aeiouə]+", w)) == 1 else None
    tail = w.split("ˈ")[-1]
    m = re.search(r"[aeiouə]", tail)
    return len(re.findall(r"[aeiouə]", tail[m.end() :])) if m else None


def stress_ru(tr: str) -> int | None:
    m = re.search(r"[АЕЁИОУЫЭЮЯ]", tr)
    if not m:
        return None
    return len(re.findall(r"[аеёиоуыэюя]", tr[m.end() :]))


def best(results: list[dict], word: str) -> dict | None:
    sig = signature(word)
    for r in results:
        if signature(r["lemma"]) == sig:
            return r
    for r in results:
        if any(signature(f[0]) == sig for f in r["forms"]):
            return r
    return results[0] if results else None


def check(nids: list[int]) -> int:
    from anki.collection import Collection

    col = Collection(str(COL_PATH))  # read everything first: lookups are slow, keep the collection free
    notes = []
    for nid in nids:
        n = col.get_note(nid)
        notes.append((nid, re.sub(r"<[^>]+>|&nbsp;", " ", n["Hebrew"]).strip(), n["IPA transcription"], n.fields[2]))
    col.close()
    bad = 0
    for nid, he, ipa, gloss in notes:
        if " " in he.strip() or re.search("[״׳\"']", he):
            print(f"SKIP {nid} {he}: phrase or abbreviation")
            continue
        plain = re.sub(r"[\u0591-\u05c7]", "", he).rstrip("־")
        r = best(search(plain), he)
        if not r:
            print(f"NONE {nid} {he}")
            continue
        form = next((f for f in r["forms"] if signature(f[0]) == signature(he)), None)
        if signature(r["lemma"]) != signature(he) and form:
            print(f"FORM {nid} {he} {form[1]} = {form[2]} of {r['lemma']} ({r['pos']}: {r['meaning']})")
            continue
        issues = []
        if signature(r["lemma"]) != signature(he):
            if re.sub("[a-z]", "", signature(r["lemma"])) != re.sub("[a-z]", "", signature(he)):
                print(f"NONE {nid} {he}: no entry with this spelling (closest: {r['lemma']} {r['meaning']})")
                continue
            issues.append(f"nikud: pealim {r['lemma']}")
        tr = lemma_translit(r["url"]) if not issues else ""
        si, sr = stress_ipa(ipa), stress_ru(tr)
        if tr and si is not None and sr is not None and si != sr:
            issues.append(f"stress: pealim {tr} vs {ipa}")
        if issues:
            bad += 1
            print(f"DIFF {nid} {he} | {gloss} | " + "; ".join(issues) + f" | pealim: {r['root']}, {r['pos']}: {r['meaning']}")
        else:
            print(f"OK   {nid} {he} {tr} | {r['root']} | {r['pos']}", flush=True)
    return 1 if bad else 0


def root_words(url: str) -> list[tuple[str, str, str, str]]:
    """(lemma, transcription, part of speech, meaning) for a pealim root listing URL."""
    soup = get(html.unescape(url))
    rows = []
    for tr in soup.select("table.dict-table-t tbody tr"):
        td = tr.find_all("td")
        if len(td) >= 4:
            rows.append((text(td[0].select_one(".menukad")), translit(td[0].select_one(".dict-transcription")), text(td[2]), text(td[3])))
    return rows


def root_url(results: list[dict], word: str) -> tuple[str, str]:
    r = best(results, word)
    if not r:
        return "", ""
    for res in get("/ru/search/?q=" + requests.utils.quote(re.sub(r"[\u0591-\u05c7]", "", word))).select(".verb-search-result"):
        if text(res.select_one(".verb-search-lemma .menukad")) == r["lemma"]:
            a = res.select_one(".verb-search-root a")
            return (r["root"], a["href"]) if a else ("", "")
    return "", ""


def collection_sigs() -> dict[str, str]:
    from anki.collection import Collection

    col = Collection(str(COL_PATH))
    sigs = {}
    for nid in col.find_notes(f'"note:{MODEL}"'):
        he = col.get_note(nid)["Hebrew"]
        for w in re.split(r"[\s,;/]+", re.sub(r"<[^>]+>", " ", he)):
            if w:
                sigs[signature(w)] = he
    col.close()
    return sigs


def roots(words: list[str]) -> int:
    sigs = collection_sigs()
    for w in words:
        root, url = root_url(search(re.sub(r"[\u0591-\u05c7]", "", w)), w)
        if not url:
            print(f"{w}: no root found\n")
            continue
        print(f"{w} — root {root}")
        for lemma, tr, pos, meaning in root_words(url):
            mark = "✓" if signature(lemma) in sigs else " "
            print(f"  {mark} {lemma}  {tr}  | {pos} | {meaning}")
        print()
    return 0


def same_root(a: str, b: str) -> bool:
    """Roots equal up to the weak last radical (pealim files הַרְצָאָה under ר-צ-א, לְהַרְצוֹת under ר-צ-ה)."""

    def norm(r: str) -> str:
        r = re.sub(r"[^\u05d0-\u05ea]", "", r)
        return r[:-1] + "ה" if r[-1:] in "אהי" else r

    return norm(a) == norm(b)


VERB_LINK = re.compile(r'color:#6a8fb5">←\s*([\u05d0-\u05ea\u0591-\u05c7־]+)')


def links() -> int:
    from anki.collection import Collection

    col = Collection(str(COL_PATH))
    todo = []
    for nid in col.find_notes(f'"note:{MODEL}" Example:*6a8fb5*'):
        n = col.get_note(nid)
        m = VERB_LINK.search(n["Example"])
        if m:
            todo.append((nid, re.sub(r"<[^>]+>", "", n["Hebrew"]).strip(), m.group(1)))
    col.close()
    bad = 0
    for nid, noun, verb in todo:
        res = search(re.sub(r"[\u0591-\u05c7]", "", verb))
        v = best(res, verb)
        nr = best(search(re.sub(r"[\u0591-\u05c7]", "", noun)), noun) if " " not in noun else None
        issues = []
        if not v or signature(v["lemma"]) != signature(verb):
            issues.append(f"verb not on pealim as written (closest: {v['lemma'] + ' ' + v['meaning'] if v else '-'})")
        elif nr and signature(nr["lemma"]) == signature(noun) and not same_root(nr["root"], v["root"]):
            issues.append(f"roots differ: noun {nr['root']}, verb {v['root']}")
        if issues:
            bad += 1
            print(f"DIFF {nid} {noun} ← {verb}: " + "; ".join(issues))
        else:
            print(f"OK   {nid} {noun} ← {verb} ({v['root']}, {v['pos']})", flush=True)
    return 1 if bad else 0


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 1
    try:
        if args[0] == "--root":
            return roots(args[1:])
        if args[0] == "--links":
            return links()
        if args[0] == "--check":
            if args[1:] == ["new"]:
                from anki.collection import Collection

                col = Collection(str(COL_PATH))
                nids = list(col.find_notes(f'"note:{MODEL}" edited:1'))
                col.close()
            else:
                nids = [int(a) for a in args[1:]]
            return check(nids)
        for w in args:
            res = search(w)
            if not res:
                print(f"{w}: nothing")
            for r in res[:5]:
                tr = lemma_translit(r["url"])
                print(f"{r['lemma']}  {tr}  | {r['root']} | {r['pos']} | {r['meaning']}")
                for f in r["forms"][:4]:
                    if f[0] != r["lemma"]:
                        print(f"    {f[0]}  {f[1]}  {f[2]}")
            print()
    except Unreachable as e:
        print(f"pealim.com unreachable: {e}. Allow www.pealim.com in the network settings, or work without it.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
