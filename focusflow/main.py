from fastapi import FastAPI
from pydantic import BaseModel
from typing import Annotated, List


app=FastAPI()

class ChoicesBase(BaseModel):
    choice_text:str
    is_correct:bool

class QuestionsBase(BaseModel):
    question_text:str
    choices: List[ChoicesBase]