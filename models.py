from typing import Optional, List
from datetime import datetime

from sqlalchemy import Text, Integer, Float, ForeignKey, DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass


class People(Base):
    __tablename__ = 'people'

    id: Mapped[Optional[str]] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    dob: Mapped[str] = mapped_column(Text, nullable=False)


class Device(Base):
    __tablename__ = 'devices'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    first_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Use string forward references for "Snapshot" to avoid circular import issues if they were in different files,
    # though here they are in the same file.
    snapshots: Mapped[List["Snapshot"]] = relationship("Snapshot", back_populates="device")


class Snapshot(Base):
    __tablename__ = 'snapshots'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"))
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    device: Mapped["Device"] = relationship("Device", back_populates="snapshots")
    metrics: Mapped[List["Metric"]] = relationship("Metric", back_populates="snapshot", cascade="all, delete-orphan")


class Metric(Base):
    __tablename__ = 'metrics'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("snapshots.id"))
    name: Mapped[str] = mapped_column(Text, nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)

    snapshot: Mapped["Snapshot"] = relationship("Snapshot", back_populates="metrics")
