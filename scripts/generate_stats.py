#!/usr/bin/env python3
"""풀이 폴더(README의 티어·분류·제출 일자)를 읽어 README용 통계 SVG를 생성한다.

- 표준 라이브러리만 사용 (matplotlib 등 불필요)
- 모든 SVG는 라이트/다크 배경 모두에서 읽히는 중간 톤 색 + 반투명 선을 사용
- 시계열 차트(진행 그래프, 활동 히트맵)는 최근 12개월 롤링 윈도우로 고정되어 축이 무한히 늘어나지 않는다
"""

import json
import math
import re
import subprocess
import os
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

HANDLE = "sernn"
REPO_ROOT = Path(__file__).parent.parent
ASSETS_DIR = REPO_ROOT / "assets"
DATA_FILE = REPO_ROOT / "data" / "problems.json"
SOLUTION_ROOTS = {
    "Baekjoon": REPO_ROOT / "백준",
    "Programmers": REPO_ROOT / "프로그래머스",
}
WINDOW_DAYS = 365          # 시계열 차트가 보여 주는 최대 기간
TODAY = datetime.now(ZoneInfo("Asia/Seoul")).date()

EXT_TO_LANG = {
    "cs": "C#", "py": "Python", "c": "C", "cpp": "C++", "cc": "C++", "java": "Java",
    "js": "JavaScript", "kt": "Kotlin", "rb": "Ruby", "swift": "Swift", "go": "Go",
    "rs": "Rust", "ts": "TypeScript", "scala": "Scala", "php": "PHP", "hs": "Haskell",
    "lua": "Lua", "pl": "Perl", "r": "R", "sh": "Bash",
}
LANG_COLOR = {
    "C#": "#9B4F96", "Python": "#3572A5", "C": "#7C8798", "C++": "#F34B7D",
    "Java": "#B07219", "JavaScript": "#F1E05A", "Kotlin": "#A97BFF", "Ruby": "#CC342D",
    "Swift": "#F05138", "Go": "#00ADD8", "Rust": "#DEA584", "TypeScript": "#3178C6",
    "Scala": "#C22D40", "PHP": "#4F5D95", "Haskell": "#5E5086", "Lua": "#3B6FD4",
    "Perl": "#0298C3", "R": "#198CE7", "Bash": "#89E051", "Other": "#8A8A8A",
}
PLATFORM_COLOR = {"Baekjoon": "#0076C0", "Programmers": "#00A98F"}

# solved.ac 티어 순서 (낮음 → 높음) 와 색
METALS = ["Bronze", "Silver", "Gold", "Platinum", "Diamond", "Ruby"]
METAL_COLOR = {
    "Bronze": "#AD5600", "Silver": "#7C8CA0", "Gold": "#EC9A00",
    "Platinum": "#27E2A4", "Diamond": "#00B4FC", "Ruby": "#FF0062", "Unrated": "#8A94A6",
}
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5}

# 라이트/다크 공통 팔레트 (대비 ~4:1)
C_TEXT = "#6B7888"
C_MUTED = "#7C8898"
C_ACCENT = "#6366F1"
C_LINE = "#8B95A5"   # 항상 stroke-opacity / fill-opacity 와 함께 사용
FONT = "ui-monospace, SFMono-Regular, 'JetBrains Mono', Menlo, Consolas, monospace"

W = 760  # 모든 이미지의 공통 폭 (README 본문 폭에 가깝게 → 축소 없이 크게 보임)


# ───────────────────────────── 데이터 수집 ─────────────────────────────

DATE_RE = re.compile(r"(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일")


def solution_files(root: Path) -> list[Path]:
    if not root.exists():
        return []
    return sorted(
        p for p in root.rglob("*")
        if p.is_file() and p.suffix.lstrip(".").lower() in EXT_TO_LANG
    )


def git_first_added_dates() -> dict[str, date]:
    """README 에 제출 일자가 없을 때를 대비한 보조값: 파일이 처음 커밋된 날짜(KST)."""
    env = {**os.environ, "TZ": "Asia/Seoul"}
    try:
        out = subprocess.run(
            ["git", "-c", "core.quotepath=false", "log", "--diff-filter=A", "--name-only",
             "--format=@@%ad", "--date=format-local:%Y-%m-%d"],
            cwd=REPO_ROOT, env=env, capture_output=True, text=True, check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    first: dict[str, date] = {}
    current = None
    for ln in out.splitlines():
        if ln.startswith("@@"):
            current = date.fromisoformat(ln[2:])
        elif ln and current and (ln not in first or current < first[ln]):
            first[ln] = current
    return first


def section(text_: str, title: str) -> str:
    m = re.search(rf"^###\s*{title}\s*\n+(.*?)(?=\n###|\Z)", text_, re.S | re.M)
    return m.group(1).strip() if m else ""


def parse_tier(platform: str, text_: str) -> str:
    m = re.match(r"#\s*\[([^\]]+)\]", text_)
    label = m.group(1).strip() if m else ""
    if platform == "Programmers":
        lv = re.search(r"level\s*(\d+)", label, re.I)
        return f"Lv.{lv.group(1)}" if lv else "Unrated"
    return label if label.split(" ")[0] in METALS else "Unrated"


def collect_problems() -> list[dict]:
    added = git_first_added_dates()
    problems = []
    for platform, root in SOLUTION_ROOTS.items():
        by_dir: dict[Path, list[Path]] = {}
        for f in solution_files(root):
            by_dir.setdefault(f.parent, []).append(f)

        for directory, files in sorted(by_dir.items()):
            readme = directory / "README.md"
            body = readme.read_text(encoding="utf-8", errors="ignore") if readme.exists() else ""

            m = DATE_RE.search(section(body, "제출 일자"))
            if m:
                solved_on = date(int(m[1]), int(m[2]), int(m[3]))
            else:
                rels = [added.get(f.relative_to(REPO_ROOT).as_posix()) for f in files]
                solved_on = min((d for d in rels if d), default=TODAY)

            tags = [t.strip() for t in section(body, "분류").split(",") if t.strip()] \
                if platform == "Baekjoon" else []
            langs = sorted({EXT_TO_LANG[f.suffix.lstrip(".").lower()] for f in files})

            problems.append({
                "platform": platform,
                "path": directory.relative_to(REPO_ROOT).as_posix(),
                "tier": parse_tier(platform, body),
                "tags": tags,
                "date": solved_on.isoformat(),
                "languages": langs,
                "files": len(files),
            })
    problems.sort(key=lambda p: (p["date"], p["path"]))
    return problems


def tier_rank(tier: str) -> int:
    """Baekjoon 티어를 비교 가능한 정수로 (Bronze V=0 … Ruby I=29). 파싱 실패는 -1."""
    parts = tier.split(" ")
    if len(parts) == 2 and parts[0] in METALS and parts[1] in ROMAN:
        return METALS.index(parts[0]) * 5 + (5 - ROMAN[parts[1]])
    return -1


def rank_to_tier(rank: int) -> str:
    return f"{METALS[rank // 5]} {['V', 'IV', 'III', 'II', 'I'][rank % 5]}"


def compute_streaks(days: set[date]) -> tuple[int, int]:
    best = run = 0
    prev = None
    for d in sorted(days):
        run = run + 1 if prev and d - prev == timedelta(days=1) else 1
        best = max(best, run)
        prev = d
    cur = 0
    d = TODAY if TODAY in days else TODAY - timedelta(days=1)
    while d in days:
        cur += 1
        d -= timedelta(days=1)
    return cur, best


def compute_stats(problems: list[dict]) -> dict:
    platforms = Counter(p["platform"] for p in problems)
    langs: Counter = Counter()
    for p in problems:
        for lang in p["languages"]:
            langs[lang] += 1
    days = {date.fromisoformat(p["date"]) for p in problems}
    cur, best = compute_streaks(days)

    boj_ranks = [tier_rank(p["tier"]) for p in problems if p["platform"] == "Baekjoon"]
    boj_top = rank_to_tier(max(boj_ranks)) if boj_ranks and max(boj_ranks) >= 0 else None
    pgs_levels = [int(p["tier"][3:]) for p in problems
                  if p["platform"] == "Programmers" and p["tier"].startswith("Lv.")]
    pgs_top = f"Lv.{max(pgs_levels)}" if pgs_levels else None

    tags = Counter(t for p in problems for t in p["tags"])
    first = min(days) if days else TODAY

    return {
        "solved": len(problems),
        "platforms": dict(platforms),
        "languages": dict(langs),
        "active_days": len(days),
        "streak": cur,
        "best_streak": best,
        "since": first,
        "boj_top": boj_top,
        "pgs_top": pgs_top,
        "tags": tags.most_common(),
        "boj_tiers": Counter(p["tier"] for p in problems if p["platform"] == "Baekjoon"),
        "pgs_levels": Counter(p["tier"] for p in problems if p["platform"] == "Programmers"),
        "day_counts": Counter(date.fromisoformat(p["date"]) for p in problems),
    }


# ───────────────────────────── SVG 도우미 ─────────────────────────────

def est_width(s: str, size: float) -> float:
    return sum(size * (1.0 if ord(c) > 0x2E80 else 0.6) for c in s)


def svg_doc(height: int, body: str, label: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" '
        f'viewBox="0 0 {W} {height}" role="img" aria-label="{escape(label)}">\n'
        f'<style>text{{font-family:{FONT}}}</style>\n{body}</svg>\n'
    )


def text(x, y, s, size=12, fill=C_TEXT, weight="normal", anchor="start", extra="") -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
            f'font-weight="{weight}" text-anchor="{anchor}" {extra}>{escape(str(s))}</text>\n')


def line(x1, y1, x2, y2, opacity=0.5, width=1, dash="") -> str:
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{C_LINE}" stroke-opacity="{opacity}" stroke-width="{width}"{d}/>\n')


def rect(x, y, w, h, fill, rx=2, opacity=1.0) -> str:
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 0):.1f}" height="{h:.1f}" '
            f'rx="{rx}" fill="{fill}" fill-opacity="{opacity}"/>\n')


def save(name: str, content: str):
    ASSETS_DIR.mkdir(exist_ok=True)
    (ASSETS_DIR / name).write_text(content, encoding="utf-8")
    print(f"  - {name}")


def nice_ticks(vmax: float, target: int = 5) -> list[int]:
    vmax = max(vmax, 1)
    raw = vmax / target
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    step = max(1, int(round(step)))
    top = int(math.ceil(vmax / step) * step)
    return list(range(0, top + 1, step))


def lang_color(name: str) -> str:
    return LANG_COLOR.get(name, LANG_COLOR["Other"])


# ───────────────────────────── 1. 프로필 카드 ─────────────────────────────

def generate_profile_card(stats: dict):
    languages = sorted(stats["languages"].items(), key=lambda kv: -kv[1])
    total_lang = sum(c for _, c in languages) or 1
    x0, x1 = 30, W - 30
    out = [text(x0, 40, HANDLE, 30, C_TEXT, "bold"),
           text(x1, 38, "Problem Solved", 14, C_ACCENT, "bold", "end"),
           line(x0, 62, x1, 62, 0.35)]

    top_tier = " · ".join(t for t in (stats["boj_top"], stats["pgs_top"]) if t) or "-"
    top_tags = " · ".join(t for t, _ in stats["tags"][:3]) or "-"
    tiles = [
        ("Total", str(stats["solved"]), C_ACCENT, 30),
        ("Baekjoon", str(stats["platforms"].get("Baekjoon", 0)), PLATFORM_COLOR["Baekjoon"], 30),
        ("Programmers", str(stats["platforms"].get("Programmers", 0)), PLATFORM_COLOR["Programmers"], 30),
        ("Streak", f'{stats["streak"]}d  (best {stats["best_streak"]}d)', C_TEXT, 20),
        ("Highest tier", top_tier, C_TEXT, 20),
        ("Top tags", top_tags, C_TEXT, 20),
    ]
    col_w = (x1 - x0) / 3
    for i, (label, value, color, size) in enumerate(tiles):
        col, row = i % 3, i // 3
        tx = x0 + col * col_w + (18 if col else 0)
        ty = 92 + row * 78
        out.append(text(tx, ty, label, 13, C_MUTED))
        fit = (col_w - 28) / max(est_width(value, 1), 1)
        out.append(text(tx, ty + 34, value, min(size, fit), color, "bold"))
        if col:
            out.append(line(x0 + col * col_w, ty - 14, x0 + col * col_w, ty + 44, 0.3))
    out.append(line(x0, 232, x1, 232, 0.2))

    # 언어 막대 + 범례
    by = 272
    out.append(text(x0, by - 10, "Languages", 13, C_MUTED))
    out.append(f'<clipPath id="lb"><rect x="{x0}" y="{by}" width="{x1 - x0}" height="14" rx="7"/></clipPath>\n')
    out.append(f'<rect x="{x0}" y="{by}" width="{x1 - x0}" height="14" rx="7" fill="{C_LINE}" fill-opacity=".2"/>\n')
    out.append('<g clip-path="url(#lb)">\n')
    bx = float(x0)
    for name, count in languages:
        bw = count / total_lang * (x1 - x0)
        out.append(rect(bx, by, bw, 14, lang_color(name), rx=0))
        bx += bw
    out.append('</g>\n')
    lx, ly = float(x0), by + 36
    for name, count in languages:
        label = f"{name} {count / total_lang * 100:.1f}%"
        wlab = est_width(label, 13) + 26
        if lx + wlab > x1 + 1:
            lx, ly = float(x0), ly + 22
        out.append(f'<circle cx="{lx + 5:.1f}" cy="{ly - 4:.1f}" r="5" fill="{lang_color(name)}"/>\n')
        out.append(text(lx + 15, ly, label, 13, C_TEXT))
        lx += wlab + 10
    h = int(ly + 24)

    save("profile_card.svg", svg_doc(h, "".join(out), f"{HANDLE} problem solving summary"))


# ───────────────────────────── 2. 진행 그래프 ─────────────────────────────

def generate_progress_graph(problems: list[dict]):
    h = 330
    ml, mr, mt, mb = 48, 22, 60, 44
    pw, ph = W - ml - mr, h - mt - mb

    dates = [date.fromisoformat(p["date"]) for p in problems]
    first = min(dates) if dates else TODAY
    start = max(first - timedelta(days=7), TODAY - timedelta(days=WINDOW_DAYS - 1))
    start = min(start, TODAY - timedelta(days=59))   # 최소 60일 폭
    n = (TODAY - start).days + 1

    per_day = {pl: Counter() for pl in SOLUTION_ROOTS}
    base = {pl: 0 for pl in SOLUTION_ROOTS}
    for p in problems:
        d = date.fromisoformat(p["date"])
        if d < start:
            base[p["platform"]] += 1        # 윈도우 이전 누적분은 기준선으로 이어 붙인다
        else:
            per_day[p["platform"]][d] += 1

    cum = {pl: [] for pl in SOLUTION_ROOTS}
    run = dict(base)
    for i in range(n):
        d = start + timedelta(days=i)
        for pl in SOLUTION_ROOTS:
            run[pl] += per_day[pl][d]
            cum[pl].append(run[pl])
    # 풀이 수가 적은 플랫폼이 아래에 오도록 쌓는다
    lower, upper = sorted(SOLUTION_ROOTS, key=lambda pl: cum[pl][-1])
    low, up = cum[lower], cum[upper]
    tot = [a + b for a, b in zip(low, up)]

    ticks = nice_ticks(max(tot[-1], 1) * 1.05)
    ymax = ticks[-1]

    def X(i): return ml + i / max(n - 1, 1) * pw
    def Y(v): return mt + ph - v / ymax * ph

    out = [text(30, 28, "Overall Progress", 17, C_ACCENT, "bold"),
           text(30 + 185, 28, f"last {n} days" if n < WINDOW_DAYS else "last 12 months", 12, C_MUTED)]

    lx = W - mr
    for pl in reversed(list(SOLUTION_ROOTS)):
        out.append(text(lx, 28, pl, 13, C_TEXT, anchor="end"))
        lx -= est_width(pl, 13) + 6
        out.append(rect(lx - 10, 19, 10, 10, PLATFORM_COLOR[pl], rx=2))
        lx -= 24

    for t in ticks:
        out.append(line(ml, Y(t), ml + pw, Y(t), 0.25, dash="3 4"))
        out.append(text(ml - 8, Y(t) + 4, t, 12, C_MUTED, anchor="end"))

    # x 눈금: 짧은 기간은 주 단위, 긴 기간은 월 단위
    if n <= 75:
        marks = [(i, (start + timedelta(days=i)).strftime("%m/%d")) for i in range(0, n, 7)]
    else:
        marks = []
        for i in range(n):
            d = start + timedelta(days=i)
            if d.day == 1:
                label = d.strftime("'%y %b") if (d.month == 1 or not marks) else d.strftime("%b")
                marks.append((i, label))
    for i, label in marks:
        out.append(line(X(i), mt + ph, X(i), mt + ph + 4, 0.5))
        out.append(text(X(i), mt + ph + 19, label, 12, C_MUTED, anchor="middle"))
    out.append(line(ml, mt + ph, ml + pw, mt + ph, 0.5))

    def pts(vals):
        return [f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vals)]

    def area(top, bottom):
        return "M" + " L".join(pts(top) + pts(bottom)[::-1]) + " Z"

    zero = [0] * n
    out.append(f'<path d="{area(low, zero)}" fill="{PLATFORM_COLOR[lower]}" fill-opacity=".35"/>\n')
    out.append(f'<path d="{area(tot, low)}" fill="{PLATFORM_COLOR[upper]}" fill-opacity=".35"/>\n')
    out.append(f'<polyline points="{" ".join(pts(low))}" fill="none" stroke="{PLATFORM_COLOR[lower]}" '
               f'stroke-width="1.8" stroke-linejoin="round"/>\n')
    out.append(f'<polyline points="{" ".join(pts(tot))}" fill="none" stroke="{C_ACCENT}" '
               f'stroke-width="2" stroke-linejoin="round"/>\n')
    out.append(f'<circle cx="{X(n - 1):.1f}" cy="{Y(tot[-1]):.1f}" r="4" fill="{C_ACCENT}"/>\n')
    out.append(text(X(n - 1) - 8, Y(tot[-1]) - 8, tot[-1], 14, C_ACCENT, "bold", "end"))

    save("progress_graph.svg", svg_doc(h, "".join(out), "Overall progress, cumulative solved problems"))


# ───────────────────────────── 3. 활동 히트맵 ─────────────────────────────

def generate_heatmap(stats: dict):
    ml, mt = 42, 62
    step = (W - ml - 22) / 53
    cell = step - 2.6
    sunday_offset = (TODAY.weekday() + 1) % 7                # 일요일=0
    first_sunday = TODAY - timedelta(days=sunday_offset + 52 * 7)
    cols = 53
    h = int(mt + 7 * step + 40)

    counts = stats["day_counts"]
    in_year = sum(c for d, c in counts.items() if d >= first_sunday)
    out = [text(30, 28, "Activity", 17, C_ACCENT, "bold"),
           text(30 + 100, 28, f"{in_year} solved in the last year", 12, C_MUTED)]

    for r, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(text(ml - 8, mt + r * step + cell - 1, label, 11, C_MUTED, anchor="end"))

    last_month = None
    for c in range(cols):
        for r in range(7):
            d = first_sunday + timedelta(days=c * 7 + r)
            if d > TODAY:
                continue
            n = counts.get(d, 0)
            x, y = ml + c * step, mt + r * step
            if n == 0:
                out.append(rect(x, y, cell, cell, C_LINE, rx=2, opacity=0.18))
            else:
                op = (0.40, 0.65, 0.85, 1.0)[min(n, 4) - 1]
                out.append(rect(x, y, cell, cell, C_ACCENT, rx=2, opacity=op))
        week_start = first_sunday + timedelta(days=c * 7)
        next_month_soon = c == 0 and (week_start + timedelta(days=21)).month != week_start.month
        if week_start.month != last_month and c < cols - 2 and not next_month_soon:
            out.append(text(ml + c * step, mt - 10, week_start.strftime("%b"), 11, C_MUTED))
        last_month = week_start.month

    # 범례
    ly = mt + 7 * step + 26
    lx = W - 22
    out.append(text(lx, ly, "More", 11, C_MUTED, anchor="end"))
    lx -= est_width("More", 11) + 6
    for op in (1.0, 0.85, 0.65, 0.40, None):
        lx -= cell
        out.append(rect(lx, ly - 10, cell, cell, C_ACCENT if op else C_LINE, rx=2, opacity=op or 0.18))
        lx -= 3
    out.append(text(lx - 3, ly, "Less", 11, C_MUTED, anchor="end"))

    save("activity_heatmap.svg", svg_doc(h, "".join(out), "Daily activity heatmap, last 12 months"))


# ───────────────────────────── 4. 티어 · 분류 분포 ─────────────────────────────

def bar_panel(x, y, title, rows, width, bar_color_fn, label_w=84, row_h=27) -> tuple[str, float]:
    """rows: [(label, count)] → 가로 막대 패널. (svg, 사용한 높이) 반환."""
    out = [text(x, y, title, 14, C_TEXT, "bold")]
    top = y + 14
    vmax = max((c for _, c in rows), default=1) or 1
    max_bar = width - label_w - 34
    for i, (label, count) in enumerate(rows):
        ry = top + i * row_h
        out.append(text(x, ry + 14, label, 12, C_MUTED))
        out.append(rect(x + label_w, ry + 3, max_bar, 14, C_LINE, rx=3, opacity=0.12))
        if count:
            out.append(rect(x + label_w, ry + 3, max(count / vmax * max_bar, 4), 14, bar_color_fn(label), rx=3))
        out.append(text(x + label_w + max_bar + 8, ry + 14, count, 12, C_TEXT, "bold"))
    if not rows:
        out.append(text(x, top + 14, "no data yet", 11, C_MUTED))
    return "".join(out), 14 + max(len(rows), 1) * row_h


def generate_breakdown(stats: dict):
    # Baekjoon: Bronze V 부터 현재 최고 티어까지 빈 칸 포함해 표시
    boj = stats["boj_tiers"]
    ranks = [tier_rank(t) for t in boj if tier_rank(t) >= 0]
    boj_rows = []
    if ranks:
        for rk in range(0, max(ranks) + 1):
            t = rank_to_tier(rk)
            boj_rows.append((t, boj.get(t, 0)))
    if boj.get("Unrated"):
        boj_rows.append(("Unrated", boj["Unrated"]))

    pgs = stats["pgs_levels"]
    lv = [int(t[3:]) for t in pgs if t.startswith("Lv.")]
    pgs_rows = [(f"Lv.{i}", pgs.get(f"Lv.{i}", 0)) for i in range(0, max(lv) + 1)] if lv else []

    tag_rows = list(stats["tags"][:8])

    gap = 28
    avail = W - 60 - gap * 2
    widths = [avail * 0.31, avail * 0.25, avail * 0.44]
    xs = [30, 30 + widths[0] + gap, 30 + widths[0] + widths[1] + gap * 2]
    y0 = 52
    parts, heights = [], []
    for x, w, title, rows, fn, lw in (
        (xs[0], widths[0], "Baekjoon tiers", boj_rows,
         lambda l: METAL_COLOR.get(l.split(" ")[0], METAL_COLOR["Unrated"]), 86),
        (xs[1], widths[1], "Programmers levels", pgs_rows, lambda l: PLATFORM_COLOR["Programmers"], 40),
        (xs[2], widths[2], "Top tags", tag_rows, lambda l: C_ACCENT, 100),
    ):
        svg, used = bar_panel(x, y0, title, rows, w, fn, label_w=lw)
        parts.append(svg)
        heights.append(used)

    h = int(y0 + max(heights) + 14)
    body = text(30, 28, "Breakdown", 17, C_ACCENT, "bold") + "".join(parts)
    for x in xs[1:]:
        body += line(x - gap / 2, y0 - 14, x - gap / 2, h - 12, 0.3)
    save("breakdown.svg", svg_doc(h, body, "Tier, level and tag distribution"))


# ───────────────────────────── main ─────────────────────────────

def main():
    print("Collecting problems from README metadata...")
    problems = collect_problems()
    stats = compute_stats(problems)

    DATA_FILE.parent.mkdir(exist_ok=True)
    DATA_FILE.write_text(json.dumps(problems, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("Generating SVGs...")
    generate_profile_card(stats)
    generate_progress_graph(problems)
    generate_heatmap(stats)
    generate_breakdown(stats)

    print(f"\nDone - {HANDLE} · {stats['solved']} solved · streak {stats['streak']}d "
          f"(best {stats['best_streak']}d) · {stats['boj_top']} / {stats['pgs_top']}")


if __name__ == "__main__":
    main()
