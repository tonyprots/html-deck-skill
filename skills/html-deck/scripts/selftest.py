#!/usr/bin/env python3
"""Самопроверка check_deck.py: каждый подложенный дефект найден, на чистой деке ошибок нет.

    python3 selftest.py

Дефекты — реальные жалобы: наезд в обычном потоке, наезд только на промежуточном шаге, случайная
выделенная строка, сноска, служебная фраза, полосы на полном экране, пропажи при пересборке.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
PAGE = """<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>t</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 8 8'%3E%3Ccircle cx='4' cy='4' r='4'/%3E%3C/svg%3E">
<style>:root{--k:1;--slide-pad:64px;--measured:#b23c00;--flame:#ff6b2c}*{box-sizing:border-box;margin:0}html,body{background:#fff;height:100%;font:20px/1.4 Arial;color:#111}
#deck{position:fixed;left:50%;top:50%;width:1280px;height:720px;transform:translate(-50%,-50%) scale(var(--k));background:#fff}
.slide{position:absolute;inset:0;padding:48px 64px 64px;display:none;flex-direction:column;gap:24px}.slide.on{display:flex}.body{flex:1;display:flex;flex-direction:column;gap:20px}
.card{flex:1;padding:20px;border:1px solid #ddd;font-size:28px}.warm{background:#ffe9dd}.wait,.gone{visibility:hidden}@keyframes rise{from{opacity:0}}.fx{animation:rise .2s}</style></head><body><main id="deck">%s</main>
<script>(function(){var s=[].slice.call(document.querySelectorAll('#deck > .slide')),i=0;
function st(x){return [].slice.call(x.querySelectorAll('[data-step]'))}
function show(n){n=Math.max(0,Math.min(s.length-1,n));s[i].classList.remove('on');i=n;s[i].classList.add('on');st(s[i]).forEach(function(e){e.classList.remove('wait','gone')});s[i].querySelectorAll('.only').forEach(function(e){e.classList.add('gone')})}
function fwd(){var h=st(s[i]).filter(function(e){return e.classList.contains('wait')})[0];if(h){h.classList.remove('wait');s[i].querySelectorAll('.only').forEach(function(e){e.classList.toggle('gone',e.dataset.at!==h.dataset.step)});return}
var j=i;show(i+1);if(j!==i)st(s[i]).forEach(function(e,k){if(k)e.classList.add('wait')})}
document.addEventListener('keydown',function(e){if(e.key==='ArrowRight')fwd();if(e.key==='f')document.documentElement.requestFullscreen()});
function fit(){document.documentElement.style.setProperty('--k',Math.min(innerWidth/1280,innerHeight/720))}addEventListener('resize',fit);fit();show(0);window.go=show})()</script></body></html>"""


def slide(title, cards, extra="", attr=""):
    body = "".join(f'<div class="card{c}"{a}>{t}</div>' for c, a, t in cards)
    return f'<section class="slide"{attr}><h2>{title}</h2><div class="body">{body}</div>{extra}</section>'


PLAIN = [("", "", "Первая мысль про книги"), ("", "", "Вторая мысль про людей"), ("", "", "Третья мысль про время")]
STEPS = [("", ' data-step="1"', "Сначала смотрим"), ("", ' data-step="2"', "Потом считаем"), ("", ' data-step="3"', "И решаем вместе")]
GOOD = [slide("Обложка доклада", PLAIN), slide("Три этапа работы", STEPS),
        slide("Сколько книг взяли", [("", "", "Читатели взяли 36,5 тыс. книг"), ("", "", "Каталог ведут в Wikipedia"), ("", ' id="x"', '<button type="button">Показать таблицу</button>')]),
        slide("Кто принимает решение", PLAIN, '<svg class="fx" viewBox="0 0 200 40" width="200" height="40"><rect width="90" height="30" fill="#ccc"/></svg>')]
BAD = [slide("Обложка доклада", PLAIN[:2] + [("", "", '<p>Строка в обычном потоке</p><p style="margin-top:-26px">Вторая наехала на первую</p>')]),
       slide("Три этапа работы", STEPS[:2], '<p class="only gone" data-at="2" style="position:absolute;left:84px;top:140px;font-size:28px">Подпись только на шаге</p>'),
       slide("Сколько книг взяли", [("", "", "Читателей стало больше"), (" warm", "", "Каталог тоже растёт"), ("", "", "Таблица ниже")],
             '<p style="font-size:12px;color:#666">По оценке команды, по состоянию на декабрь, внешней проверки нет</p>', ' style="background:#dfe8ff"')]
# (вид, номер слайда) — что обязано найтись; для пропаж — вид и кусок текста
WANT = [("text-overlap|text-cut|absolute-overlap", 1), ("text-overlap|text-cut|text-covered", 2), ("lone-accent", 3), ("footnote", 3), ("service", 3), ("letterbox", 3)]
LOST = [("слайд", "Кто принимает решение"), ("числа", "36,5"), ("названия", "Wikipedia"), ("кнопки", "Показать таблицу"), ("шаги", "было 3"), ("анимации", "rise")]


def run(*args):
    r = subprocess.run([sys.executable, str(HERE / "check_deck.py"), *args, "--json"], capture_output=True, text=True, timeout=90)
    try:
        return r.returncode, json.loads(r.stdout)
    except ValueError:
        sys.exit(f"check_deck.py не отдал JSON (код {r.returncode}): {r.stdout[-400:]}{r.stderr[-400:]}")


def main() -> int:
    fails = 0

    def expect(ok, what):
        nonlocal fails
        fails += not ok
        print(("ок    " if ok else "ПРОВАЛ ") + what)

    with tempfile.TemporaryDirectory() as d:
        os.environ["DECK_CACHE"] = d + "/cache"
        good, bad = pathlib.Path(d, "good.html"), pathlib.Path(d, "bad.html")
        good.write_text(PAGE.replace("%s", "".join(GOOD)), encoding="utf-8")
        bad.write_text(PAGE.replace("%s", "".join(BAD)), encoding="utf-8")
        with ThreadPoolExecutor(2) as ex:
            one, two = ex.submit(run, str(good)), ex.submit(run, str(bad), "--prev", str(good))
            (code, g), (bad_code, b) = one.result(), two.result()
        errors = [x for x in g["issues"] if x["level"] == "error"]
        expect(g["slides"] == 4 and sum(g["steps"].values()) == 2, f"чистая дека: слайды и шаги посчитаны ({g['slides']}, {g['steps']})")
        expect(not errors, f"чистая дека: ошибок нет {[(x['slide'], x['type'], x['note']) for x in errors] or ''}")
        expect(bad_code == 1, "плохая дека: код выхода 1")
        for kinds, n in WANT:
            expect(any(x["slide"] == n and x["type"] in kinds.split("|") for x in b["issues"]), f"слайд {n}: {kinds}")
        expect(any(x["slide"] == 2 and "на шаге" in x["note"] for x in b["issues"]), "слайд 2: наезд отнесён к шагу показа")
        for kind, text in LOST:
            expect(any(x["kind"].startswith(kind) and text in x["text"] for x in b["lost"]), f"пропажа: {kind} — {text}")
        run(str(good), "--accept")
        good.write_text(PAGE.replace("%s", "".join(GOOD[:3])), encoding="utf-8")
        code, a = run(str(good))
        expect(len(a["lost"]) >= 1 and a["lost"][0]["kind"] == "слайд", "сверка с показанной версией без --prev")
    print("Самопроверка пройдена." if not fails else f"Провалов: {fails}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
