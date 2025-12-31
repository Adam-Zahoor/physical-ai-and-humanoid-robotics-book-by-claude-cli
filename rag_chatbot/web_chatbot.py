"""
Web-based RAG Chatbot for Physical AI and Humanoid Robotics Book
This creates a Flask API that can be integrated with the Docusaurus website
"""

from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import os
import sys
from pathlib import Path

# Add the rag_chatbot directory to the path so we can import our classes
sys.path.insert(0, 'G:\\Python\\ai-book\\physical-ai-and-humanoid-robotics\\rag_chatbot')

# Import the RAG components from our existing implementation
from rag_chatbot_final import RAGChatbot, DocumentLoader, TextSplitter, EmbeddingStore

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend integration

# Initialize the chatbot (this will take some time during startup)
print("Initializing RAG Chatbot... This may take a moment.")
DOCS_PATH = "G:\\Python\\ai-book\\physical-ai-and-humanoid-robotics\\docusaurus-website\\physical-ai-website\\docs"
chatbot = RAGChatbot(DOCS_PATH)
print("RAG Chatbot initialized successfully!")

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
        
        # Get response from our RAG chatbot
        response = chatbot.chat(user_query)
        
        return jsonify({
            'response': response,
            'query': user_query
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'message': 'RAG Chatbot API is running'})

if __name__ == '__main__':
    print("Starting RAG Chatbot Web Interface...")
    print("Server will be available at http://localhost:5001")
    app.run(host='0.0.0.0', port=5001, debug=False)