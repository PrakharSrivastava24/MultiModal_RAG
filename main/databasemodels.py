from sqlalchemy import (
    Column, Integer, String, TIMESTAMP,
    text, Enum, Text, ForeignKey
)
from sqlalchemy.orm import declarative_base, relationship
import enum

Base = declarative_base()

class Chat(Base):
    __tablename__ = "chats"

    id = Column(Integer, primary_key=True)
    chat_name = Column(String(100), nullable=False)
    created_at = Column(
        TIMESTAMP,
        server_default=text("CURRENT_TIMESTAMP")
    )

    messages = relationship(
        "Message",
        back_populates="chat",
        cascade="all, delete"
    )


class SenderEnum(enum.Enum):
    User = "User"
    AI = "AI"


class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, autoincrement=True)
    chat_id = Column(
        Integer,
        ForeignKey("chats.id", ondelete="CASCADE"),
        nullable=False
    )
    sender = Column(Enum(SenderEnum), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(
        TIMESTAMP,
        server_default=text("CURRENT_TIMESTAMP")
    )

    chat = relationship("Chat", back_populates="messages")
