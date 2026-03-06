import re
import time
import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Optional

from apps.messages_scraper.scrapers.base import BaseScraper


class AMensagemScraper(BaseScraper):
    """
    Scraper específico para o site https://amensagem.org
    """

    INDEX_URL = "https://amensagem.org/biblioteca/busca-mensagens/"

    def get_index(self) -> List[Dict]:
        print(f"[AMensagemScraper] Fetching index from {self.INDEX_URL}...")
        response = requests.get(self.INDEX_URL, timeout=30)
        if response.status_code != 200:
            print(f"[AMensagemScraper] Error fetching page: {response.status_code}")
            return []

        soup = BeautifulSoup(response.text, 'html.parser')
        table_body = soup.find('tbody', class_='row-striping')

        if not table_body:
            print("[AMensagemScraper] Table body not found.")
            return []

        results = []
        for row in table_body.find_all('tr'):
            row_class = row.get('class', [])
            is_data_row = any(
                re.match(r'row-(\d+)', c) and int(re.match(r'row-(\d+)', c).group(1)) >= 2
                for c in row_class
            )
            if not is_data_row:
                continue

            cols = row.find_all('td')
            if len(cols) < 3:
                continue

            link = cols[1].find('a')
            if not link:
                continue

            url = link.get('href')
            titulo = link.get_text(strip=True)
            data_raw = cols[2].get_text(strip=True)
            data_pregacao = self._parse_date(data_raw)

            link_upload = None
            if len(cols) >= 4:
                upload_a = cols[3].find('a')
                if upload_a:
                    link_upload = upload_a.get('href')

            results.append({
                'url': url,
                'titulo': titulo,
                'data_pregacao': data_pregacao,
                'link_upload': link_upload,
            })

        return results

    def get_content(self, url: str) -> List[str]:
        time.sleep(0.5)
        response = requests.get(url, timeout=30)
        if response.status_code != 200:
            print(f"[AMensagemScraper] Error fetching {url}: {response.status_code}")
            return []

        soup = BeautifulSoup(response.text, 'html.parser')
        content_div = soup.find('div', class_='entry-content')

        if not content_div:
            print(f"[AMensagemScraper] No entry-content for {url}")
            return []

        for tag in content_div(['script', 'style', 'audio']):
            tag.decompose()

        paragraphs = content_div.find_all('p', recursive=False)
        if not paragraphs:
            paragraphs = content_div.find_all('p')

        return [
            p.get_text(separator="\n", strip=True)
            for p in paragraphs
            if p.get_text(strip=True)
        ]

    def _parse_date(self, date_str: str) -> Optional[str]:
        match = re.search(r'(\d{4})-(\d{2})(\d{2})', date_str)
        if match:
            return f"{match.group(1)}-{match.group(2)}-{match.group(3)}"
        return date_str
