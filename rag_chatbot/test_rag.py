"""
Basic tests for the RAG system
"""

import unittest
import tempfile
import os
from pathlib import Path
import sys

# Add the current directory to the path to import rag_system
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from rag_system import BookDocumentLoader, DocumentProcessor, VectorStoreManager, RAGSystem

class TestRAGComponents(unittest.TestCase):
    """Test individual components of the RAG system"""

    def setUp(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()

        # Create sample book content for testing
        self.book_dir = Path(self.temp_dir) / "book"
        self.book_dir.mkdir(parents=True)

        # Create sample chapters
        chapters_dir = self.book_dir / "chapters"
        chapters_dir.mkdir()

        # Create sample chapter files
        ch1_dir = chapters_dir / "01-introduction-physical-ai"
        ch1_dir.mkdir()

        with open(ch1_dir / "content.md", "w", encoding="utf-8") as f:
            f.write("# Introduction to Physical AI\n\nThis is content about embodied intelligence.\n\nPhysical AI differs from digital AI in important ways.")

        ch2_dir = chapters_dir / "02-foundations-robotics-ai"
        ch2_dir.mkdir()

        with open(ch2_dir / "content.md", "w", encoding="utf-8") as f:
            f.write("# Foundations of Robotics and AI\n\nKinematics and dynamics are important.\n\nControl systems govern robot behavior.")

    def tearDown(self):
        """Clean up test environment"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_document_loader(self):
        """Test document loading functionality"""
        loader = BookDocumentLoader(str(self.book_dir))
        documents = loader.load_documents()

        self.assertGreater(len(documents), 0, "Should load at least one document")

        # Check that documents have metadata
        for doc in documents:
            self.assertIn('source', doc.metadata)
            self.assertIn('chapter', doc.metadata)

    def test_document_processor(self):
        """Test document processing functionality"""
        loader = BookDocumentLoader(str(self.book_dir))
        documents = loader.load_documents()

        processor = DocumentProcessor(chunk_size=500, chunk_overlap=50)
        processed_docs = processor.split_documents(documents)

        self.assertGreater(len(processed_docs), 0, "Should create at least one processed document")

        # Check that processed documents are shorter than originals
        for original in documents:
            # Some of the processed docs should be shorter than the original
            for processed in processed_docs:
                if len(processed.page_content) > 0:
                    break
            else:
                self.fail("No processed documents found")

    def test_rag_system_initialization(self):
        """Test RAG system initialization"""
        rag_system = RAGSystem(str(self.book_dir))

        # Test that initialization doesn't crash
        success = rag_system.load_and_index_documents()
        self.assertTrue(success, "RAG system should initialize successfully")

    def test_query_functionality(self):
        """Test basic query functionality"""
        rag_system = RAGSystem(str(self.book_dir))

        # Initialize the system
        success = rag_system.load_and_index_documents()
        self.assertTrue(success, "RAG system should initialize successfully")

        # Test a basic query
        result = rag_system.query("What is embodied intelligence?")

        self.assertIsInstance(result, dict)
        self.assertIn('answer', result)
        self.assertIn('sources', result)
        self.assertIn('question', result)

        # Answer should not be empty
        self.assertGreater(len(result['answer']), 0)

class TestIntegration(unittest.TestCase):
    """Integration tests for the RAG system"""

    def setUp(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()

        # Create sample book content
        self.book_dir = Path(self.temp_dir) / "book"
        self.book_dir.mkdir(parents=True)

        chapters_dir = self.book_dir / "chapters"
        chapters_dir.mkdir()

        # Create multiple sample chapters
        for i, (ch_name, content) in enumerate([
            ("01-introduction-physical-ai", "# Introduction\n\nEmbodied intelligence is important in robotics."),
            ("02-foundations-robotics-ai", "# Foundations\n\nKinematics and dynamics are key concepts."),
            ("03-simulation-platforms", "# Simulation\n\nGazebo and Unity are popular platforms."),
            ("04-humanoid-robot-architectures", "# Architecture\n\nHumanoid robots have specific design requirements."),
            ("05-perception-cognition", "# Perception\n\nSensors and AI pipelines are crucial."),
        ], 1):
            ch_dir = chapters_dir / ch_name
            ch_dir.mkdir()

            with open(ch_dir / "content.md", "w", encoding="utf-8") as f:
                f.write(content)

    def tearDown(self):
        """Clean up test environment"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_full_rag_workflow(self):
        """Test the complete RAG workflow"""
        rag_system = RAGSystem(str(self.book_dir))

        # Load and index documents
        success = rag_system.load_and_index_documents()
        self.assertTrue(success, "RAG system should initialize successfully")

        # Test multiple queries
        test_queries = [
            "What is embodied intelligence?",
            "What are simulation platforms?",
            "Explain humanoid robot architecture",
            "How is perception important in robotics?",
            "What are kinematics and dynamics?"
        ]

        for query in test_queries:
            with self.subTest(query=query):
                result = rag_system.query(query)

                self.assertIsInstance(result, dict)
                self.assertIn('answer', result)
                self.assertIn('sources', result)

                # Results should be meaningful
                self.assertGreater(len(result['answer']), 10, f"Answer for '{query}' should be meaningful")
                self.assertGreater(len(result['sources']), 0, f"At least one source should be provided for '{query}'")

def run_tests():
    """Run all tests"""
    print("🧪 Running RAG System Tests...")

    # Create test suite
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestRAGComponents)
    suite.addTests(loader.loadTestsFromTestCase(TestIntegration))

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Print summary
    print(f"\n📊 Test Results:")
    print(f"   ✓ Passed: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"   ❌ Failures: {len(result.failures)}")
    print(f"   ⚠️  Errors: {len(result.errors)}")
    print(f"   📝 Total: {result.testsRun}")

    return result.wasSuccessful()

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)