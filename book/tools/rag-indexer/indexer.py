#!/usr/bin/env python3
"""
RAG Indexer for Physical AI and Humanoid Robotics Book
This tool processes book content for retrieval-augmented generation systems.
"""

import os
import json
import re
from pathlib import Path
from typing import Dict, List, Tuple
import markdown
from bs4 import BeautifulSoup


class RAGIndexer:
    """Indexer for making book content RAG-ready."""

    def __init__(self, content_dir: str, output_dir: str = "indexed_content"):
        """
        Initialize the indexer.

        Args:
            content_dir: Directory containing book chapters
            output_dir: Directory to store indexed content
        """
        self.content_dir = Path(content_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        # Initialize metadata storage
        self.metadata = {
            "chapters": {},
            "concepts": {},
            "cross_references": []
        }

    def extract_text_from_markdown(self, md_file: Path) -> str:
        """Extract plain text from markdown file."""
        with open(md_file, 'r', encoding='utf-8') as f:
            md_content = f.read()

        # Convert markdown to HTML, then extract text
        html = markdown.markdown(md_content)
        soup = BeautifulSoup(html, 'html.parser')
        return soup.get_text()

    def chunk_text(self, text: str, chunk_size: int = 512, overlap: int = 50) -> List[str]:
        """Split text into overlapping chunks for RAG."""
        sentences = re.split(r'[.!?]+', text)
        chunks = []
        current_chunk = ""

        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) == 0:
                continue

            if len(current_chunk) + len(sentence) < chunk_size:
                current_chunk += " " + sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())

                # Start new chunk with overlap
                words = current_chunk.split()
                overlap_text = " ".join(words[-overlap:]) if len(words) > overlap else current_chunk
                current_chunk = overlap_text + " " + sentence

        if current_chunk:
            chunks.append(current_chunk.strip())

        return chunks

    def extract_key_terms(self, text: str) -> List[str]:
        """Extract key terms from text using simple heuristics."""
        # Look for capitalized terms, technical terms, etc.
        # This is a simplified version - in practice, you'd use NLP
        key_terms = []

        # Find potential terms (capitalized words, technical terms)
        potential_terms = re.findall(r'\b[A-Z][a-z]+\b|\b[a-z]+-[a-z]+\b|\b\w+ing\b', text)

        # Filter for likely important terms
        important_patterns = [
            r'.*intelligence.*',
            r'.*robot.*',
            r'.*control.*',
            r'.*perception.*',
            r'.*cognition.*',
            r'.*embod.*',
            r'.*motion.*',
            r'.*planning.*',
            r'.*actuat.*',
            r'.*sensor.*',
            r'.*humanoid.*',
            r'.*kinemat.*',
            r'.*dynam.*'
        ]

        for term in potential_terms:
            for pattern in important_patterns:
                if re.search(pattern, term, re.IGNORECASE):
                    key_terms.append(term.lower())
                    break

        return list(set(key_terms))  # Remove duplicates

    def process_chapter(self, chapter_path: Path) -> Dict:
        """Process a single chapter and return its indexed data."""
        print(f"Processing chapter: {chapter_path.name}")

        # Extract text content
        text = self.extract_text_from_markdown(chapter_path)

        # Create chunks
        chunks = self.chunk_text(text)

        # Extract key terms
        key_terms = self.extract_key_terms(text)

        # Create chapter metadata
        chapter_metadata = {
            "file_path": str(chapter_path),
            "title": chapter_path.stem,
            "word_count": len(text.split()),
            "chunk_count": len(chunks),
            "key_terms": key_terms,
            "chunks": []
        }

        # Add chunk information
        for i, chunk in enumerate(chunks):
            chunk_metadata = {
                "id": f"{chapter_path.stem}_chunk_{i}",
                "text": chunk,
                "length": len(chunk),
                "key_terms": [term for term in key_terms if term in chunk.lower()]
            }
            chapter_metadata["chunks"].append(chunk_metadata)

        return chapter_metadata

    def index_book(self):
        """Process all chapters in the content directory."""
        print("Starting RAG indexing process...")

        # Find all markdown files in chapters
        chapter_files = list(self.content_dir.rglob("*.md"))

        for chapter_file in chapter_files:
            # Skip glossaries, summaries, etc. that aren't main content
            if any(skip in chapter_file.name.lower() for skip in ['glossary', 'summary', 'applications']):
                continue

            try:
                chapter_data = self.process_chapter(chapter_file)

                # Store chapter metadata
                self.metadata["chapters"][chapter_file.stem] = {
                    "path": str(chapter_file),
                    "title": chapter_data["title"],
                    "word_count": chapter_data["word_count"],
                    "chunk_count": chapter_data["chunk_count"],
                    "key_terms": chapter_data["key_terms"]
                }

                # Store chunk data in separate file
                chunk_file = self.output_dir / f"{chapter_file.stem}_chunks.json"
                with open(chunk_file, 'w', encoding='utf-8') as f:
                    json.dump(chapter_data["chunks"], f, indent=2)

                print(f"  Indexed {chapter_data['chunk_count']} chunks for {chapter_file.name}")

            except Exception as e:
                print(f"  Error processing {chapter_file}: {e}")

        # Save overall metadata
        metadata_file = self.output_dir / "metadata.json"
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, indent=2)

        print(f"Indexing complete! Processed {len(self.metadata['chapters'])} chapters.")
        print(f"Output written to: {self.output_dir}")

    def search(self, query: str) -> List[Dict]:
        """Simple search functionality for indexed content."""
        # This is a basic implementation - in practice, you'd use vector databases
        results = []

        # Load all chunk files
        chunk_files = list(self.output_dir.glob("*_chunks.json"))

        query_lower = query.lower()

        for chunk_file in chunk_files:
            with open(chunk_file, 'r', encoding='utf-8') as f:
                chunks = json.load(f)

            for chunk in chunks:
                if query_lower in chunk["text"].lower():
                    results.append({
                        "chunk_id": chunk["id"],
                        "text": chunk["text"],
                        "relevance": 1.0  # Basic implementation
                    })

        # Sort by relevance (basic implementation)
        results.sort(key=lambda x: x["relevance"], reverse=True)
        return results[:10]  # Return top 10 results


def main():
    """Command-line interface for the RAG indexer."""
    import argparse

    parser = argparse.ArgumentParser(description="RAG Indexer for Physical AI Book")
    parser.add_argument("--content-dir", default="book/chapters", help="Directory containing book chapters")
    parser.add_argument("--output-dir", default="book/tools/rag-indexer/indexed_content", help="Directory to store indexed content")
    parser.add_argument("--search", help="Search query (optional)")

    args = parser.parse_args()

    indexer = RAGIndexer(args.content_dir, args.output_dir)

    if args.search:
        # Perform search
        results = indexer.search(args.search)
        print(f"Search results for '{args.search}':")
        for i, result in enumerate(results, 1):
            print(f"{i}. {result['text'][:100]}...")
    else:
        # Perform indexing
        indexer.index_book()


if __name__ == "__main__":
    main()