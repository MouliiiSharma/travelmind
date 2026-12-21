from sqlalchemy import create_engine, Column, Integer, String, Float, ForeignKey, Text, DateTime, text
import datetime
from sqlalchemy.orm import declarative_base, sessionmaker, relationship


DATABASE_URL = "sqlite:///./travelmind.db"


engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class Group(Base):
    __tablename__ = "groups"

    id = Column(Integer, primary_key=True, index=True)
    group_name = Column(String, unique=True, nullable=False)

    selected_destination = Column(String, nullable=True)
    trip_days = Column(Integer, nullable=True)
    saved_itinerary = Column(Text, nullable=True)
    adapted_preferences_json = Column(Text, nullable=True)
    learning_feedback = Column(Text, nullable=True)

    members = relationship("Member", back_populates="group", cascade="all, delete")
    preferences = relationship("Preference", back_populates="group", cascade="all, delete")
    expenses = relationship("Expense", back_populates="group", cascade="all, delete")
    pins = relationship("GroupPin", back_populates="group", cascade="all, delete")


class Member(Base):
    __tablename__ = "members"

    id = Column(Integer, primary_key=True, index=True)
    member_name = Column(String, nullable=False)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)

    group = relationship("Group", back_populates="members")
    preferences = relationship("Preference", back_populates="member", cascade="all, delete")
    paid_expenses = relationship("Expense", back_populates="paid_by_member")


class Preference(Base):
    __tablename__ = "preferences"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)

    adventure = Column(Integer, nullable=False)
    food = Column(Integer, nullable=False)
    history = Column(Integer, nullable=False)
    nightlife = Column(Integer, nullable=False)
    nature = Column(Integer, nullable=False)
    budget = Column(Integer, nullable=False)

    group = relationship("Group", back_populates="preferences")
    member = relationship("Member", back_populates="preferences")


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)
    paid_by_member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    title = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    category = Column(String, nullable=False)
    split_between = Column(String, nullable=False)

    group = relationship("Group", back_populates="expenses")
    paid_by_member = relationship("Member", back_populates="paid_expenses")


class GroupDocument(Base):
    """
    Tracks a single uploaded trip document (PDF, image, text) for a group.
    Each document is split into chunks stored in GroupDocumentChunk.
    """
    __tablename__ = "group_documents"

    id          = Column(Integer, primary_key=True, index=True)
    group_id    = Column(Integer, ForeignKey("groups.id"), nullable=False)
    filename    = Column(String, nullable=False)
    doc_type    = Column(String, nullable=False)   # "pdf" | "image" | "text"
    chunk_count = Column(Integer, default=0)
    uploaded_at = Column(DateTime, default=datetime.datetime.utcnow)

    group  = relationship("Group")
    chunks = relationship("GroupDocumentChunk", back_populates="document",
                          cascade="all, delete")


class GroupDocumentChunk(Base):
    """
    Stores one text chunk from an uploaded document along with its
    SentenceTransformer embedding serialised as a JSON float array.
    At query time cosine similarity is computed in numpy — no separate
    per-group FAISS index is needed for the relatively small per-group
    document sets.
    """
    __tablename__ = "group_document_chunks"

    id             = Column(Integer, primary_key=True, index=True)
    group_id       = Column(Integer, ForeignKey("groups.id"), nullable=False)
    document_id    = Column(Integer, ForeignKey("group_documents.id"), nullable=False)
    filename       = Column(String,  nullable=False)
    chunk_index    = Column(Integer, nullable=False)
    chunk_text     = Column(Text,    nullable=False)
    embedding_json = Column(Text,    nullable=False)   # JSON-serialised float list

    document = relationship("GroupDocument", back_populates="chunks")


class GroupPin(Base):
    __tablename__ = "group_pins"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)
    member_name = Column(String, nullable=False)
    title = Column(String, nullable=False)
    item_type = Column(String, nullable=False)   # "location" | "link" | "note"
    content = Column(Text, nullable=True)        # link / notes
    coords = Column(String, nullable=True)         # "lat,lon"
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    group = relationship("Group", back_populates="pins")


def init_db():
    Base.metadata.create_all(bind=engine)
    with engine.connect() as conn:
        try:
            conn.execute(text("ALTER TABLE groups ADD COLUMN adapted_preferences_json TEXT"))
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute(text("ALTER TABLE groups ADD COLUMN learning_feedback TEXT"))
            conn.commit()
        except Exception:
            pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()