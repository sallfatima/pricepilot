"""
Outil de recherche de sites web pour identifier les meilleures sources de prix GPU.
"""
import asyncio
import httpx
from typing import List, Dict, Any
from loguru import logger
from bs4 import BeautifulSoup


class SearchTool:
    """Outil pour rechercher des sites e-commerce pertinents."""
    
    def __init__(self):
        self.timeout = httpx.Timeout(10.0)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        # Sites e-commerce français connus
        self.known_retailers = {
            "ldlc": "https://www.ldlc.com",
            "materiel.net": "https://www.materiel.net",
            "topachat": "https://www.topachat.com",
            "amazon.fr": "https://www.amazon.fr",
            "rueducommerce": "https://www.rueducommerce.fr",
            "cdiscount": "https://www.cdiscount.com",
            "grosbill": "https://www.grosbill.com",
        }
    
    async def search(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """
        Recherche des sites pour une requête donnée.
        
        Args:
            query: Requête de recherche
            max_results: Nombre maximum de résultats
            
        Returns:
            Liste de sites avec URLs et métadonnées
        """
        logger.info(f"🔍 Recherche: {query}")
        
        try:
            # Méthode 1: Utiliser les sites connus
            known_results = await self._search_known_retailers(query)
            
            # Méthode 2: Recherche DuckDuckGo (pas de quota)
            ddg_results = await self._search_duckduckgo(query, max_results)
            
            # Combiner les résultats
            all_results = known_results + ddg_results
            
            # Dédupliquer
            unique_results = self._deduplicate(all_results)
            
            return unique_results[:max_results]
        
        except Exception as e:
            logger.error(f"❌ Erreur de recherche: {e}")
            return []
    
    async def _search_known_retailers(self, query: str) -> List[Dict[str, Any]]:
        """Recherche dans les retailers connus."""
        results = []
        
        # Construire des URLs de recherche pour chaque retailer
        for name, base_url in self.known_retailers.items():
            search_url = self._build_search_url(base_url, query, name)
            if search_url:
                results.append({
                    "title": f"{name} - {query}",
                    "url": search_url,
                    "source": name,
                    "type": "known_retailer"
                })
        
        return results
    
    def _build_search_url(self, base_url: str, query: str, site_name: str) -> str:
        """Construit une URL de recherche pour un site donné."""
        query_encoded = query.replace(" ", "+")
        
        # Patterns de recherche par site
        search_patterns = {
            "ldlc": f"{base_url}/recherche/{query_encoded}",
            "materiel.net": f"{base_url}/recherche/{query_encoded}",
            "topachat": f"{base_url}/recherche/{query_encoded}",
            "amazon.fr": f"{base_url}/s?k={query_encoded}",
            "rueducommerce": f"{base_url}/recherche/{query_encoded}",
            "cdiscount": f"{base_url}/search/?q={query_encoded}",
            "grosbill": f"{base_url}/recherche/{query_encoded}",
        }
        
        return search_patterns.get(site_name, base_url)
    
    async def _search_duckduckgo(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """
        Recherche via DuckDuckGo (sans API key requise).
        """
        results = []
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout, headers=self.headers) as client:
                # DuckDuckGo HTML search
                url = f"https://html.duckduckgo.com/html/?q={query}"
                
                response = await client.get(url)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Parser les résultats
                for result in soup.select('.result__a')[:max_results]:
                    title = result.get_text(strip=True)
                    href = result.get('href', '')
                    
                    if href and 'uddg' in href:
                        # Extraire l'URL réelle depuis le lien DDG
                        import urllib.parse
                        parsed = urllib.parse.parse_qs(
                            urllib.parse.urlparse(href).query
                        )
                        actual_url = parsed.get('uddg', [''])[0]
                        
                        if actual_url:
                            results.append({
                                "title": title,
                                "url": actual_url,
                                "source": "duckduckgo",
                                "type": "search_result"
                            })
        
        except Exception as e:
            logger.warning(f"⚠️ Recherche DuckDuckGo échouée: {e}")
        
        return results
    
    def _deduplicate(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Déduplique les résultats par domaine."""
        seen_domains = set()
        unique = []
        
        for result in results:
            domain = self._extract_domain(result.get("url", ""))
            if domain and domain not in seen_domains:
                seen_domains.add(domain)
                unique.append(result)
        
        return unique
    
    def _extract_domain(self, url: str) -> str:
        """Extrait le domaine d'une URL."""
        from urllib.parse import urlparse
        try:
            parsed = urlparse(url)
            return parsed.netloc
        except:
            return ""
    
    async def validate_url(self, url: str) -> bool:
        """Valide qu'une URL est accessible."""
        try:
            async with httpx.AsyncClient(timeout=self.timeout, headers=self.headers) as client:
                response = await client.head(url, follow_redirects=True)
                return response.status_code < 400
        except:
            return False
