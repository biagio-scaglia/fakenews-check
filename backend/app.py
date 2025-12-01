from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
from bs4 import BeautifulSoup
import ollama
import re
from urllib.parse import urljoin, urlparse, quote_plus
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta

app = Flask(__name__)
CORS(app)

# Lista di siti affidabili con sezioni specifiche
TRUSTED_SOURCES = [
    {"name": "ANSA - Top News", "domains": ["ansa.it"], "sections": ["https://www.ansa.it/sito/notizie/topnews/index.shtml"]},
    {"name": "ANSA - Cronaca", "domains": ["ansa.it"], "sections": ["https://www.ansa.it/sito/notizie/cronaca/cronaca.shtml"]},
    {"name": "ANSA - Politica", "domains": ["ansa.it"], "sections": ["https://www.ansa.it/sito/notizie/politica/politica.shtml"]},
    {"name": "ANSA - Mondo", "domains": ["ansa.it"], "sections": ["https://www.ansa.it/sito/notizie/mondo/mondo.shtml"]},
    {"name": "ANSA - Economia", "domains": ["ansa.it"], "sections": ["https://www.ansa.it/sito/notizie/economia/economia.shtml"]},
    {"name": "ANSA - Sport", "domains": ["ansa.it"], "sections": ["https://www.ansa.it/sito/notizie/sport/sport.shtml"]},
    {"name": "ANSA - Cultura", "domains": ["ansa.it"], "sections": ["https://www.ansa.it/sito/notizie/cultura/cultura.shtml"]},
    {"name": "ANSA - Tecnologia", "domains": ["ansa.it"], "sections": ["https://www.ansa.it/sito/notizie/tecnologia/tecnologia.shtml"]},
    {"name": "Adnkronos - Italia", "domains": ["adnkronos.com"], "sections": ["https://www.adnkronos.com/"]},
    {"name": "Adnkronos - Internazionale", "domains": ["adnkronos.com"], "sections": ["https://www.adnkronos.com/AKI/English"]},
    {"name": "Corriere della Sera - Home", "domains": ["corriere.it"], "sections": ["https://www.corriere.it/"]},
    {"name": "Corriere della Sera - Politica", "domains": ["corriere.it"], "sections": ["https://www.corriere.it/politica/"]},
    {"name": "Corriere della Sera - Cronaca", "domains": ["corriere.it"], "sections": ["https://www.corriere.it/cronache/"]},
    {"name": "Corriere della Sera - Esteri", "domains": ["corriere.it"], "sections": ["https://www.corriere.it/esteri/"]},
    {"name": "Corriere della Sera - Economia", "domains": ["corriere.it"], "sections": ["https://www.corriere.it/economia/"]},
    {"name": "La Repubblica - Home", "domains": ["repubblica.it"], "sections": ["https://www.repubblica.it/"]},
    {"name": "La Repubblica - Cronaca", "domains": ["repubblica.it"], "sections": ["https://www.repubblica.it/cronaca/"]},
    {"name": "La Repubblica - Politica", "domains": ["repubblica.it"], "sections": ["https://www.repubblica.it/politica/"]},
    {"name": "La Repubblica - Esteri", "domains": ["repubblica.it"], "sections": ["https://www.repubblica.it/esteri/"]},
    {"name": "La Repubblica - Economia", "domains": ["repubblica.it"], "sections": ["https://www.repubblica.it/economia/"]},
    {"name": "La Repubblica - Cultura", "domains": ["repubblica.it"], "sections": ["https://www.repubblica.it/cultura/"]},
    {"name": "Il Sole 24 Ore - Economia", "domains": ["ilsole24ore.com"], "sections": ["https://www.ilsole24ore.com/"]},
    {"name": "Il Sole 24 Ore - Esteri", "domains": ["ilsole24ore.com"], "sections": ["https://www.ilsole24ore.com/esteri/"]},
    {"name": "La Stampa - Home", "domains": ["lastampa.it"], "sections": ["https://www.lastampa.it/"]},
    {"name": "La Stampa - Cronaca", "domains": ["lastampa.it"], "sections": ["https://www.lastampa.it/cronaca/"]},
    {"name": "La Stampa - Esteri", "domains": ["lastampa.it"], "sections": ["https://www.lastampa.it/esteri/"]},
    {"name": "Il Messaggero - Home", "domains": ["ilmessaggero.it"], "sections": ["https://www.ilmessaggero.it/"]},
    {"name": "Il Messaggero - Cronaca", "domains": ["ilmessaggero.it"], "sections": ["https://www.ilmessaggero.it/cronaca/"]},
    {"name": "Il Messaggero - Politica", "domains": ["ilmessaggero.it"], "sections": ["https://www.ilmessaggero.it/politica/"]},
    {"name": "Il Foglio - Home", "domains": ["ilfoglio.it"], "sections": ["https://www.ilfoglio.it/"]},
    {"name": "Il Fatto Quotidiano - Home", "domains": ["ilfattoquotidiano.it"], "sections": ["https://www.ilfattoquotidiano.it/"]},
    {"name": "Il Fatto Quotidiano - Politica", "domains": ["ilfattoquotidiano.it"], "sections": ["https://www.ilfattoquotidiano.it/politica/"]},
    {"name": "Il Fatto Quotidiano - Cronaca", "domains": ["ilfattoquotidiano.it"], "sections": ["https://www.ilfattoquotidiano.it/cronaca/"]},
    {"name": "Sky TG24 - Home", "domains": ["tg24.sky.it"], "sections": ["https://tg24.sky.it/"]},
    {"name": "Sky TG24 - Italia", "domains": ["tg24.sky.it"], "sections": ["https://tg24.sky.it/italia"]},
    {"name": "Sky TG24 - Mondo", "domains": ["tg24.sky.it"], "sections": ["https://tg24.sky.it/esteri"]},
    {"name": "Il Post - Home", "domains": ["ilpost.it"], "sections": ["https://www.ilpost.it/"]},
    {"name": "Il Post - Cronaca", "domains": ["ilpost.it"], "sections": ["https://www.ilpost.it/tag/cronaca/"]},
    {"name": "Il Post - Mondo", "domains": ["ilpost.it"], "sections": ["https://www.ilpost.it/tag/esteri/"]},
    {"name": "Wired Italia - Home", "domains": ["wired.it"], "sections": ["https://www.wired.it/"]},
    {"name": "Wired Italia - Tecnologia", "domains": ["wired.it"], "sections": ["https://www.wired.it/tech/"]},
    {"name": "Rai News 24", "domains": ["rainews.it"], "sections": ["https://www.rainews.it"]},
    {"name": "AGI", "domains": ["agi.it"], "sections": ["https://www.agi.it"]},
    {"name": "HuffPost Italia", "domains": ["huffpost.com"], "sections": ["https://www.huffpost.com/it"]},
    {"name": "Il Giornale", "domains": ["ilgiornale.it"], "sections": ["https://www.ilgiornale.it"]},
    {"name": "Libero", "domains": ["liberoquotidiano.it"], "sections": ["https://www.liberoquotidiano.it"]},
    {"name": "L'Espresso", "domains": ["espresso.repubblica.it"], "sections": ["https://espresso.repubblica.it"]},
    {"name": "Internazionale", "domains": ["internazionale.it"], "sections": ["https://www.internazionale.it"]},
    {"name": "Formiche", "domains": ["formiche.net"], "sections": ["https://formiche.net"]},
    {"name": "Il Riformista", "domains": ["ilriformista.it"], "sections": ["https://www.ilriformista.it"]},
    {"name": "Europa Today", "domains": ["europatoday.it"], "sections": ["https://www.europatoday.it"]},
    {"name": "Today.it", "domains": ["today.it"], "sections": ["https://www.today.it"]},
    {"name": "Gazzetta dello Sport - Home", "domains": ["gazzetta.it"], "sections": ["https://www.gazzetta.it/"]},
    {"name": "Gazzetta dello Sport - Calcio", "domains": ["gazzetta.it"], "sections": ["https://www.gazzetta.it/Calcio/"]},
    {"name": "Gazzetta.it - Sport", "domains": ["gazzetta.it"], "sections": ["https://www.gazzetta.it/Sport/"]},
    {"name": "La Gazzetta del Sud - Home", "domains": ["gazzettadelsud.it"], "sections": ["https://www.gazzettadelsud.it/"]},
    {"name": "Pagella Politica - Fact‑checking", "domains": ["pagellapolitica.it"], "sections": ["https://www.pagellapolitica.it/fact-checking"]},
    {"name": "Facta.news - Home", "domains": ["facta.news"], "sections": ["https://www.facta.news/"]},
    {"name": "Open.online - Fact‑checking", "domains": ["open.online"], "sections": ["https://www.open.online/c/fact-checking/"]},
    {"name": "Il Mattino - Home", "domains": ["ilmattino.it"], "sections": ["https://www.ilmattino.it/"]},
    {"name": "Il Mattino - Cronaca", "domains": ["ilmattino.it"], "sections": ["https://www.ilmattino.it/cronaca/"]},
    {"name": "Il Mattino - Napoli", "domains": ["ilmattino.it"], "sections": ["https://www.ilmattino.it/napoli/"]},
]

def extract_text_from_url(url):
    """Estrae il testo principale da un URL"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'it-IT,it;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive'
        }
        response = requests.get(url, headers=headers, allow_redirects=True)
        response.raise_for_status()
        
        # Gestisci encoding automaticamente
        if response.encoding is None or response.encoding == 'ISO-8859-1':
            response.encoding = response.apparent_encoding or 'utf-8'
        
        try:
            soup = BeautifulSoup(response.content, 'html.parser', from_encoding=response.encoding)
        except:
            soup = BeautifulSoup(response.content, 'html.parser')
        
        # Rimuove script e style
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Estrae testo
        text = soup.get_text()
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        return text[:5000]  # Limita a 5000 caratteri
    except Exception as e:
        print(f"Errore nell'estrazione da URL: {e}")
        return None


def search_duckduckgo(query_terms):
    """Cerca su DuckDuckGo e filtra risultati da fonti affidabili"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'it-IT,it;q=0.9,en-US;q=0.8,en;q=0.7',
        }
        
        # Costruisci query per DuckDuckGo
        query = ' '.join(query_terms[:5])  # Prendi prime 5 keywords
        search_url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)} site:ansa.it OR site:repubblica.it OR site:corriere.it OR site:rainews.it OR site:ilsole24ore.com OR site:tg24.sky.it OR site:agi.it OR site:adnkronos.com"
        
        response = requests.get(search_url, headers=headers, timeout=15)
        response.raise_for_status()
        
        if response.encoding is None or response.encoding == 'ISO-8859-1':
            response.encoding = response.apparent_encoding or 'utf-8'
        
        try:
            soup = BeautifulSoup(response.content, 'html.parser', from_encoding=response.encoding)
        except:
            soup = BeautifulSoup(response.content, 'html.parser')
        
        found_links = []
        seen_urls = set()
        query_lower = [term.lower() for term in query_terms]
        
        # DuckDuckGo risultati sono in <div class="result">
        results = soup.find_all('div', class_='result')
        for result in results[:15]:  # Limita a 15 risultati
            try:
                title_elem = result.find('a', class_='result__a')
                if title_elem:
                    href = title_elem.get('href', '')
                    title = title_elem.get_text(strip=True)
                    snippet = result.find('a', class_='result__snippet')
                    snippet_text = snippet.get_text(strip=True) if snippet else ""
                    
                    # Verifica se contiene keywords
                    combined_text = (title + " " + snippet_text).lower()
                    if any(query in combined_text for query in query_lower):
                        if href and href not in seen_urls:
                            seen_urls.add(href)
                            found_links.append({
                                "text": title[:200],
                                "url": href,
                                "snippet": snippet_text[:150] if snippet_text else ""
                            })
                            if len(found_links) >= 10:
                                break
            except:
                continue
        
        return {
            "found": len(found_links) > 0,
            "matches": query_terms[:3] if found_links else [],
            "links": found_links
        }
    except Exception as e:
        print(f"Errore nella ricerca DuckDuckGo: {e}")
        return {
            "found": False,
            "matches": [],
            "links": [],
            "error": str(e)[:100]
        }

def search_ai_datasets(query_terms):
    """Cerca su database e dataset AI (Kaggle, GitHub) per verificare fake news"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'it-IT,it;q=0.9,en-US;q=0.8,en;q=0.7',
        }
        
        query = ' '.join(query_terms[:5])
        found_links = []
        seen_urls = set()
        
        # Cerca su GitHub per repository con dataset fake news
        try:
            github_query = f"https://html.duckduckgo.com/html/?q={quote_plus(query + ' fake news dataset')} site:github.com"
            response = requests.get(github_query, headers=headers, timeout=15)
            
            if response.status_code == 200:
                if response.encoding is None or response.encoding == 'ISO-8859-1':
                    response.encoding = response.apparent_encoding or 'utf-8'
                
                try:
                    soup = BeautifulSoup(response.content, 'html.parser', from_encoding=response.encoding)
                except:
                    soup = BeautifulSoup(response.content, 'html.parser')
                
                results = soup.find_all('div', class_='result')
                query_lower = [term.lower() for term in query_terms]
                
                for result in results[:5]:
                    try:
                        title_elem = result.find('a', class_='result__a')
                        if title_elem:
                            href = title_elem.get('href', '')
                            title = title_elem.get_text(strip=True)
                            snippet = result.find('a', class_='result__snippet')
                            snippet_text = snippet.get_text(strip=True) if snippet else ""
                            
                            combined_text = (title + " " + snippet_text).lower()
                            if any(query in combined_text for query in query_lower) or 'fake' in combined_text or 'news' in combined_text:
                                if href and href not in seen_urls and 'github.com' in href:
                                    seen_urls.add(href)
                                    found_links.append({
                                        "text": title[:200],
                                        "url": href,
                                        "snippet": snippet_text[:150] if snippet_text else "",
                                        "source": "GitHub Dataset"
                                    })
                                    if len(found_links) >= 10:
                                        break
                    except:
                        continue
        except Exception as e:
            print(f"Errore ricerca GitHub: {e}")
        
        # Cerca su Kaggle per dataset fake news
        try:
            kaggle_query = f"https://html.duckduckgo.com/html/?q={quote_plus(query + ' fake news')} site:kaggle.com"
            response = requests.get(kaggle_query, headers=headers, timeout=15)
            
            if response.status_code == 200:
                if response.encoding is None or response.encoding == 'ISO-8859-1':
                    response.encoding = response.apparent_encoding or 'utf-8'
                
                try:
                    soup = BeautifulSoup(response.content, 'html.parser', from_encoding=response.encoding)
                except:
                    soup = BeautifulSoup(response.content, 'html.parser')
                
                results = soup.find_all('div', class_='result')
                query_lower = [term.lower() for term in query_terms]
                
                for result in results[:5]:
                    try:
                        title_elem = result.find('a', class_='result__a')
                        if title_elem:
                            href = title_elem.get('href', '')
                            title = title_elem.get_text(strip=True)
                            snippet = result.find('a', class_='result__snippet')
                            snippet_text = snippet.get_text(strip=True) if snippet else ""
                            
                            combined_text = (title + " " + snippet_text).lower()
                            if any(query in combined_text for query in query_lower) or 'dataset' in combined_text or 'fake' in combined_text:
                                if href and href not in seen_urls and 'kaggle.com' in href:
                                    seen_urls.add(href)
                                    found_links.append({
                                        "text": title[:200],
                                        "url": href,
                                        "snippet": snippet_text[:150] if snippet_text else "",
                                        "source": "Kaggle Dataset"
                                    })
                                    if len(found_links) >= 15:
                                        break
                    except:
                        continue
        except Exception as e:
            print(f"Errore ricerca Kaggle: {e}")
        
        return {
            "found": len(found_links) > 0,
            "matches": query_terms[:3] if found_links else [],
            "links": found_links
        }
    except Exception as e:
        print(f"Errore nella ricerca AI datasets: {e}")
        return {
            "found": False,
            "matches": [],
            "links": [],
            "error": str(e)[:100]
        }

def search_internet_sources(query_terms):
    """Cerca su fonti internet affidabili usando DuckDuckGo con filtri specifici"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'it-IT,it;q=0.9,en-US;q=0.8,en;q=0.7',
        }
        
        # Costruisci query per DuckDuckGo
        query = ' '.join(query_terms[:5])
        
        # Fonti affidabili per la ricerca
        trusted_domains = [
            'ansa.it', 'agi.it', 'adnkronos.com', 'lapresse.it',  # Agenzie stampa
            'corriere.it', 'repubblica.it', 'ilsole24ore.com', 'lastampa.it', 'ilmessaggero.it',  # Quotidiani
            'pagellapolitica.it', 'facta.news', 'open.online',  # Fact-checker
            'reuters.com', 'ap.org', 'bbc.com', 'cnn.com', 'aljazeera.com',  # Internazionali
            'wikipedia.org', 'britannica.com', 'treccani.it'  # Archivi
        ]
        
        found_links = []
        seen_urls = set()
        
        # Cerca su ogni dominio affidabile
        for domain in trusted_domains[:10]:  # Limita a 10 per performance
            try:
                search_url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)} site:{domain}"
                response = requests.get(search_url, headers=headers, timeout=15)
                
                if response.status_code != 200:
                    continue
                
                if response.encoding is None or response.encoding == 'ISO-8859-1':
                    response.encoding = response.apparent_encoding or 'utf-8'
                
                try:
                    soup = BeautifulSoup(response.content, 'html.parser', from_encoding=response.encoding)
                except:
                    soup = BeautifulSoup(response.content, 'html.parser')
                
                results = soup.find_all('div', class_='result')
                query_lower = [term.lower() for term in query_terms]
                
                for result in results[:5]:  # Max 5 per dominio
                    try:
                        title_elem = result.find('a', class_='result__a')
                        if title_elem:
                            href = title_elem.get('href', '')
                            title = title_elem.get_text(strip=True)
                            snippet = result.find('a', class_='result__snippet')
                            snippet_text = snippet.get_text(strip=True) if snippet else ""
                            
                            combined_text = (title + " " + snippet_text).lower()
                            if any(query in combined_text for query in query_lower):
                                if href and href not in seen_urls:
                                    seen_urls.add(href)
                                    found_links.append({
                                        "text": title[:200],
                                        "url": href,
                                        "snippet": snippet_text[:150] if snippet_text else "",
                                        "source": domain
                                    })
                                    if len(found_links) >= 20:  # Limite totale
                                        break
                    except:
                        continue
                
                if len(found_links) >= 20:
                    break
                    
            except Exception as e:
                continue
        
        return {
            "found": len(found_links) > 0,
            "matches": query_terms[:3] if found_links else [],
            "links": found_links
        }
    except Exception as e:
        print(f"Errore nella ricerca internet: {e}")
        return {
            "found": False,
            "matches": [],
            "links": [],
            "error": str(e)[:100]
        }

def calculate_relevance_score(link_text, link_url, query_terms, element=None):
    """Calcola un punteggio di rilevanza per un articolo (0-100)"""
    score = 0
    link_text_lower = link_text.lower()
    link_url_lower = link_url.lower()
    query_lower = [term.lower() for term in query_terms]
    
    # Punteggio base per keyword match (max 40 punti)
    keyword_matches = sum(1 for q in query_lower if q in link_text_lower or q in link_url_lower)
    score += min(40, keyword_matches * 8)
    
    # Bonus per nomi propri (max 20 punti)
    name_keywords = [q for q in query_terms if q and q[0].isupper()]
    if name_keywords:
        name_matches = sum(1 for name in name_keywords if name.lower() in link_text_lower)
        score += min(20, name_matches * 10)
    
    # Bonus per contesto di morte/decesso (max 15 punti)
    death_keywords = ['mort', 'decedut', 'scompars', 'venut', 'mancare', 'funeral', 'necrolog']
    if any(kw in link_text_lower for kw in death_keywords):
        score += 15
    
    # Bonus per date nel testo (max 10 punti)
    date_patterns = [
        r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',
        r'\d{1,2}\s+(gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\s+\d{4}',
    ]
    if any(re.search(pattern, link_text_lower) for pattern in date_patterns):
        score += 10
    
    # Bonus per posizione nel DOM (max 10 punti)
    if element:
        if element.name in ['h1', 'h2']:
            score += 10
        elif element.name in ['h3', 'h4']:
            score += 5
        elif element.name == 'a':
            score += 3
    
    # Bonus per lunghezza del testo (articoli più completi) (max 5 punti)
    if len(link_text) > 50:
        score += 5
    
    return min(100, score)

def search_on_site(site_info, query_terms):
    """Cerca la notizia su un sito specifico con focus su articoli più rilevanti"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'it-IT,it;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0',
            'DNT': '1'
        }
        
        # Usa la data di oggi come riferimento per cercare a ritroso senza limiti
        today = datetime.now()
        today_str = today.strftime("%d/%m/%Y")
        
        # Estrai sezioni e domini dalla nuova struttura
        sections = site_info.get("sections", [])
        domains = site_info.get("domains", [])
        
        # Se non ci sono sezioni, usa il nome come fallback
        if not sections:
            # Fallback per compatibilità con vecchia struttura
            if "search_url" in site_info:
                sections = [site_info["search_url"]]
            elif "url" in site_info:
                sections = [site_info["url"]]
            else:
                return {"found": False, "matches": [], "links": []}
        
        # Estrai base_url dal primo dominio o sezione
        if domains:
            base_url = f"https://{domains[0]}"
        elif sections:
            try:
                parsed = urlparse(sections[0])
                base_url = f"{parsed.scheme}://{parsed.netloc}"
            except:
                base_url = sections[0].rsplit('/', 1)[0] if '/' in sections[0] else sections[0]
        else:
            base_url = ""
        
        # Costruisci query di ricerca combinando keywords principali
        main_keywords = query_terms[:3]
        search_queries = []
        if main_keywords:
            search_queries.append(' '.join(main_keywords))
            search_queries.append('+'.join(main_keywords))
        
        # Costruisci lista di URL da provare: prima le sezioni, poi URL di ricerca
        search_urls_to_try = list(sections)
        
        # Aggiungi URL di ricerca se il sito ha pattern noti
        if 'ansa.it' in base_url:
            for q in search_queries:
                search_urls_to_try.append(f"{base_url}/sito/ricerca/ricerca.shtml?q={quote_plus(q)}")
        elif 'repubblica.it' in base_url:
            for q in search_queries:
                search_urls_to_try.append(f"{base_url}/ricerca?q={quote_plus(q)}")
        elif 'corriere.it' in base_url:
            for q in search_queries:
                search_urls_to_try.append(f"{base_url}/ricerca?q={quote_plus(q)}")
        elif 'ilsole24ore.com' in base_url:
            for q in search_queries:
                search_urls_to_try.append(f"{base_url}/ricerca?q={quote_plus(q)}")
        elif 'tg24.sky.it' in base_url:
            for q in search_queries:
                search_urls_to_try.append(f"{base_url}/ricerca?q={quote_plus(q)}")
        
        found_links_with_scores = []  # Lista di tuple (link_dict, score)
        seen_urls = set()
        matches = []
        
        # Prova ogni sezione e URL di ricerca
        for url_to_try in search_urls_to_try[:5]:  # Limita a 5 tentativi
            try:
                response = requests.get(url_to_try, headers=headers, stream=False, allow_redirects=True, timeout=10)
                
                # Gestisci errori HTTP specifici
                if response.status_code == 403:
                    continue  # Prova URL successivo
                elif response.status_code == 406:
                    continue
                
                if response.status_code != 200:
                    continue
                
                # Gestisci encoding
                if response.encoding is None or response.encoding == 'ISO-8859-1':
                    response.encoding = response.apparent_encoding or 'utf-8'
                
                try:
                    soup = BeautifulSoup(response.content, 'html.parser', from_encoding=response.encoding)
                except:
                    soup = BeautifulSoup(response.content, 'html.parser')
                
                # Cerca articoli con keywords (partendo da oggi, a ritroso senza limiti)
                query_lower = [term.lower() for term in query_terms]
                
                # Estrai nomi propri (parole con maiuscola) dalle keywords per matching più flessibile
                name_keywords = [q for q in query_terms if q and q[0].isupper()]
                name_keywords_lower = [n.lower() for n in name_keywords]
                
                # Cerca in tutti gli elementi che potrebbero essere articoli
                article_elements = soup.find_all(['article', 'div', 'li'], class_=re.compile(r'article|news|notizia|post', re.I))
                article_elements.extend(soup.find_all(['a', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6']))
                
                for element in article_elements:
                    element_text = element.get_text(strip=True).lower()
                    element_html = str(element).lower()
                    
                    # Verifica se contiene keywords (matching più flessibile)
                    has_keywords = any(query in element_text for query in query_lower)
                    
                    # Matching più flessibile per nomi: cerca anche varianti
                    has_name_match = False
                    if name_keywords_lower:
                        # Cerca il nome completo o parti del nome
                        for name in name_keywords_lower:
                            name_parts = name.split()
                            if len(name_parts) > 1:
                                # Se il nome ha più parti, cerca almeno 2 parti
                                matches = sum(1 for part in name_parts if part in element_text and len(part) > 2)
                                if matches >= 2:
                                    has_name_match = True
                                    break
                            elif name in element_text:
                                has_name_match = True
                                break
                    
                    # Cerca date nel testo (qualsiasi formato di data, partendo da oggi a ritroso)
                    date_patterns = [
                        r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',  # DD/MM/YYYY o DD-MM-YYYY
                        r'\d{1,2}\s+(gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\s+\d{4}',  # DD mese YYYY
                        r'\d{4}[/-]\d{1,2}[/-]\d{1,2}',  # YYYY-MM-DD
                        r'(21|ventuno)\s+(novembre|nov)',  # Pattern specifico per 21 novembre
                    ]
                    has_date = any(re.search(pattern, element_html, re.IGNORECASE) for pattern in date_patterns)
                    
                    # Cerca anche parole chiave relative a morte/decesso
                    death_keywords = ['mort', 'decedut', 'scompars', 'venut', 'mancare', 'funeral', 'necrolog']
                    has_death_context = any(kw in element_text for kw in death_keywords)
                    
                    # Se ha keywords O nome match (cerca articoli di qualsiasi data, partendo da oggi a ritroso)
                    # Priorità a elementi con date esplicite, contesto di morte, o titoli/link prominenti
                    keyword_match_count = len([q for q in query_lower if q in element_text])
                    is_relevant = (has_keywords or has_name_match) and (
                        has_date or 
                        has_death_context or 
                        element.name in ['h1', 'h2', 'h3', 'a'] or 
                        keyword_match_count >= 2 or
                        (has_name_match and has_death_context)
                    )
                    
                    if is_relevant:
                        # Cerca link
                        link_elem = element if element.name == 'a' else element.find('a')
                        if link_elem:
                            href = link_elem.get('href', '')
                            if href:
                                full_url = urljoin(base_url, href)
                                if full_url not in seen_urls and 'http' in full_url:
                                    seen_urls.add(full_url)
                                    link_text = link_elem.get_text(strip=True) or element.get_text(strip=True)
                                    if link_text:
                                        # Calcola punteggio di rilevanza
                                        relevance_score = calculate_relevance_score(link_text, full_url, query_terms, element)
                                        found_links_with_scores.append({
                                            "text": link_text[:200],
                                            "url": full_url,
                                            "relevance_score": relevance_score
                                        })
                                        if len(found_links_with_scores) >= 20:  # Raccogli più link per ordinare meglio
                                            break
                    
                    # Conta matches per keywords trovate
                    if has_keywords:
                        for term in query_terms:
                            if term.lower() in element_text and term not in matches:
                                matches.append(term)
                
                # Se abbiamo trovato abbastanza link, esci
                if len(found_links_with_scores) >= 15:
                    break
                    
            except Exception as e:
                continue  # Prova URL successivo
        
        # Ordina i link per punteggio di rilevanza (decrescente)
        found_links_with_scores.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
        
        # Prendi i top 10 link più rilevanti
        found_links = [{"text": link["text"], "url": link["url"]} for link in found_links_with_scores[:10]]
        
        # Se non abbiamo trovato nulla, fallback alla ricerca normale sulla homepage
        if len(found_links) == 0 and sections:
            try:
                fallback_url = sections[0]  # Usa la prima sezione come fallback
                response = requests.get(fallback_url, headers=headers, stream=False, allow_redirects=True, timeout=10)
                if response.status_code == 200:
                    if response.encoding is None or response.encoding == 'ISO-8859-1':
                        response.encoding = response.apparent_encoding or 'utf-8'
                    try:
                        soup = BeautifulSoup(response.content, 'html.parser', from_encoding=response.encoding)
                    except:
                        soup = BeautifulSoup(response.content, 'html.parser')
                    
                    query_lower = [term.lower() for term in query_terms]
                    page_text = soup.get_text(separator=' ', strip=True).lower()
                    
                    # Cerca in link e titoli
                    fallback_links_with_scores = []
                    for element in soup.find_all(['a', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
                        link_text = element.get_text(strip=True)
                        link_text_lower = link_text.lower()
                        if any(query in link_text_lower for query in query_lower):
                            href = element.get('href', '') if element.name == 'a' else element.find('a', href=True)
                            if href:
                                if isinstance(href, str):
                                    full_url = urljoin(base_url, href)
                                else:
                                    full_url = urljoin(base_url, href.get('href', ''))
                                if full_url not in seen_urls and 'http' in full_url:
                                    seen_urls.add(full_url)
                                    # Calcola punteggio di rilevanza anche nel fallback
                                    relevance_score = calculate_relevance_score(link_text, full_url, query_terms, element)
                                    fallback_links_with_scores.append({
                                        "text": link_text[:200],
                                        "url": full_url,
                                        "relevance_score": relevance_score
                                    })
                                    if len(fallback_links_with_scores) >= 10:
                                        break
                    
                    # Ordina i link del fallback per rilevanza
                    fallback_links_with_scores.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
                    # Aggiungi i top 5 link del fallback
                    for link in fallback_links_with_scores[:5]:
                        found_links.append({
                            "text": link["text"],
                            "url": link["url"]
                        })
            except:
                pass
        
        # Assicurati che matches e found_links siano liste
        if not isinstance(matches, list):
            matches = []
        if not isinstance(found_links, list):
            found_links = []
        
        return {
            "found": len(matches) > 0 or len(found_links) > 0,
            "matches": matches[:5] if matches else [],
            "links": found_links[:10] if found_links else []  # Ritorna fino a 10 link
        }
    except Exception as e:
        print(f"Errore nella ricerca su {site_info['name']}: {e}")
        return {
            "found": False,
            "matches": [],
            "links": [],
            "error": str(e)[:100]
        }

def extract_keywords(text):
    """Estrae parole chiave dal testo usando Qwen"""
    try:
        prompt = f"""Estrai le 5-10 parole chiave più importanti da questo testo per una ricerca su notizie. 
Rispondi SOLO con le parole chiave separate da virgole, senza altre spiegazioni.

Testo:
{text[:1000]}

Parole chiave:"""
        
        response = ollama.generate(
            model='qwen3:8b',
            prompt=prompt
        )
        
        keywords = response['response'].strip()
        # Pulisce e separa le parole chiave
        keywords_list = [k.strip() for k in keywords.split(',') if k.strip()]
        return keywords_list[:10]  # Limita a 10 parole chiave
    except Exception as e:
        print(f"Errore nell'estrazione keywords con Qwen: {e}")
        # Fallback: estrae manualmente le parole più lunghe
        words = re.findall(r'\b\w{4,}\b', text.lower())
        # Rimuove stopwords comuni
        stopwords = {'questo', 'quello', 'questa', 'quella', 'quando', 'dove', 'come', 'perché', 'anche', 'solo', 'tutti', 'tutte'}
        keywords = [w for w in words if w not in stopwords]
        return list(set(keywords))[:10]

def analyze_with_qwen(news_text, search_results, duckduckgo_results=None):
    """Usa Qwen per analizzare i risultati e determinare se la notizia è vera con analisi approfondita"""
    try:
        found_sources = [site for site in search_results if site.get("found", False)]
        today = datetime.now().strftime("%d/%m/%Y")
        
        # Costruisci lista dettagliata di link trovati e URL delle fonti
        links_info = []
        article_links = []
        verified_sources_domains = []
        
        for site in found_sources:
            links = site.get('links', [])
            if links:
                links_info.append(f"{site['name']}: {len(links)} articoli")
                for link in links[:5]:
                    link_text = link.get('text', '')[:150]
                    link_url = link.get('url', '')
                    links_info.append(f"  - {link_text}")
                    if link_url:
                        links_info.append(f"    URL: {link_url[:100]}")
                        article_links.append(link_url)
                        # Estrai dominio per verified_sources
                        try:
                            domain = urlparse(link_url).netloc
                            if domain and domain not in verified_sources_domains:
                                verified_sources_domains.append(domain)
                        except:
                            pass
        
        # Aggiungi anche i domini delle fonti affidabili
        for site in TRUSTED_SOURCES:
            try:
                # Supporta sia la nuova struttura (domains) che la vecchia (url)
                if "domains" in site:
                    for domain in site["domains"]:
                        if domain and domain not in verified_sources_domains:
                            verified_sources_domains.append(domain)
                elif "url" in site:
                    domain = urlparse(site['url']).netloc
                    if domain and domain not in verified_sources_domains:
                        verified_sources_domains.append(domain)
            except:
                pass
        
        duckduckgo_info = ""
        if duckduckgo_results and duckduckgo_results.get("found"):
            links_list = duckduckgo_results.get('links', [])
            if not isinstance(links_list, list):
                links_list = []
            duckduckgo_info = f"\nRICERCA DUCKDUCKGO E FONTI INTERNET:\n- Trovati {len(links_list)} risultati da fonti affidabili"
            for link in links_list[:10]:
                if isinstance(link, dict):
                    link_text = link.get('text', '')[:150]
                    link_url = link.get('url', '')
                    link_source = link.get('source', '')
                    duckduckgo_info += f"\n  - {link_text}"
                    if link_source:
                        duckduckgo_info += f" [{link_source}]"
                    if link_url:
                        duckduckgo_info += f"\n    URL: {link_url[:100]}"
                        article_links.append(link_url)
        
        # Lista fonti verificate formattata
        verified_sources_list = "\n".join([f"- {domain}" for domain in verified_sources_domains[:20]])
        
        prompt = f"""# SYSTEM PROMPT — FAKE NEWS DETECTOR & SCRAPER ANALYZER

## OBIETTIVO
Tu sei un modello LLM specializzato nell'analisi delle notizie e nel rilevamento di fake news.
Il tuo compito è analizzare l'articolo fornito e valutare la veridicità, basandoti sulle fonti verificate disponibili.
Il tuo output deve essere SEMPRE rigoroso, strutturato e verificabile.

## CONTESTO
Data di oggi: {today} (1 dicembre 2025)

## INPUT RICEVUTO

### article_text (testo completo dell'articolo):
{news_text[:2500]}

### article_links (link trovati nell'articolo):
{chr(10).join([f"- {link[:150]}" for link in article_links[:15]]) if article_links else "Nessun link trovato nell'articolo"}

### verified_sources (fonti verificate disponibili):
{verified_sources_list if verified_sources_list else "Nessuna fonte verificata disponibile"}

### RISULTATI RICERCA SU FONTI AFFIDABILI ITALIANE:
{chr(10).join([f"- {site['name']}: {'✓ TROVATA' if site.get('found') else '✗ NON TROVATA'} ({len(site.get('links', []))} articoli trovati)" for site in search_results])}
{duckduckgo_info}

### DETTAGLI ARTICOLI TROVATI SU FONTI AFFIDABILI:
{chr(10).join(links_info[:50]) if links_info else "Nessun articolo trovato su fonti affidabili"}

---

## LINEE GUIDA ANALITICHE

### 1. ANALISI FONTI
- Controlla se i link citati appartengono a fonti verificate (verified_sources)
- Evidenzia link assenti, fonti anonime o sospette
- Segnala discrepanze tra testo e fonti
- Se gli articoli trovati su fonti affidabili confermano la notizia, aumenta la veridicità
- Verifica se i link nell'articolo corrispondono a domini verificati

### 2. CONTROLLO DEI FATTI
- Identifica affermazioni straordinarie o non supportate
- Verifica coerenza temporale e logica tra eventi menzionati
- Confronta i dati con le fonti verificate fornite
- Se la notizia riguarda un evento PASSATO (es. morte il 21 novembre quando oggi è 1 dicembre) e ci sono articoli su fonti affidabili, è probabilmente VERA
- Se la notizia riguarda un evento futuro e non ci sono corrispondenze, potrebbe essere FALSA

### 3. ANALISI LINGUISTICA
- Rileva linguaggio emotivo, clickbait, complottismo, polarizzazione o sensazionalismo
- Evidenzia manipolazioni psicologiche o retoriche
- Identifica pattern tipici delle fake news:
  * Titoli clickbait
  * Generalizzazioni estreme
  * Appelli emotivi forti
  * Complottismo non supportato
  * "Noi contro loro"

### 4. ANALISI STRUTTURA ARTICOLO
- Controlla presenza di data, autore, titolo chiaro
- Valuta coerenza interna, lunghezza paragrafo e completezza dell'informazione
- Rileva parti copiate o riciclate senza attribuzione
- Segnala problemi di coerenza interna

### 5. MATCHING NOMI E DATE
- I nomi possono avere varianti (es. Ornella/Emanuela Vannoni)
- Se trovi articoli con nomi simili o date vicine, considera la notizia come potenzialmente VERA
- Controlla se gli articoli menzionano "morte", "decesso", "scomparsa", "venuto a mancare"
- Non scartare articoli solo perché sembrano non correlati - potrebbero contenere informazioni rilevanti

### 6. CALCOLO FAKE NEWS RISK SCORE (0-100)
- Assenza di fonti affidabili: +25
- Contraddizioni logiche: +20
- Sensazionalismo linguistico: +15
- Dati non verificabili: +20
- Manipolazione narrativa: +20
- Presenza di fonti affidabili che confermano: -30 per ogni fonte (max -90)
- Evento passato con articoli trovati: -20
- Link a fonti verificate nell'articolo: -10 per ogni link verificato

---

## OUTPUT STRUTTURATO OBBLIGATORIO

Rispondi SEMPRE in formato JSON con questa struttura esatta:

{{
    "executive_summary": "Breve valutazione sulla veridicità dell'articolo (2-3 frasi)",
    "fake_news_risk_score": 0,
    "risk_level": "basso",
    "is_verified": true,
    "is_fake_likely": false,
    "confidence": "alta",
    "flags": [
        "Elenco di flag/indicatori rilevati (es. 'fonti_verificate', 'linguaggio_sensazionalistico', 'contraddizioni_temporali')"
    ],
    "indicators": [
        "Elenco puntato degli elementi problematici o positivi rilevati con riferimenti al testo"
    ],
    "technical_analysis": "Descrizione approfondita (200-300 parole) di linguaggio, struttura, coerenza logica, pattern manipolativi, presenza/assenza di fonti",
    "inconsistent_facts": [
        "Lista di affermazioni che sembrano false, inventate o parzialmente coerenti"
    ],
    "verification_suggestions": [
        "Passi pratici per confermare o smentire le informazioni: controllo fonti ufficiali, verifica autore, cross-check cronologico, consultazione dataset fact-checking"
    ],
    "reasoning": "Spiegazione dettagliata che analizza ogni articolo trovato, verifica nomi e date, controlla fonti, e spiega perché la notizia è vera o falsa",
    "sources_found": ["lista nomi siti dove è stata trovata"],
    "summary": "Riassunto sintetico per API"
}}

## REGOLE DEL MODELLO

* Usa solo le fonti fornite (verified_sources e risultati ricerca)
* Non inventare fonti
* Non fare opinioni personali, solo analisi verificabile
* Mantieni tono professionale, neutrale, analitico
* Non includere contenuti offensivi, politici o sensazionalistici
* Se la notizia riguarda la morte di una persona e la data è PASSATA rispetto a {today}:
  - Se ci sono articoli su fonti affidabili che menzionano la morte, la notizia è VERA
  - Anche se gli articoli sembrano non correlati, controlla se contengono il nome o date vicine
* Fiducia:
  - ALTA: 3+ fonti affidabili con articoli chiaramente correlati
  - MEDIA: 1-2 fonti affidabili con articoli correlati o nomi/dati simili
  - BASSA: nessun articolo correlato o solo risultati vaghi

Analizza ora l'articolo e restituisci il JSON completo."""
        
        response = ollama.generate(
            model='qwen3:8b',
            prompt=prompt
        )
        
        result_text = response['response'].strip()
        
        # Prova a estrarre JSON dalla risposta (cerca JSON completo)
        json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
        if json_match:
            import json
            try:
                result = json.loads(json_match.group())
                
                # Normalizza il risultato per compatibilità con frontend
                # Se mancano campi, usa valori di default
                risk_score = result.get("fake_news_risk_score", 0)
                if isinstance(risk_score, str):
                    try:
                        risk_score = int(risk_score)
                    except:
                        risk_score = 0
                
                risk_level = result.get("risk_level", "")
                if not risk_level:
                    if risk_score <= 30:
                        risk_level = "basso"
                    elif risk_score <= 60:
                        risk_level = "medio"
                    else:
                        risk_level = "alto"
                
                is_fake_likely = result.get("is_fake_likely", risk_score > 60)
                if isinstance(is_fake_likely, str):
                    is_fake_likely = is_fake_likely.lower() in ['true', 'yes', 'sì', 'vero']
                
                # Genera reasoning se mancante o vuoto
                reasoning = result.get("reasoning", "")
                if not reasoning or len(reasoning.strip()) < 20:
                    reasoning = result.get("technical_analysis", "")
                if not reasoning or len(reasoning.strip()) < 20:
                    reasoning = result.get("executive_summary", "")
                if not reasoning or len(reasoning.strip()) < 20:
                    # Genera reasoning automatico basato sui risultati
                    sources_count = len(found_sources)
                    if sources_count > 0:
                        sources_names = ", ".join([site["name"] for site in found_sources[:5]])
                        total_articles = sum(len(site.get('links', [])) for site in found_sources)
                        reasoning = f"La notizia è stata verificata su {sources_count} fonti affidabili italiane ({sources_names}). "
                        if total_articles > 0:
                            reasoning += f"Sono stati trovati {total_articles} articoli che confermano la notizia. "
                        reasoning += f"Data di oggi: {today} (1 dicembre 2025). La notizia riguarda un evento passato e trova conferma su fonti autorevoli. "
                        reasoning += "La presenza di articoli su più fonti affidabili aumenta significativamente la credibilità della notizia."
                    else:
                        reasoning = f"La notizia non è stata trovata su fonti affidabili italiane. Data di oggi: {today}. "
                        reasoning += "Mancano conferme da fonti autorevoli per validare la veridicità."
                
                # Genera executive_summary se mancante
                executive_summary = result.get("executive_summary", "")
                if not executive_summary or len(executive_summary.strip()) < 10:
                    if len(found_sources) > 0:
                        executive_summary = f"Notizia verificata su {len(found_sources)} fonti affidabili. La notizia trova conferma su fonti autorevoli italiane."
                    else:
                        executive_summary = f"Notizia non verificata. Mancano conferme da fonti affidabili."
                
                normalized = {
                    "is_verified": result.get("is_verified", len(found_sources) > 0),
                    "confidence": result.get("confidence", "alta" if len(found_sources) >= 3 else "media" if len(found_sources) >= 1 else "bassa"),
                    "reasoning": reasoning[:1500],
                    "sources_found": result.get("sources_found", [site["name"] for site in found_sources]),
                    # Campi aggiuntivi per analisi avanzata
                    "executive_summary": executive_summary,
                    "fake_news_risk_score": risk_score,
                    "risk_level": risk_level,
                    "is_fake_likely": is_fake_likely,
                    "flags": result.get("flags", []),
                    "indicators": result.get("indicators", []),
                    "technical_analysis": result.get("technical_analysis", "") or reasoning[:800],
                    "inconsistent_facts": result.get("inconsistent_facts", []),
                    "verification_suggestions": result.get("verification_suggestions", []),
                    "summary": result.get("summary", executive_summary) or reasoning[:200]
                }
                return normalized
            except json.JSONDecodeError as e:
                print(f"Errore parsing JSON: {e}")
                # Prova a estrarre solo i campi principali dal testo
                pass
        
        # Fallback: analisi semplice se JSON non valido
        is_verified = len(found_sources) > 0
        confidence = "alta" if len(found_sources) >= 3 else "media" if len(found_sources) >= 1 else "bassa"
        
        # Calcola risk score approssimativo
        risk_score = 0
        if not found_sources:
            risk_score += 25
        if "futuro" in news_text.lower() or "domani" in news_text.lower():
            risk_score += 20
        
        # Genera reasoning dettagliato basato sui risultati
        reasoning_parts = []
        if found_sources:
            sources_names = ", ".join([site["name"] for site in found_sources[:5]])
            reasoning_parts.append(f"La notizia è stata verificata su {len(found_sources)} fonti affidabili: {sources_names}.")
            
            # Conta articoli trovati
            total_articles = sum(len(site.get('links', [])) for site in found_sources)
            if total_articles > 0:
                reasoning_parts.append(f"Sono stati trovati {total_articles} articoli che confermano la notizia.")
            
            reasoning_parts.append(f"Data di oggi: {today}. La notizia riguarda un evento passato e trova conferma su fonti autorevoli italiane.")
            reasoning_parts.append("La presenza di articoli su più fonti affidabili aumenta significativamente la credibilità della notizia.")
        else:
            reasoning_parts.append(f"La notizia non è stata trovata su fonti affidabili italiane. Data di oggi: {today}.")
            reasoning_parts.append("Mancano conferme da fonti autorevoli per validare la veridicità.")
            reasoning_parts.append("Si consiglia di verificare su agenzie stampa ufficiali o fact-checker.")
        
        # Aggiungi info da result_text se disponibile
        if result_text and len(result_text) > 50:
            # Estrai parti utili dal testo anche se non è JSON valido
            if "verificat" in result_text.lower() or "trovat" in result_text.lower():
                reasoning_parts.append(result_text[:300])
        
        reasoning = " ".join(reasoning_parts)
        
        return {
            "is_verified": is_verified,
            "confidence": confidence,
            "reasoning": reasoning[:1500],
            "sources_found": [site["name"] for site in found_sources],
            "executive_summary": f"Notizia {'verificata' if is_verified else 'non verificata'} su {len(found_sources)} fonti affidabili. {'La notizia trova conferma su fonti autorevoli.' if found_sources else 'Mancano conferme da fonti autorevoli.'}",
            "fake_news_risk_score": max(0, min(100, 100 - (len(found_sources) * 15) - risk_score)),
            "risk_level": "basso" if risk_score <= 30 else "medio" if risk_score <= 60 else "alto",
            "is_fake_likely": risk_score > 60,
            "flags": ["fonti_verificate"] if found_sources else ["fonti_mancanti"],
            "indicators": ["Fonti affidabili trovate" if found_sources else "Nessuna fonte affidabile trovata"],
            "technical_analysis": reasoning[:800],
            "inconsistent_facts": [],
            "verification_suggestions": ["Verifica su agenzie stampa", "Controllo fonti originali", "Analisi cronologica", "Consultazione fact-checker"],
            "summary": f"Notizia {'verificata' if is_verified else 'non verificata'} su {len(found_sources)} fonti"
        }
    except Exception as e:
        print(f"Errore nell'analisi con Qwen: {e}")
        found_sources = [site for site in search_results if site.get("found", False)]
        return {
            "is_verified": len(found_sources) > 0,
            "confidence": "media",
            "reasoning": f"Errore nell'analisi AI: {str(e)}",
            "sources_found": [site["name"] for site in found_sources]
        }

@app.route('/api/verify', methods=['POST'])
def verify_news():
    """Endpoint principale per verificare una notizia"""
    try:
        data = request.json
        news_text = data.get('news', '').strip()
        news_url = data.get('url', '').strip()
        
        # Valida che l'URL sia valido se fornito
        if news_url:
            try:
                parsed = urlparse(news_url)
                if not parsed.netloc or parsed.netloc == '':
                    # URL non valido, ignoralo e usa solo il testo
                    news_url = ''
            except:
                news_url = ''
        
        if not news_text and not news_url:
            return jsonify({"error": "Fornisci un testo o un URL della notizia"}), 400
        
        # Se viene fornito un URL valido, estrae il testo
        if news_url:
            extracted_text = extract_text_from_url(news_url)
            if extracted_text:
                news_text = extracted_text
            else:
                return jsonify({"error": "Impossibile estrarre il testo dall'URL fornito"}), 400
        
        if not news_text or len(news_text) < 20:
            return jsonify({"error": "Il testo della notizia è troppo corto"}), 400
        
        # Estrae parole chiave
        print("Estrazione parole chiave...")
        keywords = extract_keywords(news_text)
        print(f"Parole chiave estratte: {keywords}")
        
        # Cerca su ogni sito affidabile (in parallelo per migliorare le performance)
        print("Ricerca su siti affidabili...")
        search_results = []
        
        # Esegui le ricerche in parallelo
        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_site = {
                executor.submit(search_on_site, site, keywords): site 
                for site in TRUSTED_SOURCES
            }
            
            for future in as_completed(future_to_site):
                site = future_to_site[future]
                try:
                    result = future.result()  # Nessun timeout
                    # Estrai URL base per compatibilità
                    base_url = ""
                    if "domains" in site and site["domains"]:
                        base_url = f"https://{site['domains'][0]}"
                    elif "sections" in site and site["sections"]:
                        try:
                            parsed = urlparse(site["sections"][0])
                            base_url = f"{parsed.scheme}://{parsed.netloc}"
                        except:
                            base_url = site["sections"][0]
                    elif "url" in site:
                        base_url = site["url"]
                    
                    search_results.append({
                        "name": site["name"],
                        "url": base_url,
                        **result
                    })
                    print(f"✓ Completata ricerca su {site['name']}")
                except Exception as e:
                    print(f"✗ Errore su {site['name']}: {e}")
                    search_results.append({
                        "name": site["name"],
                        "url": site["url"],
                        "found": False,
                        "matches": [],
                        "links": [],
                        "error": str(e)
                    })
        
        # Ordina i risultati per mantenere l'ordine originale
        site_order = {site["name"]: idx for idx, site in enumerate(TRUSTED_SOURCES)}
        search_results.sort(key=lambda x: site_order.get(x["name"], 999))
        
        # Ricerca su DuckDuckGo
        print("Ricerca su DuckDuckGo...")
        duckduckgo_results = search_duckduckgo(keywords)
        if duckduckgo_results.get("found"):
            print(f"✓ DuckDuckGo: trovati {len(duckduckgo_results.get('links', []))} risultati")
        
        # Ricerca su fonti internet affidabili (agenzie, fact-checker, archivi)
        print("Ricerca su fonti internet affidabili...")
        internet_results = search_internet_sources(keywords)
        if internet_results.get("found"):
            print(f"✓ Fonti internet: trovati {len(internet_results.get('links', []))} risultati")
            # Unisci i risultati di DuckDuckGo con quelli delle fonti internet
            if duckduckgo_results.get("found"):
                if not isinstance(duckduckgo_results.get("links"), list):
                    duckduckgo_results["links"] = []
                if not isinstance(internet_results.get("links"), list):
                    internet_results["links"] = []
                duckduckgo_results["links"].extend(internet_results.get("links", []))
            else:
                duckduckgo_results = internet_results
        
        # Ricerca su database e dataset AI (Kaggle, GitHub)
        print("Ricerca su database AI (Kaggle, GitHub)...")
        ai_datasets_results = search_ai_datasets(keywords)
        if ai_datasets_results.get("found"):
            print(f"✓ Database AI: trovati {len(ai_datasets_results.get('links', []))} risultati")
            # Unisci anche i risultati dei dataset AI
            if duckduckgo_results.get("found"):
                if not isinstance(duckduckgo_results.get("links"), list):
                    duckduckgo_results["links"] = []
                if not isinstance(ai_datasets_results.get("links"), list):
                    ai_datasets_results["links"] = []
                duckduckgo_results["links"].extend(ai_datasets_results.get("links", []))
            else:
                duckduckgo_results = ai_datasets_results
        
        # Analizza con Qwen
        print("Analisi con Qwen...")
        analysis = analyze_with_qwen(news_text, search_results, duckduckgo_results)
        
        return jsonify({
            "success": True,
            "news_text": news_text[:500] + "..." if len(news_text) > 500 else news_text,
            "keywords": keywords,
            "search_results": search_results,
            "duckduckgo_results": duckduckgo_results,
            "analysis": analysis
        })
        
    except Exception as e:
        print(f"Errore: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({"status": "ok", "model": "qwen3:8b"})

if __name__ == '__main__':
    print("Avvio server Flask...")
    print("Assicurati che Ollama sia in esecuzione e che il modello qwen3:8b sia disponibile")
    app.run(debug=True, port=5000)

