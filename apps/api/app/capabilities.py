CAPABILITIES = [
    {"id": "audio.generate", "label": "生成音乐", "group": "audio"},
    {"id": "audio.regenerate", "label": "局部重生", "group": "audio"},
    {"id": "lyrics.generate", "label": "歌词生成", "group": "lyrics"},
    {"id": "lyrics.rewrite", "label": "歌词改写", "group": "lyrics"},
    {"id": "lexicon.expand", "label": "词库扩写", "group": "lexicon"},
    {"id": "form.suggest", "label": "曲式建议", "group": "suggest"},
    {"id": "harmony.suggest", "label": "和弦建议", "group": "suggest"},
    {"id": "melody.suggest", "label": "旋律建议", "group": "suggest"},
]

SENSITIVE_WORDS = ("违禁样例", "竞品曲名杀伤")


def contains_sensitive(text: str) -> bool:
    return any(w in text for w in SENSITIVE_WORDS)
