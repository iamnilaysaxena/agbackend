from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class Hit(Base):
    __tablename__ = "hits"

    id = Column(Integer, primary_key=True)
    user_name = Column(String)
    fe_instance = Column(String)
    be_instance = Column(String)
    client_ip = Column(String)
    request_id = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)
