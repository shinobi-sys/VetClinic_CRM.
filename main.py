from typing import Optional
from datetime import datetime
from fastapi import FastAPI, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Field, SQLModel, create_engine, Session, select, or_

# --- 1. БАЗА ДАННЫХ ---
class Appointment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    owner_name: str
    pet_name: str
    phone: str
    reason: str
    date_time: datetime = Field(default_factory=datetime.now)
    status: str = Field(default="Запланировано")

sqlite_file_name = "vet.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"
engine = create_engine(sqlite_url)

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session

# --- 2. НАСТРОЙКИ ---
app = FastAPI(title="VetManager")
templates = Jinja2Templates(directory="templates")

@app.on_event("startup")
def on_startup():
    create_db_and_tables()

# --- 3. МАРШРУТЫ ---

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request, q: str = None, session: Session = Depends(get_session)):
    statement = select(Appointment).order_by(Appointment.date_time)
    
    if q:
        statement = statement.where(
            or_(
                Appointment.owner_name.contains(q),
                Appointment.pet_name.contains(q),
                Appointment.phone.contains(q)
            )
        )
    
    results = session.exec(statement).all()
    return templates.TemplateResponse("index.html", {"request": request, "appointments": results, "q": q})

@app.post("/add")
async def add_appointment(
    owner_name: str = Form(...),
    pet_name: str = Form(...),
    phone: str = Form(...),
    reason: str = Form(...),
    date_time: str = Form(...),
    session: Session = Depends(get_session)
):
    # Исправленная обработка времени
    try:
        dt_obj = datetime.fromisoformat(date_time)
    except ValueError:
        # На случай если браузер шлет старый формат
        dt_obj = datetime.strptime(date_time, "%Y-%m-%dT%H:%M")
        
    new_appoint = Appointment(
        owner_name=owner_name, pet_name=pet_name, phone=phone,
        reason=reason, date_time=dt_obj
    )
    session.add(new_appoint)
    session.commit()
    # ТУТ БЫЛА ОШИБКА, ТЕПЕРЬ 303
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)

@app.get("/delete/{appoint_id}")
async def delete_appointment(appoint_id: int, session: Session = Depends(get_session)):
    appoint = session.get(Appointment, appoint_id)
    if appoint:
        session.delete(appoint)
        session.commit()
    # ТУТ ТОЖЕ 303
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)

@app.get("/complete/{appoint_id}")
async def complete_appointment(appoint_id: int, session: Session = Depends(get_session)):
    appoint = session.get(Appointment, appoint_id)
    if appoint:
        appoint.status = "✅ Завершено"
        session.add(appoint)
        session.commit()
    # И ТУТ 303
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)