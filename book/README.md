# Physical AI and Humanoid Robotics Book

This repository contains the content for the "Physical AI and Humanoid Robotics" book, an AI-native textbook that teaches Physical AI and Humanoid Robotics by bridging artificial intelligence with embodied, physical systems.

## Structure

The book is organized into 10 chapters, each designed to be modular and searchable for AI consumption:

- **chapters/** - All book chapters, organized by number
- **examples/** - Code examples and simulation exercises
- **exercises/** - Practical exercises for each chapter
- **diagrams/** - Visual diagrams and illustrations
- **tools/** - Utilities for RAG indexing and content validation

## Getting Started

### Prerequisites

- Ubuntu Linux 22.04 LTS (recommended)
- Python 3.11
- ROS 2 Humble Hawksbill
- Git

### Setup

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd physical-ai-humanoid-robotics-book
   ```

2. Install Python dependencies:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. For ROS 2 integration, follow the setup in `specs/001-ai-humanoid-robotics-book/quickstart.md`

### Running Examples

To run the Chapter 1 simulation example:
```bash
cd book/examples/simulation
python3 ch1-embodied-intelligence-demo.py
```

## AI-Native Features

This book is designed for retrieval-augmented generation (RAG) systems:

- Modular, searchable content
- Consistent metadata and tagging
- Tools for content indexing and validation
- Structured for AI consumption

## Contributing

See the contributing guidelines in the main repository.

## License

See the license information in the main repository.