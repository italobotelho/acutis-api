import os
import sys

from sqlalchemy.orm import Session
from api.database import engine, Base
from api.models import Pope, Saint

def reset_db():
    print("Dropping popes table...")
    Pope.__table__.drop(bind=engine, checkfirst=True)
    print("Creating popes table...")
    Pope.__table__.create(bind=engine, checkfirst=True)
    print("Done!")

if __name__ == "__main__":
    reset_db()
