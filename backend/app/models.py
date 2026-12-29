"""Relational model for the matchmaker, in the Postgres schema `matchmaker`.

Conventions: surrogate integer PK on every entity; every FK states its ON DELETE
(join tables CASCADE with their parent, everything else RESTRICT so history is never lost
silently); natural keys (email, skill name) are unique; every FK and filter column is indexed.
"""

from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

SCHEMA = "matchmaker"

OFFICES = ("US", "India")
REQUEST_KINDS = ("session", "review")
REQUEST_STATUSES = ("open", "accepted", "completed", "declined")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class Base(DeclarativeBase):
    metadata = MetaData(
        schema=SCHEMA,
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "pk": "pk_%(table_name)s",
        },
    )


class Consultant(Base):
    __tablename__ = "consultant"
    __table_args__ = (
        CheckConstraint(_in("office", OFFICES), name="office"),
        CheckConstraint(
            "work_start_hour >= 0 AND work_start_hour < work_end_hour AND work_end_hour <= 24",
            name="hours",
        ),
        Index("ix_consultant_office", "office"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(200), unique=True)
    office: Mapped[str] = mapped_column(String(10))
    timezone: Mapped[str] = mapped_column(String(50))  # IANA name, e.g. Asia/Kolkata
    work_start_hour: Mapped[int] = mapped_column(Integer)  # local time, 0-23
    work_end_hour: Mapped[int] = mapped_column(Integer)  # local time, 1-24


class Skill(Base):
    __tablename__ = "skill"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)


class ConsultantSkill(Base):
    __tablename__ = "consultant_skill"
    __table_args__ = (
        UniqueConstraint("consultant_id", "skill_id", name="uq_consultant_skill_pair"),
        CheckConstraint("proficiency BETWEEN 1 AND 5", name="proficiency"),
        CheckConstraint("years_experience >= 0", name="years"),
        Index("ix_consultant_skill_skill_id", "skill_id"),  # consultant_id is the unique's prefix
        Index("ix_consultant_skill_proficiency", "proficiency"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    consultant_id: Mapped[int] = mapped_column(ForeignKey("consultant.id", ondelete="CASCADE"))
    skill_id: Mapped[int] = mapped_column(ForeignKey("skill.id", ondelete="CASCADE"))
    proficiency: Mapped[int] = mapped_column(Integer)
    years_experience: Mapped[int] = mapped_column(Integer)


class Client(Base):
    __tablename__ = "client"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)


class Project(Base):
    __tablename__ = "project"
    __table_args__ = (Index("ix_project_client_id", "client_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("client.id", ondelete="RESTRICT"))
    name: Mapped[str] = mapped_column(String(150))


class Assignment(Base):
    __tablename__ = "assignment"
    __table_args__ = (
        CheckConstraint("allocation_pct BETWEEN 0 AND 100", name="allocation"),
        CheckConstraint("start_date <= end_date", name="dates"),
        Index("ix_assignment_consultant_id", "consultant_id"),
        Index("ix_assignment_project_id", "project_id"),
        Index("ix_assignment_end_date", "end_date"),  # "available" filter
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    consultant_id: Mapped[int] = mapped_column(ForeignKey("consultant.id", ondelete="CASCADE"))
    project_id: Mapped[int] = mapped_column(ForeignKey("project.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String(100))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    allocation_pct: Mapped[int] = mapped_column(Integer)


class Request(Base):
    __tablename__ = "request"
    __table_args__ = (
        CheckConstraint(_in("kind", REQUEST_KINDS), name="kind"),
        CheckConstraint(_in("status", REQUEST_STATUSES), name="status"),
        Index("ix_request_requester_id", "requester_id"),
        Index("ix_request_expert_id", "expert_id"),
        Index("ix_request_skill_id", "skill_id"),
        Index("ix_request_status", "status"),
        Index("ix_request_kind", "kind"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    requester_id: Mapped[int] = mapped_column(ForeignKey("consultant.id", ondelete="RESTRICT"))
    expert_id: Mapped[int] = mapped_column(ForeignKey("consultant.id", ondelete="RESTRICT"))
    skill_id: Mapped[int] = mapped_column(ForeignKey("skill.id", ondelete="RESTRICT"))
    kind: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
