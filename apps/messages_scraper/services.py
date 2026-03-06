import io
import os
import json
import time
import zipfile
from typing import Optional

from apps.messages_scraper.models import MessageIndex, MessageParagraph, ScraperProvider, IntegrationLog


# ─────────────────────────────────────────────
# Helper: split text into stanzas by word count
# ─────────────────────────────────────────────
def split_into_stanzas(text: str, max_words: int) -> list[str]:
    words = text.split()
    if len(words) <= max_words:
        return [text]
    stanzas = []
    for i in range(0, len(words), max_words):
        chunk = " ".join(words[i:i + max_words])
        if i + max_words < len(words):
            chunk += " ..."
        stanzas.append(chunk)
    return stanzas


# ─────────────────────────────────────────────
# Scraper Factory
# ─────────────────────────────────────────────
def get_scraper_for_provider(provider: ScraperProvider):
    """Loads and returns the correct scraper based on provider.scraper_class."""
    import importlib
    module = importlib.import_module(f"apps.messages_scraper.scrapers.{provider.scraper_class.lower().replace('scraper', '').rstrip('_')}")
    cls = getattr(module, provider.scraper_class)
    return cls()


# ─────────────────────────────────────────────
# Scrape Index Service
# ─────────────────────────────────────────────
class ScrapeIndexService:
    def execute(self, provider: ScraperProvider) -> int:
        scraper = get_scraper_for_provider(provider)
        rows = scraper.get_index()
        count = 0
        for row in rows:
            _, created = MessageIndex.objects.get_or_create(
                url=row['url'],
                defaults={
                    'provider': provider,
                    'titulo': row['titulo'],
                    'data_pregacao': row.get('data_pregacao'),
                    'link_upload': row.get('link_upload'),
                }
            )
            if created:
                count += 1
        print(f"[ScrapeIndexService] New messages: {count}")
        return count


# ─────────────────────────────────────────────
# Scrape Content Service
# ─────────────────────────────────────────────
class ScrapeContentService:
    def execute(self, provider: ScraperProvider, limit: Optional[int] = None) -> int:
        scraper = get_scraper_for_provider(provider)
        messages = MessageIndex.objects.filter(provider=provider, mapeado=False)
        if limit:
            messages = messages[:limit]

        total = 0
        for message in messages:
            print(f"[ScrapeContentService] Processing: {message.titulo}")
            try:
                paragraphs = scraper.get_content(message.url)
                para_objs = [
                    MessageParagraph(message=message, paragrafo_ordem=i + 1, texto=p)
                    for i, p in enumerate(paragraphs)
                ]
                if para_objs:
                    MessageParagraph.objects.bulk_create(para_objs)
                message.mapeado = True
                message.save()
                total += 1
            except Exception as e:
                print(f"[ScrapeContentService] Error: {e}")

        return total


# ─────────────────────────────────────────────
# Export Service (browser or filesystem)
# ─────────────────────────────────────────────
class ExportService:
    def build_data(self, provider_id: Optional[int] = None) -> list:
        qs = MessageIndex.objects.filter(mapeado=True)
        if provider_id:
            qs = qs.filter(provider_id=provider_id)

        result = []
        for m in qs:
            result.append({
                'id': m.id,
                'url': m.url,
                'titulo': m.titulo,
                'data_pregacao': m.data_pregacao,
                'link_upload': m.link_upload,
                'paragraphs': list(
                    m.paragraphs.values_list('texto', flat=True).order_by('paragrafo_ordem')
                ),
            })
        return result

    def to_json_bytes(self, provider_id: Optional[int] = None) -> bytes:
        data = self.build_data(provider_id)
        return json.dumps(data, ensure_ascii=False, indent=2).encode('utf-8')

    def to_txt_zip_bytes(self, provider_id: Optional[int] = None, max_words: int = 120) -> bytes:
        data = self.build_data(provider_id)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
            for m in data:
                if not m['paragraphs']:
                    continue
                stanzas = []
                for p in m['paragraphs']:
                    stanzas.extend(split_into_stanzas(p, max_words))
                content = "\n\n".join(stanzas)
                safe = "".join(c if c.isalnum() else "_" for c in m['titulo'])
                zf.writestr(f"{m['id']}_{safe}.txt", content)
        return buf.getvalue()

    def to_single_txt_bytes(self, message: MessageIndex, max_words: int = 120) -> bytes:
        stanzas = []
        for p in message.paragraphs.all().order_by('paragrafo_ordem'):
            stanzas.extend(split_into_stanzas(p.texto, max_words))
        return "\n\n".join(stanzas).encode('utf-8')

    def to_single_json_bytes(self, message: MessageIndex) -> bytes:
        data = {
            'id': message.id,
            'titulo': message.titulo,
            'url': message.url,
            'data_pregacao': message.data_pregacao,
            'paragraphs': list(
                message.paragraphs.values_list('texto', flat=True).order_by('paragrafo_ordem')
            ),
        }
        return json.dumps(data, ensure_ascii=False, indent=2).encode('utf-8')


# ─────────────────────────────────────────────
# Holiric Integration Service
# ─────────────────────────────────────────────
class HoliricIntegrationService:
    """
    Envia mensagens mapeadas para a API do Holiric.
    Configure HOLIRIC_API_URL e HOLIRIC_API_KEY no .env/.settings.
    """

    def __init__(self, api_url: str, api_key: str, max_words: int = 120):
        self.api_url = api_url
        self.api_key = api_key
        self.max_words = max_words

    def sync(self, provider_id: Optional[int] = None) -> dict:
        import requests as req

        qs = MessageIndex.objects.filter(mapeado=True)
        if provider_id:
            qs = qs.filter(provider_id=provider_id)

        success, failed = 0, 0
        for message in qs:
            stanzas = []
            for p in message.paragraphs.all().order_by('paragrafo_ordem'):
                stanzas.extend(split_into_stanzas(p.texto, self.max_words))

            payload = {
                'title': message.titulo,
                'url': message.url,
                'date': message.data_pregacao,
                'content': stanzas,
            }

            try:
                r = req.post(
                    self.api_url,
                    json=payload,
                    headers={'Authorization': f'Bearer {self.api_key}'},
                    timeout=15,
                )
                status = 'SUCCESS' if r.status_code < 400 else 'FAILED'
                IntegrationLog.objects.update_or_create(
                    message=message,
                    target='Holiric',
                    defaults={'status': status, 'response_payload': r.text[:1000]},
                )
                if status == 'SUCCESS':
                    message.processado = True
                    message.save()
                    success += 1
                else:
                    failed += 1
            except Exception as e:
                IntegrationLog.objects.update_or_create(
                    message=message,
                    target='Holiric',
                    defaults={'status': 'FAILED', 'response_payload': str(e)},
                )
                failed += 1

        return {'synced': success, 'failed': failed}
