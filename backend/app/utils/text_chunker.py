"""
Splits text into fragments (chunking)
"""
import re
from typing import List, Dict, Any, Optional
from app.core.config import settings


class TextChunker:
    """Splits text into fragments"""
    
    def __init__(self, max_chunk_size: Optional[int] = None, overlap: Optional[int] = None):
        """
        Inicjalizacja chunkera
        
        Args:
            max_chunk_size: Maximum fragment size in characters (default from config)
            overlap: Fragment overlap in characters (default from config)
        """
        self.max_chunk_size = max_chunk_size or settings.CHUNK_SIZE
        self.overlap = overlap or settings.CHUNK_OVERLAP
    
    def chunk_text(self, text: str) -> List[Dict[str, Any]]:
        """
        Splits text into fragments
        
        Args:
            text: Tekst do podzielenia
            
        Returns:
            List of fragments with metadata
        """
        if not text or len(text.strip()) == 0:
            return []
        
        # First try to split by paragraphs
        paragraphs = self._split_by_paragraphs(text)
        
        if len(paragraphs) <= 1:
            # No paragraphs: split by sentences
            return self._chunk_by_sentences(text)
        else:
            # Split by paragraphs, merging small ones
            return self._chunk_by_paragraphs(paragraphs)
    
    def _split_by_paragraphs(self, text: str) -> List[str]:
        """Splits text into paragraphs"""
        # Split on blank lines, or on single newlines if there are none
        paragraphs = re.split(r'\n\s*\n', text.strip())
        if len(paragraphs) <= 1:
            paragraphs = text.split('\n')
        
        # Drop empty paragraphs
        return [p.strip() for p in paragraphs if p.strip()]
    
    def _chunk_by_paragraphs(self, paragraphs: List[str]) -> List[Dict[str, Any]]:
        """Splits text into fragments by paragraph"""
        chunks = []
        current_chunk = ""
        current_start = 0
        position = 1
        
        for paragraph in paragraphs:
            # Check whether adding this paragraph would exceed the limit
            if len(current_chunk) + len(paragraph) + 2 <= self.max_chunk_size:
                if current_chunk:
                    current_chunk += "\n\n" + paragraph
                else:
                    current_chunk = paragraph
            else:
                # Save the current fragment if it is not empty
                if current_chunk:
                    chunks.append({
                        'content': current_chunk,
                        'start_position': current_start,
                        'end_position': current_start + len(current_chunk),
                        'position': position
                    })
                    position += 1
                    current_start += len(current_chunk) - self.overlap
                
                # Start a new fragment
                current_chunk = paragraph
        
        # Add the last fragment
        if current_chunk:
            chunks.append({
                'content': current_chunk,
                'start_position': current_start,
                'end_position': current_start + len(current_chunk),
                'position': position
            })
        
        return chunks
    
    def _chunk_by_sentences(self, text: str) -> List[Dict[str, Any]]:
        """Splits text into fragments by sentence"""
        # Simple sentence split
        sentences = re.split(r'[.!?]+\s+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if len(sentences) <= 1:
            # Cannot split by sentences: split into equal parts
            return self._chunk_by_size(text)
        
        chunks = []
        current_chunk = ""
        current_start = 0
        position = 1
        
        for sentence in sentences:
            # Check whether adding this sentence would exceed the limit
            if len(current_chunk) + len(sentence) + 2 <= self.max_chunk_size:
                if current_chunk:
                    current_chunk += ". " + sentence
                else:
                    current_chunk = sentence
            else:
                # Save the current fragment if it is not empty
                if current_chunk:
                    chunks.append({
                        'content': current_chunk,
                        'start_position': current_start,
                        'end_position': current_start + len(current_chunk),
                        'position': position
                    })
                    position += 1
                    current_start += len(current_chunk) - self.overlap
                
                # Start a new fragment
                current_chunk = sentence
        
        # Add the last fragment
        if current_chunk:
            chunks.append({
                'content': current_chunk,
                'start_position': current_start,
                'end_position': current_start + len(current_chunk),
                'position': position
            })
        
        return chunks
    
    def _chunk_by_size(self, text: str) -> List[Dict[str, Any]]:
        """Splits text into fixed-size fragments"""
        chunks = []
        position = 1
        
        for i in range(0, len(text), self.max_chunk_size - self.overlap):
            chunk_text = text[i:i + self.max_chunk_size]
            if chunk_text.strip():
                chunks.append({
                    'content': chunk_text.strip(),
                    'start_position': i,
                    'end_position': i + len(chunk_text),
                    'position': position
                })
                position += 1
        
        return chunks