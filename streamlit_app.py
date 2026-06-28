# import os 
# import warnings
# import uuid 
# import base64 
# import textwrap
# from io import BytesIO 
# from typing import Optional 
# from PIL import Image 
# from langchain_core._api.deprecation import LangChainDeprecationWarning

# # Suppress LangChain Pydantic V1 warnings
# warnings.filterwarnings("ignore", category=LangChainDeprecationWarning) 

# from dotenv import load_dotenv

# # --- Core LangChain components (assumed functional) ---
# # Assuming these imports work and are set up correctly in your environment
# try:
#     from langchain.chains import create_history_aware_retriever, create_retrieval_chain
#     from langchain.chains.combine_documents import create_stuff_documents_chain
#     from langchain_openai import OpenAIEmbeddings, ChatOpenAI 
#     from langchain_pinecone import PineconeVectorStore
#     from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
#     from langchain_core.runnables.history import RunnableWithMessageHistory
#     from langchain_community.chat_message_histories import SQLChatMessageHistory
#     from langchain_core.messages import HumanMessage, AIMessage
# except ImportError as e:
#     # This block handles the case where required LangChain packages are missing
#     print(f"Warning: LangChain import failed: {e}. Running in a minimal Streamlit UI mode.")

# # --- Import Streamlit ---
# import streamlit as st

# # --- Import the verified DB functions from db_manager.py ---
# # Note: YOU MUST ENSURE db_manager.py is correct and present
# # Assuming db_manager is a functional separate file
# from db_manager import (
#     add_new_user, 
#     get_user_details, 
#     verify_password, 
#     create_user_table, 
#     get_all_user_session_ids, 
#     create_message_store_table,
#     update_user_password,
#     update_user_details
# )


# # --- CONFIGURATION & TEMPLATES ---

# SYSTEM_TEMPLATE = """
# You are a highly professional Legal Assistant. Your role is to analyze provided legal judgements and documents (Context) 
# and answer the user's questions based ONLY on that context.
# Be comprehensive, precise, and cite the relevant parts of the document if necessary.
# If the information required to answer the question is not present in the context, state clearly, "The requested information is not explicitly covered in the provided legal documents."
# Maintain a professional and formal tone at all times.
# """

# # ----------------------------------------------------------------------
# # 🌟 CUSTOM CSS FOR UI/UX WIN (FULLY DARK & TRANSPARENT THEME)
# # ----------------------------------------------------------------------

# # 1. Define the background image URL
# BACKGROUND_IMAGE_URL = 'https://i.pinimg.com/736x/7f/bf/4e/7fbf4e94ded39ee80c29a49d3dcc558d.jpg'
# ACCENT_COLOR = '#4a90e2' # Bright Blue
# SIDEBAR_DARK = '#1f2937' # Very dark gray/blue for sidebar
# USER_BUBBLE_DARK = 'rgba(55, 65, 81, 0.85)'
# ASSISTANT_BUBBLE_DARK = 'rgba(31, 41, 55, 0.85)'

# CUSTOM_CSS = f"""
# <style>
# /* Base Styles with Background Image */
# .stApp {{
#     background-image: url('{BACKGROUND_IMAGE_URL}'); 
#     background-size: cover; 
#     background-attachment: fixed; 
#     background-position: center;
#     color: #f0f0f0; 
# }}

# /* Header and Title Styling */
# .stApp header {{
#     /* Removed visibility: hidden to check for layout issues, but kept to hide standard Streamlit menu */
#     display: none !important; 
# }}
# h1, h2, h3 {{
#     color: {ACCENT_COLOR}; 
# }}

# /* ----------------------------------------------------- */
# /* --- SIDEBAR/NAVBAR STYLES (Focus on visibility) --- */
# /* ----------------------------------------------------- */

# /* **CRITICAL FIX 1:** Target the sidebar canvas container */
# /* Updated classes for better coverage and higher priority */
# .st-emotion-cache-1osxw6f.e1fqkh3o1, .st-emotion-cache-1o8g00s, .st-emotion-cache-1cypcdb, 
# section.main .st-emotion-cache-1osxw6f, 
# section[data-testid="stSidebar"] > div.st-emotion-cache-1osxw6f {{
#     background-color: {SIDEBAR_DARK} !important; 
#     color: #ffffff !important; 
#     border-right: 1px solid {ACCENT_COLOR};
#     box-shadow: 2px 0 5px rgba(0,0,0,0.4);
#     padding-top: 20px; 
#     z-index: 100 !important;
# }}

# /* Ensure headings/text inside the sidebar are white */
# section[data-testid="stSidebar"] h1, 
# section[data-testid="stSidebar"] h2, 
# section[data-testid="stSidebar"] h3, 
# section[data-testid="stSidebar"] p, 
# section[data-testid="stSidebar"] label {{
#     color: #ffffff !important;
# }}

# /* Sidebar Buttons */
# section[data-testid="stSidebar"] .stButton>button {{
#     border: 1px solid {ACCENT_COLOR}; 
#     background-color: transparent; 
#     color: #ffffff !important; 
#     transition: all 0.2s ease;
# }}
# section[data-testid="stSidebar"] .stButton>button:hover {{
#     background-color: rgba(74, 144, 226, 0.15); 
#     border-color: #ffffff;
# }}

# /* Sidebar Selectbox (Conversation History) */
# section[data-testid="stSidebar"] .stSelectbox > div {{
#     background-color: #2c3e50; 
#     border: 1px solid #3e5163;
#     border-radius: 5px;
# }}
# section[data-testid="stSidebar"] .stSelectbox p {{
#     color: #ffffff !important;
# }}

# /* ----------------------------------------------------- */
# /* --- CRITICAL FIX 2: CHEVRON/COLLAPSED SIDEBAR VISIBILITY --- */
# /* ----------------------------------------------------- */

# /* Targeting the specific Streamlit class for the open/close button */
# .st-emotion-cache-1opb2m6, .st-emotion-cache-bkb50k, 
# [data-testid="stSidebarUserContent"] + button {{
#     background-color: rgba(31, 41, 55, 0.9) !important; /* Dark background */
#     color: #ffffff !important; /* White chevron icon */
#     border: 1px solid {ACCENT_COLOR} !important; /* Accent border for visibility */
#     box-shadow: 0 0 10px rgba(0, 0, 0, 0.5) !important; /* Shadow for lift */
#     border-radius: 0 8px 8px 0 !important; /* Rounded edge */
#     z-index: 1000 !important; 
# }}

# /* Ensure the button is visible on hover/focus */
# .st-emotion-cache-1opb2m6:hover, .st-emotion-cache-bkb50k:hover {{
#     background-color: {ACCENT_COLOR} !important; /* Blue highlight on hover */
#     color: #ffffff !important;
# }}

# /* ----------------------------------------------------- */
# /* --- CHAT MESSAGE STYLES (FULL DARK THEME) --- */
# /* ----------------------------------------------------- */

# /* This targets the container for the messages (to remove the default white background) */
# .st-emotion-cache-1r6rzzw {{ 
#     background-color: transparent !important;
# }}

# /* User Message Bubble */
# .stChatMessage:has(.st-emotion-cache-1c7v0a5.e1ywh91c1:contains("user")) {{
#     background-color: {USER_BUBBLE_DARK}; 
#     color: #ffffff; 
#     text-align: right;
#     border-top-right-radius: 0;
#     padding: 10px 20px;
#     border-radius: 12px;
#     margin-bottom: 10px;
# }}

# /* Assistant Message Bubble */
# .stChatMessage:has(.st-emotion-cache-1c7v0a5.e1ywh91c1:contains("assistant")) {{
#     background-color: {ASSISTANT_BUBBLE_DARK}; 
#     color: #ffffff; 
#     box-shadow: 0 1px 3px rgba(0,0,0,0.15);
#     border-top-left-radius: 0;
#     padding: 10px 20px;
#     border-radius: 12px;
#     margin-bottom: 10px;
# }}

# /* --- CHAT INPUT FIXES --- */
# /* Chat input bar at the bottom fixed position */
# .st-emotion-cache-1j0e9y.eczf16r0 {{
#     position: fixed;
#     bottom: 0;
#     /* Adjust width to account for the expanded sidebar (300px default width) */
#     width: calc(100% - 300px); 
#     padding: 10px 0;
#     background-color: rgba(31, 41, 55, 0.95) !important; 
#     box-shadow: 0 -2px 10px rgba(0,0,0,0.3);
# }}

# /* Input text box background */
# .st-emotion-cache-1y4ezz2.ezq8lfc1 {{
#     background-color: #2c3e50 !important; 
# }}

# /* Input placeholder/typing text color */
# .st-emotion-cache-1p0090x {{
#     color: #ffffff !important; 
# }}


# /* Custom Profile Icon CSS for large size */
# .large-profile-pic {{
#     display: inline-block; 
#     width: 100px; 
#     height: 100px; 
#     border-radius: 50%; 
#     overflow: hidden; 
#     border: 3px solid {ACCENT_COLOR};
#     margin-bottom: 15px;
# }}
# .large-profile-pic img {{
#     width: 100%; 
#     height: 100%; 
#     object-fit: cover;
# }}

# /* Clean up markdown links/buttons */
# a, button {{
#     color: {ACCENT_COLOR} !important;
# }}

# </style>
# """

# # ----------------------------------------------------------------------
# # --- HELPER FUNCTIONS ---
# # ----------------------------------------------------------------------

# def get_image_base64(image_data: Optional[bytes]) -> str:
#     """Converts image bytes to a base64 string for embedding in HTML/CSS."""
#     if image_data:
#         try:
#             image = Image.open(BytesIO(image_data))
#             buffer = BytesIO()
#             image.save(buffer, format="PNG") 
#             return base64.b64encode(buffer.getvalue()).decode()
#         except Exception:
#             return base64.b64encode(image_data).decode()
#     return ""

# def get_profile_icon_html(user_session_state, size="small") -> str:
#     """Generates the HTML/CSS for the circular profile picture."""
#     img_data_b64 = user_session_state.get('profile_picture_b64', '')
    
#     if not img_data_b64:
#         # Fallback to a default icon
#         return f'<span style="font-size: 24px; vertical-align: middle; color: #ffffff; background-color: {ACCENT_COLOR}; border-radius: 50%; padding: 5px;">👤</span>'

#     if size == "large":
#         return f"""
#           <div class="large-profile-pic">
#              <img src="data:image/png;base64,{img_data_b64}" alt="Profile Picture">
#           </div>
#           """
#     else:
#         html_code = f"""
#          <div style="display: inline-block; width: 30px; height: 30px; border-radius: 50%; overflow: hidden; vertical-align: middle; margin-right: 10px; border: 1px solid {ACCENT_COLOR};">
#              <img src="data:image/png;base64,{img_data_b64}" style="width: 100%; height: 100%; object-fit: cover;">
#          </div>
#          """
#         return html_code


# # ----------------------------------------------------------------------
# # 1. RAG Chain and Memory Functions 
# # ----------------------------------------------------------------------

# @st.cache_resource
# def load_rag_chain():
#     try:
#         load_dotenv()
#         if not os.getenv("PINECONE_API_KEY") or not os.getenv("OPENAI_API_KEY"):
#             st.error("API Keys missing. Running in simple chatbot mode.")
            
#         embeddings = OpenAIEmbeddings(model="text-embedding-ada-002")
#         llm = ChatOpenAI(model_name="gpt-3.5-turbo", temperature=0.3, streaming=True)
        
#         INDEX_NAME = "legal-judgements-index"
        
#         vectorstore = PineconeVectorStore.from_existing_index(index_name=INDEX_NAME, embedding=embeddings)
#         retriever = vectorstore.as_retriever(k=5)
        
#         rephrase_prompt = ChatPromptTemplate.from_messages([
#             MessagesPlaceholder(variable_name="chat_history"),
#             ("user", "{input}"),
#             ("user", "Given the above conversation, generate a concise, standalone search query to search the legal documents. Do NOT use any historical context if the current message is a new, standalone question.")
#         ])
        
#         history_aware_retriever = create_history_aware_retriever(llm, retriever, rephrase_prompt)
#         final_prompt = ChatPromptTemplate.from_messages([
#             ("system", SYSTEM_TEMPLATE + "\n\n**Context from retrieved documents:**\n{context}"),
#             MessagesPlaceholder(variable_name="chat_history"),
#             ("user", "{input}"),
#         ])
#         question_answer_chain = create_stuff_documents_chain(llm, final_prompt)
#         rag_chain = create_retrieval_chain(history_aware_retriever, question_answer_chain)
#         return rag_chain

#     except Exception as e:
#         # Fallback to simple LLM chain if RAG fails
#         # Note: This fallback path might be simplified as it doesn't need context for create_stuff_documents_chain
#         st.warning(f"RAG Chain setup failed: {e}. Falling back to a basic LLM chat interface.")
#         llm = ChatOpenAI(model_name="gpt-3.5-turbo", temperature=0.3, streaming=True)
        
#         # Simple prompt for non-RAG mode
#         simple_prompt = ChatPromptTemplate.from_messages([
#             ("system", SYSTEM_TEMPLATE + "\n**NOTE:** Running in limited, non-RAG mode. Context retrieval failed. I can answer general questions but cannot cite specific documents."),
#             MessagesPlaceholder(variable_name="chat_history"),
#             ("user", "{input}"),
#         ])
#         # Create a basic chain that ignores the retrieval step (context will be an empty list or ignored)
#         # Note: Since create_retrieval_chain requires a retriever, we use create_stuff_documents_chain directly.
#         simple_chain = create_stuff_documents_chain(llm, simple_prompt)
        
#         # Wrapper class to mimic the retrieval chain structure needed by RunnableWithMessageHistory
#         class SimpleChatWrapper:
#             def __init__(self, chain):
#                 self.chain = chain
#             def stream(self, inputs, config):
#                 # The simple chain expects only 'input' and 'chat_history' as a dictionary
#                 # It doesn't use the 'context' key.
#                 # The simple chain's output is 'output', not 'answer'.
                
#                 # To make it compatible with the stream logic, we can adjust the prompt logic or 
#                 # simply pass the required inputs and map the output.
                
#                 # Given the user's existing stream_chain() relies on 'answer' or 'output',
#                 # we'll map the simple chain output 'output' to 'answer' in the main logic.
                
#                 # Since the simple chain is a documents chain, it expects: {'input': ..., 'chat_history': ..., 'context': []}
#                 # We mock the retrieval chain's output format for compatibility.
#                 # This is a simplification and assumes the streaming logic can handle the output.
                
#                 # For simplicity and to avoid a complex custom wrapper, we return a generator 
#                 # that yields the output under the 'answer' key.
                
#                 # Note: The original RAG chain output format is {'input': ..., 'context': [...], 'chat_history': [...], 'answer': ...}
                
#                 # We run the simple chain with empty context and yield the result.
                
#                 # Since the original streaming logic is designed for the RAG chain's output structure, 
#                 # the simplest compatibility is to have the simple chain return the expected output key.
                
#                 # However, create_stuff_documents_chain's stream method yields parts of the output. 
#                 # We need to wrap it to yield a dictionary with 'answer'.
                
#                 for chunk in self.chain.stream({'input': inputs['input'], 'chat_history': inputs['chat_history'], 'context': []}):
#                     yield {"answer": chunk.content}

#             # Add an invoke method for compatibility if needed, but stream is the focus
#             def invoke(self, inputs, config):
#                 # For basic compatibility
#                 output = self.chain.invoke({'input': inputs['input'], 'chat_history': inputs['chat_history'], 'context': []})
#                 return {"answer": output.content}
                
#         return SimpleChatWrapper(simple_chain)


# # --- History and Session Management ---

# def get_session_history(session_id: str):
#     """
#     Creates and returns an SQLChatMessageHistory object for a given session ID.
#     Uses the absolute path to ensure the correct users.db file is accessed.
#     """
#     connection_string = f"sqlite:///{os.path.abspath('users.db')}" 
#     return SQLChatMessageHistory(session_id=session_id, connection_string=connection_string)

# def start_new_chat_id(user_db_id: str):
#     """Generates a new, unique session ID tied to the user's DB ID."""
#     # Ensure user_db_id is always a string for the session key
#     return f"{str(user_db_id)}-{uuid.uuid4()}"

# def handle_new_chat():
#     """Resets the current chat in the main window and starts a new persistent session."""
#     if st.session_state.logged_in:
#         # Use str(user_id) to ensure correct key creation
#         st.session_state.current_session_id = start_new_chat_id(st.session_state.user_id)
#         st.session_state.messages = []
#         st.session_state.history_visible = False 
#         st.toast("New Conversation Started! ➕", icon="➕")
#         st.session_state.rerun_flag = True 

# def load_historical_chat(session_id_to_load: str):
#     """Loads a specific persistent chat history into the main window."""
#     try:
#         history = get_session_history(session_id_to_load)
#         retrieved_messages = history.messages
        
#         st.session_state.messages = retrieved_messages 
#         st.session_state.current_session_id = session_id_to_load 
#         st.session_state.history_visible = False 
        
#         # Check if history is empty before trying to access the first message
#         if history.messages:
#             first_msg = next((msg.content for msg in history.messages if msg.type == "human"), "A past conversation")
#             st.toast(f"Loaded: {first_msg[:30]}... 📚", icon="📚")
#         else:
#             st.toast("Loaded an empty historical chat. 📚", icon="📚")
            
#         st.session_state.rerun_flag = True 
#     except Exception as e:
#         st.error(f"Failed to load chat: {e}")

# # --- Display History in Sidebar (Simplified and Modernized) ---
# def display_chat_history(user_db_id):
#     """Displays titles of all persistent chat sessions for the logged-in user using a selectbox."""
    
#     try:
#         # Ensure user_db_id is passed as a string
#         all_session_ids = get_all_user_session_ids(str(user_db_id))
#     except Exception as e:
#         st.error(f"Error fetching session IDs: {e}")
#         return
        
#     if not all_session_ids:
#         st.info("No saved chat history found.")
#         return

#     st.markdown("### 📚 Saved Conversations") 
    
#     session_options = {}
    
#     # Generate titles for the selectbox
#     for session_id in reversed(all_session_ids):
#         try:
#             history = get_session_history(session_id)
#             if history.messages:
#                 first_human_message = next((msg for msg in history.messages if msg.type == "human"), None)
#                 title = textwrap.shorten(first_human_message.content, width=40, placeholder="...") if first_human_message else f"Chat (No Q - ID: {session_id[:8]})"
#             else:
#                 title = f"Empty Chat (ID: {session_id[:8]})"
#         except Exception:
#             title = f"Error Loading Chat (ID: {session_id[:8]})"
            
#         is_active = (session_id == st.session_state.current_session_id)
        
#         # Display active chat with an emoji prefix for clarity
#         display_title = f"▶️ {title}" if is_active else title
#         session_options[display_title] = session_id
            
#     # Use selectbox for clean, space-saving UI
#     selected_title = st.selectbox(
#         "Select a conversation:",
#         options=list(session_options.keys()),
#         # Find the index of the currently active chat, default to 0
#         index=list(session_options.keys()).index(next((k for k, v in session_options.items() if v == st.session_state.current_session_id), list(session_options.keys())[0])),
#         key="history_select_box"
#     )

#     # Use a hidden button and on_change callback for smoother history loading
#     # To fix the immediate loading issue with selectbox, we use a dedicated button.
#     session_id_to_load = session_options[selected_title]
#     if st.button("Load Chat", key="load_chat_btn", use_container_width=True, type="secondary"):
#         if session_id_to_load != st.session_state.current_session_id:
#              load_historical_chat(session_id_to_load)
#         else:
#              st.info("This chat is already active.")
             
#     st.markdown("---")
            

# # ----------------------------------------------------------------------
# # 2. Streamlit Authentication and Navigation Functions
# # ----------------------------------------------------------------------

# def init_session_state():
#     """Initializes necessary session state variables."""
#     # Ensure all required keys exist
#     keys = ['logged_in', 'current_page', 'user_id', 'username', 'email', 'profile_picture_b64', 
#             'messages', 'current_session_id', 'history_visible', 'setting_view', 'rerun_flag']
#     for key in keys:
#         if key not in st.session_state:
#             # Set default values
#             if key in ['logged_in', 'history_visible', 'rerun_flag']:
#                 st.session_state[key] = False
#             elif key == 'current_page':
#                 st.session_state[key] = "login"
#             elif key == 'messages':
#                 st.session_state[key] = []
#             elif key == 'setting_view':
#                 st.session_state[key] = "view"
#             else:
#                 st.session_state[key] = None

#     # Ensure setting_view is correctly initialized for logged-in users
#     if st.session_state.logged_in and st.session_state.setting_view is None:
#         st.session_state.setting_view = "view"
        
#     # Ensure session ID is created if logged in but missing
#     if st.session_state.logged_in and st.session_state.current_session_id is None and st.session_state.user_id is not None:
#         st.session_state.current_session_id = start_new_chat_id(st.session_state.user_id)


# def login_page():
#     col1, col2, col3 = st.columns([1, 2, 1])
    
#     with col2: 
#         st.markdown("<h1 style='text-align: center; color: #4a90e2;'>🛡️ Secure Legal Access</h1>", unsafe_allow_html=True)
#         st.markdown("<p style='text-align: center; color: #f0f0f0;'>Please log in to your specialized legal research platform.</p>", unsafe_allow_html=True)
#         st.markdown("---")

#         with st.form("login_form"):
#             username = st.text_input("Username", placeholder="Enter your username")
#             password = st.text_input("Password", type="password", placeholder="Enter your password")
            
#             submitted = st.form_submit_button("Login", type="primary", use_container_width=True)

#             if submitted:
#                 user_id, hashed_password, uname, email, pp_data = get_user_details(username)
                
#                 if user_id is not None and verify_password(password, hashed_password):
#                     st.session_state.logged_in = True
#                     st.session_state.user_id = str(user_id) 
#                     st.session_state.username = uname
#                     st.session_state.email = email
#                     st.session_state.profile_picture_b64 = get_image_base64(pp_data) 
                    
#                     st.session_state.current_page = "app"
#                     st.session_state.messages = [] 
#                     # CRITICAL FIX: Ensure session ID is created on login
#                     st.session_state.current_session_id = start_new_chat_id(str(user_id)) 
#                     st.session_state.setting_view = "view" # Set default view
#                     st.toast(f"Welcome back, {uname}! 👋", icon="👋")
#                     st.session_state.rerun_flag = True # Flag for safe rerun
#                 else:
#                     st.error("Invalid username or password.")
                
#         st.markdown("<div style='text-align: center; color: #f0f0f0;'>--- OR ---</div>", unsafe_allow_html=True)
#         if st.button("Need an account? Sign Up", use_container_width=True, type="secondary"):
#             st.session_state.current_page = "signup"
#             st.session_state.rerun_flag = True 

# def signup_page():
#     col1, col2, col3 = st.columns([1, 2, 1])
    
#     with col2:
#         st.markdown("<h1 style='text-align: center; color: #4a90e2;'>📝 Create Your Account</h1>", unsafe_allow_html=True)
#         st.markdown("<p style='text-align: center; color: #f0f0f0;'>Join the secure legal research platform.</p>", unsafe_allow_html=True)
#         st.markdown("---")
        
#         with st.form("signup_form"):
#             new_username = st.text_input("Choose a Username")
#             new_email = st.text_input("Email")
#             new_password = st.text_input("Choose a Password", type="password")
#             confirm_password = st.text_input("Confirm Password", type="password")
            
#             profile_file = st.file_uploader("Upload Profile Picture (PNG/JPG)", type=["png", "jpg", "jpeg"], help="A professional picture helps us personalize your experience.")
            
#             submitted = st.form_submit_button("Create Account", type="primary", use_container_width=True)

#             if submitted:
#                 if not new_username or not new_email or not new_password:
#                     st.error("Please fill in all mandatory fields.")
#                     return
                
#                 if new_password != confirm_password:
#                     st.error("Passwords do not match.")
#                     return
                
#                 if len(new_password) < 6:
#                     st.error("Password must be at least 6 characters.")
#                     return
                
#                 profile_data_bytes = profile_file.read() if profile_file else None

#                 if add_new_user(new_username, new_email, new_password, profile_data_bytes):
#                     st.success("Account created successfully! Please log in.")
#                     st.session_state.current_page = "login"
#                     st.session_state.rerun_flag = True
#                 else:
#                     st.error("Username or Email already exists. Please choose a different one.")
                        
#         st.markdown("<div style='text-align: center; color: #f0f0f0;'>--- OR ---</div>", unsafe_allow_html=True)
#         if st.button("Already have an account? Login", use_container_width=True, type="secondary"):
#             st.session_state.current_page = "login"
#             st.session_state.rerun_flag = True

# def account_settings_view():
#     """Displays user details."""
#     st.markdown("#### Your Profile")

#     st.markdown(get_profile_icon_html(st.session_state, size="large"), unsafe_allow_html=True)
    
#     col1, col2 = st.columns([1, 3])
#     with col1:
#         st.markdown("**Username:**")
#         st.markdown("**Email:**")
#     with col2:
#         st.markdown(f"`{st.session_state.username}`")
#         st.markdown(f"`{st.session_state.email}`")

#     st.caption(f"User ID: {st.session_state.user_id}")
#     st.markdown("---")
#     if st.button("Update Details / Change Password", key="update_btn", use_container_width=True, help="Modify your credentials and profile picture."):
#         st.session_state.setting_view = "update"
#         st.session_state.rerun_flag = True 

# def account_settings_update():
#     """Allows user to update username, email, and password."""
#     st.markdown("#### Update Details")
#     st.warning("Only fill the password fields if you wish to change your password.")

#     with st.form("update_details_form", clear_on_submit=False):
#         st.subheader("Account Information")
#         new_username = st.text_input("New Username", value=st.session_state.username)
#         new_email = st.text_input("New Email", value=st.session_state.email)
        
#         st.subheader("Change Picture")
#         new_profile_file = st.file_uploader("Upload new photo", type=["png", "jpg", "jpeg"])

#         st.subheader("Security")
#         new_password = st.text_input("New Password", type="password", key="update_new_pwd")
#         confirm_password = st.text_input("Confirm New Password", type="password", key="update_confirm_pwd")

#         updated = st.form_submit_button("Save Changes", type="primary", use_container_width=True)
        
#         if updated:
#             password_updated = False
            
#             # 1. Handle Password Update Logic
#             if new_password or confirm_password:
#                 if new_password != confirm_password:
#                     st.error("Passwords do not match.")
#                     return
#                 if len(new_password) < 6:
#                     st.error("Password must be at least 6 characters.")
#                     return
                
#                 if not update_user_password(st.session_state.user_id, new_password):
#                     st.error("Failed to update password. Try again.")
#                     return
#                 password_updated = True

#             # 2. Handle Profile Picture Update
#             profile_data_bytes = new_profile_file.read() if new_profile_file else None
            
#             # 3. Handle Username/Email Update
#             if update_user_details(st.session_state.user_id, new_username, new_email, profile_data_bytes):
#                 st.session_state.username = new_username
#                 st.session_state.email = new_email
#                 if profile_data_bytes:
#                     st.session_state.profile_picture_b64 = get_image_base64(profile_data_bytes)
                
#                 st.success(f"Details updated successfully! {'Password changed.' if password_updated else ''} ✅")
#                 st.session_state.setting_view = "view" 
#                 st.session_state.rerun_flag = True
#             else:
#                 st.error("Failed to update details (Username or Email may be taken).")

#     st.markdown("---")
#     if st.button("Back to Profile View", key="back_to_view_btn", use_container_width=True):
#         st.session_state.setting_view = "view"
#         st.session_state.rerun_flag = True

# def render_sidebar():
#     """Renders the entire sidebar content."""
    
#     st.title("Legal AI Platform") 
#     st.markdown("---")

#     # User Profile Header
#     sidebar_header = f"{get_profile_icon_html(st.session_state)} <span style='vertical-align: middle; font-weight: bold; color: #ffffff;'>{st.session_state.username}</span>"
#     st.markdown(sidebar_header, unsafe_allow_html=True)
#     st.caption(f"ID: {st.session_state.user_id[:8]}...")
#     st.markdown("---")
    
#     # Account Settings Expander
#     with st.expander("**⚙️ Account Settings**", expanded=False):
#         if st.session_state.setting_view == "view":
#             account_settings_view()
#         else:
#             account_settings_update()
            
#         if st.button("Logout", key="logout_btn", type="secondary", use_container_width=True, help="End your secure session."):
#             # Clear all session state on logout
#             keys_to_clear = list(st.session_state.keys())
#             for key in keys_to_clear:
#                 del st.session_state[key]
#             st.session_state.rerun_flag = True

#     st.markdown("---")
    
#     # New Chat Button
#     st.button("➕ Start New Chat", key="new_chat_btn", type="secondary", use_container_width=True, on_click=handle_new_chat)
#     st.markdown("---")
    
#     # History Panel Container 
#     st.markdown("### Session History") 
    
#     # Use a container with max height for scrollable history
#     # The height must be set to prevent history from pushing other elements off-screen
#     with st.container(height=300):
#         # user_id is guaranteed to be present and a string if logged_in is True
#         display_chat_history(st.session_state.user_id)


# def main_app_page():
#     """The main chat application page."""
    
#     # --- Sidebar for user and session management (The Navbar) ---
#     try:
#         with st.sidebar:
#             render_sidebar()
#     except Exception as e:
#         # Note: If the error is related to missing session state keys on initial load, 
#         # the init_session_state should have fixed it.
#         st.error(f"FATAL ERROR: Failed to render the Navigation Bar/Sidebar. Error: {e}")
#         return # Halt execution if sidebar fails

#     # --- Main Chat Window Logic ---
#     st.markdown("## ⚖️ Advanced Legal Assistant")
#     st.markdown("---")
    
#     try:
#         rag_chain = load_rag_chain()
#     except Exception as e:
#         st.error(f"Failed to load RAG Chain. Chat functionality disabled. Error: {e}")
#         return

#     session_id = st.session_state.current_session_id 
    
#     # Check if a session ID is unexpectedly missing and fix it
#     if session_id is None:
#         st.session_state.current_session_id = start_new_chat_id(st.session_state.user_id)
#         session_id = st.session_state.current_session_id
        
#     conversational_rag_chain = RunnableWithMessageHistory(
#         rag_chain,
#         get_session_history,
#         input_messages_key="input",
#         history_messages_key="chat_history",
#         output_messages_key="answer", 
#     )
    
#     # Initial Greeting on empty chat
#     if not st.session_state.messages:
#         with st.chat_message("assistant", avatar="⚖️"):
#             st.markdown(
#                 f"**Welcome, {st.session_state.username}!** I am your **Specialized Legal Assistant**. "
#                 "How can I help you analyze your legal documents today? Please ask a precise question based on the provided judgements."
#             )
    
#     # Display existing messages
#     for message in st.session_state.messages:
#         role = "user" if message.type == "human" else "assistant"
        
#         if role == "assistant":
#             with st.chat_message(role, avatar="⚖️"): 
#                 st.markdown(message.content)
#         else:
#             with st.chat_message(role):
#                 st.markdown(message.content)

#     if prompt := st.chat_input("Ask a question about the legal documents..."):
        
#         # Add user message to state immediately for display
#         st.session_state.messages.append(HumanMessage(content=prompt))
        
#         # Display the new user message
#         with st.chat_message("user"):
#             st.markdown(prompt)

#         config = {"configurable": {"session_id": session_id}}
        
#         # Start the assistant message
#         with st.chat_message("assistant", avatar="⚖️"):
            
#             def stream_chain():
#                 full_response = ""
#                 placeholder = st.empty() 
                
#                 # Check if the rag_chain is the simple wrapper (no 'output' key, only 'answer')
#                 is_simple_chain = isinstance(rag_chain, SimpleChatWrapper)

#                 for chunk in conversational_rag_chain.stream({"input": prompt}, config=config):
#                     # Safely access the response part, prioritizing 'answer'
#                     response_part = chunk.get("answer")
#                     if response_part is None:
#                         # Fallback for the simple chain or if retrieval chain structure changes
#                         # Retrieval chain output: {'input': ..., 'answer': ..., 'context': ...}
#                         # Simple chain output (if invoked): {'answer': ...}
#                         # The stream yields chunks, which should be inside 'answer' for the retrieval chain's final step.
#                         # For the fallback, we look for the 'output' key which is not standard but was in the original code
#                          response_part = chunk.get("output", "")
                    
#                     full_response += response_part
#                     placeholder.markdown(full_response + "▌") 
                        
#                 placeholder.markdown(full_response)
#                 st.session_state.messages.append(AIMessage(content=full_response))
            
#             stream_chain()
            
# # ----------------------------------------------------------------------
# # 3. Main App Logic
# # ----------------------------------------------------------------------

# def main():
#     # 1. Config and CSS
#     st.set_page_config(
#         page_title="Legal Research Assistant | Secure Platform", 
#         page_icon="⚖️", 
#         layout="wide",
#         # This line ensures the sidebar attempts to load open!
#         initial_sidebar_state="expanded" 
#     )
#     st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    
#     # 2. State and Database Setup
#     init_session_state()
#     create_user_table() 
#     create_message_store_table() 

#     # 3. Routing
#     if st.session_state.logged_in and st.session_state.current_page == "app":
#         main_app_page()
#     elif st.session_state.current_page == "signup":
#         signup_page()
#     else: # Default to login
#         st.session_state.current_page = "login"
#         login_page()
        
#     # 4. Global Rerun Check
#     if st.session_state.rerun_flag:
#         st.session_state.rerun_flag = False # Reset flag
#         st.rerun()

# if __name__ == "__main__":
#     main()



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
# Assuming these imports work and are set up correctly in your environment
try:
    from langchain.chains import create_history_aware_retriever, create_retrieval_chain
    from langchain.chains.combine_documents import create_stuff_documents_chain
    from langchain_openai import OpenAIEmbeddings, ChatOpenAI 
    from langchain_pinecone import PineconeVectorStore
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langchain_core.runnables.history import RunnableWithMessageHistory
    from langchain_community.chat_message_histories import SQLChatMessageHistory
    from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
except ImportError as e:
    # Define placeholder classes/objects if imports fail, to allow Streamlit UI to run minimally
    print(f"Warning: LangChain import failed: {e}. Running in a minimal Streamlit UI mode.")
    class DummyChain:
        def stream(self, *args, **kwargs):
            yield {"answer": "Error: RAG and LLM functionality is disabled due to missing packages or API keys."}
        def invoke(self, *args, **kwargs):
            return {"answer": "Error: RAG and LLM functionality is disabled due to missing packages or API keys."}
    
    # Define placeholder functions/classes needed by the code
    def create_history_aware_retriever(*args, **kwargs): return DummyChain()
    def create_retrieval_chain(*args, **kwargs): return DummyChain()
    def create_stuff_documents_chain(*args, **kwargs): return DummyChain()
    class OpenAIEmbeddings:
        def __init__(self, *args, **kwargs): pass
    class ChatOpenAI:
        def __init__(self, *args, **kwargs): pass
    class PineconeVectorStore:
        @classmethod
        def from_existing_index(cls, *args, **kwargs):
            class DummyRetriever:
                def as_retriever(self, *args, **kwargs): return None
            return DummyRetriever()
    class ChatPromptTemplate:
        @classmethod
        def from_messages(cls, *args, **kwargs): return None
    class MessagesPlaceholder:
        def __init__(self, *args, **kwargs): pass
    class RunnableWithMessageHistory:
        def __init__(self, *args, **kwargs): pass
        def stream(self, *args, **kwargs): 
            # Mimic streaming an error message
            yield {"answer": "Error: LLM/RAG system is offline."}
        def invoke(self, *args, **kwargs):
            return {"answer": "Error: LLM/RAG system is offline."}
    class SQLChatMessageHistory:
        def __init__(self, *args, **kwargs): self.messages = []
    class HumanMessage:
        def __init__(self, content, *args, **kwargs): self.content = content; self.type = "human"
    class AIMessage:
        def __init__(self, content, *args, **kwargs): self.content = content; self.type = "ai"
    class BaseMessage:
        def __init__(self, content, type): self.content = content; self.type = type
        
# --- Import Streamlit ---
import streamlit as st

# --- Import the verified DB functions from db_manager.py ---
# Assuming db_manager is a functional separate file
# NOTE: YOU MUST ENSURE db_manager.py is correct and present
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
# 🌟 CUSTOM CSS FOR UI/UX WIN (FULLY DARK & TRANSPARENT THEME) - FINAL ATTEMPT
# ----------------------------------------------------------------------

# 1. Define the colors and image
BACKGROUND_IMAGE_URL = 'https://i.pinimg.com/736x/7f/bf/4e/7fbf4e94ded39ee80c29a49d3dcc558d.jpg'
ACCENT_COLOR = '#4a90e2' # Bright Blue
SIDEBAR_DARK = '#1f2937' # Very dark gray/blue for sidebar
USER_BUBBLE_DARK = 'rgba(55, 65, 81, 0.85)'
ASSISTANT_BUBBLE_DARK = 'rgba(31, 41, 55, 0.85)'

CUSTOM_CSS = f"""
<style>
/* ----------------------------------------------------- */
/* **NUCLEAR FIX 1:** Re-enable the background image and ensure fallback color */
.stApp {{
    background-image: url('{BACKGROUND_IMAGE_URL}'); 
    background-color: #0d1117; /* Solid Dark Base Fallback */
    background-size: cover; 
    background-attachment: fixed; 
    background-position: center;
    color: #f0f0f0; 
}}

/* Hide the Streamlit Header/Hamburger Menu */
header {{
    visibility: hidden; 
    height: 0;
}}

h1, h2, h3 {{
    color: {ACCENT_COLOR}; 
}}

/* ----------------------------------------------------- */
/* **NUCLEAR FIX 2:** Target the core sidebar containers using reliable IDs */
/* High priority for the sidebar background itself */
[data-testid="stSidebar"] > div:first-child {{
    background-color: {SIDEBAR_DARK} !important; 
    color: #ffffff !important; 
    border-right: 1px solid {ACCENT_COLOR};
    box-shadow: 2px 0 5px rgba(0,0,0,0.4);
    min-width: 250px !important;
    z-index: 99999 !important; /* Extremely high z-index to force visibility */
}}

/* Sidebar Content Wrapper - Ensure padding is applied here */
[data-testid="stSidebarUserContent"] {{
    padding-top: 20px; 
    color: #ffffff !important;
}}


/* Ensure all text/elements inside the sidebar are white */
[data-testid="stSidebar"] * {{
    color: #ffffff !important;
}}

/* Ensure the CHEVRON/COLLAPSED button is visible */
[data-testid="stCollapsedControl"] {{
    background-color: rgba(31, 41, 55, 0.9) !important; 
    color: #ffffff !important; 
    border: 1px solid {ACCENT_COLOR} !important; 
    border-radius: 0 8px 8px 0 !important; 
    z-index: 100000 !important; 
}}
[data-testid="stCollapsedControl"]:hover {{
    background-color: {ACCENT_COLOR} !important; 
}}

/* ----------------------------------------------------- */
/* --- CHAT MESSAGE STYLES --- */
/* ----------------------------------------------------- */

.stChatMessage:has([data-testid="stChatMessageContent"] > div:contains("user")) {{
    background-color: {USER_BUBBLE_DARK}; 
    color: #ffffff; 
    text-align: right;
    border-top-right-radius: 0;
    padding: 10px 20px;
    border-radius: 12px;
    margin-bottom: 10px;
}}

.stChatMessage:has([data-testid="stChatMessageContent"] > div:contains("assistant")) {{
    background-color: {ASSISTANT_BUBBLE_DARK}; 
    color: #ffffff; 
    box-shadow: 0 1px 3px rgba(0,0,0,0.15);
    border-top-left-radius: 0;
    padding: 10px 20px;
    border-radius: 12px;
    margin-bottom: 10px;
}}

/* --- CHAT INPUT FIXES --- */
/* Target the final input wrapper */
.st-emotion-cache-1j0e9y.eczf16r0,
[data-testid="stChatInput"] {{
    position: fixed;
    bottom: 0;
    width: calc(100% - 300px); 
    padding: 10px 0;
    background-color: rgba(31, 41, 55, 0.95) !important; 
    box-shadow: 0 -2px 10px rgba(0,0,0,0.3);
}}

/* Input text box background */
.st-emotion-cache-1y4ezz2.ezq8lfc1 {{
    background-color: #2c3e50 !important; 
}}

/* Input placeholder/typing text color */
.st-emotion-cache-1p0090x {{
    color: #ffffff !important; 
}}


/* Custom Profile Icon CSS for large size */
.large-profile-pic {{
    display: inline-block; 
    width: 100px; 
    height: 100px; 
    border-radius: 50%; 
    overflow: hidden; 
    border: 3px solid {ACCENT_COLOR};
    margin-bottom: 15px;
}}
.large-profile-pic img {{
    width: 100%; 
    height: 100%; 
    object-fit: cover;
}}

/* Clean up markdown links/buttons */
a, button {{
    color: {ACCENT_COLOR} !important;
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
        # Fallback to a default icon
        return f'<span style="font-size: 24px; vertical-align: middle; color: #ffffff; background-color: {ACCENT_COLOR}; border-radius: 50%; padding: 5px;">👤</span>'

    if size == "large":
        return f"""
          <div class="large-profile-pic">
             <img src="data:image/png;base64,{img_data_b64}" alt="Profile Picture">
          </div>
          """
    else:
        html_code = f"""
         <div style="display: inline-block; width: 30px; height: 30px; border-radius: 50%; overflow: hidden; vertical-align: middle; margin-right: 10px; border: 1px solid {ACCENT_COLOR};">
             <img src="data:image/png;base64,{img_data_b64}" style="width: 100%; height: 100%; object-fit: cover;">
         </div>
         """
        return html_code


# ----------------------------------------------------------------------
# 1. RAG Chain and Memory Functions 
# ----------------------------------------------------------------------

# Define SimpleChatWrapper to handle the fallback chain compatibility
class SimpleChatWrapper:
    def __init__(self, chain):
        self.chain = chain
    def stream(self, inputs, config):
        # We need to ensure 'context' is included for the documents chain, even if empty
        stream_inputs = {'input': inputs['input'], 'chat_history': inputs['chat_history'], 'context': []}
        for chunk in self.chain.stream(stream_inputs, config=config):
            # Output from create_stuff_documents_chain stream is BaseMessage content
            yield {"answer": chunk.content}
    def invoke(self, inputs, config):
        output = self.chain.invoke({'input': inputs['input'], 'chat_history': inputs['chat_history'], 'context': []})
        return {"answer": output.content}

@st.cache_resource
def load_rag_chain():
    try:
        load_dotenv()
        if not os.getenv("PINECONE_API_KEY") or not os.getenv("OPENAI_API_KEY"):
            raise ValueError("API Keys missing. Falling back to simple chatbot mode.")
            
        embeddings = OpenAIEmbeddings(model="text-embedding-ada-002")
        llm = ChatOpenAI(model_name="gpt-3.5-turbo", temperature=0.3, streaming=True)
        
        INDEX_NAME = "legal-judgements-index"
        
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

    except Exception as e:
        # Fallback to simple LLM chain if RAG fails
        st.warning(f"RAG Chain setup failed: {e}. Falling back to a basic LLM chat interface.")
        llm = ChatOpenAI(model_name="gpt-3.5-turbo", temperature=0.3, streaming=True)
        
        simple_prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_TEMPLATE + "\n**NOTE:** Running in limited, non-RAG mode. Context retrieval failed. I can answer general questions but cannot cite specific documents."),
            MessagesPlaceholder(variable_name="chat_history"),
            ("user", "{input}"),
        ])
        
        # We need a documents chain that accepts context (even if empty)
        simple_chain = create_stuff_documents_chain(llm, simple_prompt)
        
        # Return the wrapper to maintain compatibility with the outer conversational chain logic
        return SimpleChatWrapper(simple_chain)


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
    return f"{str(user_db_id)}-{uuid.uuid4()}"

def handle_new_chat():
    """Resets the current chat in the main window and starts a new persistent session."""
    if st.session_state.logged_in:
        st.session_state.current_session_id = start_new_chat_id(st.session_state.user_id)
        st.session_state.messages = []
        st.session_state.history_visible = False 
        st.toast("New Conversation Started! ➕", icon="➕")
        st.session_state.rerun_flag = True 

def load_historical_chat(session_id_to_load: str):
    """Loads a specific persistent chat history into the main window."""
    try:
        history = get_session_history(session_id_to_load)
        retrieved_messages = history.messages
        
        st.session_state.messages = retrieved_messages 
        st.session_state.current_session_id = session_id_to_load 
        st.session_state.history_visible = False 
        
        if history.messages:
            first_msg = next((msg.content for msg in history.messages if msg.type == "human"), "A past conversation")
            st.toast(f"Loaded: {first_msg[:30]}... 📚", icon="📚")
        else:
            st.toast("Loaded an empty historical chat. 📚", icon="📚")
            
        st.session_state.rerun_flag = True 
    except Exception as e:
        st.error(f"Failed to load chat: {e}")

# --- Display History in Sidebar ---
def display_chat_history(user_db_id):
    """Displays titles of all persistent chat sessions for the logged-in user using a selectbox."""
    
    try:
        all_session_ids = get_all_user_session_ids(str(user_db_id))
    except Exception as e:
        st.error(f"Error fetching session IDs: {e}")
        return
        
    if not all_session_ids:
        st.info("No saved chat history found.")
        return

    st.markdown("### 📚 Saved Conversations") 
    
    session_options = {}
    
    for session_id in reversed(all_session_ids):
        try:
            history = get_session_history(session_id)
            if history.messages:
                # Find the first human message
                first_human_message = next((msg for msg in history.messages if msg.type == "human"), None)
                if first_human_message and isinstance(first_human_message, BaseMessage):
                    title = textwrap.shorten(first_human_message.content, width=40, placeholder="...")
                else:
                    title = f"Chat (No Q - ID: {session_id[:8]})"
            else:
                title = f"Empty Chat (ID: {session_id[:8]})"
        except Exception:
            title = f"Error Loading Chat (ID: {session_id[:8]})"
            
        is_active = (session_id == st.session_state.current_session_id)
        display_title = f"▶️ {title}" if is_active else title
        session_options[display_title] = session_id
            
    # Find the key for the active session, default to the first in the list
    default_index = list(session_options.keys()).index(
        next((k for k, v in session_options.items() if v == st.session_state.current_session_id), 
             list(session_options.keys())[0]))
    
    selected_title = st.selectbox(
        "Select a conversation:",
        options=list(session_options.keys()),
        index=default_index,
        key="history_select_box"
    )

    session_id_to_load = session_options[selected_title]
    if st.button("Load Chat", key="load_chat_btn", use_container_width=True, type="secondary"):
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
    keys = ['logged_in', 'current_page', 'user_id', 'username', 'email', 'profile_picture_b64', 
            'messages', 'current_session_id', 'history_visible', 'setting_view', 'rerun_flag']
    for key in keys:
        if key not in st.session_state:
            if key in ['logged_in', 'history_visible', 'rerun_flag']:
                st.session_state[key] = False
            elif key == 'current_page':
                st.session_state[key] = "login"
            elif key == 'messages':
                st.session_state[key] = []
            elif key == 'setting_view':
                st.session_state[key] = "view"
            else:
                st.session_state[key] = None

    if st.session_state.logged_in and st.session_state.current_session_id is None and st.session_state.user_id is not None:
        st.session_state.current_session_id = start_new_chat_id(st.session_state.user_id)


def login_page():
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2: 
        st.markdown("<h1 style='text-align: center; color: #4a90e2;'>🛡️ Secure Legal Access</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #f0f0f0;'>Please log in to your specialized legal research platform.</p>", unsafe_allow_html=True)
        st.markdown("---")

        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            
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
                    st.session_state.setting_view = "view" 
                    st.toast(f"Welcome back, {uname}! 👋", icon="👋")
                    st.session_state.rerun_flag = True
                else:
                    st.error("Invalid username or password.")
                
        st.markdown("<div style='text-align: center; color: #f0f0f0;'>--- OR ---</div>", unsafe_allow_html=True)
        if st.button("Need an account? Sign Up", use_container_width=True, type="secondary"):
            st.session_state.current_page = "signup"
            st.session_state.rerun_flag = True 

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
                if not all([new_username, new_email, new_password]):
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
                    st.session_state.rerun_flag = True
                else:
                    st.error("Username or Email already exists. Please choose a different one.")
                        
        st.markdown("<div style='text-align: center; color: #f0f0f0;'>--- OR ---</div>", unsafe_allow_html=True)
        if st.button("Already have an account? Login", use_container_width=True, type="secondary"):
            st.session_state.current_page = "login"
            st.session_state.rerun_flag = True

def account_settings_view():
    """Displays user details."""
    st.markdown("#### Your Profile")

    st.markdown(get_profile_icon_html(st.session_state, size="large"), unsafe_allow_html=True)
    
    col1, col2 = st.columns([1, 3])
    with col1:
        st.markdown("**Username:**")
        st.markdown("**Email:**")
    with col2:
        st.markdown(f"`{st.session_state.username}`")
        st.markdown(f"`{st.session_state.email}`")

    st.caption(f"User ID: {st.session_state.user_id}")
    st.markdown("---")
    if st.button("Update Details / Change Password", key="update_btn", use_container_width=True, help="Modify your credentials and profile picture."):
        st.session_state.setting_view = "update"
        st.session_state.rerun_flag = True 

def account_settings_update():
    """Allows user to update username, email, and password."""
    st.markdown("#### Update Details")
    st.warning("Only fill the password fields if you wish to change your password.")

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
            
            # 1. Handle Password Update Logic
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

            # 2. Handle Profile Picture Update
            profile_data_bytes = new_profile_file.read() if new_profile_file else None
            
            # 3. Handle Username/Email Update
            if update_user_details(st.session_state.user_id, new_username, new_email, profile_data_bytes):
                st.session_state.username = new_username
                st.session_state.email = new_email
                if profile_data_bytes:
                    st.session_state.profile_picture_b64 = get_image_base64(profile_data_bytes)
                
                st.success(f"Details updated successfully! {'Password changed.' if password_updated else ''} ✅")
                st.session_state.setting_view = "view" 
                st.session_state.rerun_flag = True
            else:
                st.error("Failed to update details (Username or Email may be taken).")

    st.markdown("---")
    if st.button("Back to Profile View", key="back_to_view_btn", use_container_width=True):
        st.session_state.setting_view = "view"
        st.session_state.rerun_flag = True

def render_sidebar():
    """Renders the entire sidebar content."""
    
    st.title("Legal AI Platform") 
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
            
        if st.button("Logout", key="logout_btn", type="secondary", use_container_width=True, help="End your secure session."):
            keys_to_clear = list(st.session_state.keys())
            for key in keys_to_clear:
                del st.session_state[key]
            st.session_state.rerun_flag = True

    st.markdown("---")
    
    # New Chat Button
    st.button("➕ Start New Chat", key="new_chat_btn", type="secondary", use_container_width=True, on_click=handle_new_chat)
    st.markdown("---")
    
    # History Panel Container 
    st.markdown("### Session History") 
    
    with st.container(height=300):
        display_chat_history(st.session_state.user_id)


def main_app_page():
    """The main chat application page."""
    
    # CRITICAL FIX: Force the sidebar container to exist early 
    # Use st.empty() inside the sidebar to force Streamlit to render the wrapper
    placeholder = st.sidebar.empty()
    
    # --- Sidebar for user and session management (The Navbar) ---
    try:
        with placeholder.container():
            render_sidebar()
    except Exception as e:
        # If this fails, the sidebar content may not appear, but the sidebar wrapper should.
        st.error(f"Failed to render the Navigation Bar/Sidebar. Error: {e}")
        return 

    # --- Main Chat Window Logic ---
    st.markdown("## ⚖️ Advanced Legal Assistant")
    st.markdown("---")
    
    try:
        rag_chain = load_rag_chain()
    except Exception as e:
        st.error(f"Failed to load RAG Chain. Chat functionality disabled. Error: {e}")
        return

    session_id = st.session_state.current_session_id 
        
    conversational_rag_chain = RunnableWithMessageHistory(
        rag_chain,
        get_session_history,
        input_messages_key="input",
        history_messages_key="chat_history",
        output_messages_key="answer", 
    )
    
    # Initial Greeting on empty chat
    if not st.session_state.messages:
        with st.chat_message("assistant", avatar="⚖️"):
            st.markdown(
                f"**Welcome, {st.session_state.username}!** I am your **Specialized Legal Assistant**. "
                "How can I help you analyze your legal documents today? Please ask a precise question based on the provided judgements."
            )
    
    # Display existing messages
    for message in st.session_state.messages:
        role = "user" if message.type == "human" else "assistant"
        
        # Use avatar logic based on role
        avatar = "⚖️" if role == "assistant" else "user" 
        
        with st.chat_message(role, avatar=avatar):
            st.markdown(message.content)

    if prompt := st.chat_input("Ask a question about the legal documents..."):
        
        # Display the new user message
        with st.chat_message("user"):
            st.markdown(prompt)

        config = {"configurable": {"session_id": session_id}}
        
        # Start the assistant message
        with st.chat_message("assistant", avatar="⚖️"):
            
            def stream_chain():
                full_response = ""
                placeholder = st.empty() 
                
                # Append HumanMessage to state immediately after displaying it
                # We need to do this here before streaming the AI response
                st.session_state.messages.append(HumanMessage(content=prompt))

                for chunk in conversational_rag_chain.stream({"input": prompt}, config=config):
                    # Safely access the response part, prioritizing 'answer'
                    response_part = chunk.get("answer", "")
                    
                    full_response += response_part
                    placeholder.markdown(full_response + "▌") 
                        
                placeholder.markdown(full_response)
                # Append AIMessage to state after receiving the full response
                st.session_state.messages.append(AIMessage(content=full_response))
            
            stream_chain()
            
# ----------------------------------------------------------------------
# 3. Main App Logic
# ----------------------------------------------------------------------

def main():
    # 1. Config and CSS
    st.set_page_config(
        page_title="Legal Research Assistant | Secure Platform", 
        page_icon="⚖️", 
        layout="wide",
        # This is correct and forces the sidebar to attempt to open
        initial_sidebar_state="expanded" 
    )
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    
    # 2. State and Database Setup
    init_session_state()
    # Ensure DBs are created first
    create_user_table() 
    create_message_store_table() 

    # 3. Routing
    if st.session_state.logged_in and st.session_state.current_page == "app":
        main_app_page()
    elif st.session_state.current_page == "signup":
        signup_page()
    else: # Default to login
        st.session_state.current_page = "login"
        login_page()
        
    # 4. Global Rerun Check
    if st.session_state.rerun_flag:
        st.session_state.rerun_flag = False
        st.rerun()

if __name__ == "__main__":
    main()