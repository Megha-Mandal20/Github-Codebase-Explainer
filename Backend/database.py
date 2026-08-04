from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base

db_url = "sqlite:///./github.db"
engine = create_engine(db_url, connect_args={"check_same_thread": False})
sessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class ChatHistory(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True,index=True)
    thread_id = Column(String)
    repo_url = Column(String)
    question = Column(String)
    message = Column(String)
    role = Column(String)  # 'human' or 'ai'