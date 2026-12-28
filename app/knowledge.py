"""分类知识库检索（轻量 RAG）：按关键词相似度从 Knowledge 表召回相关条目。"""

from sqlmodel import Session

from models import Knowledge


def _score(text: str, query: str) -> int:
    if not text:
        return 0
    text_lower = text.lower()
    keywords = [w for w in query.replace("，", " ").replace("、", " ").split() if w]
    score = 0
    for kw in keywords:
        if kw and kw.lower() in text_lower:
            score += len(kw)
    for ch in query:
        if ch.strip() and ch in text:
            score += 1
    return score


def retrieve(session: Session, query: str, category: str | None = None, top_k: int = 3) -> str:
    """召回与问题最相关的分类规则，拼成可供模型参考的文本块。"""
    if not query.strip():
        return ""

    rows = session.query(Knowledge).all()
    scored: list[tuple[int, Knowledge]] = []
    for row in rows:
        haystack = " ".join(
            [row.rule_name or "", row.keywords or "", row.description or "", row.disposal or ""]
        )
        score = _score(haystack, query)
        if category and row.category and category in (row.category or ""):
            score += 3
        if score > 0:
            scored.append((score, row))

    scored.sort(key=lambda x: x[0], reverse=True)
    top = [r for _, r in scored[:top_k]]
    if not top:
        return ""

    blocks = []
    for row in top:
        blocks.append(
            f"【{row.category}】{row.rule_name}"
            + f"\n说明：{row.description or '—'}"
            + f"\n投放建议：{row.disposal or '—'}"
            + (f"\n注意：{row.caution}" if row.caution else "")
        )
    return "以下是知识库中可参考的分类规则，请结合资料回答：\n" + "\n\n".join(blocks)
