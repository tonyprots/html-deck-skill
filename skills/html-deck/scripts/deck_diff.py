#!/usr/bin/env python3
"""Что пропало между двумя версиями деки. Нужен playwright: опись снимается с готовой страницы,
поэтому видит и то, что слайд рисует скриптом.

    python3 deck_diff.py старая.html новая.html

Сверяются: слайды, заголовки, числа, названия, кнопки и ссылки, шаги показа, картинки и схемы,
именованные анимации, целые текстовые блоки. Переезд на другой слайд потерей не считается.
Каждую строку отчёта вернуть в деку или объяснить автору, почему её больше нет.
"""
from __future__ import annotations  # запуск на Python 3.9: dict | None

import json
import re
import sys

# Опись деки: зовётся в странице, возвращает список слайдов и имена анимаций.
INVENTORY = r"""() => {
  const deck = document.querySelector('#deck'); if (!deck) return null;
  const slides = [...document.querySelectorAll('#deck > .slide')]; if (!slides.length) return null;
  const txt = e => (e.textContent || '').replace(/[\s\u00a0]+/g, ' ').replace(/\u2060/g, '').trim();
  const skip = 'script,style,noscript,template,title,desc';
  const inline = /^(A|B|I|EM|STRONG|SPAN|SMALL|CODE|SUP|SUB|MARK|U|S|TSPAN|BR|WBR|NOBR|LABEL)$/i;
  const blocks = s => { const out = new Map(), w = document.createTreeWalker(s, NodeFilter.SHOW_TEXT);
    for (let t; (t = w.nextNode()); ) { if (!t.data.trim() || t.parentElement.closest(skip)) continue;
      let b = t.parentElement; while (b !== s && inline.test(b.tagName) && b.parentElement !== s && !/^(flex|grid|block)$/.test(getComputedStyle(b).display)) b = b.parentElement;
      out.set(b, ((out.get(b) || '') + ' ' + t.data).replace(/[\s\u00a0]+/g, ' ').replace(/\u2060/g, '').trim()); }
    return [...out.values()]; };
  const anims = new Set();
  for (const sh of document.styleSheets) { let rules = []; try { rules = sh.cssRules; } catch (e) {} for (const r of rules) if (r.type === 7) anims.add(r.name); }
  const used = new Set(); document.querySelectorAll('#deck *').forEach(e => getComputedStyle(e).animationName.split(',').forEach(a => { a = a.trim(); if (anims.has(a)) used.add(a); }));
  return { anims: [...used], slides: slides.map(s => {
    const h = s.querySelector('h1,h2,.dv-title,h3');
    return { title: h ? txt(h) : '', blocks: blocks(s),
      buttons: [...s.querySelectorAll('button,a[href],[role=button],[role=tab],summary,select')].map(e => txt(e) || e.getAttribute('aria-label') || e.title || '').filter(Boolean),
      marked: s.querySelectorAll('[data-step],[data-frag]').length,
      media: { 'картинки': s.querySelectorAll('img').length, 'видео': s.querySelectorAll('video').length, 'схемы': [...s.querySelectorAll('svg')].filter(v => !v.parentElement.closest('svg') && v.getBoundingClientRect && (v.viewBox.baseVal && v.viewBox.baseVal.width > 60 || v.querySelectorAll('*').length > 12)).length, 'холсты': s.querySelectorAll('canvas').length } }; }) };
}"""

NUM = re.compile(r"(?<![\w.,])[≈~+−-]?\d(?:[\d  ]*\d)?(?:[.,]\d+)?(?:\s?(?:%|‰|₽|\$|€|×|млрд|млн|тыс|трлн))?(?!\w)")
NAME = re.compile(r"(?<![\w.])(?:[A-Z][\w.+-]*[A-Za-z0-9+]|[a-z]+[A-Z]\w+)(?:\s[A-Z0-9][\w.+-]*)*|(?<=[а-яё,;:(«—–] )[А-ЯЁ][а-яё]{2,}(?:[- ][А-ЯЁ]?[а-яё\d]+)?|«[^»]{2,40}»")
WORD = re.compile(r"[A-Za-zА-Яа-яЁё]{4,}|\d+")


def norm_num(x: str) -> str:
    return re.sub(r"\s+", "", x).lstrip("≈~+").replace(",", ".").replace("−", "-")


def stems(text: str) -> set:
    return {w.lower().replace("ё", "е")[:5] for w in WORD.findall(text)}


def numbers(text: str) -> dict:
    # одиночные цифры 0–9 без единицы — номера шагов и пунктов, их не сверяем
    found = {norm_num(m.group()): m.group().strip() for m in NUM.finditer(text)}
    return {k: v for k, v in found.items() if not re.fullmatch(r"-?\d", k)}


def names(text: str) -> dict:
    return {m.group().strip("«» ").lower().replace("ё", "е"): m.group().strip("«» ") for m in NAME.finditer(text)}


def flat(slide: dict) -> str:
    return " \n ".join(slide["blocks"])


def pair(old: list, new: list) -> dict:
    """Старый слайд → новый: сначала по заголовку, потом по доле общих слов."""
    taken, out = set(), {}
    titles = {}
    for j, s in enumerate(new):
        titles.setdefault(s["title"].lower(), []).append(j)
    for i, s in enumerate(old):
        same = [j for j in titles.get(s["title"].lower(), []) if j not in taken] if s["title"] else []
        if same:
            j = min(same, key=lambda j: abs(j - i)); out[i] = j; taken.add(j)
    new_st = [stems(flat(s)) for s in new]
    scored = []
    for i, s in enumerate(old):
        if i in out:
            continue
        a = stems(flat(s))
        for j, b in enumerate(new_st):
            if j not in taken and a and b:
                scored.append((len(a & b) / min(len(a), len(b)) * .5 + len(a & b) / len(a | b) * .5, i, j))
    for score, i, j in sorted(scored, reverse=True):
        if score >= .34 and i not in out and j not in taken:
            out[i] = j; taken.add(j)
    return out


def compare(old: dict, new: dict, old_steps: dict | None = None, new_steps: dict | None = None) -> list:
    """Список потерь: {key, slide (номер в старой, с 1), now (номер в новой), kind, text}."""
    a, b = old["slides"], new["slides"]
    match, out = pair(a, b), []
    text_new = " \n ".join(flat(s) for s in b)
    flat_new = re.sub(r"\s+", " ", text_new.lower().replace("ё", "е"))
    num_new, block_new = set(numbers(text_new)), [stems(x) for s in b for x in s["blocks"]]
    all_new = stems(text_new)
    btn_new = {x.lower() for s in b for x in s["buttons"]}

    def add(i, kind, text):
        out.append({"key": f"{kind}|{text}".lower(), "slide": i + 1, "now": match[i] + 1 if i in match else None, "kind": kind, "text": text})

    for i, s in enumerate(a):
        body = flat(s)
        if i not in match:
            add(i, "слайд", s["title"] or body[:70]); continue
        t = b[match[i]]
        lost_num = [v for k, v in numbers(body).items() if k not in num_new]
        if lost_num:
            add(i, "числа", ", ".join(lost_num[:12]))
        lost_name = [v for k, v in names(body).items() if k not in flat_new and not (stems(k) and stems(k) <= all_new)]
        if lost_name:
            add(i, "названия", ", ".join(lost_name[:10]))
        lost_btn = [x for x in dict.fromkeys(s["buttons"]) if x.lower() not in btn_new and len(x) < 80 and x not in lost_name]
        if lost_btn:
            add(i, "кнопки и ссылки", ", ".join(lost_btn[:8]))
        so = max((old_steps or {}).get(str(i), 0), s["marked"]); sn = max((new_steps or {}).get(str(match[i]), 0), t["marked"])
        if so > sn:
            add(i, "шаги показа", f"было {so}, стало {sn}")
        for k, v in s["media"].items():
            if v > t["media"].get(k, 0):
                add(i, k, f"было {v}, стало {t['media'].get(k, 0)}")
        for x in s["blocks"]:
            st = stems(x)
            if len(x.split()) < 4 or len(st) < 3:
                continue
            if max((len(st & y) / len(st) for y in block_new), default=0) < .4:
                add(i, "текст", x[:110])
    gone = [x for x in old["anims"] if x not in new["anims"]]
    if gone:
        out.append({"key": "анимации|" + ",".join(gone), "slide": 0, "now": None, "kind": "анимации", "text": ", ".join(gone)})
    return out


def render(lost: list, limit: int = 40) -> str:
    """Одна строка на слайд; пропавшие слайды — вместе; тексты — счётом и двумя примерами."""
    rows, by = [], {}
    gone = [x for x in lost if x["kind"] == "слайд"]
    if gone:
        rows.append("  слайды целиком: " + "; ".join(f"{x['slide']} «{x['text'][:60]}»" for x in gone))
    for x in lost:
        if x["kind"] != "слайд":
            by.setdefault((x["slide"], x["now"]), {}).setdefault(x["kind"], []).append(x["text"])
    for (n, now), kinds in by.items():
        where = "вся дека" if not n else f"слайд {n}" + (f" (теперь {now})" if now and now != n else "")
        parts = [f"{k} — {', '.join(v)}" for k, v in kinds.items() if k != "текст"]
        t = kinds.get("текст", [])
        if t:
            parts.append(f"текст ({len(t)}) — " + ", ".join(f"«{x[:70]}»" for x in t[:2]))
        rows.append(f"  {where}: " + "; ".join(parts))
    if len(rows) > limit:
        rows = rows[:limit] + [f"  … и ещё {len(rows) - limit} слайдов, полностью: deck_diff.py"]
    return "\n".join(rows)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    from check_deck import main  # одна точка запуска браузера
    main([sys.argv[2], "--prev", sys.argv[1], "--only", "diff"])
