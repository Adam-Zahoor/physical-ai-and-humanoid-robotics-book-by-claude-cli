"""
Demo script for the Physical AI and Humanoid Robotics RAG Chatbot
"""

import os
from pathlib import Path
import sys

# Add the current directory to the path to import rag_system
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from rag_system import RAGSystem

def demo():
    """Demonstrate the RAG system functionality"""
    print("🤖 Physical AI and Humanoid Robotics RAG Chatbot Demo")
    print("=" * 60)

    # Path to the book directory (adjust as needed)
    book_path = "G:/Python/ai-book/physical-ai-and-humanoid-robotics/book"

    if not Path(book_path).exists():
        print(f"❌ Book path does not exist: {book_path}")
        print("Please update the book_path variable in this script to point to your book directory")
        return

    print(f"📁 Loading book content from: {book_path}")
    print("⚡ Initializing RAG system...")

    # Initialize RAG system
    rag_system = RAGSystem(book_path)

    # Load and index documents
    if not rag_system.load_and_index_documents():
        print("❌ Failed to load and index documents")
        return

    print("✅ RAG system initialized successfully!")
    print("\n🎯 Demo Queries:")

    # Example questions to demonstrate functionality
    demo_questions = [
        "What is embodied intelligence?",
        "Explain the key components of humanoid robot architecture",
        "How do simulation platforms like Gazebo help in robotics development?",
        "What are the main challenges in human-robot interaction?",
        "Describe the perception systems used in humanoid robots",
        "How does motion planning work for humanoid robots?",
        "What safety considerations are important in humanoid robotics?",
        "Explain the role of ROS 2 in humanoid robotics"
    ]

    for i, question in enumerate(demo_questions, 1):
        print(f"\n{i}. Question: {question}")
        print("-" * 40)

        try:
            result = rag_system.query(question)
            print(f"Answer: {result['answer']}")

            if result['sources']:
                print(f"📖 Sources referenced: {len(result['sources'])}")
                for j, source in enumerate(result['sources'][:2], 1):  # Show top 2 sources
                    print(f"   {j}. {source['source']} (Chapter: {source['chapter']})")
                    print(f"      Preview: {source['content'][:100]}...")

        except Exception as e:
            print(f"❌ Error processing query: {e}")

        print("\n" + "="*60)

    print("\n🎉 Demo completed!")
    print("\n💡 You can now use the Streamlit interface for interactive conversations:")
    print("   streamlit run streamlit_app.py")

if __name__ == "__main__":
    demo()