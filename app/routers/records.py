"""数据管理路由：咨询记录、常见物品分类库的增删改查（CRUD）。"""

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from database import get_session, SessionLocal
from models import GarbageItem, Consult
from schemas import ConsultUpdate, ItemIn

records = APIRouter()


# ============ 咨询记录 ============

@records.get("/api/consults")
def list_consults(limit: int = 50, session: Session = Depends(get_session)):
    rows = session.exec(select(Consult).order_by(Consult.consult_id.desc()).limit(limit)).all()
    return [
        {
            "consult_id": r.consult_id,
            "item_name": r.item_name,
            "question": r.question,
            "reply": r.reply,
            "status": r.status,
            "image_url": r.image_url,
            "created_at": str(r.created_at) if r.created_at else None,
        }
        for r in rows
    ]


@records.get("/api/consults/{consult_id}")
def get_consult(consult_id: int, session: Session = Depends(get_session)):
    row = session.get(Consult, consult_id)
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
    return row


@records.put("/api/consults/{consult_id}")
def update_consult(consult_id: int, data: ConsultUpdate, session: Session = Depends(get_session)):
    row = session.get(Consult, consult_id)
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(row, field, value)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


@records.delete("/api/consults/{consult_id}")
def delete_consult(consult_id: int, session: Session = Depends(get_session)):
    row = session.get(Consult, consult_id)
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
    session.delete(row)
    session.commit()
    return {"message": "successful", "consult_id": consult_id}


# ============ 常见物品分类库 ============

@records.get("/api/items")
def list_items(keyword: str | None = None, session: Session = Depends(get_session)):
    query = select(GarbageItem)
    rows = session.exec(query).all()
    if keyword:
        rows = [p for p in rows if keyword in (p.name or "") or keyword in (p.material or "")]
    return [
        {
            "item_id": p.item_id,
            "category": p.category,
            "name": p.name,
            "material": p.material,
            "disposal_note": p.disposal_note,
            "caution": p.caution,
        }
        for p in rows
    ]


@records.post("/api/items")
def create_item(data: ItemIn, session: Session = Depends(get_session)):
    row = GarbageItem(**data.model_dump())
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


@records.put("/api/items/{item_id}")
def update_item(item_id: int, data: ItemIn, session: Session = Depends(get_session)):
    row = session.get(GarbageItem, item_id)
    if not row:
        raise HTTPException(status_code=404, detail="物品记录不存在")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(row, field, value)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


@records.delete("/api/items/{item_id}")
def delete_item(item_id: int, session: Session = Depends(get_session)):
    row = session.get(GarbageItem, item_id)
    if not row:
        raise HTTPException(status_code=404, detail="物品记录不存在")
    session.delete(row)
    session.commit()
    return {"message": "successful", "item_id": item_id}
