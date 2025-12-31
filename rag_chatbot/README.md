# Physical AI and Humanoid Robotics RAG Chatbot

This RAG (Retrieval-Augmented Generation) chatbot provides an AI-powered interface to the Physical AI and Humanoid Robotics book content. Users can ask questions about the book and receive context-aware, accurate responses based on the book's content.

## Features

- **Semantic Search**: Finds relevant content from the entire book using vector embeddings
- **Context-Aware Responses**: Generates answers based on retrieved context from the book
- **Source Attribution**: Shows which chapters and documents were used to generate the response
- **Interactive Interface**: Clean Streamlit-based web interface
- **Conversation Memory**: Remembers context from previous exchanges in the session

## Prerequisites

- Python 3.8+
- Google Gemini API key (for embeddings and LLM)
- Access to the Physical AI and Humanoid Robotics book content

## Installation

1. Clone the repository:
   ```bash
   git clone <your-repo-url>
   cd rag_chatbot
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set up environment variables:
   ```bash
   cp .env.example .env
   # Edit .env with your OpenAI API key
   ```

## Usage

### Web Interface (Recommended)

Start the Streamlit application:

```bash
streamlit run streamlit_app.py
```

Then open your browser to `http://localhost:8501` and follow the instructions to initialize the system with your book path.

### Command Line Interface

Query the system directly:

```bash
python rag_system.py --book-path /path/to/book/directory --query "Your question here"
```

### Interactive Mode

Run without a query to enter interactive mode:

```bash
python rag_system.py --book-path /path/to/book/directory
```

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Book Content  │───▶│  Embedding &  │───▶│   Vector DB     │
│   (Markdown)    │    │  Chunking     │    │  (ChromaDB)     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                             │
┌─────────────────┐    ┌─────────────────┐    └─────────────────┘
│   User Query    │───▶│  RAG Chain     │───▶│  AI Response    │
│                 │    │  (LangChain)    │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Components

- **Document Loader**: Loads and parses all book content from the chapters directory
- **Text Splitter**: Splits documents into manageable chunks for embedding
- **Vector Store**: ChromaDB for storing and retrieving semantic embeddings
- **LLM**: OpenAI GPT model for generating context-aware responses
- **Retriever**: Finds relevant book content based on user queries
- **Streamlit UI**: Web interface for easy interaction

## Configuration

The system can be configured via environment variables in the `.env` file:

- `GOOGLE_API_KEY`: Your Google Gemini API key
- `LLM_MODEL`: LLM model to use (default: gemini-pro)
- `EMBEDDING_MODEL`: Embedding model (default: models/embedding-001)
- `CHROMA_DB_PATH`: Path to store the vector database
- `CHUNK_SIZE`: Size of text chunks for processing
- `TEMPERATURE`: Creativity vs factuality balance

## Supported Queries

The chatbot can answer questions about:

- Embodied Intelligence concepts
- Humanoid robot architectures and components
- Simulation platforms (Gazebo, Unity, NVIDIA Isaac)
- Motion planning and control systems
- Human-robot interaction principles
- Perception and cognition systems
- ROS 2 integration
- Safety and ethical considerations
- Advanced topics and future directions

## Example Questions

- "What is embodied intelligence?"
- "Explain the key components of a humanoid robot"
- "How does motion planning work for bipedal robots?"
- "What safety considerations are important in HRI?"
- "Describe the perception systems used in humanoid robots"

## Performance Tips

- The first initialization will take time as it processes all book content
- Subsequent runs will be faster as the vector database is persisted
- For best results, ask specific questions related to the book content
- The system remembers conversation context within a session

## Troubleshooting

If you encounter issues:

1. Verify your OpenAI API key is correct and has sufficient credits
2. Ensure the book path points to the correct directory with markdown files
3. Check that all required dependencies are installed
4. Look at the console output for specific error messages

## Security

- Store your Google API key securely and never commit it to version control
- The system only accesses content from the specified book directory
- No user data is stored beyond the current session

## Customization

The system can be customized for different books or content by modifying the document loader to point to your content directory.