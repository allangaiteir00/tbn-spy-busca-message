import requests
from bs4 import BeautifulSoup
import sqlite3
import re

URL_INDEX = "https://amensagem.org/biblioteca/busca-mensagens/"
DB_NAME = "messages.db"

def init_db():
    # Database is initialized via schema.sql, but we can ensure it here
    conn = sqlite3.connect(DB_NAME)
    conn.execute("CREATE TABLE IF NOT EXISTS mensagem_indice (id INTEGER PRIMARY KEY AUTOINCREMENT, url TEXT UNIQUE NOT NULL, titulo TEXT NOT NULL, data_pregacao TEXT, link_upload TEXT, mapeado INTEGER DEFAULT 0, processado INTEGER DEFAULT 0, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)")
    conn.close()

def parse_date(date_str):
    # column-3 1947-0412 => ano de pregação -> ano-mes-dia
    # Format seems to be YYYY-MMDD
    match = re.search(r'(\d{4})-(\d{2})(\d{2})', date_str)
    if match:
        return f"{match.group(1)}-{match.group(2)}-{match.group(3)}"
    return date_str

def scrape_index():
    print(f"Fetching {URL_INDEX}...")
    response = requests.get(URL_INDEX)
    if response.status_code != 200:
        print(f"Error fetching page: {response.status_code}")
        return

    soup = BeautifulSoup(response.text, 'html.parser')
    table_body = soup.find('tbody', class_='row-striping')
    
    if not table_body:
        print("Table body with class 'row-striping' not found.")
        return

    rows = table_body.find_all('tr')
    msgs = []
    
    # Each row has a class like "row-2", "row-3", etc.
    # The user asked to take from row-2 onwards.
    # In BeautifulSoup find_all('tr') returns all rows. We can filter by class or index.
    # Looking at the image, row-1 seems to be the first one listed (A Fé É o Firme Fundamento).
    # Wait, the user said "começando do row-2 em diante".
    # Looking at the HTML in the second image:
    # <tr class="row-2">
    #   <td class="column-1">1</td>
    #   <td class="column-2"><a href="...">A Fé É o Firme Fundamento</a></td>
    #   <td class="column-3">1947-0412</td>
    #   ...
    
    for row in rows:
        row_class = row.get('class', [])
        # Check if the row class starts with 'row-' and the number is >= 2
        # Or just skip the first row if it's a header (but it's in tbody, so likely row-2 is the first data row)
        is_data_row = False
        for c in row_class:
            match = re.match(r'row-(\d+)', c)
            if match and int(match.group(1)) >= 2:
                is_data_row = True
                break
        
        if not is_data_row:
            continue

        cols = row.find_all('td')
        if len(cols) < 3:
            continue

        # Column-2: url and title
        col2 = cols[1] # index 1
        link = col2.find('a')
        if not link:
            continue
        
        url = link.get('href')
        titulo = link.get_text(strip=True)

        # Column-3: data_pregacao
        col3 = cols[2]
        data_raw = col3.get_text(strip=True)
        data_pregacao = parse_date(data_raw)

        # Column-4: link upload (optional)
        link_upload = None
        if len(cols) >= 4:
            col4 = cols[3]
            upload_a = col4.find('a')
            if upload_a:
                link_upload = upload_a.get('href')

        msgs.append({
            'url': url,
            'titulo': titulo,
            'data_pregacao': data_pregacao,
            'link_upload': link_upload
        })

    print(f"Found {len(msgs)} messages. Saving to database...")
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    count = 0
    for m in msgs:
        try:
            cursor.execute("""
                INSERT OR IGNORE INTO mensagem_indice (url, titulo, data_pregacao, link_upload)
                VALUES (?, ?, ?, ?)
            """, (m['url'], m['titulo'], m['data_pregacao'], m['link_upload']))
            if cursor.rowcount > 0:
                count += 1
        except Exception as e:
            print(f"Error inserting {m['url']}: {e}")
    
    conn.commit()
    conn.close()
    print(f"Inserted {count} new messages.")

if __name__ == "__main__":
    scrape_index()
