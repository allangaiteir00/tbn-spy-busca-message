import sqlite3
import json
import os

DB_NAME = "messages.db"

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def export_index_json(filename="messages_index.json"):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, url, titulo, data_pregacao, link_upload, mapeado FROM mensagem_indice")
    rows = cursor.fetchall()
    
    data = [dict(row) for row in rows]
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    
    conn.close()
    print(f"Exported index to {filename}")

def split_text_by_words(text, max_words=120):
    words = text.split()
    if len(words) <= max_words:
        return [text]
    
    chunks = []
    for i in range(0, len(words), max_words):
        chunk = " ".join(words[i:i + max_words])
        if i + max_words < len(words):
            chunk += " ..."
        chunks.append(chunk)
    return chunks

def export_message_txt(msg_id, output_dir="exports", max_words_per_paragraph=120):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get message info
    cursor.execute("SELECT titulo FROM mensagem_indice WHERE id = ?", (msg_id,))
    msg_info = cursor.fetchone()
    if not msg_info:
        print(f"Message ID {msg_id} not found.")
        conn.close()
        return
    
    titulo = msg_info['titulo']
    
    # Get paragraphs
    cursor.execute("SELECT texto FROM mensagem_conteudo WHERE indice_id = ? ORDER BY paragrafo_ordem", (msg_id,))
    paragraphs = cursor.fetchall()
    
    if not paragraphs:
        print(f"No content found for Message ID {msg_id}")
        conn.close()
        return
    
    # Sanitize filename
    safe_title = "".join([c if c.isalnum() else "_" for c in titulo])
    filename = os.path.join(output_dir, f"{msg_id}_{safe_title}.txt")
    
    final_paragraphs = []
    for p in paragraphs:
        chunks = split_text_by_words(p['texto'], max_words_per_paragraph)
        final_paragraphs.extend(chunks)
    
    content = "\n\n".join(final_paragraphs)
    
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(content)
    
    conn.close()
    print(f"Exported message to {filename} (Split by {max_words_per_paragraph} words)")

def export_all_to_json(filename="messages_full.json"):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get ALL messages from index
    cursor.execute("SELECT id, url, titulo, data_pregacao, mapeado FROM mensagem_indice")
    messages = cursor.fetchall()
    
    full_data = []
    for m in messages:
        msg_dict = dict(m)
        if m['mapeado'] == 1:
            cursor.execute("SELECT texto FROM mensagem_conteudo WHERE indice_id = ? ORDER BY paragrafo_ordem", (m['id'],))
            paras = cursor.fetchall()
            msg_dict['conteudo'] = [p['texto'] for p in paras]
        else:
            msg_dict['conteudo'] = []
        full_data.append(msg_dict)
        
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(full_data, f, ensure_ascii=False, indent=4)
        
    conn.close()
    print(f"Exported all index messages ({len(full_data)} items) to {filename}")

def export_txt_from_json(json_file="messages_full.json", output_dir="exports", max_words_per_paragraph=120):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    if not os.path.exists(json_file):
        print(f"Error: {json_file} not found. Run 'export' with JSON format first.")
        return

    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    count = 0
    for m in data:
        if not m.get('conteudo'):
            continue
            
        msg_id = m['id']
        titulo = m['titulo']
        
        # Sanitize filename
        safe_title = "".join([c if c.isalnum() else "_" for c in titulo])
        filename = os.path.join(output_dir, f"{msg_id}_{safe_title}.txt")
        
        final_paragraphs = []
        for p_text in m['conteudo']:
            chunks = split_text_by_words(p_text, max_words_per_paragraph)
            final_paragraphs.extend(chunks)
        
        content = "\n\n".join(final_paragraphs)
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(content)
        
        count += 1
    
    print(f"Exported {count} messages from {json_file} to {output_dir}/ (Split by {max_words_per_paragraph} words)")

if __name__ == "__main__":
    # Example usage
    export_index_json()
    # Export first few processed messages as TXT
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM mensagem_indice WHERE mapeado = 1 LIMIT 5")
    processed_ids = cursor.fetchall()
    conn.close()
    
    for (pid,) in processed_ids:
        export_message_txt(pid)
    
    export_all_to_json()
