import requests
from bs4 import BeautifulSoup
import sqlite3
import time

DB_NAME = "messages.db"

def scrape_content(limit=None):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Get unmapped messages
    query = "SELECT id, url, titulo FROM mensagem_indice WHERE mapeado = 0"
    if limit:
        query += f" LIMIT {limit}"
    
    cursor.execute(query)
    messages = cursor.fetchall()
    
    if not messages:
        print("No unmapped messages found.")
        conn.close()
        return

    print(f"Found {len(messages)} messages to map.")
    
    for msg_id, url, titulo in messages:
        print(f"Processing ({msg_id}): {titulo} - {url}")
        try:
            response = requests.get(url, timeout=30)
            if response.status_code != 200:
                print(f"  Error fetching {url}: {response.status_code}")
                continue
            
            soup = BeautifulSoup(response.text, 'html.parser')
            content_div = soup.find('div', class_='entry-content')
            
            if not content_div:
                print(f"  Entry content not found for {url}")
                continue
            
            # Remove the audio player if it exists
            player = content_div.find('div', class_='mejs-container')
            if player:
                player.decompose()
            
            # Also remove any script tags or other non-text elements
            for tag in content_div(['script', 'style', 'audio']):
                tag.decompose()

            # Find all paragraphs
            # Sometimes the text is directly in the div or in p tags
            paragraphs = content_div.find_all('p', recursive=False)
            
            # If no direct p tags, try to find all p tags
            if not paragraphs:
                paragraphs = content_div.find_all('p')
            
            # Extract text from paragraphs
            text_data = []
            for i, p in enumerate(paragraphs):
                text = p.get_text(separator="\n", strip=True)
                if text:
                    text_data.append((msg_id, i + 1, text))
            
            if text_data:
                # Insert paragraphs
                cursor.executemany("""
                    INSERT INTO mensagem_conteudo (indice_id, paragrafo_ordem, texto)
                    VALUES (?, ?, ?)
                """, text_data)
                
                # Update mapeado flag
                cursor.execute("UPDATE mensagem_indice SET mapeado = 1 WHERE id = ?", (msg_id,))
                conn.commit()
                print(f"  Saved {len(text_data)} paragraphs.")
            else:
                print(f"  No text paragraphs found for {url}")
                # Mark as mapped even if empty to avoid infinite loop? 
                # Or maybe better leave as 0 and investigate.
                # For now let's mark as 1 to progress.
                cursor.execute("UPDATE mensagem_indice SET mapeado = 1 WHERE id = ?", (msg_id,))
                conn.commit()

            # Be nice to the server
            time.sleep(0.5)
            
        except Exception as e:
            print(f"  Error processing {url}: {e}")
            conn.rollback()

    conn.close()
    print("Content scraping completed.")

if __name__ == "__main__":
    scrape_content()
