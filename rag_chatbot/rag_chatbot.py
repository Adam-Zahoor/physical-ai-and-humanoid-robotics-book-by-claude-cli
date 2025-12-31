# RAG Chatbot for Physical AI and Humanoid Robotics Book

import os
import json
from typing import List, Dict, Any
import logging
from pathlib import Path

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DocumentLoader:
    """Load and parse documents from the book"""
    
    def __init__(self, docs_path: str):
        self.docs_path = Path(docs_path)
        self.documents = []
        
    def load_documents(self) -> List[Dict[str, Any]]:
        """Load all markdown documents from the book"""
        documents = []
        
        # Walk through all markdown files in the docs directory
        for md_file in self.docs_path.rglob("*.md"):
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # Create document object
                doc = {
                    'id': str(md_file.relative_to(self.docs_path)),
                    'content': content,
                    'path': str(md_file),
                    'title': self._extract_title(content) or str(md_file.name),
                    'module': self._extract_module_info(str(md_file))
                }
                documents.append(doc)
                
            except Exception as e:
                logger.error(f"Error loading document {md_file}: {e}")
                
        logger.info(f"Loaded {len(documents)} documents")
        return documents
    
    def _extract_title(self, content: str) -> str:
        """Extract title from markdown content"""
        lines = content.split('\n')
        for line in lines[:10]:  # Check first 10 lines
            if line.strip().startswith('# '):
                return line.strip()[2:]  # Remove '# ' prefix
        return ""
    
    def _extract_module_info(self, file_path: str) -> str:
        """Extract module information from file path"""
        path_parts = Path(file_path).parts
        for part in path_parts:
            if 'module' in part.lower():
                return part
        return "unknown"

class TextSplitter:
    """Split documents into chunks for embedding"""
    
    def __init__(self, chunk_size: int = 1000, overlap: int = 200):
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def split_documents(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Split documents into overlapping chunks"""
        chunks = []
        
        for doc in documents:
            content = doc['content']
            title = doc['title']
            path = doc['path']
            
            # Split content into chunks
            doc_chunks = self._split_text(content)
            
            for i, chunk in enumerate(doc_chunks):
                chunk_doc = {
                    'id': f"{doc['id']}_chunk_{i}",
                    'content': chunk,
                    'title': title,
                    'path': path,
                    'source_doc': doc['id']
                }
                chunks.append(chunk_doc)
        
        logger.info(f"Split into {len(chunks)} chunks")
        return chunks
    
    def _split_text(self, text: str) -> List[str]:
        """Split text into overlapping chunks"""
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + self.chunk_size
            
            # If we're near the end, just take the remainder
            if end >= len(text):
                chunks.append(text[start:])
                break
            
            # Find a good break point (try to break at sentence or paragraph boundary)
            chunk = text[start:end]
            
            # Look for good break points before the hard limit
            break_points = ['. ', '! ', '? ', '\n\n', '\n# ', '\n## ', '\n### ']
            best_break = end - self.overlap  # Default break point with overlap
            
            for bp in break_points:
                last_bp = chunk.rfind(bp)
                if last_bp != -1 and last_bp > start + self.chunk_size // 2:  # Only break if it's not too early
                    best_break = start + last_bp + len(bp)
                    break
            
            chunks.append(text[start:best_break])
            start = best_break - self.overlap  # Apply overlap
        
        return chunks

# For the RAG system, we'll use sentence-transformers for embeddings
# and a simple similarity search approach
try:
    from sentence_transformers import SentenceTransformer
    import numpy as np
    from sklearn.metrics.pairwise import cosine_similarity
    
    class EmbeddingStore:
        """Store and search document embeddings"""
        
        def __init__(self):
            # Use a pre-trained model for embeddings
            self.model = SentenceTransformer('all-MiniLM-L6-v2')
            self.chunks = []
            self.embeddings = None
        
        def add_chunks(self, chunks: List[Dict[str, Any]]):
            """Add document chunks and compute their embeddings"""
            self.chunks = chunks
            texts = [chunk['content'] for chunk in chunks]
            
            logger.info("Computing embeddings for chunks...")
            self.embeddings = self.model.encode(texts)
            logger.info(f"Computed embeddings for {len(texts)} chunks")
        
        def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
            """Search for relevant chunks based on query"""
            if self.embeddings is None or len(self.embeddings) == 0:
                return []
            
            # Encode the query
            query_embedding = self.model.encode([query])
            
            # Calculate similarities
            similarities = cosine_similarity(query_embedding, self.embeddings)[0]
            
            # Get top-k most similar chunks
            top_indices = np.argsort(similarities)[::-1][:top_k]
            
            results = []
            for idx in top_indices:
                if similarities[idx] > 0.1:  # Only return chunks with reasonable similarity
                    chunk = self.chunks[idx].copy()
                    chunk['similarity'] = float(similarities[idx])
                    results.append(chunk)
            
            return results

except ImportError:
    logger.warning("sentence-transformers not available. Using mock implementation.")
    
    class EmbeddingStore:
        """Mock embedding store for when dependencies are not available"""
        
        def __init__(self):
            self.chunks = []
        
        def add_chunks(self, chunks: List[Dict[str, Any]]):
            """Add document chunks"""
            self.chunks = chunks
        
        def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
            """Mock search implementation"""
            # Simple keyword matching for demo purposes
            results = []
            query_lower = query.lower()
            
            for chunk in self.chunks:
                content_lower = chunk['content'].lower()
                if any(word in content_lower for word in query_lower.split()[:3]):  # Match first 3 words
                    chunk_copy = chunk.copy()
                    chunk_copy['similarity'] = 0.5  # Mock similarity
                    results.append(chunk_copy)
            
            return results[:top_k]

class RAGChatbot:
    """RAG Chatbot for the Physical AI and Humanoid Robotics book"""
    
    def __init__(self, docs_path: str):
        self.docs_path = docs_path
        self.document_loader = DocumentLoader(docs_path)
        self.text_splitter = TextSplitter()
        self.embedding_store = EmbeddingStore()
        self.conversation_history = []
        
        # Load and process documents
        self._initialize_kb()
    
    def _initialize_kb(self):
        """Initialize the knowledge base"""
        logger.info("Initializing knowledge base...")
        
        # Load documents
        documents = self.document_loader.load_documents()
        
        # Split into chunks
        chunks = self.text_splitter.split_documents(documents)
        
        # Add to embedding store
        self.embedding_store.add_chunks(chunks)
        
        logger.info("Knowledge base initialized successfully!")
    
    def get_relevant_context(self, query: str, top_k: int = 3) -> str:
        """Get relevant context from the knowledge base"""
        results = self.embedding_store.search(query, top_k)
        
        context_parts = []
        for result in results:
            context_parts.append(f"Source: {result['path']}\nContent: {result['content'][:500]}...\n")
        
        return "\n".join(context_parts)
    
    def generate_response(self, query: str, context: str) -> str:
        """Generate response using the context"""
        # This is a simplified response generation
        # In a real system, you would use a language model
        
        if not context:
            return "I couldn't find any relevant information in the book to answer your question. Please try rephrasing your question."
        
        # Simple response generation based on context
        # In a real implementation, you would use a more sophisticated approach
        response = f"Based on the Physical AI and Humanoid Robotics book:\n\n{context}\n\nThis information comes from the book's content on physical AI and humanoid robotics."
        
        return response
    
    def chat(self, user_query: str) -> str:
        """Main chat method"""
        logger.info(f"Processing query: {user_query}")
        
        # Get relevant context
        context = self.get_relevant_context(user_query)
        
        # Generate response
        response = self.generate_response(user_query, context)
        
        # Store in conversation history
        self.conversation_history.append({
            'query': user_query,
            'response': response,
            'timestamp': __import__('datetime').datetime.now().isoformat()
        })
        
        return response

def main():
    """Main function to run the RAG chatbot"""
    # Path to the docs directory
    docs_path = "G:\\Python\\ai-book\\physical-ai-and-humanoid-robotics\\docusaurus-website\\physical-ai-website\\docs"
    
    # Create the chatbot
    chatbot = RAGChatbot(docs_path)
    
    print("Physical AI and Humanoid Robotics RAG Chatbot")
    print("=" * 50)
    print("Ask me anything about Physical AI and Humanoid Robotics!")
    print("Type 'quit' to exit.\n")
    
    while True:
        try:
            user_input = input("You: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("Chatbot: Goodbye! Thanks for learning about Physical AI and Humanoid Robotics!")
                break
            
            if not user_input:
                continue
            
            response = chatbot.chat(user_input)
            print(f"Chatbot: {response}\n")
            
        except KeyboardInterrupt:
            print("\nChatbot: Goodbye! Thanks for learning about Physical AI and Humanoid Robotics!")
            break
        except Exception as e:
            print(f"Chatbot: Sorry, I encountered an error: {e}\n")

if __name__ == "__main__":
    main()