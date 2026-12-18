"""One small CRUD factory, so every master table behaves the same way."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def get_db(request: Request):
    with request.app.state.sessions() as s:
        yield s


def as_dict(obj):
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}


def commit(s: Session):
    try:
        s.commit()
    except IntegrityError:
        s.rollback()
        raise HTTPException(409, "Duplicate record, or it refers to something that does not exist.")


def fetch(s: Session, model, item_id: int):
    obj = s.get(model, item_id)
    if obj is None:
        raise HTTPException(404, f"{model.__name__} {item_id} not found")
    return obj


def crud(name: str, model, schema, soft_delete: bool = False, check=None) -> APIRouter:
    router = APIRouter(prefix=f"/api/{name}", tags=[name])

    @router.get("")
    def index(s: Session = Depends(get_db)):
        return [as_dict(o) for o in s.scalars(select(model).order_by(model.id))]

    @router.post("", status_code=201)
    def create(body: schema, s: Session = Depends(get_db)):
        if check:
            check(s, body, None)
        obj = model(**body.model_dump())
        s.add(obj)
        commit(s)
        return as_dict(obj)

    @router.put("/{item_id}")
    def update(item_id: int, body: schema, s: Session = Depends(get_db)):
        obj = fetch(s, model, item_id)
        if check:
            check(s, body, item_id)
        for key, value in body.model_dump().items():
            setattr(obj, key, value)
        commit(s)
        return as_dict(obj)

    @router.delete("/{item_id}", status_code=204)
    def delete(item_id: int, s: Session = Depends(get_db)):
        obj = fetch(s, model, item_id)
        if soft_delete:
            obj.active = False  # keeps past rosters intact
        else:
            s.delete(obj)
        commit(s)

    return router
