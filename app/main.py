from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import create_engine, Column, Integer, String, Date, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from pydantic import BaseModel
from datetime import date, timedelta
from typing import List, Optional

# --- Database Setup ---
DATABASE_URL = "sqlite:////app/data/pocketadmin.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# --- Models ---
class Tenant(Base):
    __tablename__ = "tenants"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True)
    api_token = Column(String, unique=True, index=True)
    plan = Column(String) # "Basic" or "Pro"
    reminder_quota = Column(Integer)
    reminders_used = Column(Integer, default=0)

class RoomType(Base):
    __tablename__ = "room_types"
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"))
    name = Column(String)
    price = Column(Integer)

class Night(Base):
    __tablename__ = "nights"
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"))
    room_type_id = Column(Integer, ForeignKey("room_types.id"))
    date = Column(Date)
    status = Column(String, default="free") # "free" or "booked"

class Booking(Base):
    __tablename__ = "bookings"
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"))
    room_type_id = Column(Integer, ForeignKey("room_types.id"))
    guest_name = Column(String)
    check_in = Column(Date)
    check_out = Column(Date)

class Reminder(Base):
    __tablename__ = "reminders"
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"))
    booking_id = Column(Integer, ForeignKey("bookings.id"))

Base.metadata.create_all(bind=engine)

# --- Dependencies ---
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Добавляем стандартную схему безопасности для Swagger UI
security = HTTPBearer()

def get_current_tenant(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    token = credentials.credentials
    tenant = db.query(Tenant).filter(Tenant.api_token == token).first()
    if not tenant:
        raise HTTPException(status_code=401, detail="Invalid token")
    return tenant

# --- Schemas ---
class RoomTypeCreate(BaseModel):
    name: str
    price: int

class BookingCreate(BaseModel):
    room_type_id: int
    guest_name: str
    check_in: date
    check_out: date

# --- API Endpoints ---
app = FastAPI(title="PocketAdmin API")

@app.get("/")
def root():
    return {"message": "PocketAdmin API is running"}

@app.post("/room-types")
def create_room_type(room: RoomTypeCreate, tenant: Tenant = Depends(get_current_tenant), db: Session = Depends(get_db)):
    new_room = RoomType(tenant_id=tenant.id, name=room.name, price=room.price)
    db.add(new_room)
    db.commit()
    db.refresh(new_room)

    # Generate nights for 30 days (simplified for demo)
    today = date.today()
    for i in range(30):
        night = Night(tenant_id=tenant.id, room_type_id=new_room.id, date=today + timedelta(days=i))
        db.add(night)
    db.commit()
    return {"message": "Room type created and nights generated", "room_id": new_room.id}

@app.post("/bookings")
def create_booking(booking: BookingCreate, tenant: Tenant = Depends(get_current_tenant), db: Session = Depends(get_db)):
    # Check if room belongs to tenant
    room = db.query(RoomType).filter(RoomType.id == booking.room_type_id, RoomType.tenant_id == tenant.id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room type not found")

    # Check nights availability
    delta = booking.check_out - booking.check_in
    nights_to_book = [booking.check_in + timedelta(days=i) for i in range(delta.days)]

    nights_query = db.query(Night).filter(
        Night.tenant_id == tenant.id,
        Night.room_type_id == booking.room_type_id,
        Night.date.in_(nights_to_book)
    ).all()

    if len(nights_query) != len(nights_to_book) or any(n.status == "booked" for n in nights_query):
        raise HTTPException(status_code=409, detail="One or more nights are not available")

    # Mark nights as booked
    for n in nights_query:
        n.status = "booked"

    new_booking = Booking(
        tenant_id=tenant.id,
        room_type_id=booking.room_type_id,
        guest_name=booking.guest_name,
        check_in=booking.check_in,
        check_out=booking.check_out
    )
    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)
    return {"message": "Booking created", "booking_id": new_booking.id}

@app.get("/bookings/{booking_id}")
def get_booking(booking_id: int, tenant: Tenant = Depends(get_current_tenant), db: Session = Depends(get_db)):
    booking = db.query(Booking).filter(Booking.id == booking_id, Booking.tenant_id == tenant.id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    return booking

@app.post("/bookings/{booking_id}/send-reminder")
def send_reminder(booking_id: int, tenant: Tenant = Depends(get_current_tenant), db: Session = Depends(get_db)):
    # Verify booking belongs to tenant
    booking = db.query(Booking).filter(Booking.id == booking_id, Booking.tenant_id == tenant.id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    # Check quota
    if tenant.reminders_used >= tenant.reminder_quota:
        raise HTTPException(status_code=429, detail="quota_exceeded: Limit exhausted")

    # Simulate sending
    tenant.reminders_used += 1
    new_reminder = Reminder(tenant_id=tenant.id, booking_id=booking.id)
    db.add(new_reminder)
    db.commit()
    return {"message": "Reminder sent successfully", "reminders_used": tenant.reminders_used, "quota": tenant.reminder_quota}

# --- Init Data (For Demo) ---
@app.on_event("startup")
def init_data():
    db = SessionLocal()
    if db.query(Tenant).count() == 0:
        tenant_a = Tenant(name="Hotel A", api_token="token_a", plan="Basic", reminder_quota=50)
        tenant_b = Tenant(name="Hotel B", api_token="token_b", plan="Pro", reminder_quota=2000)
        db.add(tenant_a)
        db.add(tenant_b)
        db.commit()
    db.close()
