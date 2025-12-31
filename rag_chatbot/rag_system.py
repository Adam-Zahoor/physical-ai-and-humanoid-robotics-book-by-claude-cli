"""
RAG (Retrieval-Augmented Generation) System for Physical AI and Humanoid Robotics Book
Simple version using in-memory storage with NumPy (no chromadb required)
"""

import os
import sys
import logging
import pickle
import numpy as np
from typing import List, Dict, Any
from pathlib import Path
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configure Google Gemini API
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "")
if GOOGLE_API_KEY:
    genai.configure(api_key=GOOGLE_API_KEY)


class BookDocumentLoader:
    """Load and process documents from the Physical AI and Humanoid Robotics book"""

    def __init__(self, book_path: str):
        self.book_path = Path(book_path)

    def load_documents(self) -> List[Dict[str, str]]:
        """Load all documents from the book directories"""
        documents = []

        # Load from all chapter directories
        for chapter_dir in self.book_path.glob("chapters/**"):
            if chapter_dir.is_dir():
                for txt_file in chapter_dir.glob("**/*.md"):
                    try:
                        with open(txt_file, 'r', encoding='utf-8') as f:
                            content = f.read()

                        doc = {
                            "page_content": content,
                            "metadata": {
                                "source": str(txt_file.relative_to(self.book_path)),
                                "chapter": chapter_dir.name
                            }
                        }
                        documents.append(doc)
                    except Exception as e:
                        logger.warning(f"Could not load {txt_file}: {e}")

        # Also load from the main book directory (excluding chapters)
        for txt_file in self.book_path.glob("**/*.md"):
            if "chapters" not in str(txt_file):
                try:
                    with open(txt_file, 'r', encoding='utf-8') as f:
                        content = f.read()

                    doc = {
                        "page_content": content,
                        "metadata": {
                            "source": str(txt_file.relative_to(self.book_path)),
                            "chapter": "other"
                        }
                    }
                    documents.append(doc)
                except Exception as e:
                    logger.warning(f"Could not load {txt_file}: {e}")

        logger.info(f"Loaded {len(documents)} documents from book")
        return documents


class TextSplitter:
    """Simple text splitter for documents"""

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split_documents(self, documents: List[Dict]) -> List[Dict]:
        """Split documents into chunks"""
        split_docs = []

        for doc in documents:
            content = doc["page_content"]
            metadata = doc["metadata"]

            # Split by paragraphs first
            paragraphs = content.split("\n\n")

            current_chunk = ""
            current_sources = []

            for para in paragraphs:
                para = para.strip()
                if not para:
                    continue

                # If adding this paragraph would exceed chunk size, save current chunk
                if len(current_chunk) + len(para) + 2 > self.chunk_size and current_chunk:
                    split_docs.append({
                        "page_content": current_chunk.strip(),
                        "metadata": {**metadata, "sources": current_sources}
                    })

                    # Start new chunk with overlap
                    if self.chunk_overlap > 0 and len(current_chunk) > self.chunk_overlap:
                        overlap_start = max(0, len(current_chunk) - self.chunk_overlap)
                        current_chunk = current_chunk[overlap_start:]
                        current_sources = ["..."]
                    else:
                        current_chunk = ""
                        current_sources = []

                current_chunk += ("\n\n" if current_chunk else "") + para
                current_sources.append(para[:50] + "..." if len(para) > 50 else para)

            # Don't forget the last chunk
            if current_chunk:
                split_docs.append({
                    "page_content": current_chunk.strip(),
                    "metadata": {**metadata, "sources": current_sources}
                })

        logger.info(f"Split into {len(split_docs)} document chunks")
        return split_docs


class GoogleEmbeddings:
    """Google Gemini embeddings using the genai API"""

    def __init__(self, model: str = "models/embedding-001"):
        self.model = model

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of documents"""
        embeddings = []
        for text in texts:
            try:
                result = genai.embed_content(
                    model=self.model,
                    content=text,
                    task_type="retrieval_document"
                )
                embeddings.append(result["embedding"])
            except Exception as e:
                logger.error(f"Error embedding document: {e}")
                # Return random vector as fallback for testing
                embeddings.append(np.random.randn(768).tolist())

        return embeddings

    def embed_query(self, text: str) -> List[float]:
        """Embed a query"""
        try:
            result = genai.embed_content(
                model=self.model,
                content=text,
                task_type="retrieval_query"
            )
            return result["embedding"]
        except Exception as e:
            logger.error(f"Error embedding query: {e}")
            return np.random.randn(768).tolist()


class SimpleVectorStore:
    """Simple in-memory vector store using NumPy"""

    def __init__(self, persist_path: str = None):
        self.documents = []  # List of document texts
        self.metadatas = []  # List of metadata dicts
        self.embeddings = None  # NumPy array of embeddings
        self.persist_path = persist_path
        self._load_if_exists()

    def _load_if_exists(self):
        """Load from disk if exists"""
        if self.persist_path and os.path.exists(self.persist_path + "_embeddings.pkl"):
            try:
                with open(self.persist_path + "_embeddings.pkl", 'rb') as f:
                    data = pickle.load(f)
                    self.documents = data.get('documents', [])
                    self.metadatas = data.get('metadatas', [])
                    self.embeddings = data.get('embeddings', None)
                logger.info(f"Loaded {len(self.documents)} documents from vector store")
            except Exception as e:
                logger.warning(f"Could not load vector store: {e}")

    def _save_to_disk(self):
        """Save to disk"""
        if self.persist_path and self.embeddings is not None:
            try:
                os.makedirs(os.path.dirname(self.persist_path), exist_ok=True)
                with open(self.persist_path + "_embeddings.pkl", 'wb') as f:
                    pickle.dump({
                        'documents': self.documents,
                        'metadatas': self.metadatas,
                        'embeddings': self.embeddings
                    }, f)
            except Exception as e:
                logger.warning(f"Could not save vector store: {e}")

    def add_documents(self, texts: List[str], embeddings: List[List[float]], metadatas: List[Dict]):
        """Add documents to the store"""
        self.documents.extend(texts)
        self.metadatas.extend(metadatas)

        if self.embeddings is None:
            self.embeddings = np.array(embeddings)
        else:
            self.embeddings = np.vstack([self.embeddings, embeddings])

        self._save_to_disk()
        logger.info(f"Added {len(texts)} documents to vector store (total: {len(self.documents)})")

    def similarity_search(self, query_embedding: List[float], k: int = 5) -> List[Dict]:
        """Search for similar documents using cosine similarity"""
        if self.embeddings is None or len(self.embeddings) == 0:
            return []

        query_vec = np.array(query_embedding)
        query_norm = np.linalg.norm(query_vec)

        if query_norm == 0:
            return []

        # Compute cosine similarity
        similarities = np.dot(self.embeddings, query_vec) / (
            np.linalg.norm(self.embeddings, axis=1) * query_norm
        )

        # Get top k indices
        top_indices = np.argsort(similarities)[-k:][::-1]

        results = []
        for idx in top_indices:
            if similarities[idx] > 0.1:  # Threshold for relevance
                results.append({
                    "page_content": self.documents[idx],
                    "metadata": self.metadatas[idx],
                    "distance": 1 - similarities[idx]  # Convert similarity to distance
                })

        return results


class RAGChatbot:
    """RAG Chatbot for Physical AI and Humanoid Robotics Book"""

    def __init__(self, vector_store: SimpleVectorStore):
        self.vector_store = vector_store
        self.embeddings = GoogleEmbeddings()
        self.chat_history = []

    def _generate_answer(self, question: str, context_docs: List[Dict]) -> str:
        """Generate an answer using Gemini based on context"""
        if not GOOGLE_API_KEY:
            # Fallback: return context directly
            context = "\n\n".join([doc["page_content"][:500] for doc in context_docs])
            return f"Based on the book content:\n\n{context[:2000]}...\n\nNote: Add GOOGLE_API_KEY to .env for AI-generated answers."

        # Build context from retrieved documents
        context = ""
        sources = []
        for i, doc in enumerate(context_docs):
            context += f"\n--- Document {i+1} ---\n"
            context += doc["page_content"]
            sources.append(doc["metadata"].get("source", "Unknown"))

        # Create prompt for Gemini
        prompt = f"""You are a helpful assistant for the "Physical AI and Humanoid Robotics" book.
Answer the user's question based ONLY on the provided context from the book.

If the answer is not in the context, say "I couldn't find a specific answer to this question in the book."

Question: {question}

Context:
{context}

Answer in a helpful, informative manner:"""

        try:
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content(prompt)
            answer = response.text

            # Add sources to answer
            if sources:
                answer += f"\n\nSources: {', '.join(set(sources))}"

            return answer
        except Exception as e:
            logger.error(f"Error generating answer: {e}")
            return f"Sorry, I encountered an error: {str(e)}"

    def query(self, question: str) -> Dict[str, Any]:
        """Answer a question based on the book content"""
        try:
            # Add to chat history
            self.chat_history.append({"role": "user", "content": question})

            # Generate query embedding
            query_embedding = self.embeddings.embed_query(question)

            # Search for relevant documents
            context_docs = self.vector_store.similarity_search(query_embedding, k=5)

            if not context_docs:
                return {
                    "answer": "I couldn't find any relevant content in the book. Please try a different question.",
                    "sources": [],
                    "question": question
                }

            # Generate answer
            answer = self._generate_answer(question, context_docs)

            # Format sources
            sources = []
            for doc in context_docs:
                sources.append({
                    "content": doc["page_content"][:500] + "...",
                    "source": doc["metadata"].get("source", "Unknown"),
                    "chapter": doc["metadata"].get("chapter", "Unknown")
                })

            # Add assistant response to chat history
            self.chat_history.append({"role": "assistant", "content": answer})

            return {
                "answer": answer,
                "sources": sources,
                "question": question
            }
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            return {
                "answer": f"Sorry, I encountered an error processing your question: {str(e)}",
                "sources": [],
                "question": question
            }


class RAGSystem:
    """Main RAG System that orchestrates the components"""

    def __init__(self, book_path: str, persist_directory: str = "./vector_store"):
        self.book_path = Path(book_path)
        self.persist_directory = persist_directory

        # Initialize components
        self.document_loader = BookDocumentLoader(book_path)
        self.document_processor = TextSplitter()
        self.vector_store = SimpleVectorStore(persist_path=persist_directory)
        self.chatbot = None

    def load_and_index_documents(self) -> bool:
        """Load, process, and index all book documents"""
        logger.info("Starting document loading and indexing process...")

        # Check if already indexed
        if len(self.vector_store.documents) > 0:
            logger.info(f"Found {len(self.vector_store.documents)} already indexed documents")
            self.chatbot = RAGChatbot(self.vector_store)
            return True

        # Load documents
        documents = self.document_loader.load_documents()
        if not documents:
            logger.error("No documents were loaded. Check the book path.")
            return False

        # Process documents
        processed_docs = self.document_processor.split_documents(documents)

        # Generate embeddings
        logger.info("Generating embeddings for documents...")
        texts = [doc["page_content"] for doc in processed_docs]
        metadatas = [doc["metadata"] for doc in processed_docs]
        embeddings = GoogleEmbeddings().embed_documents(texts)

        # Add to vector store
        self.vector_store.add_documents(texts, embeddings, metadatas)

        # Initialize chatbot
        self.chatbot = RAGChatbot(self.vector_store)

        logger.info("Document loading and indexing completed!")
        return True

    def query(self, question: str) -> Dict[str, Any]:
        """Query the RAG system"""
        if not self.chatbot:
            return {
                "answer": "The RAG system has not been initialized yet. Please load documents first.",
                "sources": [],
                "question": question
            }

        return self.chatbot.query(question)


def main():
    """Main function for command-line interface"""
    import argparse

    parser = argparse.ArgumentParser(description="RAG Chatbot for Physical AI and Humanoid Robotics Book")
    parser.add_argument("--book-path", type=str, required=True, help="Path to the book directory")
    parser.add_argument("--persist-dir", type=str, default="./vector_store", help="Directory to persist vector database")
    parser.add_argument("--query", type=str, help="Single query to test the system")

    args = parser.parse_args()

    # Initialize RAG system
    rag_system = RAGSystem(args.book_path, args.persist_dir)

    if not rag_system.load_and_index_documents():
        print("Failed to load and index documents. Exiting.")
        sys.exit(1)

    if args.query:
        # Single query mode
        result = rag_system.query(args.query)
        print(f"Question: {result['question']}")
        print(f"Answer: {result['answer']}")
        print("\nSources:")
        for i, source in enumerate(result['sources'][:2]):
            print(f"{i+1}. {source['source']} (Chapter: {source['chapter']})")
            print(f"   Preview: {source['content'][:200]}...\n")
    else:
        # Interactive mode
        print("RAG Chatbot for Physical AI and Humanoid Robotics Book")
        print("Type 'quit' to exit\n")

        while True:
            try:
                question = input("Enter your question: ").strip()

                if question.lower() in ['quit', 'exit', 'q']:
                    break

                if not question:
                    continue

                result = rag_system.query(question)
                print(f"\nAnswer: {result['answer']}\n")

                if result['sources']:
                    print("Sources referenced:")
                    for i, source in enumerate(result['sources'][:3]):
                        print(f"  {i+1}. {source['source']} (Chapter: {source['chapter']})")
                    print()

            except KeyboardInterrupt:
                print("\nExiting...")
                break
            except Exception as e:
                print(f"Error: {e}")


if __name__ == "__main__":
    main()
