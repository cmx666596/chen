"""视觉路由：物品图片识别（千问 VL）+ 图片上传 + 分类记录入库。"""

import base64
import re
import uuid
from pathlib import Path

from fastapi import APIRouter, Body, Depends, UploadFile, File
from fastapi.responses import JSONResponse
from sqlmodel import Session

from config import BASE_DIR, ConfigError, text_client
from database import SessionLocal, get_session
from llm import vision_classify
from models import Consult, Classification
from schemas import DiagnoseRequest

vision = APIRouter()

UPLOAD_DIR = BASE_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

KNOWN_CATEGORIES = ["可回收物", "有害垃圾", "厨余垃圾", "其他垃圾"]


def _extract_category(*texts: str) -> str:
    """从识别结果中提取四大类，提取不到时返回待判断。"""
    conclusion_pattern = re.compile(r"(?:分类结论|分类结果|正确分类)[:：]\s*([^\n，。；;]+)")
    for text in texts:
        if not text:
            continue
        match = conclusion_pattern.search(text)
        scope = match.group(1) if match else text
        for category in KNOWN_CATEGORIES:
            if category in scope:
                return category

    # 兜底：去掉“非/不属于/不是”等否定语境后再匹配，避免误判
    for text in texts:
        if not text:
            continue
        scope = re.sub(r"(非|不属于|不是|不算)[^，。；\n]*?", "", text)
        for category in KNOWN_CATEGORIES:
            if category in scope:
                return category
    return "待判断"


def _persist_image(image: str) -> str:
    """把 data URL 图片落盘到静态目录，数据库只保存相对访问地址。"""
    if not image:
        return image
    if image.startswith(("http://", "https://", "/static/")):
        return image

    match = re.match(r"^data:(image/[a-zA-Z0-9.+-]+);base64,(.*)$", image, re.S)
    if not match:
        raise ValueError("图片格式必须是 data:image/...;base64,... 形式")

    mime = match.group(1).lower()
    suffix_map = {
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "image/bmp": ".bmp",
    }
    suffix = suffix_map.get(mime)
    if not suffix:
        raise ValueError("仅支持 jpg/png/webp/bmp 图片")

    raw = base64.b64decode(match.group(2))
    file_name = f"{uuid.uuid4().hex}{suffix}"
    (UPLOAD_DIR / file_name).write_bytes(raw)
    return f"/static/uploads/{file_name}"


@vision.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    """上传图片文件，返回可访问的静态地址。"""
    suffix = Path(file.filename or "img.jpg").suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}:
        return JSONResponse({"message": "failed", "error": "仅支持 jpg/png/webp/bmp 图片。"}, status_code=400)

    file_name = f"{uuid.uuid4().hex}{suffix}"
    content = await file.read()
    (UPLOAD_DIR / file_name).write_bytes(content)
    return {"message": "successful", "image_url": f"/static/uploads/{file_name}"}


@vision.post("/diagnose")
def diagnose(data: DiagnoseRequest = Body(...), session: Session = Depends(get_session)):
    if not data.image:
        return JSONResponse({"message": "failed", "error": "没有收到图片。"}, status_code=400)

    try:
        observations = vision_classify(data.image, data.content)
    except ConfigError as exc:
        return JSONResponse({"message": "failed", "error": str(exc)}, status_code=503)
    except Exception as exc:
        return JSONResponse({"message": "failed", "error": f"识图失败：{exc}"}, status_code=502)

    try:
        image_url = _persist_image(data.image)
    except ValueError as exc:
        return JSONResponse({"message": "failed", "error": str(exc)}, status_code=400)
    except Exception as exc:
        return JSONResponse({"message": "failed", "error": f"图片保存失败：{exc}"}, status_code=500)

    try:
        client, model, _ = text_client()
        user_prompt = (
            f"待分类物品：{data.item_name or '未知'}\n"
            f"图片中识别到的信息：{observations}\n"
            f"用户补充描述：{data.content or '无'}\n"
            "请判断它属于可回收物、有害垃圾、厨余垃圾、其他垃圾中的哪一类；"
            "先给出分类结论，再说明判断依据，最后分点给出投放前处理步骤和注意事项。"
        )
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "你是垃圾分类智能助手，回答通俗、可落地。"},
                {"role": "user", "content": user_prompt},
            ],
            stream=False,
        )
        plan = completion.choices[0].message.content.strip() or "（暂未生成分类建议）"

        category = _extract_category(plan, observations)
        with SessionLocal() as db:
            consult = Consult(
                item_name=data.item_name,
                question=data.content or "（图片上传分类）",
                image_url=image_url,
                reply=plan,
                status="classified",
            )
            db.add(consult)
            db.commit()
            db.refresh(consult)

            classification = Classification(
                consult_id=consult.consult_id,
                item_name=data.item_name,
                category=category,
                basis=observations,
                disposal=plan,
                image_url=image_url,
            )
            db.add(classification)
            db.commit()

        return {
            "message": "successful",
            "observations": observations,
            "category": category,
            "treatment": plan,
            "consult_id": consult.consult_id,
        }
    except ConfigError as exc:
        return JSONResponse({"message": "failed", "error": str(exc)}, status_code=503)
    except Exception as exc:
        import traceback
        traceback.print_exc()
        return JSONResponse(
            {"message": "failed", "error": f"分类或入库失败：{exc}"},
            status_code=500,
        )
