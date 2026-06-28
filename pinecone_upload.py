
    
    
    
import os
from pinecone import Pinecone, ServerlessSpec
from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings 

# --- CONFIGURATION (UPDATE THESE WITH YOUR REGENERATED KEYS) ---
# IMPORTANT: Use your newly regenerated API keys here!
from dotenv import load_dotenv
import os

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = "legal-judgements-index"
# Path relative to the script in the milestone-3 folder
FILE_PATH = "data_pinecone/Maneka Gandhi vs. Union of India (UOI) and Ors. (25.01.1978 - SC).pdf"
EMBEDDING_DIMENSION = 1536 # For 'text-embedding-ada-002'

# Set environment variable for LangChain/OpenAI
os.environ['OPENAI_API_KEY'] = OPENAI_API_KEY

def upload_documents_to_pinecone():
    print("Starting Pinecone upload process...")
    # Initialize Pinecone
    pc = Pinecone(api_key=PINECONE_API_KEY)
    embeddings_model = OpenAIEmbeddings(model="text-embedding-ada-002")

    # 1. Load and Split Documents
    loader = PyPDFLoader(FILE_PATH)
    documents = loader.load()
    
    # FIX: Correct name used (RecursiveCharacterTextSplitter)
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )
    split_documents = text_splitter.split_documents(documents)
    print(f"-> Total text chunks created: {len(split_documents)}")

    # 2. Setup Pinecone Index (FIXED LOGIC FOR INDEX CHECK)
    print("-> Checking for existing index...")
    
    # FIX: This robustly gets the list of index names, resolving the TypeError
    index_names = [index.name for index in pc.list_indexes()]
    
    if INDEX_NAME not in index_names:
        print(f"-> Creating new index '{INDEX_NAME}'...")
        pc.create_index(
            name=INDEX_NAME,
            dimension=EMBEDDING_DIMENSION,
            metric="cosine",
            spec=ServerlessSpec(cloud='aws', region='us-east-1')
        )
    index = pc.Index(INDEX_NAME)

    # 3. Embed and Upload in Batches
    batch_size = 100
    print("-> Embedding and uploading chunks in batches...")
    num_batches = len(split_documents) // batch_size + (1 if len(split_documents) % batch_size != 0 else 0)

    for i in range(0, len(split_documents), batch_size):
        batch = split_documents[i:i + batch_size]
        ids = [f"doc_{i + j}" for j in range(len(batch))]
        texts = [doc.page_content for doc in batch]
        
        # Prepare metadata
        metadata = [{"source": doc.metadata.get("source", os.path.basename(FILE_PATH))} for doc in batch]
        
        vectors = embeddings_model.embed_documents(texts)
        index.upsert(vectors=zip(ids, vectors, metadata))
        
        print(f"   Uploaded batch {i // batch_size + 1}/{num_batches}")
    
    print(f"\n✅ All documents uploaded to Pinecone index: {INDEX_NAME}")

if __name__ == "__main__":
    upload_documents_to_pinecone()