import re
from sqlalchemy.orm import Session
from api.database import SessionLocal
from api.models import Pope, Saint

def link_popes_and_saints():
    db: Session = SessionLocal()
    
    popes = db.query(Pope).all()
    saints = db.query(Saint).all()
    
    # Pre-group saints by official_name for faster lookup
    saints_by_name = {}
    for s in saints:
        name = s.official_name
        if name not in saints_by_name:
            saints_by_name[name] = []
        saints_by_name[name].append(s)

    matched_count = 0
    total_to_match = 0
    
    print("[*] Starting Unification (Popes <-> Saints)...")
    
    for pope in popes:
        # Check if the pope has a title indicating sainthood/beatification
        has_title = re.search(r'^(Saint|Blessed|Venerable|Servant of God)\s+', pope.papal_name)
        if not has_title:
            continue
            
        total_to_match += 1
        
        # Clean the name:
        # 1. Remove the title
        clean_name = re.sub(r'^(Saint|Blessed|Venerable|Servant of God)\s+', '', pope.papal_name)
        # 2. Remove anything in parenthesis, e.g. "Anacletus (Cletus)" -> "Anacletus"
        clean_name = re.sub(r'\s*\(.*?\)', '', clean_name).strip()
        
        # We also might have to try without the numeral for first popes (e.g. Clement I -> Clement)
        # But GCatholic saints list usually has the numeral if the pope is famous, let's try exact first.
        candidates = saints_by_name.get(clean_name, [])
        
        selected_saint = None
        
        if len(candidates) == 1:
            selected_saint = candidates[0]
        elif len(candidates) > 1:
            # Multiple homonyms found. Filter by 'Pope' or 'Apostle' in short_bio
            for candidate in candidates:
                bio = candidate.short_bio or ""
                if "Pope" in bio or "Apostle" in bio:
                    selected_saint = candidate
                    break
                    
        if selected_saint:
            pope.saint_id = selected_saint.id
            matched_count += 1
        else:
            # AUTO-SEED: The Pope is a Saint/Blessed but missing from the generic GCatholic Saints index.
            # We create a new Saint record using the Pope's extracted data to normalize the API.
            status_match = re.search(r'^(Saint|Blessed|Venerable|Servant of God)', pope.papal_name)
            current_status = status_match.group(1) if status_match else "Unknown"
            
            new_saint = Saint(
                official_name=clean_name,
                baptism_name=pope.baptism_name,
                current_status=current_status,
                short_bio="Pope.",
                birth_place=pope.birth_place,
                is_doctor_of_church=False
            )
            
            db.add(new_saint)
            db.flush() # flush to generate the new_saint.id
            
            pope.saint_id = new_saint.id
            matched_count += 1
            
    db.commit()
    db.close()
    
    print(f"=== UNIFICATION SUMMARY ===")
    print(f"Total Popes expecting a match: {total_to_match}")
    print(f"Successfully matched or auto-seeded: {matched_count}")
    print("===========================")

if __name__ == "__main__":
    link_popes_and_saints()
