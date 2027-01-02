#!/usr/bin/env python3
"""Wrap every used note type's templates in <div class=fit> + auto-fit script (idempotent).

The front also gets a hidden copy of the back (.fit-ghost): the script fits that copy and
gives the front the same zoom, so the question is as big as it will be on the back. Skipped
for note types with sounds or TTS (the copy would play them on the front) and for backs
without {{FrontSide}}.
"""

import re

from anki.collection import Collection

from config import COL_PATH, SKILL

SCRIPT = (SKILL / "templates/fit.html").read_text()
CSS = (SKILL / "templates/fit.css").read_text()


GHOST = re.compile(r"<!--ghost-->.*?<!--/ghost-->\s*", re.DOTALL)


def strip(s):
    s = GHOST.sub("", s)
    s = re.sub(r"<!--fit:v\d+-->.*?</script>\s*", "", s, flags=re.DOTALL)
    s = s.replace('<div class="fit"><!--fit-->', "").replace("<!--/fit--></div>", "")
    s = re.sub(r'^<div class="fit">(.*)</div>$', r"\1", s.strip(), flags=re.DOTALL)  # pre-marker wrap
    return s.strip()


def wrap(s, ghost=""):
    return f'<div class="fit"><!--fit-->{strip(s)}<!--/fit--></div>\n{ghost}{SCRIPT}'


def ghost(q, a):
    body = strip(a).replace("{{FrontSide}}", f"<div>{strip(q)}</div>")
    return f'<!--ghost--><div class="fit fit-ghost" style="display:none" aria-hidden="true">{body}</div><!--/ghost-->\n'


def has_sound(nt):
    if any("{{tts" in t["afmt"] or "[sound:" in t["afmt"] for t in nt["tmpls"]):
        return True
    return bool(col.db.scalar("select 1 from notes where mid = ? and flds like '%[sound:%' limit 1", nt["id"]))


col = Collection(str(COL_PATH))
try:
    for nt in col.models.all():
        if not col.models.use_count(nt):
            continue
        sound = has_sound(nt)
        for t in nt["tmpls"]:
            g = "" if sound or "{{FrontSide}}" not in t["afmt"] else ghost(t["qfmt"], t["afmt"])
            t["qfmt"], t["afmt"] = wrap(t["qfmt"], g), wrap(t["afmt"])
        nt["css"] = re.sub(r"/\*fit:v\d+\*/.*", "", nt["css"], flags=re.DOTALL).rstrip() + "\n\n" + CSS
        col.models.update_dict(nt)
        print("updated", nt["name"])
finally:
    col.close()
