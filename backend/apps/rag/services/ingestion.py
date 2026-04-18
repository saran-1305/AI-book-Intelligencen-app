import logging
import requests
import re
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from apps.rag.services.chunking import ChunkingService
from apps.rag.services.vector_store import VectorStoreService

logger = logging.getLogger(__name__)

class SeleniumScraper:
    def fetch_book_data_headless(self, book_title: str) -> dict:
        """ Task 7 Feature: Deep search utilizing headless Selenium """
        logger.info(f"[Selenium] Booting headless Chrome to search for '{book_title}'")
        options = Options()
        options.add_argument('--headless')
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        options.add_argument('--log-level=3')
        
        try:
            # Task 7: Boot Headless Chrome. Relies on Selenium 4.6+ built-in manager
            driver = webdriver.Chrome(options=options)
            # Default to OpenLibrary search endpoint
            driver.get(f"https://openlibrary.org/search?q={requests.utils.quote(book_title)}")
            time.sleep(3) # Wait for JS execution
            
            # Extract first result
            results = driver.find_elements(By.CLASS_NAME, "searchResultItem")
            if not results:
                driver.quit()
                return None
                
            first_hit = results[0]
            title = first_hit.find_element(By.CLASS_NAME, "booktitle").text
            try:
                author = first_hit.find_element(By.CLASS_NAME, "bookauthor").text
            except:
                author = "Unknown"
            
            link = first_hit.find_element(By.CLASS_NAME, "booktitle").find_element(By.TAG_NAME, "a").get_attribute("href")
            
            # Go to deep page
            driver.get(link)
            time.sleep(2)
            
            try:
                description = driver.find_element(By.CSS_SELECTOR, ".work-description").text
            except:
                description = "Deep description could not be fully expanded by selenium. Using title block."
                
            driver.quit()
            
            return {
                "title": title,
                "authors": [author],
                "description": description if len(description) > 50 else f"General details about the book {title}.",
                "id": link.split("/")[-1]
            }
        except Exception as e:
            logger.error(f"[Selenium Error] {e}")
            return None

class APIDataFetcher:
    def fetch_from_google_books(self, query: str) -> dict:
        """
        Uses free Google Books API to pull data.
        """
        logger.info(f"[Background Thread] Extracting keywords and fetching book data for query: '{query}'")
        
        # Simple stop-words removal trick for better search
        keywords = " ".join([w for w in query.split() if w.lower() not in ["what", "is", "the", "explain", "about", "who"]])
        if not keywords.strip():
            keywords = query
            
        url = f"https://www.googleapis.com/books/v1/volumes?q={requests.utils.quote(keywords)}&maxResults=1"
        try:
            resp = requests.get(url, timeout=10)
            if resp.status_code == 200:
                items = resp.json().get('items', [])
                if items:
                    info = items[0].get('volumeInfo', {})
                    return {
                        "title": info.get('title', 'Unknown Title'),
                        "authors": info.get('authors', ['Unknown Author']),
                        "description": info.get('description', ''),
                        "id": items[0].get('id', 'unknown_id')
                    }
        except Exception as e:
            logger.error(f"[Google API Error] {e}")
        return None

    def fetch_from_open_library(self, query: str) -> dict:
        """ Uses Open Library API as secondary fallback """
        logger.info(f"[API] Trying Open Library API fallback for: '{query}'")
        keywords = " ".join([w for w in query.split() if w.lower() not in ["what", "is", "the", "explain", "about", "who"]])
        
        try:
            url = f"https://openlibrary.org/search.json?q={requests.utils.quote(keywords or query)}&limit=1"
            resp = requests.get(url, timeout=10)
            if resp.status_code == 200:
                docs = resp.json().get('docs', [])
                if docs:
                    doc = docs[0]
                    title = doc.get("title", 'Unknown Title')
                    
                    # Fetch detailed work for description
                    work_key = doc.get("key", "")
                    description = ""
                    if work_key:
                        work_resp = requests.get(f"https://openlibrary.org{work_key}.json", timeout=5)
                        if work_resp.status_code == 200:
                            work_data = work_resp.json()
                            desc_data = work_data.get("description", "")
                            description = desc_data.get("value") if isinstance(desc_data, dict) else desc_data
                    
                    return {
                        "title": title,
                        "authors": doc.get('author_name', ['Unknown Author']),
                        "description": description or doc.get("first_sentence", [""])[0],
                        "id": str(doc.get("cover_i", "unknown_id"))
                    }
        except Exception as e:
            logger.error(f"[Open Library API Error] {e}")
        return None

    def fetch_combined(self, query: str) -> dict:
        """ Tries Google Books first, then Open Library, then Selenium deep crawl. """
        data = self.fetch_from_google_books(query)
        if data and len(data.get('description', '')) > 100:
            return data
            
        logger.info("[Background Thread] Basic APIs lacked robust detail. Reverting to deep Selenium Scrawl.")
        scraper = SeleniumScraper()
        selenium_data = scraper.fetch_book_data_headless(query)
        
        if selenium_data and selenium_data['description']:
            return selenium_data
            
        return self.fetch_from_open_library(query)

def trigger_background_ingestion(query: str):
    """
    Called asynchronously from views.py.
    1. Fetches book logic from Google Books.
    2. Chunks description.
    3. Pushes into ChromaDB.
    """
    logger.info("--------------------")
    logger.info(f"[Background Thread] Starting Auto-Ingestion for: '{query}'")
    
    fetcher = APIDataFetcher()
    book_data = fetcher.fetch_combined(query)
    
    if not book_data or not book_data['description']:
        logger.info("[Background Thread] Failed to find descriptive book data. Aborting ingestion.")
        return
        
    logger.info(f"[Background Thread] Found Book '{book_data['title']}' by {', '.join(book_data['authors'])}. Preparing embeddings...")
    
    # Text to slice up
    full_text = f"Title: {book_data['title']}\nAuthor: {', '.join(book_data['authors'])}\n\n{book_data['description']}"
    
    # 2. Chunking
    chunker = ChunkingService()
    chunks = chunker.chunk_text(full_text)
    
    # 3. Embedding Storage
    store = VectorStoreService()
    metadata = {
        "title": book_data['title'],
        "source": "Google Books Auto-Learning",
    }
    
    logger.info(f"[Background Thread] Storing {len(chunks)} embedded chunks into Vector Database...")
    store.add_chunks(book_data['id'], chunks, metadata)
    
    logger.info(f"[Background Thread] SUCCESS! Book has been fully ingested. It will answer using RAG next time.")
    logger.info("--------------------")
