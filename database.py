from sqlalchemy import create_engine, Column, String, Integer, Boolean, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from config import DATABASE_URL

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    
    user_id = Column(Integer, primary_key=True)
    preferences = Column(JSON, default=list)
    disliked_genres = Column(JSON, default=list)
    liked_books = Column(JSON, default=list)
    disliked_books = Column(JSON, default=list)

class BookRecommendation(Base):
    __tablename__ = 'book_recommendations'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer)
    book_data = Column(JSON)
    shown = Column(Boolean, default=False)
    clicked = Column(Boolean, default=False)
    disliked = Column(Boolean, default=False)

engine = create_engine(DATABASE_URL)
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)

def get_db_session():
    return Session()