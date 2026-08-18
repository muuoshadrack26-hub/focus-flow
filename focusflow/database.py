from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base

url_db='postgresql://amani:amani55!@localhost:5432/amani'

engine=create_engine(url_db)

Sessionlocal=sessionmaker()

