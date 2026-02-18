from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base

DATABASE_URL = "sqlite:///people.db"    

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}  # IMPORTANT for SQLite + Flask
)

SessionLocal = sessionmaker(bind=engine)
