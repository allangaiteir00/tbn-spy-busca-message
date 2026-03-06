from abc import ABC, abstractmethod
from typing import List, Dict, Optional


class BaseScraper(ABC):
    """
    Interface base para todos os scrapers.
    Cada novo provedor deve implementar esta interface.
    """

    @abstractmethod
    def get_index(self) -> List[Dict]:
        """
        Retorna uma lista de dicionários com os dados do índice.
        Cada dicionário deve conter: url, titulo, data_pregacao, link_upload
        """
        raise NotImplementedError

    @abstractmethod
    def get_content(self, url: str) -> List[str]:
        """
        Dado um URL de mensagem, retorna uma lista de parágrafos (strings).
        """
        raise NotImplementedError
