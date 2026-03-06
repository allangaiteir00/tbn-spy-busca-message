from django.db import models

class ScraperProvider(models.Model):
    name = models.CharField(max_length=100, unique=True)
    base_url = models.URLField(max_length=255)
    scraper_class = models.CharField(max_length=100, help_text="Nome da classe do scraper (ex: AMensagemScraper)")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Provedor de Scraper'
        verbose_name_plural = 'Provedores de Scraper'

    def __str__(self):
        return self.name

class MessageIndex(models.Model):
    provider = models.ForeignKey(ScraperProvider, related_name='messages', on_delete=models.CASCADE, null=True)
    url = models.URLField(unique=True)
    titulo = models.CharField(max_length=255)
    data_pregacao = models.CharField(max_length=50, null=True, blank=True)
    link_upload = models.URLField(null=True, blank=True)
    mapeado = models.BooleanField(default=False)
    processado = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'mensagem_indice'
        verbose_name = 'Índice de Mensagem'
        verbose_name_plural = 'Índices de Mensagens'

    def __str__(self):
        return self.titulo

class MessageParagraph(models.Model):
    message = models.ForeignKey(MessageIndex, related_name='paragraphs', on_delete=models.CASCADE)
    paragrafo_ordem = models.IntegerField()
    texto = models.TextField()

    class Meta:
        db_table = 'mensagem_conteudo'
        ordering = ['paragrafo_ordem']
        verbose_name = 'Parágrafo de Mensagem'
        verbose_name_plural = 'Parágrafos de Mensagens'

    def __str__(self):
        return f"{self.message.titulo} - P{self.paragrafo_ordem}"

class IntegrationLog(models.Model):
    message = models.ForeignKey(MessageIndex, on_delete=models.CASCADE)
    target = models.CharField(max_length=50, default='Holiric')
    status = models.CharField(max_length=20, choices=[('PENDING', 'Pendente'), ('SUCCESS', 'Sucesso'), ('FAILED', 'Falha')])
    response_payload = models.TextField(null=True, blank=True)
    synced_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Log de Integração'
        verbose_name_plural = 'Logs de Integração'
