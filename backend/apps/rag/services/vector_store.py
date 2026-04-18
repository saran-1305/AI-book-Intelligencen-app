import chromadb
from chromadb.config import Settings
import logging
from django.conf import settings
import os
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

class VectorStoreService:
    def __init__(self):
        # Local persistent SQLite database for Chroma
        chroma_db_dir = os.path.join(settings.BASE_DIR, 'chroma_db')
        self.client = chromadb.PersistentClient(path=chroma_db_dir)
        self.collection = self.client.get_or_create_collection(name="books_knowledge")
        
        # Load embedding model. all-MiniLM-L6-v2 is fast and accurate enough for this.
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')

    def add_chunks(self, book_id: str, chunks: list[str], metadata: dict):
        """
        Generates embeddings and stores the chunks inside ChromaDB.
        """
        if not chunks:
            return

        # Generate embeddings
        embeddings = self.embedder.encode(chunks).tolist()
        
        # Prepare IDs and Metadata
        ids = [f"{book_id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [metadata for _ in range(len(chunks))]

        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas
        )
        logger.info(f"Indexed {len(chunks)} chunks for book: {book_id}")

    def semantic_search(self, query: str, top_k: int = 5, where: dict = None) -> list[dict]:
        """
        Retrieves top k semantically similar chunks. Supports filtering.
        """
        query_embedding = self.embedder.encode([query]).tolist()
        
        kwargs = {
            "query_embeddings": query_embedding,
            "n_results": top_k
        }
        if where:
            kwargs["where"] = where
            
        results = self.collection.query(**kwargs)
        
        # Format the response from Chroma
        retrieved_items = []
        if results and results['documents']:
            for i in range(len(results['documents'][0])):
                retrieved_items.append({
                    "id": results['ids'][0][i],
                    "document": results['documents'][0][i],
                    "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                    # If similarity distances provided:
                    "distance": results['distances'][0][i] if 'distances' in results else None
                })
        return retrieved_items
