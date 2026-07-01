import json
from datetime import date
from sqlalchemy.orm import Session
from api.database import SessionLocal, engine
from api import models
import re

def safe_date_parse(date_str):
    if not date_str:
        return None
    
    # Clean up strings
    date_str = date_str.replace('?', '').replace('c.', '').strip()
    
    if date_str.upper() == 'B.C.':
        return None  # PostgreSQL Date doesn't easily support BC natively without historical configurations
    
    # Match YYYY.MM.DD
    match = re.search(r'(\d{1,4})\.(\d{2})\.(\d{2})', date_str)
    if match:
        year = int(match.group(1))
        month = int(match.group(2))
        day = int(match.group(3))
        try:
            return date(year, month, day)
        except ValueError:
            return None
            
    # Try year only
    match_year = re.search(r'^(\d{1,4})$', date_str)
    if match_year:
        year = int(match_year.group(1))
        return date(year, 1, 1) # Fallback to Jan 1st if only year is known
        
    return None

def parse_feast_date(feast_str):
    if not feast_str:
        return None, None
    # Usually MM.DD
    match = re.search(r'(\d{1,2})\.(\d{1,2})', feast_str)
    if match:
        return int(match.group(1)), int(match.group(2))
    return None, None

def seed_saints():
    models.Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()
    
    with open('data/saints.json', 'r', encoding='utf-8') as f:
        saints_data = json.load(f)
        
    inserted_count = 0
    skipped_count = 0

    print(f"[*] Starting ETL pipeline for {len(saints_data)} Saints...")

    for data in saints_data:
        # Check if exists by official_name and current_status
        current_status = data.get('current_status', 'Unknown')
        existing = db.query(models.Saint).filter(
            models.Saint.official_name == data['official_name'],
            models.Saint.current_status == current_status
        ).first()
        
        if existing:
            skipped_count += 1
            continue
            
        # Parse Feast Day
        f_month, f_day = parse_feast_date(data.get('feast_date_raw'))
        
        # Parse Death Date
        d_date = safe_date_parse(data.get('death_date_raw'))
        
        # Clean Death Place (e.g. remove "† 73" or "Age 80")
        d_place = data.get('death_place')
        if d_place:
            d_place = re.sub(r'†\s*\d*', '', d_place).strip()
            d_place = re.sub(r'(?i)(?:-|,|;)?\s*Age\s*\d+', '', d_place).strip()
        
        saint = models.Saint(
            official_name=data['official_name'],
            current_status=current_status,
            vocation=data.get('religious_order'), # Save order in vocation since models.py doesn't have religious_order for Saints
            death_place=d_place,
            death_date=d_date,
            feast_month=f_month,
            feast_day=f_day,
            short_bio=data.get('short_bio'),
            is_doctor_of_church=data.get('is_doctor_of_church', False)
        )
        
        db.add(saint)
        inserted_count += 1

    db.commit()
    db.close()
    
    print("\n=== ETL SUMMARY ===")
    print(f"Total inserted: {inserted_count}")
    print(f"Total skipped (already exist): {skipped_count}")
    print("===================")

if __name__ == "__main__":
    seed_saints()
