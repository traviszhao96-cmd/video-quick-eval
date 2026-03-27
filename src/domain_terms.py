"""
命理领域术语热词与标准化规则
"""
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Iterable, List, Tuple


PROJECT_ROOT = Path(__file__).resolve().parent.parent
TERMS_FILE = PROJECT_ROOT / "prompts" / "metaphysics_terms.json"

DEFAULT_HOTWORDS = [
    "紫微斗数",
    "钦天门",
    "钦天四化",
    "文墨天机",
    "命盘",
    "排盘",
    "定盘",
    "论命",
    "宫位",
    "星曜",
    "命宫",
    "兄弟宫",
    "夫妻宫",
    "子女宫",
    "财帛宫",
    "疾厄宫",
    "迁移宫",
    "交友宫",
    "官禄宫",
    "田宅宫",
    "福德宫",
    "父母宫",
    "身宫",
    "来因宫",
    "生年四化",
    "化禄",
    "化权",
    "化科",
    "化忌",
    "飞化",
    "飞宫",
    "自化",
    "离心自化",
    "向心自化",
    "体用",
    "双象",
    "独象",
    "平方",
    "叠宫",
    "大限",
    "流年",
    "流月",
    "六亲",
    "生肖定位",
    "用神",
    "廉贞",
    "贪狼",
    "巨门",
    "天机",
    "太阴",
    "太阳",
    "文昌",
    "文曲",
    "左辅",
    "右弼",
    "天同",
    "天梁",
    "天府",
    "武曲",
    "七杀",
    "破军",
    "天相",
    "紫微",
]

DEFAULT_REPLACEMENTS = [
    ("紫薇斗数", "紫微斗数"),
    ("紫薇", "紫微"),
    ("斗术", "斗数"),
    ("清天门", "钦天门"),
    ("亲天门", "钦天门"),
    ("青天门", "钦天门"),
    ("钦天们", "钦天门"),
    ("清天四化", "钦天四化"),
    ("连贞", "廉贞"),
    ("连真", "廉贞"),
    ("天量", "天梁"),
    ("武区", "武曲"),
    ("五曲", "武曲"),
    ("文常", "文昌"),
    ("文去", "文曲"),
    ("文取", "文曲"),
    ("右壁", "右弼"),
    ("右毕", "右弼"),
    ("左府", "左辅"),
    ("贪郎", "贪狼"),
    ("巨们", "巨门"),
    ("来音宫", "来因宫"),
    ("来因工", "来因宫"),
    ("命般", "命盘"),
    ("大线", "大限"),
    ("留年", "流年"),
    ("字化", "自化"),
    ("非宫", "飞宫"),
    ("非忌", "飞忌"),
    ("蝶宫", "叠宫"),
    ("右壁运", "右弼运"),
]

DEFAULT_REGEX_REPLACEMENTS = [
    (r"紫[薇微][斗抖豆][数术束处]", "紫微斗数"),
    (r"[钦清亲青]天门", "钦天门"),
    (r"生年[事四]化", "生年四化"),
]

DEFAULT_INITIAL_PROMPT = (
    "以下内容主要讨论紫微斗数、钦天四化与论命方法。"
    "请优先正确识别这些术语：紫微斗数、命盘、宫位、来因宫、生年四化、"
    "化禄、化权、化科、化忌、飞化、自化、体用、命宫、夫妻宫、迁移宫、"
    "大限、流年、流月、六亲、廉贞、贪狼、巨门、文昌、文曲、左辅、右弼。"
)


def _dedupe_keep_order(items: Iterable[str]) -> List[str]:
    seen = set()
    deduped: List[str] = []
    for item in items:
        normalized = str(item).strip()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        deduped.append(normalized)
    return deduped


def _parse_replacements(raw_replacements) -> List[Tuple[str, str]]:
    replacements: List[Tuple[str, str]] = []

    if isinstance(raw_replacements, dict):
        for wrong, correct in raw_replacements.items():
            if wrong and correct:
                replacements.append((str(wrong), str(correct)))
        return replacements

    if isinstance(raw_replacements, list):
        for item in raw_replacements:
            if isinstance(item, dict):
                wrong = str(item.get("wrong", "")).strip()
                correct = str(item.get("correct", "")).strip()
                if wrong and correct:
                    replacements.append((wrong, correct))
            elif isinstance(item, (list, tuple)) and len(item) == 2:
                wrong = str(item[0]).strip()
                correct = str(item[1]).strip()
                if wrong and correct:
                    replacements.append((wrong, correct))

    return replacements


@lru_cache(maxsize=1)
def load_metaphysics_term_spec() -> dict:
    """加载命理术语配置。"""
    hotwords = list(DEFAULT_HOTWORDS)
    replacements = list(DEFAULT_REPLACEMENTS)
    regex_replacements = list(DEFAULT_REGEX_REPLACEMENTS)
    initial_prompt = DEFAULT_INITIAL_PROMPT

    if TERMS_FILE.exists():
        try:
            data = json.loads(TERMS_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}

        hotwords.extend(data.get("hotwords", []))
        replacements.extend(_parse_replacements(data.get("replacements", [])))

        custom_regex = _parse_replacements(data.get("regex_replacements", []))
        regex_replacements.extend(custom_regex)

        custom_initial_prompt = str(data.get("initial_prompt", "")).strip()
        if custom_initial_prompt:
            initial_prompt = custom_initial_prompt

    replacements.sort(key=lambda item: len(item[0]), reverse=True)

    return {
        "hotwords": _dedupe_keep_order(hotwords),
        "replacements": replacements,
        "regex_replacements": regex_replacements,
        "initial_prompt": initial_prompt,
    }


def build_hotwords(extra_hotwords: Iterable[str] = None) -> str:
    """构造 whisper 热词字符串。"""
    spec = load_metaphysics_term_spec()
    hotwords = list(spec["hotwords"])
    if extra_hotwords:
        hotwords.extend(extra_hotwords)
    return ", ".join(_dedupe_keep_order(hotwords))


def build_initial_prompt(extra_hotwords: Iterable[str] = None) -> str:
    """构造 whisper 初始提示词。"""
    spec = load_metaphysics_term_spec()
    hotwords = _dedupe_keep_order(list(extra_hotwords or []))
    if not hotwords:
        return spec["initial_prompt"]
    return f"{spec['initial_prompt']} 额外术语：{'、'.join(hotwords)}。"


def normalize_metaphysics_text(text: str) -> str:
    """将常见命理术语误写统一为标准写法。"""
    if not text:
        return text

    spec = load_metaphysics_term_spec()
    normalized = text

    for pattern, replacement in spec["regex_replacements"]:
        normalized = re.sub(pattern, replacement, normalized)

    for wrong, correct in spec["replacements"]:
        normalized = normalized.replace(wrong, correct)

    normalized = re.sub(r"[ \t]+", " ", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()
