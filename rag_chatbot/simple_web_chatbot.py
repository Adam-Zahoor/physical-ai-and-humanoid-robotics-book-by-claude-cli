"""
Simplified Web-based RAG Chatbot for Physical AI and Humanoid Robotics Book
This creates a Flask API that can be integrated with the Docusaurus website
"""

from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import os
import sys
import json
from pathlib import Path

# Simplified version without heavy dependencies
class SimpleRAGChatbot:
    """Simplified RAG chatbot without heavy dependencies"""

    def __init__(self, docs_path: str):
        self.docs_path = Path(docs_path)
        self.knowledge_base = self._load_knowledge_base()
        
    def _load_knowledge_base(self):
        """Load knowledge base from markdown files"""
        knowledge = []
        
        # Walk through all markdown files in the docs directory
        for md_file in self.docs_path.rglob("*.md"):
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # Create knowledge entry
                knowledge.append({
                    'id': str(md_file.relative_to(self.docs_path)),
                    'content': content,
                    'path': str(md_file),
                    'title': self._extract_title(content) or str(md_file.name)
                })
                
            except Exception as e:
                print(f"Error loading document {md_file}: {e}")
                
        print(f"Loaded {len(knowledge)} documents into knowledge base")
        return knowledge
    
    def _extract_title(self, content: str) -> str:
        """Extract title from markdown content"""
        lines = content.split('\n')
        for line in lines[:10]:  # Check first 10 lines
            if line.strip().startswith('# '):
                return line.strip()[2:]  # Remove '# ' prefix
        return ""
    
    def search_knowledge(self, query: str, top_k: int = 3) -> list:
        """Simple keyword-based search in knowledge base"""
        query_lower = query.lower()
        results = []
        
        for doc in self.knowledge_base:
            content_lower = doc['content'].lower()
            # Count keyword matches
            keywords = query_lower.split()
            matches = sum(1 for keyword in keywords if keyword in content_lower)
            
            if matches > 0:
                results.append({
                    'document': doc,
                    'matches': matches,
                    'relevance': matches / len(keywords) if keywords else 0
                })
        
        # Sort by relevance and return top_k
        results.sort(key=lambda x: x['relevance'], reverse=True)
        return results[:top_k]
    
    def generate_response(self, query: str) -> str:
        """Generate response based on knowledge base"""
        search_results = self.search_knowledge(query)
        
        if not search_results:
            return "I couldn't find any relevant information in the book to answer your question. Please try rephrasing your question."
        
        # Combine relevant information from top results
        context_parts = []
        for result in search_results[:2]:  # Use top 2 results
            doc = result['document']
            # Extract relevant portion (first 500 chars after title)
            content_lines = doc['content'].split('\n')
            content_text = ' '.join(content_lines[1:])  # Skip title line
            snippet = content_text[:500] + "..." if len(content_text) > 500 else content_text
            context_parts.append(f"From {doc['title']}: {snippet}")
        
        context = " ".join(context_parts)
        
        response = f"Based on the Physical AI and Humanoid Robotics book:\n\n{context}\n\nThis information comes from the book's content on physical AI and humanoid robotics."
        
        return response

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend integration

# Initialize the chatbot (this will take some time during startup)
print("Initializing Simple RAG Chatbot... This may take a moment.")
DOCS_PATH = "G:\\Python\\ai-book\\physical-ai-and-humanoid-robotics\\docusaurus-website\\physical-ai-website\\docs"
chatbot = SimpleRAGChatbot(DOCS_PATH)
print("Simple RAG Chatbot initialized successfully!")

@app.route('/')
def home():
    """Serve the chatbot interface"""
    html_template = '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Physical AI & Humanoid Robotics Chatbot</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                max-width: 800px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f5f5f5;
            }
            .chat-container {
                background-color: white;
                border-radius: 10px;
                padding: 20px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                height: 600px;
                display: flex;
                flex-direction: column;
            }
            .chat-messages {
                flex-grow: 1;
                overflow-y: auto;
                margin-bottom: 20px;
                padding: 10px;
                background-color: #fafafa;
                border-radius: 5px;
                height: 400px;
            }
            .message {
                margin: 10px 0;
                padding: 10px;
                border-radius: 5px;
                max-width: 80%;
            }
            .user-message {
                background-color: #007bff;
                color: white;
                margin-left: auto;
                text-align: right;
            }
            .bot-message {
                background-color: #e9ecef;
                color: black;
                margin-right: auto;
            }
            .input-area {
                display: flex;
                gap: 10px;
            }
            #user-input {
                flex-grow: 1;
                padding: 10px;
                border: 1px solid #ddd;
                border-radius: 5px;
                font-size: 16px;
            }
            #send-button {
                padding: 10px 20px;
                background-color: #007bff;
                color: white;
                border: none;
                border-radius: 5px;
                cursor: pointer;
                font-size: 16px;
            }
            #send-button:hover {
                background-color: #0056b3;
            }
            .typing-indicator {
                display: none;
                color: #666;
                font-style: italic;
                margin: 10px 0;
            }
        </style>
    </head>
    <body>
        <h1>Physical AI & Humanoid Robotics Assistant</h1>
        <div class="chat-container">
            <div id="chat-messages" class="chat-messages">
                <div class="message bot-message">
                    Hello! I'm your Physical AI and Humanoid Robotics assistant. Ask me anything about the book!
                </div>
            </div>
            <div class="typing-indicator" id="typing-indicator">
                Assistant is thinking...
            </div>
            <div class="input-area">
                <input type="text" id="user-input" placeholder="Ask a question about Physical AI and Humanoid Robotics..." onkeypress="handleKeyPress(event)">
                <button id="send-button" onclick="sendMessage()">Send</button>
            </div>
        </div>

        <script>
            function sendMessage() {
                const inputElement = document.getElementById('user-input');
                const message = inputElement.value.trim();
                
                if (!message) return;
                
                // Add user message to chat
                addMessage(message, 'user');
                inputElement.value = '';
                
                // Show typing indicator
                document.getElementById('typing-indicator').style.display = 'block';
                
                // Send message to backend
                fetch('/chat', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({query: message})
                })
                .then(response => response.json())
                .then(data => {
                    // Hide typing indicator
                    document.getElementById('typing-indicator').style.display = 'none';
                    
                    // Add bot response to chat
                    addMessage(data.response, 'bot');
                })
                .catch(error => {
                    console.error('Error:', error);
                    document.getElementById('typing-indicator').style.display = 'none';
                    addMessage('Sorry, I encountered an error processing your request.', 'bot');
                });
            }
            
            function addMessage(message, sender) {
                const chatMessages = document.getElementById('chat-messages');
                
                const messageDiv = document.createElement('div');
                messageDiv.classList.add('message');
                messageDiv.classList.add(sender === 'user' ? 'user-message' : 'bot-message');
                messageDiv.textContent = message;
                
                chatMessages.appendChild(messageDiv);
                
                // Scroll to bottom
                chatMessages.scrollTop = chatMessages.scrollHeight;
            }
            
            function handleKeyPress(event) {
                if (event.key === 'Enter') {
                    sendMessage();
                }
            }
        </script>
    </body>
    </html>
    '''
    return render_template_string(html_template)

@app.route('/chat', methods=['POST'])
def chat():
    """Handle chat requests"""
    try:
        data = request.json
        user_query = data.get('query', '')
        
        if not user_query:
            return jsonify({'error': 'No query provided'}), 400
        
        # Get response from our simple RAG chatbot
        response = chatbot.generate_response(user_query)
        
        return jsonify({
            'response': response,
            'query': user_query
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'message': 'Simple RAG Chatbot API is running'})

if __name__ == '__main__':
    print("Starting Simple RAG Chatbot Web Interface...")
    print("Server will be available at http://localhost:5001")
    app.run(host='0.0.0.0', port=5001, debug=False)