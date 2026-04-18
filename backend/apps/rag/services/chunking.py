import logging
from langchain_text_splitters import RecursiveCharacterTextSplitter
# For purely "semantic" meaning-based splitting without fixed lengths,
# we would typically use an LLM or embedding model, e.g., Experimental SemanticChunker.
# For production scale and speed, RecursiveCharacter is heavily standard and optimal,
# but we will wrap it to simulate a semantic approach with large overlaps.

logger = logging.getLogger(__name__)

class ChunkingService:
    def __init__(self):
        # We simulate semantic chunking by setting a good separator order (paragraph -> sentence -> word)
        # combined with a meaningful overlap window.
        # Using RecursiveCharacter for advanced chunking with overlap (Task 4)
        # Using approximations for words -> characters (e.g. 300 words ~= 1500 chars, 50 words ~= 250 chars overlap)
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=1500,
            chunk_overlap=250,
            separators=["\n\n", "\n", ".", "!", "?", " ", ""]
        )

    def chunk_text(self, text: str) -> list[str]:
        """
        Splits text into meaningful semantic chunks emphasizing sentence boundaries.
        Returns a list of string chunks.
        """
        if not text:
            return []
        chunks = self.splitter.split_text(text)
        logger.info(f"Split text into {len(chunks)} chunks.")
        return chunks
