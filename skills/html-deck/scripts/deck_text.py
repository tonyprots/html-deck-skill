#!/usr/bin/env python3
"""Текстовая выгрузка HTML-деки: по одной секции на блок, для вычитки
humanizer-ru / editorial и для заметок докладчика. С `--lint` — проверки
текста, которые раньше делались глазами и пропускались.

    python3 deck_text.py index.html                  # в stdout
    python3 deck_text.py index.html out.txt          # в файл
    python3 deck_text.py index.html --lint           # проверки, доклад
    python3 deck_text.py index.html --lint --genre analytic

Что ловит `--lint` (код выхода 1, если есть флаги):
- `words`  — слов на контентном слайде больше порога жанра. Порог выведен из
  принятых дек: доклады — медиана ~70, p90 ~105;
  аналитика для руководства — медиана ~115, p90 ~165. Флаг —
  повод резать или делить слайд, а не приговор.
- `swing`  — качели «не X, а Y» и «X, а не Y» (правило в repeat-offenders,
  возвращалось на каждой деке, последний раз «цель, а не задача»).
- `latin`  — латиница на слайде: каждое слово — кандидат в «термин без
  расшифровки». Для доклада перед залом без технического фона проверить
  каждое: объяснено на этом или раньше — оставить, нет — убрать или
  перевести. Печатается списком, флагом не считается.
- `service` — похоже на служебное: источник, методика, оговорка о данных,
  рабочая пометка. Такое автор снимает с каждой деки; место ему в чате или
  в `drafts/`. Список на просмотр: «проверить» бывает и по делу.
"""
import html
import re
import sys

LIMITS = {"talk": 90, "analytic": 150}
WORD = re.compile(r"[\wЁё]+(?:[-’'][\wЁё]+)*", re.U)
SWING = [
    re.compile(r"(?<![\wЁё])[Нн]е\s+(?!только\b|всегда\b|сразу\b|просто\b|важно\b)[^,.;:!?\n«»]{1,40}?,\s+а\s+(?!не\b|также\b|потом\b)", re.U),
    re.compile(r"[\wЁё»]+,\s+а\s+не\s+(?!только\b)[\wЁё]+", re.U),
]
SERVICE = re.compile("|".join([
    r"(?m:^)\s*[*¹²³†]\s*\S", r"\bисточник[аи]?\s*:", r"\bсноск[аи]\b", r"\bпояснени[ея]\b", r"\bметодик[аи]\b", r"\bпогрешност",
    r"\b(?:наш[аи]?|мо[йя])\s+(?:расч[её]т|оценк[аи]|подсч[её]т)", r"\bоценк[аи]\s+команды", r"\bпо\s+(?:оценке\s+команды|модели|финмодели|СПАРК\w*|справке)\b",
    r"\b(?:данных|расч[её]та|оценки|итогов)\s+(?:пока\s+)?(?:нет|мало|недостаточно|не\s+хватает)\b", r"\bнет\s+данных\b", r"\bнд\b",
    r"\bне\s+(?:раскрыва\w+|публику\w+|опубликова\w+|сообщал\w+|найден[оаы]?|нашл[иа]|подтвержд[её]н\w*|проверял\w*|оценивал\w*|показала\s+сама)\b", r"\bпроверки\s+нет\b",
    r"\bуточня(?:ем|ется)\b", r"\bжд[её]м\s+(?:ответ|подтвержд|данны)", r"(?m:^)\s*(?:проверить|уточнить|дописать|todo|tbd)\b",
    r"\bкак\s+(?:считали|собрали|собирали|читать\s+цифры)\b", r"\bчто\s+не\s+считаем\b", r"\bв\s+сумму\s+не\s+вход", r"\bв\s+одном\s+масштабе\b",
    r"\bпо\s+состоянию\s+на\b", r"\bсрез\s+на\b", r"\bпоказано\s+\d+\s+\w+\s+из\s+\d+", r"\bне\s+факт\s+из\s+источник",
]), re.I | re.U)
LATIN = re.compile(r"(?<![\w/.@-])[A-Za-z][A-Za-z0-9+#.-]*[A-Za-z0-9+#]|(?<![\w/.@-])[A-Za-z](?![\w])")


def sections(src: str):
    return re.findall(r'<section\b[^>]*?\bclass="slide([^"]*)"[^>]*>(.*?)</section>', src, flags=re.S)


def clean(fragment: str) -> str:
    fragment = re.sub(r"<style.*?</style>", "", fragment, flags=re.S)
    fragment = re.sub(r"<(br|/p|/h\d|/li|/tr|/div)\s*/?>", "\n", fragment)
    fragment = re.sub(r"<[^>]+>", " ", fragment)
    lines = [re.sub(r"[ \t]+", " ", html.unescape(l)).strip() for l in fragment.split("\n")]
    # инлайновые теги (<b>, <small>) дают лишний пробел перед знаком препинания
    lines = [re.sub(r" ([,.:;!?%)»])", r"\1", l) for l in lines]
    return "\n".join(l for l in lines if l)


def kind_of(cls: str) -> str:
    return "divider" if "divider" in cls else "cover" if "cover" in cls else "bento" if "bento" in cls else "slide"


def dump(path: str) -> str:
    src = open(path, encoding="utf-8").read()
    out = []
    for i, (cls, body) in enumerate(sections(src)):
        out.append(f"===== {i:02d} [{kind_of(cls)}] =====\n{clean(body)}\n")
    return "\n".join(out)


def service(text: str):
    """Строки, похожие на служебные: (найденное, строка)."""
    for line in text.replace("\xa0", " ").replace("\u2060", "").split("\n"):
        m = SERVICE.search(line)
        if m:
            line = line.strip()
            a = max(0, line.find(m.group().strip()) - 40)
            yield m.group().strip(), ("…" if a else "") + line[a:a + 110]


def find(path: str, genre: str = "talk"):
    """Замечания к тексту деки: (индекс слайда с нуля, вид, пояснение, первая строка слайда)."""
    for i, (cls, body) in enumerate(sections(open(path, encoding="utf-8").read())):
        text = clean(body)
        flat = re.sub(r"\s+", " ", text.replace("\xa0", " "))
        n, top = len(WORD.findall(flat)), text.split("\n")[0][:80]
        if kind_of(cls) == "slide" and n > LIMITS[genre]:
            yield i, "words", f"{n} слов при пороге {LIMITS[genre]}", top
        for rx in SWING:
            for m in rx.finditer(flat):
                yield i, "swing", f"…{flat[max(0, m.start() - 12):m.end() + 20]}…", top
        for hit, line in service(text):
            yield i, "service", line, top


def lint(path: str, genre: str) -> int:
    src = open(path, encoding="utf-8").read()
    limit, flags, latin_all = LIMITS[genre], 0, {}
    print(f"{'#':>3}  {'вид':<8}{'слов':>5}  заголовок")
    for i, (cls, body) in enumerate(sections(src)):
        text, kind = clean(body), kind_of(cls)
        flat = re.sub(r"\s+", " ", text.replace("\xa0", " "))
        n = len(WORD.findall(flat))
        title = (text.split("\n") or [""])[0][:60]
        over = kind == "slide" and n > limit
        print(f"{i:>3}  {kind:<8}{n:>5}{'  ⚠' if over else '   '} {title}")
        if over:
            flags += 1
            print(f"       words: {n} > {limit} — резать или делить")
        for rx in SWING:
            for m in rx.finditer(flat):
                flags += 1
                print(f"       swing: …{flat[max(0, m.start() - 12):m.end() + 20]}…")
        for hit, line in service(text):
            flags += 1
            print(f"       service: {line}")
        for w in LATIN.findall(flat):
            if len(w) > 1:
                latin_all.setdefault(w, i)
    if latin_all:
        print("\nЛатиница, слово(первый слайд) — каждое объяснено залу или убрать:")
        print("  " + ", ".join(f"{w}({i})" for w, i in latin_all.items()))
    print(f"\nФлагов: {flags} (порог слов {limit}, жанр {genre})")
    return 1 if flags else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if "--lint" in args:
        genre = args[args.index("--genre") + 1] if "--genre" in args else "talk"
        if genre not in LIMITS:
            sys.exit(f"--genre: {', '.join(LIMITS)}")
        sys.exit(lint(args[0], genre))
    text = dump(args[0])
    if len(args) > 1:
        open(args[1], "w", encoding="utf-8").write(text)
        print(f"{args[1]}: {text.count('=====') // 2} блоков")
    else:
        print(text)
