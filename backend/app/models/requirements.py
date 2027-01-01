from sqlalchemy import Column, Float, Integer, String

from app.db.session import Base


class Requirement(Base):
    __tablename__ = "requirements"

    id = Column(Integer, primary_key=True, index=True)

    app_name = Column(String(100), nullable=False)

    region = Column(String(50), nullable=False)

    expected_users = Column(Integer, nullable=False)

    budget = Column(Float, nullable=False)
    