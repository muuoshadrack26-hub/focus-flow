from pydantic import BaseModel
from sqlmodel import Field
from sqlalchemy.orm import DeclarativeBase,mapped_column,Mapped,relationship

class Base(DeclarativeBase):
    print("another day cuhh")
class User(Base):
  __tablename__ = "Users"
  id:Mapped[int]=mapped_column(primary_key=True)
  name:Mapped[str]
  addresses:Mapped[list["Address"]]=relationship(back_populates="user")
