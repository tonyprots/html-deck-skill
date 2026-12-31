#!/usr/bin/env python3
"""Вышла ли новая версия скилла и какой командой её поставить.

    python3 scripts/update_check.py          # строка, если есть новее; иначе ничего
    python3 scripts/update_check.py --json
    python3 scripts/update_check.py --now    # спросить GitHub сейчас, не дожидаясь недели

Сам скрипт ничего не обновляет: печатает команду, а выполняет её агент после согласия пользователя.
GitHub спрашивается не чаще раза в неделю, с коротким таймаутом: уходит только запрос номера последнего
релиза, без сведений о деках. Ответ лежит в ~/.cache/<скилл>/update-check.json. Нет сети — молчит,
код выхода всегда 0. HTML_DECK_NO_UPDATE_CHECK=1 выключает проверку.

Файл переносимый: для другого скилла поменять NAME и REPO и положить рядом с SKILL.md файл VERSION.
Без VERSION это рабочий исходник, а не установка, и проверка не идёт. Только стандартная библиотека.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import sys
import time
import urllib.request
from pathlib import Path

NAME = "html-deck"
REPO = "tonyprots/html-deck-skill"

SKILL_DIR = Path(__file__).resolve().parents[1]
WEEK = 7 * 24 * 3600
OFF = NAME.upper().replace("-", "_") + "_NO_UPDATE_CHECK"


def state_path() -> Path:
    return Path.home() / ".cache" / NAME / "update-check.json"


def parse(text) -> tuple[int, ...] | None:
    """Номер версии; всё, что на него не похоже, отбрасывается и до агента не доходит."""
    m = re.fullmatch(r"v?(\d+(?:\.\d+){1,3})", str(text or "").strip())
    return tuple(int(x) for x in m.group(1).split(".")) if m else None


def installed(skill: Path = SKILL_DIR) -> str | None:
    try:
        text = (skill / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return text if parse(text) else None


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def fetch() -> str:
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/latest",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": NAME})
    with urllib.request.urlopen(req, timeout=3) as r:  # noqa: S310 — адрес постоянный
        return json.load(r).get("tag_name")


def how(skill: Path = SKILL_DIR, home: Path | None = None) -> str | None:
    """Команда обновления под то, как скилл поставлен; None — способ не распознан."""
    home = (home or Path.home()).resolve()
    parts = skill.parts
    # плагин Claude Code: …/plugins/cache/<маркетплейс>/<плагин>/<версия>/skills/<скилл>
    for i in range(len(parts) - 4):
        if parts[i:i + 2] == ("plugins", "cache"):
            return f"claude plugin update {shlex.quote(parts[i + 3] + '@' + parts[i + 2])}"
    # клон репозитория: <клон>/skills/<скилл>
    clone = skill.parents[1]
    if (clone / ".git").exists() and read_json(clone / ".claude-plugin" / "plugin.json").get("name") == NAME:
        return f"git -C {shlex.quote(str(clone))} pull --ff-only"
    # skills CLI: у проекта свой skills-lock.json, у глобальной установки — в ~/.agents
    for d in skill.parents:
        if d != home and NAME in (read_json(d / "skills-lock.json").get("skills") or {}):
            return f"cd {shlex.quote(str(d))} && npx skills update {NAME} -p -y"
    if home in skill.parents and NAME in (read_json(home / ".agents" / ".skill-lock.json").get("skills") or {}):
        return f"npx skills update {NAME} -g -y"
    return None


def check(path: Path | None = None, *, ask=fetch, now: float | None = None, force: bool = False, skill: Path = SKILL_DIR) -> dict | None:
    have = installed(skill)
    if not have or os.environ.get(OFF, "") not in ("", "0"):
        return None
    path, now = path or state_path(), time.time() if now is None else now
    state = read_json(path)
    asked = state.get("checked_at")
    if force or not isinstance(asked, (int, float)) or not 0 <= now - asked < WEEK:
        try:
            tag = ask()
        except Exception:  # noqa: BLE001 — нет сети, лимит, GitHub лежит: дека важнее
            tag = None
        state = {"checked_at": now, "latest": tag if parse(tag) else state.get("latest")}
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(state), encoding="utf-8")
        except OSError:
            pass
    new = parse(state.get("latest"))
    if not new or new <= parse(have):
        return None
    return {"skill": NAME, "installed": have, "latest": ".".join(map(str, new)), "how": how(skill),
            "notes": f"https://github.com/{REPO}/releases"}


def main(argv: list[str]) -> int:
    new = check(force="--now" in argv)
    if "--json" in argv:
        print(json.dumps(new or {}, ensure_ascii=False))
    elif new:
        step = f"Обновить: {new['how']}" if new["how"] else f"Обновить тем же способом, каким ставили: https://github.com/{REPO}"
        print(f"Вышла {NAME} {new['latest']}, установлена {new['installed']}. {step}\nЧто нового: {new['notes']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
