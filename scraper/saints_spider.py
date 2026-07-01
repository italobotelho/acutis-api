import os
import json
import requests
from bs4 import BeautifulSoup
import re
import time

BASE_URL = "http://www.gcatholic.org/saints/data/"
START_URL = "saints-A.htm"
MAX_PAGES = 999999  # No practical limit, scrape all pages

def extract_saints_from_page(soup):
    saints_data = []
    
    # Each saint is stored in a <tr> with an ID in the main table
    # Specifically, they are inside <table class="tbp"> -> <tr> with id
    rows = soup.find_all('tr', id=True)
    
    for row in rows:
        data = {}
        
        # 1. GCatholic ID
        data['gcatholic_id'] = row['id']
        
        # 2. Extract Name and Status
        name_p = row.find('p', class_='name')
        if name_p:
            zname = name_p.find('span', class_='zname')
            if zname:
                # Status (Saint, Blessed, etc.)
                zsaint = zname.find('span', class_='zsaint')
                if zsaint:
                    data['current_status'] = zsaint.get_text(strip=True)
                    zsaint.extract() # Remove from DOM so it doesn't pollute name
                
                # Order
                zorder = zname.find('a', class_='zorder')
                if zorder:
                    data['religious_order'] = zorder.get_text(strip=True)
                    zorder.extract() # Remove from DOM
                
                # Official Name
                raw_name = zname.get_text(separator=' ', strip=True)
                # Clean up trailing commas or spaces
                data['official_name'] = raw_name.strip(', ')
                
        # 3. Extract Details Table (Died, Feast, etc.)
        ntb = row.find('table', class_='ntb')
        if ntb:
            for info_row in ntb.find_all('tr'):
                cells = info_row.find_all('td')
                if len(cells) == 2:
                    label = cells[0].get_text(strip=True)
                    val_td = cells[1]
                    
                    if label == "Died:":
                        # Extract death place from znote
                        znote = val_td.find('span', class_='znote')
                        if znote:
                            place = znote.get_text(strip=True).strip('() ')
                            place = re.sub(r'[✝🩸]', '', place)
                            place = re.sub(r'(?i)(?:-|,|;)?\s*Age\s*\d+', '', place).strip('() ')
                            data['death_place'] = place
                            znote.extract()
                            
                        # Extract death date
                        date_text = val_td.get_text(strip=True)
                        date_text = re.sub(r'[✝🩸]', '', date_text)
                        date_text = re.sub(r'\(Age \d+\)', '', date_text).strip()
                        if date_text:
                            data['death_date_raw'] = date_text
                            
                    elif label == "Feast:":
                        # It might contain links, we just want the text "MM.DD"
                        feast_text = val_td.get_text(separator=' ', strip=True)
                        if feast_text:
                            data['feast_date_raw'] = feast_text
                            
        # 4. Extract Short Bio
        # It's usually the last <p class="indent">
        indent_ps = row.find_all('p', class_='indent')
        if indent_ps:
            # The bio is often the last one
            bio_p = indent_ps[-1]
            bio_text = bio_p.get_text(separator=' ', strip=True)
            data['short_bio'] = bio_text
            
            if "Doctor of the Church" in bio_text:
                data['is_doctor_of_church'] = True
            else:
                data['is_doctor_of_church'] = False
                
        if 'official_name' in data and data['official_name']:
            saints_data.append(data)
            
    return saints_data

def get_next_page(soup):
    next_link = soup.find('a', title="Next Page")
    if next_link and 'href' in next_link.attrs:
        return next_link['href']
    return None

def main():
    print(f"[*] Starting Saints Spider (Limit: {MAX_PAGES} pages)")
    
    current_page = START_URL
    pages_crawled = 0
    all_saints = []
    
    while current_page and pages_crawled < MAX_PAGES:
        # Some links in GC might not have .htm extension, append it if missing
        url_to_fetch = current_page
        if not url_to_fetch.endswith('.htm'):
            url_to_fetch += '.htm'
            
        full_url = BASE_URL + url_to_fetch
        print(f"[>] Crawling page {pages_crawled + 1}: {full_url}")
        
        headers = {'User-Agent': 'Mozilla/5.0'}
        try:
            response = requests.get(full_url, headers=headers, timeout=10)
            response.raise_for_status()
        except Exception as e:
            print(f"[!] Error fetching {full_url}: {e}")
            break
            
        soup = BeautifulSoup(response.text, 'html.parser')
        
        saints = extract_saints_from_page(soup)
        all_saints.extend(saints)
        print(f"    - Extracted {len(saints)} saints.")
        
        pages_crawled += 1
        
        # Find next page
        next_page = get_next_page(soup)
        if not next_page:
            print("    - No more pages found.")
            break
            
        current_page = next_page
        time.sleep(1) # Be polite
        
    print(f"\n=== SUCCESS: Scraped {len(all_saints)} saints across {pages_crawled} pages ===")
    
    # Save to JSON
    # Go up one level since scraper is inside /scraper
    out_path = '../data/saints.json'
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(all_saints, f, indent=4, ensure_ascii=False)
    
    print(f"[*] Data saved to {out_path}")

if __name__ == "__main__":
    main()