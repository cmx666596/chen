"""SQLModel 数据表定义：咨询记录、分类结果、常见物品库、分类知识库。"""

from datetime import datetime
from typing import Optional

from sqlalchemy import Column, Text
from sqlmodel import Field, SQLModel
from sqlmodel.main import NaiveDatetime


class Consult(SQLModel, table=True):
    """居民分类咨询记录（一次文字提问或一次图片识别一条）。"""

    consult_id: Optional[int] = Field(default=None, primary_key=True)
    item_name: Optional[str] = Field(default=None, max_length=100)
    question: str = Field(sa_column=Column(Text))
    image_url: Optional[str] = Field(default=None, sa_column=Column(Text))
    reply: Optional[str] = Field(default=None, sa_column=Column(Text))
    status: str = Field(default="pending", max_length=20)
    created_at: Optional[NaiveDatetime] = Field(default_factory=lambda: datetime.now())

    __tablename__ = "consult"


class Classification(SQLModel, table=True):
    """分类结果记录（由图片识别或文本咨询沉淀）。"""

    classification_id: Optional[int] = Field(default=None, primary_key=True)
    consult_id: Optional[int] = Field(default=None, foreign_key="consult.consult_id")
    item_name: Optional[str] = Field(default=None, max_length=100)
    category: Optional[str] = Field(default=None, max_length=30)
    basis: Optional[str] = Field(default=None, sa_column=Column(Text))
    disposal: Optional[str] = Field(default=None, sa_column=Column(Text))
    image_url: Optional[str] = Field(default=None, sa_column=Column(Text))
    confidence: Optional[str] = Field(default=None, max_length=50)
    created_at: Optional[NaiveDatetime] = Field(default_factory=lambda: datetime.now())

    __tablename__ = "classification"


class GarbageItem(SQLModel, table=True):
    """常见物品分类参考表，供 Function Calling 查询。"""

    item_id: Optional[int] = Field(default=None, primary_key=True)
    category: str = Field(max_length=30)
    name: str
    material: Optional[str] = Field(default=None, max_length=100)
    disposal_note: Optional[str] = Field(default=None, sa_column=Column(Text))
    caution: Optional[str] = Field(default=None, sa_column=Column(Text))

    __tablename__ = "garbage_item"


class Knowledge(SQLModel, table=True):
    """垃圾分类知识库（RAG 检索语料，按关键词匹配后注入模型上下文）。"""

    knowledge_id: Optional[int] = Field(default=None, primary_key=True)
    category: str = Field(max_length=30)
    rule_name: str
    description: Optional[str] = Field(default=None, sa_column=Column(Text))
    disposal: Optional[str] = Field(default=None, sa_column=Column(Text))
    caution: Optional[str] = Field(default=None, sa_column=Column(Text))
    keywords: Optional[str] = Field(default=None, sa_column=Column(Text))

    __tablename__ = "knowledge"
