"""Pydantic 请求/响应数据模型，做参数校验。"""

from typing import Optional

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """文本/多轮对话请求。"""

    content: str = Field(..., min_length=1, description="用户提问内容")
    session_id: str = Field(default="default", description="会话标识")
    item_name: Optional[str] = Field(default=None, description="待分类物品名称")
    image_url: Optional[str] = Field(default=None, description="已上传图片的访问地址")
    search: bool = Field(default=False, description="是否联网检索（预留）")


class DiagnoseRequest(BaseModel):
    """图片分类请求：base64 data URL + 补充描述。"""

    image: str = Field(..., description="图片 data URL（data:image/...;base64,xxxx）")
    content: str = Field(default="", description="用户补充描述")
    item_name: Optional[str] = Field(default=None)
    session_id: str = Field(default="default")


class ItemIn(BaseModel):
    """新增/修改常见物品分类入参。"""

    category: str = Field(..., max_length=30)
    name: str
    material: Optional[str] = None
    disposal_note: Optional[str] = None
    caution: Optional[str] = None


class ConsultUpdate(BaseModel):
    item_name: Optional[str] = None
    question: Optional[str] = None
    reply: Optional[str] = None
    status: Optional[str] = None


class AudioText(BaseModel):
    """TTS 文本入参。"""

    text: str = Field(..., min_length=1, max_length=500)


class MessageOut(BaseModel):
    message: str
    detail: Optional[str] = None
