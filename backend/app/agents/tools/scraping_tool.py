"""
Outil de scraping intelligent avec retry automatique et auto-correction.
"""
import asyncio
import httpx
from typing import Dict, Any, List, Optional
from bs4 import BeautifulSoup
from loguru import logger
import re
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

from app.models.gpu_models import PriceDataPoint


class ScrapingTool:
    """Outil de scraping intelligent avec auto-correction."""
    
    def __init__(self):
        self.timeout = httpx.Timeout(30.0)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7",
        }
        
        # Patterns de prix pour différents sites
        self.price_patterns = {
            "ldlc": {
                "selectors": [".price", ".prix", "[itemprop='price']"],
                "regex": r"(\d+(?:[.,]\d+)?)"
            },
            "amazon": {
                "selectors": [".a-price-whole", "[data-a-color='price']"],
                "regex": r"(\d+(?:[.,]\d+)?)"
            },
            "materiel.net": {
                "selectors": [".price-tag", ".prix-produit"],
                "regex": r"(\d+(?:[.,]\d+)?)"
            },
            "generic": {
                "selectors": [
                    "[itemprop='price']",
                    ".price",
                    ".prix",
                    "[class*='price']",
                    "[id*='price']"
                ],
                "regex": r"(\d+(?:[.,]\d+)?)"
            }
        }
    
    async def scrape_with_retry(
        self,
        url: str,
        gpu_model: str,
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """
        Scrape avec retry automatique et stratégies multiples.
        
        Args:
            url: URL à scraper
            gpu_model: Modèle de GPU recherché
            max_retries: Nombre maximum de tentatives
            
        Returns:
            Résultat du scraping avec données ou erreur
        """
        logger.info(f"🕷️  Scraping: {url} pour {gpu_model}")
        
        for attempt in range(max_retries):
            try:
                result = await self._scrape_attempt(url, gpu_model, attempt)
                
                if result["success"]:
                    logger.info(f"✅ Scraping réussi: {url}")
                    return result
                else:
                    logger.warning(f"⚠️ Tentative {attempt+1}/{max_retries} échouée")
                    
                    # Auto-correction: changer de stratégie
                    await asyncio.sleep(2 ** attempt)  # Backoff exponentiel
            
            except Exception as e:
                logger.error(f"❌ Erreur tentative {attempt+1}: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)
        
        return {
            "url": url,
            "gpu_model": gpu_model,
            "success": False,
            "error": "Toutes les tentatives ont échoué",
            "data": None,
            "retry_count": max_retries
        }
    
    async def _scrape_attempt(
        self,
        url: str,
        gpu_model: str,
        attempt: int
    ) -> Dict[str, Any]:
        """Tentative de scraping unique."""
        
        try:
            # Stratégie 1: HTML parsing classique
            if attempt == 0:
                return await self._scrape_html(url, gpu_model)
            
            # Stratégie 2: Playwright pour JS rendering (si nécessaire)
            elif attempt == 1:
                return await self._scrape_with_playwright(url, gpu_model)
            
            # Stratégie 3: Sélecteurs alternatifs
            else:
                return await self._scrape_html_fallback(url, gpu_model)
        
        except Exception as e:
            return {
                "url": url,
                "gpu_model": gpu_model,
                "success": False,
                "error": str(e),
                "data": None,
                "retry_count": attempt
            }
    
    async def _scrape_html(
        self,
        url: str,
        gpu_model: str
    ) -> Dict[str, Any]:
        """Scraping HTML classique."""
        
        async with httpx.AsyncClient(
            timeout=self.timeout,
            headers=self.headers,
            follow_redirects=True
        ) as client:
            
            response = await client.get(url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Détecter le site
            domain = self._extract_domain(url)
            site_name = self._identify_site(domain)
            
            # Extraire les prix
            prices = await self._extract_prices(soup, site_name)
            
            if not prices:
                return {
                    "url": url,
                    "gpu_model": gpu_model,
                    "success": False,
                    "error": "Aucun prix trouvé",
                    "data": None,
                    "retry_count": 0
                }
            
            # Filtrer les prix pertinents pour le GPU
            relevant_prices = self._filter_prices_for_gpu(prices, gpu_model, soup)
            
            return {
                "url": url,
                "gpu_model": gpu_model,
                "success": True,
                "data": relevant_prices,
                "site_name": site_name,
                "retry_count": 0
            }
    
    async def _scrape_with_playwright(
        self,
        url: str,
        gpu_model: str
    ) -> Dict[str, Any]:
        """
        Scraping avec Playwright pour les sites avec JS.
        """
        try:
            from playwright.async_api import async_playwright
            
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                
                await page.goto(url, wait_until="networkidle")
                
                # Attendre que le contenu se charge
                await page.wait_for_timeout(2000)
                
                # Récupérer le HTML
                html = await page.content()
                await browser.close()
                
                soup = BeautifulSoup(html, 'html.parser')
                
                domain = self._extract_domain(url)
                site_name = self._identify_site(domain)
                
                prices = await self._extract_prices(soup, site_name)
                relevant_prices = self._filter_prices_for_gpu(prices, gpu_model, soup)
                
                return {
                    "url": url,
                    "gpu_model": gpu_model,
                    "success": bool(relevant_prices),
                    "data": relevant_prices,
                    "site_name": site_name,
                    "method": "playwright",
                    "retry_count": 1
                }
        
        except ImportError:
            logger.warning("⚠️ Playwright non disponible, fallback sur HTML")
            return await self._scrape_html_fallback(url, gpu_model)
        except Exception as e:
            logger.error(f"❌ Playwright error: {e}")
            return await self._scrape_html_fallback(url, gpu_model)
    
    async def _scrape_html_fallback(
        self,
        url: str,
        gpu_model: str
    ) -> Dict[str, Any]:
        """Fallback avec sélecteurs alternatifs."""
        # Similar à _scrape_html mais avec sélecteurs plus agressifs
        return await self._scrape_html(url, gpu_model)
    
    async def _extract_prices(
        self,
        soup: BeautifulSoup,
        site_name: str
    ) -> List[Dict[str, Any]]:
        """Extrait tous les prix de la page."""
        prices = []
        
        # Récupérer les patterns pour ce site
        patterns = self.price_patterns.get(site_name, self.price_patterns["generic"])
        
        # Essayer chaque sélecteur
        for selector in patterns["selectors"]:
            elements = soup.select(selector)
            
            for element in elements:
                text = element.get_text(strip=True)
                
                # Extraire le prix avec regex
                matches = re.findall(patterns["regex"], text)
                
                for match in matches:
                    try:
                        # Convertir en float (gérer virgule et point)
                        price_str = match.replace(',', '.')
                        price = float(price_str)
                        
                        # Filtre de sanité (prix GPU entre 100 et 5000€)
                        if 100 <= price <= 5000:
                            prices.append({
                                "price": price,
                                "text": text,
                                "selector": selector
                            })
                    except ValueError:
                        continue
        
        return prices
    
    def _filter_prices_for_gpu(
        self,
        prices: List[Dict[str, Any]],
        gpu_model: str,
        soup: BeautifulSoup
    ) -> List[PriceDataPoint]:
        """
        Filtre les prix pertinents pour le modèle de GPU recherché.
        """
        filtered = []
        
        # Extraire les mots-clés du GPU
        gpu_keywords = gpu_model.lower().split()
        
        for price_data in prices:
            # Chercher le contexte autour du prix
            context = self._get_price_context(soup, price_data["text"])
            context_lower = context.lower()
            
            # Vérifier si le GPU est mentionné dans le contexte
            relevance_score = 0
            for keyword in gpu_keywords:
                if keyword in context_lower:
                    relevance_score += 1
            
            # Si pertinent, créer un PriceDataPoint
            if relevance_score >= len(gpu_keywords) * 0.5:  # Au moins 50% des mots-clés
                filtered.append(price_data)
        
        # Convertir en PriceDataPoint
        result = []
        for data in filtered[:3]:  # Max 3 prix par page
            result.append(PriceDataPoint(
                source_name=soup.title.string if soup.title else "Unknown",
                source_url="",  # À remplir plus tard
                price=data["price"],
                currency="EUR"
            ))
        
        return result
    
    def _get_price_context(self, soup: BeautifulSoup, price_text: str) -> str:
        """Récupère le contexte autour d'un prix."""
        # Chercher l'élément contenant le prix
        for element in soup.find_all(string=re.compile(re.escape(price_text))):
            parent = element.parent
            if parent:
                # Récupérer le texte des éléments voisins
                siblings = parent.find_all_next(limit=3)
                context_parts = [parent.get_text(strip=True)]
                context_parts.extend([s.get_text(strip=True) for s in siblings])
                return " ".join(context_parts)[:500]  # Limiter à 500 chars
        
        return ""
    
    def _extract_domain(self, url: str) -> str:
        """Extrait le domaine d'une URL."""
        from urllib.parse import urlparse
        try:
            return urlparse(url).netloc
        except:
            return ""
    
    def _identify_site(self, domain: str) -> str:
        """Identifie le nom du site à partir du domaine."""
        domain_lower = domain.lower()
        
        for site_name in ["ldlc", "amazon", "materiel", "topachat", "cdiscount"]:
            if site_name in domain_lower:
                return site_name
        
        return "generic"
    
    async def test_selectors(self, url: str) -> Dict[str, Any]:
        """
        Teste tous les sélecteurs possibles sur une URL.
        Utile pour le debug et l'amélioration.
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout, headers=self.headers) as client:
                response = await client.get(url)
                soup = BeautifulSoup(response.text, 'html.parser')
                
                results = {}
                for site_name, patterns in self.price_patterns.items():
                    results[site_name] = []
                    for selector in patterns["selectors"]:
                        elements = soup.select(selector)
                        results[site_name].append({
                            "selector": selector,
                            "found": len(elements),
                            "samples": [e.get_text(strip=True)[:100] for e in elements[:3]]
                        })
                
                return {
                    "success": True,
                    "url": url,
                    "results": results
                }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
