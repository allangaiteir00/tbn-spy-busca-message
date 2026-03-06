import argparse
import sys
from scraper_index import scrape_index
from scraper_content import scrape_content
from exporter import export_index_json, export_message_txt, export_all_to_json, get_db_connection, export_txt_from_json

def main():
    parser = argparse.ArgumentParser(description="WMB Message Scraper & Exporter CLI")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Command: index
    subparsers.add_parser("index", help="Scrape the message index from the website")

    # Command: content
    content_parser = subparsers.add_parser("content", help="Scrape content for unmapped messages")
    content_parser.add_argument("--limit", type=int, help="Limit the number of messages to scrape")

    # Command: export
    export_parser = subparsers.add_parser("export", help="Export messages to JSON/TXT")
    export_parser.add_argument("--words", type=int, default=120, help="Max words per paragraph chunk (default: 120)")
    export_parser.add_argument("--format", choices=["json", "txt", "all"], default="all", help="Export format")

    args = parser.parse_args()

    if args.command == "index":
        print("Starting index scraping...")
        scrape_index()
    
    elif args.command == "content":
        print(f"Starting content scraping (Limit: {args.limit if args.limit else 'None'})...")
        # Note: scraper_content.py would need a small update to accept a limit
        scrape_content(limit=args.limit)
        
    elif args.command == "export":
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check counts
        cursor.execute("SELECT count(*) FROM mensagem_indice WHERE mapeado = 1")
        mapped_count = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM mensagem_indice WHERE mapeado = 0")
        unmapped_count = cursor.fetchone()[0]
        
        if mapped_count == 0:
            print("No messages have been captured yet. Please run 'py cli.py content' first.")
            conn.close()
            return
            
        print(f"Exporting data (Words per chunk: {args.words})...")
        print(f"Status: {mapped_count} messages captured, {unmapped_count} pending.")
        
        if args.format in ["json", "all"]:
            export_index_json()
            export_all_to_json()
        
        if args.format in ["txt", "all"]:
            export_txt_from_json("messages_full.json", "exports", max_words_per_paragraph=args.words)
        
        if unmapped_count > 0:
            print(f"\nTIP: There are still {unmapped_count} messages without content in the database.")
            print("Run 'py cli.py content' to capture them before exporting again.")
        
        conn.close()

    else:
        parser.print_help()

if __name__ == "__main__":
    main()
