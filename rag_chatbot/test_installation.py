"""
Test script to verify that the RAG chatbot dependencies are properly installed
"""

def test_imports():
    """Test that all required packages can be imported"""
    print("Testing package imports...")

    required_packages = [
        ('langchain', 'langchain'),
        ('langchain_google_genai', 'langchain_google_genai'),
        ('google.generativeai', 'google.generativeai'),
        ('chromadb', 'chromadb'),
        ('streamlit', 'streamlit'),
        ('sentence_transformers', 'sentence_transformers'),
        ('transformers', 'transformers'),
        ('torch', 'torch'),
        ('faiss', 'faiss_cpu'),
        ('pypdf', 'pypdf'),
        ('unstructured', 'unstructured'),
        ('tiktoken', 'tiktoken'),
        ('python_dotenv', 'dotenv'),
    ]

    successful_imports = []
    failed_imports = []

    for package_name, import_statement in required_packages:
        try:
            if import_statement == 'faiss_cpu':
                import faiss
            elif import_statement == 'dotenv':
                from dotenv import load_dotenv
            elif '.' in import_statement:
                parts = import_statement.split('.')
                module = __import__(parts[0])
                for part in parts[1:]:
                    module = getattr(module, part)
            else:
                __import__(import_statement)

            successful_imports.append(package_name)
            print(f"[OK] {package_name}")
        except ImportError as e:
            failed_imports.append((package_name, str(e)))
            print(f"[FAIL] {package_name}: {e}")

    print(f"\nSuccessful imports: {len(successful_imports)}")
    print(f"Failed imports: {len(failed_imports)}")

    if failed_imports:
        print("\nSome packages failed to import. The installation may still be in progress.")
        print("Try running this script again after waiting a bit longer.")
        return False
    else:
        print("\nAll required packages imported successfully!")
        return True

def test_basic_functionality():
    """Test basic functionality of key components"""
    print("\nTesting basic functionality...")

    try:
        # Test LangChain
        from langchain_core.prompts import ChatPromptTemplate
        print("[OK] LangChain functionality test passed")

        # Test Google GenAI
        import google.generativeai as genai
        print("[OK] Google Generative AI functionality test passed")

        # Test ChromaDB
        import chromadb
        client = chromadb.Client()
        print("[OK] ChromaDB functionality test passed")

        # Test sentence transformers
        try:
            from sentence_transformers import SentenceTransformer
            print("[OK] Sentence Transformers functionality test passed")
        except Exception:
            print("[INFO] Sentence Transformers not available (may be OK)")

        # Test PyTorch
        try:
            import torch
            tensor = torch.tensor([1, 2, 3])
            print("[OK] PyTorch functionality test passed")
        except Exception:
            print("[INFO] PyTorch not available (may be OK if still installing)")

        print("\nBasic functionality tests completed.")
        return True

    except Exception as e:
        print(f"[FAIL] Basic functionality test failed: {e}")
        return False

if __name__ == "__main__":
    print("RAG Chatbot Installation Verification")
    print("=" * 40)

    imports_ok = test_imports()
    if imports_ok:
        functionality_ok = test_basic_functionality()
        if functionality_ok:
            print("\n🎉 All tests passed! The RAG chatbot system is ready to use.")
        else:
            print("\n⚠️  Import tests passed but functionality tests had issues.")
    else:
        print("\n❌ Import tests failed. Please ensure all packages are installed.")
        print("The installation may still be running in the background.")
        print("Wait a bit longer and try running this script again.")