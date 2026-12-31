#!/usr/bin/env python3
"""Одна проверка деки перед показом: вёрстка, каждый шаг показа, полный экран, текст, пропажи.

    python3 check_deck.py дека.html                       # всё, сверка с последней показанной версией
    python3 check_deck.py дека.html --prev старая.html    # сверка с указанной версией
    python3 check_deck.py дека.html --accept              # запомнить как показанную автору
    python3 check_deck.py дека.html --json

Нужен playwright с Chromium. Если в текущем Python его нет, берётся интерпретатор из переменной
DECK_PYTHON или ~/.venvs/playwright/bin/python. Окно не открывается. Обычно 3–6 секунд на деку.

Код выхода: 0 — замечаний нет, 1 — есть, 2 — проверить не удалось. «Замечаний нет» значит только то,
что чисто по измеренному: глазами слайды всё равно смотреть.

ОШИБКА — чинить. ВОПРОС — посмотреть и решить. ПРОПАЛО — вернуть или объяснить автору.
Показанные версии лежат в ~/.cache/html-deck (картинки вырезаны), по 8 последних на деку.
"""
import argparse
import gzip
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import deck_diff  # noqa: E402
import deck_text  # noqa: E402

CACHE = pathlib.Path(os.environ.get("DECK_CACHE", "~/.cache/html-deck")).expanduser()
KEEP = 8
# Чинить всегда. Остальное из аудита — вопрос: бывает задумано.
ERRORS = {"slide-overflow", "body-top-gap", "body-bottom-overflow", "body-sibling-gap", "sibling-gap", "box-overflow",
          "outside-stage", "absolute-overlap", "text-overlap", "text-cut", "text-covered", "ring-overlap", "hand-overlap",
          "footer-gap", "rule-gap", "inset-pressed", "broken-img", "bar-width-vs-label", "letterbox", "contrast",
          "font-below-12", "label-wrapped"}
HUMAN = {
    "slide-overflow": "слайд не помещается", "body-top-gap": "тело прилипло к заголовку", "body-bottom-overflow": "контент ушёл за нижний край",
    "body-sibling-gap": "блоки слиплись", "sibling-gap": "блоки слиплись", "box-overflow": "текст не помещается в блок",
    "outside-stage": "элемент за краем слайда", "absolute-overlap": "блоки наехали друг на друга", "text-overlap": "текст наехал на текст",
    "text-cut": "край блока режет текст", "text-covered": "текст закрыт другим блоком", "ring-overlap": "обводка налезла на слово",
    "hand-overlap": "пометка налезла на блок", "footer-gap": "контент прилип к кнопкам", "rule-gap": "линия вплотную к тексту",
    "inset-pressed": "текст вплотную к краю подложки", "inset-tight": "бока подложки уже, чем верх и низ", "broken-img": "картинка не открылась",
    "bar-width-vs-label": "длина столбика не равна подписи", "letterbox": "на полном экране полосы другого цвета", "contrast": "мало контраста",
    "contrast-on-gradient-check-manually": "контраст на градиенте, смотреть глазами", "font-below-12": "кегль меньше 12", "label-wrapped": "метка в две строки",
    "underfill": "слайд полупустой", "hollow": "блок растянут, внутри пусто", "void": "дыра внутри блока", "sparse-rows": "строки таблицы раздуты",
    "detached": "число далеко от подписи", "head-lines": "заголовок длиннее двух строк", "hand-many": "больше одной пометки от руки",
    "dark-fill": "тёмная плашка в светлой деке", "light-fill": "светлая плашка в тёмной деке", "big-shrunk": "крупное число ужато",
    "code-chip-line-start": "код с подложкой в начале строки", "lone-accent": "выделена одна из ряда: зачем, видно ли это на слайде",
    "footnote": "сноска внизу слайда", "words": "много слов", "swing": "качели «не X, а Y»", "service": "похоже на служебное",
}


def reexec(argv):
    """Перезапуск в интерпретаторе с playwright; None — такого нет."""
    if os.environ.get("DECK_REEXEC"):
        return None
    for p in (os.environ.get("DECK_PYTHON"), "~/.venvs/playwright/bin/python"):
        if p and os.path.exists(os.path.expanduser(p)):
            os.environ["DECK_REEXEC"] = "1"
            p = os.path.expanduser(p)
            sys.stdout.flush()
            os.execv(p, [p, str(HERE / "check_deck.py"), *argv])
    return None


def is_deck(path) -> bool:
    """Дека по шаблону: сцена #deck и слайды прямо в ней. Три-Д показ — другой скилл."""
    try:
        src = pathlib.Path(path).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False
    return bool(re.search(r"""id=["']?deck["'\s>]""", src) and re.search(r"""class=["']slide[\s"']""", src))


def slot(path) -> pathlib.Path:
    p = pathlib.Path(path).resolve()
    return CACHE / f"{p.stem[:40]}-{hashlib.sha1(str(p).encode()).hexdigest()[:10]}"


def digest(path) -> str:
    return hashlib.sha1(pathlib.Path(path).read_bytes()).hexdigest()


def rules() -> str:
    """Отпечаток самих проверок: поменялись скрипты — старый замер не годится."""
    return hashlib.sha1(b"".join((HERE / n).read_bytes() for n in ("audit-browser.js", "check_deck.py", "deck_diff.py", "deck_text.py"))).hexdigest()[:12]


def load_state(path) -> dict:
    try:
        return json.loads((slot(path) / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_state(path, state: dict):
    d = slot(path); d.mkdir(parents=True, exist_ok=True)
    tmp = d / f"state.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    tmp.replace(d / "state.json")


def accept(path, result: dict):
    """Запомнить версию как показанную автору: с ней сверяется следующая."""
    d = slot(path); d.mkdir(parents=True, exist_ok=True)
    src = pathlib.Path(path).read_text(encoding="utf-8", errors="ignore")
    light = re.sub(r"(data:[\w/+.-]+;base64,)[A-Za-z0-9+/=]{2000,}", r"\1", src)
    out = d / f"{time.strftime('%Y-%m-%d-%H%M%S')}.html.gz"
    out.write_bytes(gzip.compress(light.encode("utf-8")))
    for old in sorted(d.glob("*.html.gz"))[:-KEEP]:
        old.unlink()
    save_state(path, {"path": str(pathlib.Path(path).resolve()), "hash": result["hash"], "at": time.time(), "rules": rules(), "version": out.name,
                      "inventory": result["inventory"], "steps": result["steps"], "genre": result.get("genre", "talk"), "issues": [x["key"] for x in result["issues"]], "reported": []})


def key_of(i, x) -> str:
    # номер слайда в ключ не входит: вставили слайд впереди — старые замечания не становятся новыми
    return "|".join(str(x.get(k, "")) for k in ("type", "title", "el", "a", "b", "text", "side", "edge"))


def text_issues(path, genre: str) -> list:
    out = []
    for i, kind, note, title in deck_text.find(path, genre):
        out.append({"slide": i + 1, "type": kind, "level": "question", "note": note, "key": f"{kind}|{note if kind != 'words' else title}"})
    return out


def browse(paths: list) -> dict:
    """Снять аудит, шаги, полный экран и опись. paths: [(файл, нужен ли аудит)]."""
    from playwright.sync_api import sync_playwright
    js = (HERE / "audit-browser.js").read_text(encoding="utf-8")
    out = {}
    p = sync_playwright().start()
    b = p.chromium.launch()
    for path, full in paths:
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        pg.set_default_timeout(20000)
        try:
            pg.goto(pathlib.Path(path).resolve().as_uri(), wait_until="domcontentloaded")
            pg.wait_for_function("document.fonts.status === 'loaded'", timeout=4000)
        except Exception as e:  # noqa: BLE001 — шрифт из сети может не прийти, меряем с запасным
            if "font" not in str(e) and "Timeout" not in str(e):
                raise
        pg.wait_for_timeout(300)
        r = {"inventory": pg.evaluate(deck_diff.INVENTORY)}
        audit = pg.evaluate(js)
        r["audit"] = json.loads(audit) if isinstance(audit, str) else audit
        if r["audit"].get("slides"):
            r["walk"] = pg.evaluate("() => window.__deckWalk()")
            if full:
                pg.set_viewport_size({"width": 1280, "height": 800})
                pg.wait_for_timeout(500)
                r["edges"] = pg.evaluate("() => window.__deckEdges()")
        out[path] = r
        pg.close()
    b.close()
    # p.stop() ждёт до 20 с: гасим свой же процесс-драйвер, браузер уже закрыт
    subprocess.run(["pkill", "-9", "-P", str(os.getpid())], check=False)  # только дети этого процесса
    return out


def assemble(path, r: dict, genre: str) -> dict:
    titles = [s["title"] for s in (r["inventory"] or {"slides": []})["slides"]]
    issues = []

    def add(i, x, step=None):
        note = " · ".join(str(x[k]) for k in ("a", "b", "el", "text", "side", "px", "gap", "free", "ratio", "size", "edge", "width") if x.get(k) not in (None, "", []))
        x = {**x, "title": titles[i] if i < len(titles) else ""}
        issues.append({"slide": i + 1, "type": x["type"], "level": "error" if x["type"] in ERRORS else "question",
                       "note": (f"на шаге {step}: " if step else "") + note[:170], "key": key_of(i, x)})

    for s in r["audit"].get("bad", []):
        for x in s["issues"]:
            add(s["i"], x)
    for x in r.get("walk", {}).get("bad", []):
        add(x["i"], x, x["step"] or 1)
    for x in r.get("edges", []):
        add(x["i"], x)
    issues += text_issues(path, genre)
    return {"path": str(path), "hash": digest(path), "slides": r["audit"].get("slides", 0), "issues": issues,
            "inventory": r["inventory"], "steps": r.get("walk", {}).get("steps", {}), "genre": genre, "walked": r.get("walk", {}).get("complete"), "unmarked": r.get("walk", {}).get("unmarked"),
            "favicon": r["audit"].get("favicon"), "fkey": r["audit"].get("fkey")}


def check(path, prev=None, genre=None) -> dict:
    """Полная проверка. prev — файл прошлой версии; без него берётся последняя показанная."""
    state = load_state(path)
    genre = genre or state.get("genre", "talk")
    got = browse([(path, True)] + ([(prev, False)] if prev else []))
    res = assemble(path, got[path], genre)
    res["lost"], res["against"] = [], None
    if prev and got[prev]["inventory"]:
        res["against"] = str(prev)
        old, steps = got[prev]["inventory"], got[prev].get("walk", {}).get("steps", {})
    else:
        old, steps = state.get("inventory"), state.get("steps", {})
        if old:
            res["against"] = "показанная " + time.strftime("%d.%m %H:%M", time.localtime(state["at"]))
    if old and res["inventory"]:
        res["lost"] = deck_diff.compare(old, res["inventory"], steps, res["steps"])
    known = set(state.get("issues", []))
    for x in res["issues"]:
        x["new"] = x["key"] not in known
    return res


def report(res: dict, only_new=False, limit=12) -> str:
    """Короткий отчёт: одинаковые замечания одной строкой с номерами слайдов."""
    out = []
    for level, head in (("error", "ОШИБКА"), ("question", "ВОПРОС")):
        rows = [x for x in res["issues"] if x["level"] == level and (x.get("new") or not only_new)]
        if not rows:
            continue
        by = {}
        for x in rows:
            by.setdefault(x["type"], []).append(x)
        out.append(f"{head} — {len(rows)}")
        for t, xs in sorted(by.items(), key=lambda kv: -len(kv[1])):
            out.append(f"  {HUMAN.get(t, t)} [{t}] — {len(xs)}")
            shown = xs[:limit if len(by) < 4 else 4]
            out += [f"    слайд {x['slide']}: {x['note']}" for x in shown]
            if len(xs) > len(shown):
                rest = list(dict.fromkeys(x["slide"] for x in xs[len(shown):]))
                out.append(f"    ещё {len(xs) - len(shown)} на слайдах {', '.join(map(str, rest[:20]))}")
    if res["lost"]:
        out.append(f"ПРОПАЛО против версии «{res['against']}» — {len(res['lost'])}")
        out.append(deck_diff.render(res["lost"], 30))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck"); ap.add_argument("--prev"); ap.add_argument("--genre", choices=list(deck_text.LIMITS), help="по умолчанию как в прошлый раз, иначе talk")
    ap.add_argument("--accept", action="store_true"); ap.add_argument("--json", action="store_true")
    ap.add_argument("--new", action="store_true", help="только то, чего не было в показанной версии")
    ap.add_argument("--only", choices=["diff"]); ap.add_argument("--inventory", action="store_true", help="в --json добавить опись слайдов")
    a = ap.parse_args(argv)
    code = 2
    try:
        import playwright  # noqa: F401
    except ImportError:
        reexec(sys.argv[1:] if argv is None else argv)
        print("ВЁРСТКА НЕ ПРОВЕРЕНА: нет playwright (pip install playwright && playwright install chromium).\n"
              "Замерить руками: scripts/audit-browser.js по references/process.md. Ниже только текст.")
        for x in text_issues(a.deck, a.genre or "talk"):
            print(f"  слайд {x['slide']}: {HUMAN.get(x['type'], x['type'])} — {x['note']}")
        sys.exit(2)
    try:
        res = check(a.deck, a.prev, a.genre)
        if a.accept:
            accept(a.deck, res)
        if a.json:
            print(json.dumps({k: v for k, v in res.items() if k != "inventory" or a.inventory}, ensure_ascii=False, indent=1))
        else:
            print(f"{pathlib.Path(a.deck).name}: слайдов {res['slides']}, шагов показа {sum(res['steps'].values())}, сверено с: {res['against'] or 'не с чем, первая версия'}")
            if not res["slides"]:
                print("Не по шаблону (#deck > .slide): вёрстку и пропажи смотреть глазами.")
            if res["unmarked"]:
                print("Есть шаги без разметки data-step: промежуточные кадры не проверены, смотреть глазами.")
            if res["slides"] and res["walked"] is False:
                print("Показ не пройден до конца за отведённое время: последние слайды по шагам не проверены.")
            if res["favicon"] != True and res["slides"]:  # noqa: E712 — бывает строка 'template'
                print("Фавиконка: " + ("осталась из шаблона, заменить" if res["favicon"] == "template" else "нет своей SVG"))
            print((deck_diff.render(res["lost"], 80) or "Ничего не пропало.") if a.only == "diff" else (report(res, a.new) or ("Замечаний нет." if res["slides"] else "Замечаний к тексту нет.")))
        bad = res["lost"] if a.only == "diff" else [x for x in res["issues"] if x.get("new") or not a.new] or res["lost"]
        code = 2 if not res["slides"] else 1 if bad else 0
    except Exception as e:  # noqa: BLE001
        print(f"ПРОВЕРКА НЕ ПРОШЛА: {type(e).__name__}: {str(e)[:300]}")
    sys.stdout.flush(); sys.stderr.flush()
    os._exit(code)


if __name__ == "__main__":
    main()
