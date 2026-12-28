"""Function Calling 工具：声明 + 实际实现。

工具 1：查询本地常见物品分类与投放指南
工具 2：检索分类知识库（分类规则、注意事项）
"""

from sqlmodel import Session

from models import GarbageItem, Knowledge


def lookup_item_guide(item_name: str, category: str | None = None) -> str:
    """按物品名称/材质查询本地常见物品分类与投放注意事项。"""
    from database import SessionLocal

    with SessionLocal() as session:
        rows = session.query(GarbageItem).all()

        if category:
            rows = [p for p in rows if category in (p.category or "")]

        matched = [
            p for p in rows
            if item_name and (
                item_name in (p.name or "")
                or item_name in (p.material or "")
                or item_name in (p.disposal_note or "")
            )
        ]
        if not matched:
            matched = rows[:10]

        if not matched:
            return f"本地物品库中未查到与“{item_name}”相关的记录。"

        lines = []
        for p in matched:
            line = f"- {p.category}｜{p.name}"
            if p.material:
                line += f"（材质：{p.material}）"
            if p.disposal_note:
                line += f"：{p.disposal_note}"
            if p.caution:
                line += f"；注意：{p.caution}"
            lines.append(line)
        return "本地常见物品指南如下：\n" + "\n".join(lines)


def search_garbage_knowledge(keyword: str, category: str | None = None) -> str:
    """检索分类知识库，返回类别说明、投放建议与注意事项。"""
    from database import SessionLocal

    with SessionLocal() as session:
        query = session.query(Knowledge)
        if category:
            query = query.filter(Knowledge.category.like(f"%{category}%"))
        rows = query.all()
        matched = [
            k for k in rows
            if keyword and (
                keyword in (k.rule_name or "")
                or keyword in (k.keywords or "")
                or keyword in (k.description or "")
                or keyword in (k.disposal or "")
            )
        ]
        if not matched:
            matched = rows[:5]

        if not matched:
            return "知识库中暂未检索到相关分类条目。"

        blocks = []
        for k in matched:
            blocks.append(
                f"【{k.category}】{k.rule_name}：说明={k.description or '—'}；"
                f"投放={k.disposal or '—'}"
                + (f"；注意={k.caution}" if k.caution else "")
            )
        return "\n".join(blocks)


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "lookup_item_guide",
            "description": "查询本地常见垃圾物品的分类、材质和投放注意事项。"
            "当用户询问某件具体物品属于什么垃圾、怎么处理时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "item_name": {
                        "type": "string",
                        "description": "物品名称或关键词，如：废电池、易拉罐、外卖餐盒、剩菜",
                    },
                    "category": {
                        "type": "string",
                        "description": "可选类别：可回收物/有害垃圾/厨余垃圾/其他垃圾",
                    },
                },
                "required": ["item_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_garbage_knowledge",
            "description": "检索垃圾分类规则、类别定义和投放注意事项。"
            "当需要确认某一类垃圾的标准投放方法或易混规则时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "规则关键词，如：油污、电池、玻璃、纸张、厨余、胶带",
                    },
                    "category": {
                        "type": "string",
                        "description": "可选类别：可回收物/有害垃圾/厨余垃圾/其他垃圾",
                    },
                },
                "required": ["keyword"],
            },
        },
    },
]

AVAILABLE_FUNCTIONS = {
    "lookup_item_guide": lookup_item_guide,
    "search_garbage_knowledge": search_garbage_knowledge,
}


def run_tool(name: str, arguments: str) -> str:
    """按名字分发执行工具，异常转成文本交回模型，不让请求崩掉。"""
    import json

    func = AVAILABLE_FUNCTIONS.get(name)
    if func is None:
        return f"函数 {name} 不存在。"
    try:
        args = json.loads(arguments or "{}")
    except json.JSONDecodeError as exc:
        return f"函数 {name} 参数不是合法 JSON：{exc}"
    if not isinstance(args, dict):
        return f"函数 {name} 参数格式不正确。"
    try:
        return str(func(**args))
    except Exception as exc:
        return f"函数 {name} 执行失败：{exc}"
