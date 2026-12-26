from __future__ import annotations
from datetime import datetime, timezone
from io import BytesIO
import json
import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import create_engine, Integer, String, Text, DateTime, select, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session, sessionmaker
from sqlalchemy.pool import StaticPool
from reportlab.pdfgen import canvas
from app.optimization.solver import solve, to_units

DB_URL = os.getenv('DATABASE_URL', f"sqlite:///{Path(__file__).resolve().parents[1] / 'texcut.db'}")
engine = create_engine(DB_URL, connect_args={'check_same_thread': False} if DB_URL.startswith('sqlite') else {}, poolclass=StaticPool if DB_URL == 'sqlite:///:memory:' else None)
SessionLocal = sessionmaker(engine)
class Base(DeclarativeBase): pass
class Optimization(Base):
    __tablename__ = 'optimizations'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    fabric: Mapped[str] = mapped_column(String(200))
    payload: Mapped[str] = mapped_column(Text)
    result: Mapped[str] = mapped_column(Text)
Base.metadata.create_all(engine)

class OrderIn(BaseModel):
    reference: str = Field(min_length=1, max_length=100)
    width: float = Field(gt=0, allow_inf_nan=False)
    quantity: int = Field(gt=0)
class RequestIn(BaseModel):
    fabric: str = Field(min_length=1, max_length=200)
    width: float = Field(gt=0, allow_inf_nan=False)
    unit: Literal['cm', 'mm'] = 'cm'
    fixed_length: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    orders: list[OrderIn] = Field(min_length=1)
    time_limit: float = Field(default=10, gt=0, le=120, allow_inf_nan=False)
    @model_validator(mode='after')
    def validate_orders(self):
        to_units(self.width, self.unit)
        if any(to_units(o.width, self.unit) <= 0 or to_units(o.width, self.unit) > to_units(self.width, self.unit) for o in self.orders):
            raise ValueError('Une largeur de commande est invalide ou dépasse le tissu')
        if sum(o.quantity for o in self.orders) > 300:
            raise ValueError('Maximum 300 pièces par optimisation')
        return self

def db():
    with SessionLocal() as session: yield session

def record(row):
    return {'id': row.id, 'created_at': row.created_at.isoformat(), 'input': json.loads(row.payload), 'result': json.loads(row.result)}

app = FastAPI(title='TexCut Optimizer API')
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['*'], allow_headers=['*'])
@app.get('/api/health')
def health(): return {'status': 'ok'}
@app.post('/api/optimizations')
def optimize(data: RequestIn, session: Session = Depends(db)):
    payload = data.model_dump()
    result = solve(data.width, data.unit, [o.model_dump() for o in data.orders], time_limit=data.time_limit)
    row = Optimization(fabric=data.fabric, payload=json.dumps(payload), result=json.dumps(result))
    session.add(row); session.commit(); session.refresh(row)
    return record(row)
@app.post('/api/compare')
def compare(data: RequestIn):
    orders = [o.model_dump() for o in data.orders]
    return {'ffd': solve(data.width, data.unit, orders, 'ffd'), 'ortools': solve(data.width, data.unit, orders, time_limit=data.time_limit)}
@app.get('/api/optimizations')
def history(session: Session = Depends(db)):
    return [record(r) for r in session.scalars(select(Optimization).order_by(Optimization.id.desc())).all()]
@app.get('/api/dashboard')
def dashboard(session: Session = Depends(db)):
    rows = session.scalars(select(Optimization)).all()
    results = [json.loads(r.result) for r in rows]
    return {'optimizations': len(rows), 'orders': sum(len(json.loads(r.payload)['orders']) for r in rows), 'average_utilization': round(sum(r['utilization'] for r in results)/len(results), 2) if results else 0, 'average_waste': round(sum(r['waste_rate'] for r in results)/len(results), 2) if results else 0, 'recent': [record(r) for r in rows[-5:][::-1]]}
@app.get('/api/optimizations/{item_id}')
def detail(item_id: int, session: Session = Depends(db)):
    row = session.get(Optimization, item_id)
    if not row: raise HTTPException(404, 'Optimisation introuvable')
    return record(row)
@app.delete('/api/optimizations/{item_id}', status_code=204)
def delete(item_id: int, session: Session = Depends(db)):
    row = session.get(Optimization, item_id)
    if not row: raise HTTPException(404, 'Optimisation introuvable')
    session.delete(row); session.commit()
@app.get('/api/optimizations/{item_id}/pdf')
def pdf(item_id: int, session: Session = Depends(db)):
    row = session.get(Optimization, item_id)
    if not row: raise HTTPException(404, 'Optimisation introuvable')
    data, result = json.loads(row.payload), json.loads(row.result)
    output = BytesIO(); p = canvas.Canvas(output)
    y = 800
    def line(value):
        nonlocal y
        if y < 55: p.showPage(); y = 800
        p.drawString(40, y, str(value)[:105]); y -= 20
    p.setTitle(f'TexCut {item_id}')
    line(f'TexCut Optimizer - rapport #{item_id}')
    line(f"Date: {row.created_at.isoformat()}")
    line(f"Tissu: {data['fabric']} - {data['width']} {data['unit']}")
    if data.get('fixed_length'): line(f"Longueur fixe (information): {data['fixed_length']}")
    line('Commandes:')
    for o in data['orders']: line(f"  {o['reference']}: {o['width']} {data['unit']} x {o['quantity']}")
    line(f"Statut: {result['status']} | Plans: {result['rolls']} | Pieces: {result['pieces']}")
    line(f"Utilise: {result['used']} | Disponible: {result['available']} | Perte: {result['waste']} {data['unit']}")
    line(f"Utilisation: {result['utilization']}% | Perte: {result['waste_rate']}% | Temps: {result['elapsed_ms']} ms")
    for i, plan in enumerate(result['plans'], 1):
        parts = ' + '.join(f"{x['reference']} {x['width']}x{x['quantity']}" for x in plan['pieces'])
        line(f"Plan {i} x{plan['repetitions']}: {parts} | chute {plan['waste']} {data['unit']}")
    p.save(); output.seek(0)
    return StreamingResponse(output, media_type='application/pdf', headers={'Content-Disposition': f'attachment; filename=texcut-{item_id}.pdf'})
