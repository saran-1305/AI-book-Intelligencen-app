from celery import shared_task
import logging
from apps.rag.services.ingestion import ScraperService
from apps.rag.services.chunking import ChunkingService
from apps.rag.services.vector_store import VectorStoreService
from apps.books.models import Book

logger = logging.getLogger(__name__)

@shared_task
def process_book_ingestion(book_id: str):
    """
    Background task to scrape book content, chunk it, and index in ChromaDB.
    """
    logger.info(f"Starting async ingestion for book {book_id}")
    try:
        book = Book.objects.get(id=book_id)
        
        # 1. Scrape details
        scraper = ScraperService()
        scraped_data = scraper.scrape_book_details(book.cover_image_url or "http://example.com/mock")
        
        # In a real scenario we might scrape massive text, for now we chunk the description we got or had
        text_to_chunk = scraped_data['description'] + "\n" + book.description
        
        # 2. Chunking
        chunker = ChunkingService()
        chunks = chunker.chunk_text(text_to_chunk)
        
        # 3. Vector Storage
        store = VectorStoreService()
        metadata = {
            "title": book.title, 
            "book_id": str(book.id),
            "rating": book.rating
        }
        store.add_chunks(str(book.id), chunks, metadata)
        
        # 4. Mark indexed
        book.is_indexed = True
        book.save()
        
        logger.info(f"Successfully finished ingestion for book {book_id}")
    except Exception as e:
        logger.error(f"Failed to process book {book_id}: {str(e)}")
