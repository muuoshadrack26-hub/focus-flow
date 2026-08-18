from fastapi import Depends
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey
from sqlalchemy.sql.annotation import Annotated
from sqlmodel import Field, Session
from sqlalchemy.orm import DeclarativeBase,mapped_column,Mapped,relationship

class Base(DeclarativeBase):
    print("another day cuhh")
class Questions(Base):
    __tablename__ = "questions"
    id=Column(Integer,primary_key=True,index=True)
    question_text=Column(String,index=True)

class Choices(Base):
    __tablename__ = 'choices'
    id=Column(Integer,primary_key=True)
    choice_text=Column(String,index=True)
    is_correct=Column(Boolean,default=False)
    question_id = Column(Integer, ForeignKey("questions.id"))


