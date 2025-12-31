"""
Streamlit Interface for Physical AI and Humanoid Robotics RAG Chatbot
Simplified version compatible with the new rag_system
"""

import streamlit as st
import os
from pathlib import Path
import logging

# Add the parent directory to the path to import rag_system
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from rag_system import RAGSystem

# Configure page
st.set_page_config(
    page_title="Physical AI & Humanoid Robotics Assistant",
    page_icon="🤖",
    layout="wide"
)

# Initialize session state
if 'rag_system' not in st.session_state:
    st.session_state.rag_system = None

if 'messages' not in st.session_state:
    st.session_state.messages = []

if 'book_path' not in st.session_state:
    st.session_state.book_path = ""

def initialize_rag_system():
    """Initialize the RAG system with the book path"""
    if not st.session_state.book_path:
        st.error("Please enter the path to the book directory")
        return False

    book_path = Path(st.session_state.book_path)
    if not book_path.exists():
        st.error(f"Book path does not exist: {st.session_state.book_path}")
        return False

    try:
        # Initialize RAG system
        rag_system = RAGSystem(str(book_path))

        # Load and index documents
        if rag_system.load_and_index_documents():
            st.session_state.rag_system = rag_system
            st.success("RAG system initialized successfully!")
            return True
        else:
            st.error("Failed to initialize RAG system")
            return False

    except Exception as e:
        st.error(f"Error initializing RAG system: {str(e)}")
        return False

# Sidebar
with st.sidebar:
    st.title("📚 Book Assistant Setup")

    # Book path input
    st.session_state.book_path = st.text_input(
        "Path to book directory:",
        value=st.session_state.book_path or "G:/Python/ai-book/physical-ai-and-humanoid-robotics/book",
        help="Enter the path to the directory containing the book chapters"
    )

    # Initialize button
    if st.button("Initialize RAG System", type="primary"):
        initialize_rag_system()

    # Status
    if st.session_state.rag_system:
        st.success("✅ RAG System Ready")
    else:
        st.warning("⚠️ RAG System Not Initialized")

    # Clear chat
    if st.button("Clear Chat"):
        st.session_state.messages = []
        st.rerun()

# Main content
st.title("🤖 Physical AI & Humanoid Robotics Assistant")
st.markdown("""
Welcome to the Physical AI and Humanoid Robotics Assistant! This AI-powered assistant can answer questions about:
- Embodied Intelligence
- Humanoid Robot Architectures
- Simulation Platforms
- Motion Planning and Control
- Human-Robot Interaction
- And much more!

Ask any question about the book content and get accurate, context-aware responses.
""")

# Display chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Ask a question about Physical AI and Humanoid Robotics..."):
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Display user message
    with st.chat_message("user"):
        st.markdown(prompt)

    # Display assistant response
    with st.chat_message("assistant"):
        if st.session_state.rag_system:
            with st.spinner("Thinking..."):
                try:
                    # Get response from RAG system
                    response = st.session_state.rag_system.query(prompt)

                    # Display the answer
                    answer = response['answer']
                    st.markdown(answer)

                    # Add sources if available
                    if response['sources']:
                        with st.expander("📚 Sources Referenced"):
                            for i, source in enumerate(response['sources'][:3]):  # Show top 3 sources
                                st.write(f"**Source {i+1}:** {source['source']}")
                                st.write(f"**Chapter:** {source['chapter']}")
                                st.caption(f"Content preview: {source['content'][:200]}...")
                                st.divider()

                    # Add assistant response to chat history
                    st.session_state.messages.append({"role": "assistant", "content": answer})

                except Exception as e:
                    error_msg = f"Sorry, I encountered an error processing your question: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})
        else:
            error_msg = "Please initialize the RAG system first by providing the book path and clicking 'Initialize RAG System'"
            st.error(error_msg)
            st.session_state.messages.append({"role": "assistant", "content": error_msg})

# Add some example questions
with st.expander("💡 Example Questions"):
    st.markdown("""
    Here are some example questions you can ask:

    - What is embodied intelligence and how does it differ from digital AI?
    - Explain the key components of humanoid robot architecture
    - How do simulation platforms like Gazebo help in robotics development?
    - What are the main challenges in human-robot interaction?
    - Describe the perception systems used in humanoid robots
    - How does motion planning work for humanoid robots?
    - What safety considerations are important in humanoid robotics?
    - Explain the role of ROS 2 in humanoid robotics
    - What are the ethical implications of humanoid robots?
    - How do you implement balance control in bipedal robots?
    """)
