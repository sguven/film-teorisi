#!/usr/bin/env python3
"""Turns a lesson HTML file (written by the daily lesson task) into a content/*.json file.

Usage:  python3 scripts/lesson_from_html.py <lesson.html> [--write]
        Without --write it prints the JSON; with --write it saves
        content/<tarih>-hafta-XX-gun-Y.json (never overwrites an existing file).

The HTML must follow the data-k convention described in README.md ("Lesson HTML").
Python standard library only. Exits 1 with a message if a required part is missing.
"""
import html
import json
import pathlib
import re
import sys
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent
VOID = {"br", "img", "hr", "meta", "link", "input", "col", "wbr", "source"}
KEEP_ATTRS = {"a": ("href",), "ol": ("type", "start"), "td": ("colspan",), "th": ("colspan",)}


class Node:
    def __init__(self, tag, attrs, parent=None):
        self.tag, self.attrs, self.parent, self.kids = tag, dict(attrs), parent, []

    def find_all(self, pred):
        for k in self.kids:
            if isinstance(k, Node):
                if pred(k):
                    yield k
                yield from k.find_all(pred)

    def first(self, pred):
        return next(self.find_all(pred), None)

    def children(self, *tags):
        return [k for k in self.kids if isinstance(k, Node) and (not tags or k.tag in tags)]


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = self.cur = Node("root", {})

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur)
        self.cur.kids.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.kids.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.kids.append(data)


def inner(n, skip=None):
    """Inner HTML without attributes (except a few useful ones like href)."""
    out = []
    for k in n.kids:
        if isinstance(k, str):
            out.append(html.escape(k, quote=False))
        elif k is skip or k.tag in ("style", "script"):
            continue
        else:
            keep = "".join(f' {a}="{html.escape(k.attrs[a])}"' for a in KEEP_ATTRS.get(k.tag, ()) if k.attrs.get(a))
            out.append(f"<{k.tag}{keep}>" if k.tag in VOID else f"<{k.tag}{keep}>{inner(k)}</{k.tag}>")
    return re.sub(r"\s+", " ", "".join(out)).strip()


def text(n):
    return re.sub(r"\s+", " ", "".join(k if isinstance(k, str) else text(k) for k in n.kids)).strip()


def unwrap_p(s):
    """'<p>x</p>' -> 'x' when the value is a single paragraph."""
    m = re.fullmatch(r"<p>(.*)</p>", s)
    return m.group(1) if m and "<p>" not in m.group(1) else s


def heading_and_body(sec):
    h = sec.children("h2", "h3", "h4")
    h = h[0] if h else None
    return (text(h) if h else ""), inner(sec, skip=h)


def items(sec):
    lst = sec.first(lambda x: x.tag in ("ol", "ul"))
    return [unwrap_p(inner(li)) for li in lst.children("li")] if lst else []


def die(msg):
    sys.exit(f"HATA: {msg}")


def convert(src):
    t = Tree()
    t.feed(src)
    art = t.root.first(lambda x: "data-hafta" in x.attrs)
    if not art:
        die("data-hafta özniteliği olan <article> yok")
    by = lambda k: [n for n in art.find_all(lambda x: x.attrs.get("data-k") == k)]
    one = lambda k: (by(k) or [None])[0]
    gun = art.attrs.get("data-gun", "")
    L = {"hafta": int(art.attrs["data-hafta"]), "gun": int(gun) if gun.isdigit() else gun,
         "tarih": art.attrs.get("data-tarih", ""), "tur": art.attrs.get("data-tur", "")}
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", L["tarih"]):
        die("data-tarih YYYY-AA-GG olmalı")
    if L["tur"] not in ("ders", "tekrar", "film", "sinav"):
        die("data-tur ders/tekrar/film/sinav olmalı")
    b = one("baslik")
    if not b:
        die("data-k=baslik yok")
    L["baslik"] = re.sub(r"^\s*Hafta\s*\d+\s*·\s*(Gün\s*\d+|Tekrar)\s*:\s*", "", text(b))
    for k in ("okuma", "film"):
        if one(k) is not None:
            L[k] = text(one(k))
    if one("tek_cumle") is not None:
        L["tek_cumle"] = unwrap_p(inner(one("tek_cumle")))
    L["bolumler"] = []
    for sec in by("bolum"):
        h, body = heading_and_body(sec)
        L["bolumler"].append({"baslik": sec.attrs.get("data-baslik") or h, "html": body})
    if not L["bolumler"]:
        die("en az bir data-k=bolum gerekli")
    quiz = one("quiz")
    if quiz is not None:
        ol = quiz.first(lambda x: x.tag == "ol")
        qs = []
        for li in ol.children("li") if ol else []:
            opts = li.first(lambda x: x.tag in ("ol", "ul"))
            if not opts:
                die("quiz sorusunda seçenek listesi yok")
            soru = inner(li, skip=opts)
            secenekler = [re.sub(r"^[A-D][.)]\s*", "", unwrap_p(inner(o))) for o in opts.children("li")]
            qs.append({"soru": unwrap_p(soru), "secenekler": secenekler, "dogru": None, "aciklama": ""})
        cev = one("cevaplar")
        keys = cev.first(lambda x: x.tag in ("ol", "ul")).children("li") if cev is not None else []
        if len(keys) != len(qs):
            die(f"{len(qs)} quiz sorusu var ama cevap anahtarında {len(keys)} satır var")
        for q, li in zip(qs, keys):
            letter = (li.attrs.get("data-dogru") or "").strip().upper()
            if not letter:
                m = re.match(r"\s*\d+\s*[-–.)]\s*([A-D])\b", text(li))
                letter = m.group(1) if m else ""
            if letter not in "ABCD" or not letter or "ABCD".index(letter) >= len(q["secenekler"]):
                die(f"cevap anahtarında harf okunamadı: {text(li)[:60]}")
            q["dogru"] = "ABCD".index(letter)
            q["aciklama"] = re.sub(r"^\s*\d+\s*[-–.)]\s*[A-D]\s*[.):–-]?\s*", "", unwrap_p(inner(li)))
        L["quiz"] = qs
    sor = one("sorular")
    if sor is not None:
        h, _ = heading_and_body(sor)
        L["sorular"] = items(sor)
        L["soru_baslik"] = h or "Bugünün 3 sorusu"
    if one("ipuclari") is not None:
        L["ipuclari"] = items(one("ipuclari"))
    for k in ("gozlem", "analiz"):
        if one(k) is not None:
            _, body = heading_and_body(one(k))
            L[k] = unwrap_p(body) if k == "gozlem" else body
    ter = one("terimler")
    if ter is not None:
        rows = []
        for tr in ter.find_all(lambda x: x.tag == "tr"):
            tds = tr.children("td")
            if len(tds) < 3:
                continue  # header row
            row = {"tr": text(tds[0]), "en": text(tds[1])}
            orig = tds[0].attrs.get("data-orijinal") or tds[1].attrs.get("data-orijinal")
            if orig:
                row["orijinal"] = orig
            row["tanim"] = text(tds[2])
            rows.append(row)
        L["terimler"] = rows
    fl = one("filmler")
    if fl is not None:
        films = []
        for li in fl.find_all(lambda x: x.tag == "li" and "data-ad" in x.attrs):
            f = {"ad": li.attrs["data-ad"]}
            y = li.attrs.get("data-yil", "")
            if y.isdigit():
                f["yil"] = int(y)
            if li.attrs.get("data-yonetmen"):
                f["yonetmen"] = li.attrs["data-yonetmen"]
            note = li.attrs.get("data-not")
            if note:
                f["not"] = note
            films.append(f)
        L["filmler"] = films
    if one("yarin") is not None:
        _, body = heading_and_body(one("yarin"))
        L["yarin"] = unwrap_p(body)
    return L


def main():
    args = [a for a in sys.argv[1:] if a != "--write"]
    if len(args) != 1:
        sys.exit(__doc__)
    L = convert(pathlib.Path(args[0]).read_text(encoding="utf-8"))
    out = json.dumps(L, ensure_ascii=False, indent=2) + "\n"
    if "--write" not in sys.argv:
        print(out, end="")
        return
    g = L["gun"]
    name = f"{L['tarih']}-hafta-{L['hafta']:02d}-" + (f"gun-{g}" if isinstance(g, int) else "tekrar") + ".json"
    dst = ROOT / "content" / name
    if list((ROOT / "content").glob(f"*-hafta-{L['hafta']:02d}-" + (f"gun-{g}" if isinstance(g, int) else "tekrar") + ".json")):
        print(f"ATLANDI (zaten var): {name}")
        return
    dst.write_text(out, encoding="utf-8")
    print(f"YAZILDI: content/{name}")


if __name__ == "__main__":
    main()
