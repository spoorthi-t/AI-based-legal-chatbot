import os
from pinecone import Pinecone
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain.schema import HumanMessage, AIMessage, SystemMessage

# --- CONFIGURATION (MUST MATCH UPLOAD SCRIPT) ---
from dotenv import load_dotenv
import os

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = "legal-judgements-index"

os.environ['OPENAI_API_KEY'] = OPENAI_API_KEY
os.environ['PINECONE_API_KEY'] = PINECONE_API_KEY

# Storage for user-specific chat history
CHAT_HISTORY_STORE = {}

def get_rag_response(user_id, user_query):
    """
    Handles the RAG process: Retrieval from Pinecone + Generation by LLM.
    """
    # 1. Initialize RAG Components
    pc = Pinecone(api_key=PINECONE_API_KEY)
    index = pc.Index(INDEX_NAME)
    embeddings_model = OpenAIEmbeddings(model="text-embedding-ada-002")
    llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.1)

    # 2. Implement User-Specific Chat History (Request 2)
    if user_id not in CHAT_HISTORY_STORE:
        CHAT_HISTORY_STORE[user_id] = []
    
    history = CHAT_HISTORY_STORE[user_id]
    
    # 3. Retrieval: Search Pinecone
    # Embed the user's current query to search the documents
    query_vector = embeddings_model.embed_query(user_query)
    results = index.query(vector=query_vector, top_k=3, include_metadata=True)
    
    # Format the retrieved chunks for the LLM
    context = "\n---\n".join([res['metadata']['text'] for res in results['matches']])
    
    # 4. Prompt Construction (User-Friendly and Follow-up Capable)
    system_prompt = (
        "You are a helpful and user-friendly legal research assistant. "
        "Your task is to answer questions based **ONLY** on the CONTEXT provided below. "
        "Use the CONVERSATION HISTORY to understand follow-up questions. "
        "If the answer is not in the context, politely state: 'I cannot find the answer in the provided documents.'"
    )
    
    # Build the list of messages for the LLM
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"LEGAL DOCUMENT CONTEXT: {context}"),
        *history,  # Insert the full conversation history here
        HumanMessage(content=user_query) # Add the new query
    ]
    
    # 5. Generation
    response = llm.invoke(messages)
    ai_response = response.content
    
    # 6. Update History
    history.append(HumanMessage(content=user_query))
    history.append(AIMessage(content=ai_response))
    
    return ai_response

# --- DEMONSTRATION: CHATBOT WORKS WITH FOLLOW-UP QUESTIONS ---
if __name__ == "__main__":
    
    # Unique ID for the current intern's session
    intern_id = "intern_session_237" 
    print(f"--- Starting Chat for User: {intern_id} ---\n")

    # 1. Initial Question
    query1 = "What is the key principle established by the Supreme Court in the judgement?"
    print(f"**USER:** {query1}")
    response1 = get_rag_response(intern_id, query1)
    print(f"**CHATBOT:** {response1}\n")

    # 2. Follow-up Question (requires history - chatbot knows 'it' refers to the key principle)
    query2 = "Which article of the constitution does it primarily relate to, and what does that article guarantee?"
    print(f"**USER:** {query2}")
    response2 = get_rag_response(intern_id, query2)
    print(f"**CHATBOT:** {response2}\n")

    # 3. Separate User (Demonstrating user-specific history)
    new_intern_id = "intern_session_404"
    query3 = "What was the date of the judgement?"
    print(f"--- New Chat for User: {new_intern_id} ---\n")
    print(f"**USER:** {query3}")
    response3 = get_rag_response(new_intern_id, query3)
    print(f"**CHATBOT:** {response3}\n")
    
    print("\n\nJob Complete: Chatbot is fully functional with RAG and chat history!")