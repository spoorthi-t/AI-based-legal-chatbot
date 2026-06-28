import os
import warnings
import uuid
import base64
import textwrap
from io import BytesIO
from typing import Optional
from PIL import Image
from langchain_core._api.deprecation import LangChainDeprecationWarning

# Suppress LangChain Pydantic V1 warnings
warnings.filterwarnings("ignore", category=LangChainDeprecationWarning)

from dotenv import load_dotenv

# --- Core LangChain components (assumed functional) ---
from langchain.chains import create_history_aware_retriever, create_retrieval_chain
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_pinecone import PineconeVectorStore
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_community.chat_message_histories import SQLChatMessageHistory
from langchain_core.messages import HumanMessage, AIMessage

# --- Import Streamlit ---
import streamlit as st

# --- Import the verified DB functions from db_manager.py ---
# ASSUMES db_manager.py is available and correct
from db_manager import (
    add_new_user,
    get_user_details,
    verify_password,
    create_user_table,
    get_all_user_session_ids,
    create_message_store_table,
    update_user_password,
    update_user_details
)


# --- CONFIGURATION & TEMPLATES ---

SYSTEM_TEMPLATE = """
You are a highly professional Legal Assistant. Your role is to analyze provided legal judgements and documents (Context) 
and answer the user's questions based ONLY on that context.
Be comprehensive, precise, and cite the relevant parts of the document if necessary.
If the information required to answer the question is not present in the context, state clearly, "The requested information is not explicitly covered in the provided legal documents."
Maintain a professional and formal tone at all times.
"""

# ----------------------------------------------------------------------
# 🌟 CUSTOM CSS FOR UI/UX WIN (DARK/TRANSPARENT THEME)
# ----------------------------------------------------------------------

# 1. Define the background image URL
BACKGROUND_IMAGE_URL = 'https://i.pinimg.com/736x/7f/bf/4e/7fbf4e94ded39ee80c29a49d3dcc558d.jpg'

CUSTOM_CSS = f"""
<style>
/* Base Styles with Background Image */
.stApp {{
    /* 2. Apply the image as a background */
    background-image: url('{BACKGROUND_IMAGE_URL}');
    background-size: cover;
    background-attachment: fixed; /* Keeps image fixed when scrolling */
    background-position: center;
    /* Removed background-color fallback to let the image show through */
    color: #f0f0f0; /* Light text color for the main body/login screen */
}}

/* Header and Title Styling (Crucial Fix: Re-enables the sidebar hamburger icon) */
.stApp header {{
    visibility: visible; /* CRITICAL FIX: DO NOT HIDE THE HEADER */
    background-color: rgba(31, 41, 55, 0.7); /* Optional: Dark, semi-transparent header bar */
}}
h1, h2, h3 {{
    color: #4a90e2; /* Bright blue branding color */
}}

/* Sidebar Styling (History/Navigation Panel) */
.st-emotion-cache-1osxw6f.e1fqkh3o1, .st-emotion-cache-1osxw6f, .st-emotion-cache-1j0e9y {{ 
    /* Set sidebar to SOLID DARK for high contrast with white text */
    background-color: #1f2937 !important; 
    color: #ffffff !important; 
    border-right: 1px solid #4a90e2;
    box-shadow: 2px 0 5px rgba(0,0,0,0.4);
}}

/* Ensure h3 and other headers inside the sidebar are white */
.st-emotion-cache-1osxw6f h3, .st-emotion-cache-1osxw6f h4, .st-emotion-cache-1osxw6f h5 {{
    color: #ffffff !important;
}}

/* Change sidebar link/text color to white/light */
.st-emotion-cache-1osxw6f a, .st-emotion-cache-1osxw6f p, .st-emotion-cache-1osxw6f label, .st-emotion-cache-1osxw6f .stButton>button {{
    color: #ffffff !important;
}}

/* Sidebar Button Styling */
.st-emotion-cache-1osxw6f .stButton>button {{
    border: 1px solid #4a90e2;
}}

/* Profile View Specific Styling (Fixing the alignment issue from the screenshot) */
.user-detail-container {{
    display: flex;
    flex-direction: column;
    margin-bottom: 15px;
}}
.user-detail-row {{
    display: flex;
    justify-content: space-between;
    padding: 5px 0;
    border-bottom: 1px dashed rgba(255, 255, 255, 0.1);
}}
.user-detail-label {{
    font-weight: 600;
    color: #a0a0a0; /* Lighter gray for labels */
    min-width: 80px;
    text-align: left;
}}
.user-detail-value {{
    font-family: monospace;
    color: #ffffff; /* White for the data */
    text-align: right;
    word-break: break-all;
}}


/* Chat Message Styling */
.stChatMessage {{
    padding: 10px 20px;
    border-radius: 12px;
    margin-bottom: 10px;
}}

/* User Message Bubble (Semi-Transparent Darker Blue/User side) */
.stChatMessage:has(.st-emotion-cache-1c7v0a5.e1ywh91c1:contains("user")) {{
    /* Semi-transparent medium dark gray */
    background-color: rgba(55, 65, 81, 0.85); 
    text-align: right;
    border-top-right-radius: 0;
    color: #ffffff; /* Text is WHITE */
}}

/* Assistant Message Bubble (Semi-Transparent Dark/Bot side) */
.stChatMessage:has(.st-emotion-cache-1c7v0a5.e1ywh91c1:contains("assistant")) {{
    /* Semi-transparent dark gray */
    background-color: rgba(31, 41, 55, 0.85); 
    box-shadow: 0 1px 3px rgba(0,0,0,0.15);
    border-top-left-radius: 0;
    color: #ffffff; /* Text is WHITE */
}}

/* --- CRITICAL CHAT INPUT FIXES --- */

/* Fix 1: Target the overall chat input container background (the bar at the bottom) */
.st-emotion-cache-1j0e9y.eczf16r0 {{
    position: fixed;
    bottom: 0;
    /* Adjust width to account for the sidebar being open or closed */
    width: 100%; 
    padding: 10px 0;
    background-color: rgba(31, 41, 55, 0.95) !important; /* Dark, semi-opaque input bar */
    box-shadow: 0 -2px 10px rgba(0,0,0,0.3);
    z-index: 100;
}}

/* Fix 2: Target the specific input widget background color (the text box) */
.st-emotion-cache-1y4ezz2.ezq8lfc1 {{
    background-color: #2c3e50 !important; /* Darker text box */
}}

/* Fix 3: Target the placeholder/typing text color inside the input box */
.st-emotion-cache-1p0090x, .st-emotion-cache-1p0090x * {{
    color: #ffffff !important; /* White text on dark input box */
}}


/* Custom Profile Icon CSS for large size */
.large-profile-pic {{
    display: block; 
    width: 100px; 
    height: 100px; 
    border-radius: 50%; 
    overflow: hidden; 
    border: 3px solid #4a90e2;
    margin: 15px auto; /* Center the image */
}}
.large-profile-pic img {{
    width: 100%; 
    height: 100%; 
    object-fit: cover;
}}

/* Clean up markdown links/buttons */
a, button {{
    color: #4a90e2 !important;
}}

</style>
"""

# ----------------------------------------------------------------------
# --- HELPER FUNCTIONS ---
# ----------------------------------------------------------------------

def get_image_base64(image_data: Optional[bytes]) -> str:
    """Converts image bytes to a base64 string for embedding in HTML/CSS."""
    if image_data:
        try:
            image = Image.open(BytesIO(image_data))
            buffer = BytesIO()
            image.save(buffer, format="PNG") 
            return base64.b64encode(buffer.getvalue()).decode()
        except Exception:
            return base64.b64encode(image_data).decode()
    return ""

def get_profile_icon_html(user_session_state, size="small") -> str:
    """Generates the HTML/CSS for the circular profile picture."""
    img_data_b64 = user_session_state.get('profile_picture_b64', '')
    
    if not img_data_b64:
        # Placeholder
        return f'<span style="font-size: 24px; vertical-align: middle; color: #ffffff;">👤</span>'

    if size == "large":
          return f"""
          <div class="large-profile-pic">
              <img src="data:image/png;base64,{img_data_b64}" alt="Profile Picture">
          </div>
          """
    else:
        # Standard size for sidebar header
        html_code = f"""
        <div style="display: inline-block; width: 30px; height: 30px; border-radius: 50%; overflow: hidden; vertical-align: middle; margin-right: 10px; border: 2px solid #4a90e2;">
            <img src="data:image/png;base64,{img_data_b64}" style="width: 100%; height: 100%; object-fit: cover;">
        </div>
        """
        return html_code


# ----------------------------------------------------------------------
# 1. RAG Chain and Memory Functions 
# ----------------------------------------------------------------------

@st.cache_resource
def load_rag_chain():
    load_dotenv()
    if not os.getenv("PINECONE_API_KEY") or not os.getenv("OPENAI_API_KEY"):
        st.warning("API Keys missing. Running in simple chatbot mode.")
        
    embeddings = OpenAIEmbeddings(model="text-embedding-ada-002")
    llm = ChatOpenAI(model_name="gpt-3.5-turbo", temperature=0.5, streaming=True)
    
    INDEX_NAME = "legal-judgements-index"
    try:
        vectorstore = PineconeVectorStore.from_existing_index(index_name=INDEX_NAME, embedding=embeddings)
        retriever = vectorstore.as_retriever(k=5)
        
        rephrase_prompt = ChatPromptTemplate.from_messages([
            MessagesPlaceholder(variable_name="chat_history"),
            ("user", "{input}"),
            ("user", "Given the above conversation, generate a concise, standalone search query to search the legal documents. Do NOT use any historical context if the current message is a new, standalone question.")
        ])
        
        history_aware_retriever = create_history_aware_retriever(llm, retriever, rephrase_prompt)
        final_prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_TEMPLATE + "\n\n**Context from retrieved documents:**\n{context}"),
            MessagesPlaceholder(variable_name="chat_history"),
            ("user", "{input}"),
        ])
        question_answer_chain = create_stuff_documents_chain(llm, final_prompt)
        rag_chain = create_retrieval_chain(history_aware_retriever, question_answer_chain)
        return rag_chain

    except Exception:
        simple_prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_TEMPLATE + "\n**NOTE:** Running in limited, non-RAG mode. Context retrieval failed."),
            MessagesPlaceholder(variable_name="chat_history"),
            ("user", "{input}"),
        ])
        simple_chain = create_stuff_documents_chain(llm, simple_prompt)
        return simple_chain


# --- History and Session Management ---

def get_session_history(session_id: str):
    """
    Creates and returns an SQLChatMessageHistory object for a given session ID.
    Uses the absolute path to ensure the correct users.db file is accessed.
    """
    connection_string = f"sqlite:///{os.path.abspath('users.db')}" 
    return SQLChatMessageHistory(session_id=session_id, connection_string=connection_string)

def start_new_chat_id(user_db_id: str):
    """Generates a new, unique session ID tied to the user's DB ID."""
    return f"{user_db_id}-{uuid.uuid4()}"

def handle_new_chat():
    """Resets the current chat in the main window and starts a new persistent session."""
    if st.session_state.logged_in:
        st.session_state.current_session_id = start_new_chat_id(st.session_state.user_id)
        st.session_state.messages = []
        st.session_state.history_visible = False 
        st.toast("New Conversation Started! ➕", icon="➕")
        st.rerun()

def load_historical_chat(session_id_to_load: str):
    """Loads a specific persistent chat history into the main window."""
    try:
        history = get_session_history(session_id_to_load)
        retrieved_messages = history.messages
        
        st.session_state.messages = retrieved_messages 
        st.session_state.current_session_id = session_id_to_load 
        st.session_state.history_visible = False 
        
        first_msg = next((msg.content for msg in history.messages if msg.type == "human"), "A past conversation")
        st.toast(f"Loaded: {first_msg[:30]}... 📚", icon="📚")
        st.rerun()
    except Exception as e:
        st.error(f"Failed to load chat: {e}")

# --- Display History in Sidebar (Simplified and Modernized) ---
def display_chat_history(user_db_id):
    """Displays titles of all persistent chat sessions for the logged-in user using a selectbox."""
    
    try:
        all_session_ids = get_all_user_session_ids(user_db_id)
    except Exception as e:
        st.error(f"Error fetching session IDs: {e}")
        return
        
    if not all_session_ids:
        st.info("No saved chat history found.")
        return

    st.markdown("### 📚 Saved Conversations") 
    
    session_options = {}
    
    # Generate titles for the selectbox
    for session_id in reversed(all_session_ids):
        try:
            history = get_session_history(session_id)
            if history.messages:
                first_human_message = next((msg for msg in history.messages if msg.type == "human"), None)
                title = textwrap.shorten(first_human_message.content, width=40, placeholder="...") if first_human_message else f"Chat (No Q - ID: {session_id[:8]})"
            else:
                title = f"Empty Chat (ID: {session_id[:8]})"
        except Exception:
             title = f"Error Loading Chat (ID: {session_id[:8]})"
             
        is_active = (session_id == st.session_state.current_session_id)
        
        # Display active chat with an emoji prefix for clarity
        display_title = f"▶️ {title}" if is_active else title
        session_options[display_title] = session_id
            
    # Use selectbox for clean, space-saving UI
    selected_title = st.selectbox(
        "Select a conversation:",
        options=list(session_options.keys()),
        index=0, 
        key="history_select_box"
    )

    if st.button("Load Chat", use_container_width=True, type="secondary"):
        session_id_to_load = session_options[selected_title]
        if session_id_to_load != st.session_state.current_session_id:
             load_historical_chat(session_id_to_load)
        else:
             st.info("This chat is already active.")
             
    st.markdown("---")
            
# ----------------------------------------------------------------------
# 2. Streamlit Authentication and Navigation Functions
# ----------------------------------------------------------------------

def init_session_state():
    """Initializes necessary session state variables."""
    if 'logged_in' not in st.session_state: st.session_state.logged_in = False
    if 'current_page' not in st.session_state: st.session_state.current_page = "login" 
    if 'user_id' not in st.session_state: st.session_state.user_id = None
    if 'username' not in st.session_state: st.session_state.username = None
    if 'email' not in st.session_state: st.session_state.email = None
    if 'profile_picture_b64' not in st.session_state: st.session_state.profile_picture_b64 = None
    if 'messages' not in st.session_state: st.session_state.messages = []
    if 'current_session_id' not in st.session_state: st.session_state.current_session_id = None 
    if 'history_visible' not in st.session_state: st.session_state.history_visible = False
    if 'setting_view' not in st.session_state: st.session_state.setting_view = "view" 

def login_page():
    # Adjusted text colors for the dark background, but keeping the login form dark/readable
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2: 
        st.markdown("<h1 style='text-align: center; color: #4a90e2;'>🛡️AI-Based Legal Reference and Case Retrieval System.</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #f0f0f0;'>Please log in to your specialized legal research platform.</p>", unsafe_allow_html=True)
        st.markdown("---")

        # The form fields themselves should remain dark for readability
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            
            # The submit buttons need special dark styling to match the image, if possible
            submitted = st.form_submit_button("Login", type="primary", use_container_width=True)

            if submitted:
                user_id, hashed_password, uname, email, pp_data = get_user_details(username)
                
                if user_id is not None and verify_password(password, hashed_password):
                    st.session_state.logged_in = True
                    st.session_state.user_id = str(user_id) 
                    st.session_state.username = uname
                    st.session_state.email = email
                    st.session_state.profile_picture_b64 = get_image_base64(pp_data) 
                    
                    st.session_state.current_page = "app"
                    st.session_state.messages = [] 
                    st.session_state.current_session_id = start_new_chat_id(str(user_id)) 
                    st.toast(f"Welcome back, {uname}! 👋", icon="👋")
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
                
        st.markdown("<div style='text-align: center; color: #f0f0f0;'>--- OR ---</div>", unsafe_allow_html=True)
        if st.button("Need an account? Sign Up", use_container_width=True):
            st.session_state.current_page = "signup"
            st.rerun()

def signup_page():
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("<h1 style='text-align: center; color: #4a90e2;'>📝 Create Your Account</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #f0f0f0;'>Join the secure legal research platform.</p>", unsafe_allow_html=True)
        st.markdown("---")
        
        with st.form("signup_form"):
            new_username = st.text_input("Choose a Username")
            new_email = st.text_input("Email")
            new_password = st.text_input("Choose a Password", type="password")
            confirm_password = st.text_input("Confirm Password", type="password")
            
            profile_file = st.file_uploader("Upload Profile Picture (PNG/JPG)", type=["png", "jpg", "jpeg"], help="A professional picture helps us personalize your experience.")
            
            submitted = st.form_submit_button("Create Account", type="primary", use_container_width=True)

            if submitted:
                if not new_username or not new_email or not new_password:
                    st.error("Please fill in all mandatory fields.")
                    return
                
                if new_password != confirm_password:
                    st.error("Passwords do not match.")
                    return
                
                if len(new_password) < 6:
                    st.error("Password must be at least 6 characters.")
                    return
                
                profile_data_bytes = profile_file.read() if profile_file else None

                if add_new_user(new_username, new_email, new_password, profile_data_bytes):
                    st.success("Account created successfully! Please log in.")
                    st.session_state.current_page = "login"
                    st.rerun()
                else:
                    st.error("Username or Email already exists. Please choose a different one.")
                        
        st.markdown("<div style='text-align: center; color: #f0f0f0;'>--- OR ---</div>", unsafe_allow_html=True)
        if st.button("Already have an account? Login", use_container_width=True):
            st.session_state.current_page = "login"
            st.rerun()

def account_settings_view():
    """Displays user details with clean column alignment."""
    
    st.markdown("#### Your Profile") 
    
    # Center-aligned large profile picture
    st.markdown(get_profile_icon_html(st.session_state, size="large"), unsafe_allow_html=True)
    
    # Use HTML/CSS classes for better, custom-aligned detail display (Fixes screenshot issue)
    st.markdown("<h5 style='color: #a0a0a0;'>Account Details</h5>", unsafe_allow_html=True)

    st.markdown(
        f"""
        <div class="user-detail-container">
            <div class="user-detail-row">
                <span class="user-detail-label">Username:</span>
                <span class="user-detail-value">{st.session_state.username}</span>
            </div>
            <div class="user-detail-row">
                <span class="user-detail-label">Email:</span>
                <span class="user-detail-value">{st.session_state.email}</span>
            </div>
            <div class="user-detail-row">
                <span class="user-detail-label">User ID:</span>
                <span class="user-detail-value">{st.session_state.user_id[:8]}...</span>
            </div>
        </div>
        """, unsafe_allow_html=True
    )

    st.markdown("---")
    
    # Button Section
    if st.button("Update Details / Change Password", use_container_width=True, help="Modify your credentials and profile picture."):
        st.session_state.setting_view = "update"
        st.rerun()


def account_settings_update():
    """Allows user to update username, email, and password."""
    st.markdown("#### Update Details")
    st.warning("You must fill the password fields to change your password.")

    with st.form("update_details_form", clear_on_submit=False):
        st.subheader("Account Information")
        new_username = st.text_input("New Username", value=st.session_state.username)
        new_email = st.text_input("New Email", value=st.session_state.email)
        
        st.subheader("Change Picture")
        new_profile_file = st.file_uploader("Upload new photo", type=["png", "jpg", "jpeg"])

        st.subheader("Security")
        new_password = st.text_input("New Password", type="password", key="update_new_pwd")
        confirm_password = st.text_input("Confirm New Password", type="password", key="update_confirm_pwd")

        updated = st.form_submit_button("Save Changes", type="primary", use_container_width=True)
        
        if updated:
            password_updated = False
            # Password validation
            if new_password or confirm_password:
                if new_password != confirm_password:
                    st.error("Passwords do not match.")
                    return
                if len(new_password) < 6:
                    st.error("Password must be at least 6 characters.")
                    return
                
                if not update_user_password(st.session_state.user_id, new_password):
                    st.error("Failed to update password. Try again.")
                    return
                password_updated = True

            profile_data_bytes = new_profile_file.read() if new_profile_file else None
            
            # Update details
            if update_user_details(st.session_state.user_id, new_username, new_email, profile_data_bytes):
                st.session_state.username = new_username
                st.session_state.email = new_email
                if profile_data_bytes:
                    st.session_state.profile_picture_b64 = get_image_base64(profile_data_bytes)
                
                st.success(f"Details updated successfully! {'Password changed.' if password_updated else ''} ✅")
                st.session_state.setting_view = "view" 
                st.rerun()
            else:
                st.error("Failed to update details (Username or Email may be taken).")

    st.markdown("---")
    if st.button("Back to Profile View", use_container_width=True):
        st.session_state.setting_view = "view"
        st.rerun()

def main_app_page():
    
    st.markdown("## ⚖️ Advanced Legal Assistant")
    st.markdown("---")

    # --- Sidebar for user and session management ---
    with st.sidebar:
        # 🌟 UI IMPROVEMENT: Professional sidebar header
        st.markdown("---")

        # User Profile Header
        sidebar_header = f"{get_profile_icon_html(st.session_state)} <span style='vertical-align: middle; font-weight: bold; color: #ffffff;'>{st.session_state.username}</span>"
        st.markdown(sidebar_header, unsafe_allow_html=True)
        st.caption(f"ID: {st.session_state.user_id[:8]}...")
        st.markdown("---")
        
        # Account Settings Expander
        with st.expander("**⚙️ Account Settings**", expanded=False):
            if st.session_state.setting_view == "view":
                account_settings_view()
            else:
                account_settings_update()
            
            # Use a colored button for Logout
            st.markdown("""
            <style>
            .stButton>button[kind="logout"] {
                background-color: #e53935; /* Red color for logout */
                color: white !important;
                border: none;
            }
            </style>
            """, unsafe_allow_html=True)
            if st.button("Logout", key="logout_btn", use_container_width=True, help="End your secure session."):
                keys_to_clear = list(st.session_state.keys())
                for key in keys_to_clear:
                    del st.session_state[key]
                st.rerun()

        st.markdown("---")
        
        # New Chat Button
        st.button("➕ Start New Chat", type="secondary", use_container_width=True, on_click=handle_new_chat)
        st.markdown("---")
        
        # History Panel Container
        st.markdown("### Session History") 
        
        with st.container(height=300):
            if st.session_state.user_id:
                display_chat_history(st.session_state.user_id)
            
    # --- Chat Window Logic ---
    try:
        rag_chain = load_rag_chain()
    except Exception:
        st.error(f"Failed to load RAG Chain. Check API keys.")
        st.stop()

    session_id = st.session_state.current_session_id 
    
    conversational_rag_chain = RunnableWithMessageHistory(
        rag_chain,
        get_session_history,
        input_messages_key="input",
        history_messages_key="chat_history",
        output_messages_key="answer", 
    )
    
    # 🌟 UI IMPROVEMENT: Initial Greeting on empty chat
    if not st.session_state.messages:
        with st.chat_message("assistant", avatar="⚖️"):
            st.markdown(
                f"**Welcome, {st.session_state.username}!** I am your **Specialized Legal Assistant**. "
                "How can I help you analyze your legal documents today? Please ask a precise question based on the provided judgements."
            )
    
    # Display existing messages
    for message in st.session_state.messages:
        role = "user" if message.type == "human" else "assistant"
        
        if role == "assistant":
            # 🌟 UI IMPROVEMENT: Use distinct avatar for bot
            with st.chat_message(role, avatar="⚖️"): 
                st.markdown(message.content)
        else:
            with st.chat_message(role):
                st.markdown(message.content)

    if prompt := st.chat_input("Ask a question about the legal documents..."):
        
        with st.chat_message("user"):
            st.markdown(prompt)

        config = {"configurable": {"session_id": session_id}}
        
        with st.chat_message("assistant", avatar="⚖️"):
            st.session_state.messages.append(HumanMessage(content=prompt))
            
            def stream_chain():
                full_response = ""
                # Use a clear placeholder while streaming
                placeholder = st.empty() 
                
                for chunk in conversational_rag_chain.stream({"input": prompt}, config=config):
                    # Robust chunk handling
                    response_part = chunk.get("answer") or chunk.get("output", "")
                    
                    full_response += response_part
                    placeholder.markdown(full_response + "▌") # Streaming cursor
                    
                placeholder.markdown(full_response) # Final response
                st.session_state.messages.append(AIMessage(content=full_response))
            
            stream_chain()
            
# ----------------------------------------------------------------------
# 3. Main App Logic
# ----------------------------------------------------------------------

def main():
    # 🌟 UI/UX WIN: Set a professional page configuration and inject custom CSS
    st.set_page_config(page_title="Legal Research Assistant | Secure Platform", page_icon="⚖️", layout="wide")
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    
    init_session_state()
    
    # Database setup (must be called first)
    create_user_table() 
    create_message_store_table() 

    if st.session_state.current_page == "login" and not st.session_state.logged_in:
        login_page()
    elif st.session_state.current_page == "signup":
        signup_page()
    elif st.session_state.current_page == "app" and st.session_state.logged_in:
        main_app_page()
    else:
        st.session_state.current_page = "login"
        login_page()

if __name__ == "__main__":
    main()