from fastapi import FastAPI, Depends
from pydantic import BaseModel
from typing import Annotated, List

from sqlmodel import Session

from focusflow.database import Sessionlocal
import models

app=FastAPI()

class ChoicesBase(BaseModel):
    choice_text:str
    is_correct:bool

class QuestionsBase(BaseModel):
    question_text:str
    choices: List[ChoicesBase]

def get_db():
    db=Sessionlocal
    try:
        yield db
    finally:
        db.close()

db_dependency=Annotated[Session,Depends(get_db)]

@app.get("/questions")
async def create_question(question:QuestionsBase,db:db_dependency):
    db_question=models.Questions(question_text=question.question_text)
    db.add(db_question)
    db.commit()
    db.refresh(db_question)
    for choice in question.choices:
        db_choice=models.Choices(choice_text=choice.choice_text)