import streamlit as st
import io
from openai import OpenAI
import PyPDF2
from docx import Document
from schemas import ContractAnalysisResult

# ==========================================
# 0. API KEY CONFIGURATION (SECURED)
# ==========================================
# המערכת תמשוך את המפתח בצורה מאובטחת מהכספת של השרת
MY_API_KEY = st.secrets["OPENAI_API_KEY"]

# ==========================================
# 1. Page Config & NEXT-GEN CYBERPUNK CSS
# ==========================================
st.set_page_config(page_title="LexiGuard AI | NEXT GEN", page_icon="⚡", layout="wide")

st.markdown("""
    <style>
    /* רקע אפל טכנולוגי עם גרדיאנט רדיאלי */
    .stApp { 
        background-color: #0b0f19;
        background-image: radial-gradient(circle at 50% 0%, #1a2a42 0%, #0b0f19 70%);
        color: #e2e8f0;
    }
    
    /* כותרות בסגנון ניאון סייבר */
    h1, h2, h3 { 
        color: #00f2fe !important; 
        text-shadow: 0 0 10px rgba(0, 242, 254, 0.4); 
        font-family: 'Courier New', Courier, monospace;
        font-weight: 900;
    }
    
    /* קופסאות נתונים (Metrics) - אפקט זכוכית (Glassmorphism) מרחפת */
    div[data-testid="metric-container"] {
        background: rgba(16, 24, 39, 0.7);
        border: 1px solid rgba(0, 242, 254, 0.2);
        padding: 5% 5% 5% 10%;
        border-radius: 16px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        transition: all 0.3s ease-in-out;
    }
    div[data-testid="metric-container"]:hover {
        transform: translateY(-7px) scale(1.02);
        border: 1px solid rgba(0, 242, 254, 0.9);
        box-shadow: 0 0 25px rgba(0, 242, 254, 0.5);
    }
    div[data-testid="metric-container"] label {
        color: #94a3b8 !important;
        font-size: 1.1rem;
    }
    
    /* כפתור ראשי - מפלצתי וזוהר */
    .stButton>button {
        background: linear-gradient(90deg, #00f2fe 0%, #4facfe 100%);
        color: #000000 !important;
        border-radius: 8px;
        border: none;
        padding: 12px 28px;
        font-weight: 900;
        font-size: 1.1rem;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        transition: all 0.3s ease;
        box-shadow: 0 0 15px rgba(0, 242, 254, 0.5);
        width: 100%;
    }
    .stButton>button:hover {
        background: linear-gradient(90deg, #4facfe 0%, #00f2fe 100%);
        box-shadow: 0 0 30px rgba(0, 242, 254, 0.9);
        transform: scale(1.03);
    }
    
    /* עיצוב הטאבים למראה חללי */
    .stTabs [data-baseweb="tab-list"] { gap: 24px; border-bottom: 1px solid #1e293b; }
    .stTabs [data-baseweb="tab"] { 
        height: 50px; 
        background-color: transparent; 
        color: #94a3b8;
        font-weight: 600; 
        font-size: 1.1rem; 
    }
    .stTabs [aria-selected="true"] { color: #00f2fe !important; border-bottom: 2px solid #00f2fe !important;}
    
    /* חלוניות נפתחות (Expanders) */
    div[data-testid="stExpander"] { 
        background: rgba(30, 41, 59, 0.5); 
        border-radius: 10px; 
        border: 1px solid rgba(148, 163, 184, 0.2); 
    }
    
    /* סרגל צד (Sidebar) */
    [data-testid="stSidebar"] {
        background-color: #0f172a;
        border-right: 1px solid #1e293b;
    }

    /* תיקון צבע רכיב העלאת הקבצים (File Uploader) */
    /* אנחנו משנים את הרקע לכחול תאגידי עמוק כדי ש"Upload" יבלוט */
    div[data-testid="stFileUploadDropzone"] {
        background-color: #3e5f7a !important; /* כחול בינוני סמכותי ומלא חיות */
        border: 1px solid rgba(0, 242, 254, 0.2) !important;
        border-radius: 8px !important;
    }
    /* ומוודאים שכל הטקסט בתוך הרכיב לבן לקונטרסט מושלם */
    div[data-testid="stFileUploadDropzone"] p,
    div[data-testid="stFileUploadDropzone"] span {
        color: #ffffff !important;
    }
    </style>
    """, unsafe_allow_html=True)

# ==========================================
# 2. Session State (Memory Initialization)
# ==========================================
if "analysis_complete" not in st.session_state:
    st.session_state.analysis_complete = False
if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None
if "contract_text" not in st.session_state:
    st.session_state.contract_text = ""
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []
if "is_paid" not in st.session_state:
    st.session_state.is_paid = False

# ==========================================
# 3. Sidebar & Settings
# ==========================================
with st.sidebar:
    st.markdown("<h1>⚡ LEXIGUARD SYSTEM</h1>", unsafe_allow_html=True)
    st.caption("NEURAL NETWORK LEGAL ANALYZER v3.0")
    
    contract_category = st.selectbox("SELECT DOCUMENT CLASSIFICATION", 
        ["Rent", "Employment", "NDA", "Service Agreement", "Partnership"])
    
    suggested_questions = {
        "Rent": ["What is the monthly rent?", "Who is responsible for major repairs?", "What is the penalty for leaving early?"],
        "Employment": ["What is the base salary?", "Is there a non-compete clause?", "How many days notice for termination?"],
        "NDA": ["How long does the confidentiality last?", "What information is excluded?", "Are there survival clauses?"],
        "Service Agreement": ["What are the payment terms?", "Can the client cancel anytime?", "What is the scope of work?"],
        "Partnership": ["What is the equity split?", "How are decisions voted on?", "What is the exit strategy?"]
    }
    
    st.divider()
    if st.button("CLEAR SESSION DATA 🔄"):
        st.session_state.analysis_complete = False
        st.session_state.chat_messages = []
        st.session_state.is_paid = False
        st.rerun()

client = OpenAI(api_key=MY_API_KEY)

# ==========================================
# 4. Core Logic Functions
# ==========================================
def extract_text(file):
    fname = file.name.lower()
    content = file.read()
    if fname.endswith(".pdf"):
        pdf = PyPDF2.PdfReader(io.BytesIO(content))
        return " ".join([p.extract_text() for p in pdf.pages if p.extract_text()])
    elif fname.endswith(".docx"):
        doc = Document(io.BytesIO(content))
        return " ".join([p.text for p in doc.paragraphs])
    return content.decode("utf-8")

# ==========================================
# 5. Main UI & Analysis
# ==========================================
st.title("⚡ QUANTUM LEGAL ENGINE")
st.markdown("### INITIALIZE DOCUMENT UPLOAD SEQUENCE...")
uploaded_file = st.file_uploader("DROP FILE HERE (PDF, DOCX, TXT)", type=["pdf", "docx", "txt"])

if uploaded_file and not st.session_state.analysis_complete:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("ENGAGE ANALYSIS CORE 🚀"):
        if not client:
            st.error("SYSTEM ERROR: INVALID API KEY.")
        else:
            with st.spinner("SCANNING NEURAL PATHWAYS..."):
                try:
                    raw_text = extract_text(uploaded_file)
                    st.session_state.contract_text = raw_text
                    
                    response = client.beta.chat.completions.parse(
                        model="gpt-4o-2024-08-06",
                        messages=[
                            {"role": "system", "content": f"You are a top-tier US legal expert. Analyze this {contract_category} contract meticulosuly. Provide actionable advice for each red flag, including formally written, legally sound alternative clauses the user can copy-paste to replace the bad one."},
                            {"role": "user", "content": raw_text}
                        ],
                        response_format=ContractAnalysisResult
                    )
                    
                    st.session_state.analysis_result = response.choices[0].message.parsed
                    st.session_state.analysis_complete = True
                    st.balloons()
                    st.rerun()

                except Exception as e:
                    st.error(f"CRITICAL FAILURE: {e}")

# ==========================================
# 6. Display Results, Paywall & Chat
# ==========================================
if st.session_state.analysis_complete:
    res = st.session_state.analysis_result
    
    # Key Metrics
    col1, col2, col3 = st.columns(3)
    risk_color = "normal" if res.overall_risk_score < 40 else "inverse"
    col1.metric("Risk Assessment Score", f"{res.overall_risk_score} / 100", delta_color=risk_color)
    col2.metric("Critical Red Flags Found", len(res.red_flags))
    col3.metric("Financial Obligations Found", len(res.financial_obligations))

    st.markdown("<br>", unsafe_allow_html=True)
    
    # 3. The Paywall & License System
    if not st.session_state.is_paid:
        st.error("🔒 **FULL INTELLIGENCE REPORT LOCKED**")
        st.write(f"We detected **{len(res.red_flags)} specific vulnerabilities** in your contract. Unlock the full report to reveal the exact clauses, financial mapping, and get AI-generated counter-clauses to protect yourself.")
        
        # כפתור הרכישה של גאמרוד
        gumroad_link = "https://lexiguard.gumroad.com/l/pqumce" 
        st.link_button("💳 Get License Key ($1.00)", gumroad_link, use_container_width=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        st.write("🛡️ **Already purchased? Enter your License Key below:**")
        
        # הגדרת המפתחות המורשים (תוכל להוסיף כאן איזה קודים שתרצה)
        VALID_KEYS = ["LEXI-VIP-100", "TEST-KEY-2026", "GUMROAD-1"]
        
        col_key, col_btn = st.columns([3, 1])
        with col_key:
            user_key = st.text_input("License Key", label_visibility="collapsed", placeholder="Enter your key here...")
        with col_btn:
            if st.button("Unlock 🔓", use_container_width=True):
                if user_key in VALID_KEYS:
                    st.session_state.is_paid = True
                    st.rerun()
                elif user_key:
                    st.error("Invalid Key.")

    # 4. The Unlocked Content (Only shows if paid)
    if st.session_state.is_paid:
        st.success("✅ Payment successful. Full report unlocked.")
        
        st.markdown("<br>", unsafe_allow_html=True)
        tab1, tab2, tab3 = st.tabs(["I. Executive Summary & Risks", "II. Financial Mapping", "III. AI Legal Counsel"])

        with tab1:
            st.markdown("### Executive Brief")
            st.info(res.executive_summary)
            
            st.markdown("### Clause Vulnerabilities & Counter-Measures")
            for flag in res.red_flags:
                with st.expander(f"{flag.risk_level.upper()} RISK: {flag.clause_topic}"):
                    st.markdown(f"**Legal Implication:**<br> {flag.explanation}", unsafe_allow_html=True)
                    st.markdown(f"**Firm Recommendation:**<br> <span style='color:#0f2537; font-weight:bold;'>{flag.recommendation}</span>", unsafe_allow_html=True)
                    
                    # THE NEW COUNTER CLAUSE FEATURE
                    st.markdown("<br>**🛡️ Copy-Paste Counter Clause (Send to other party):**", unsafe_allow_html=True)
                    st.code(flag.counter_clause, language="markdown")

        with tab2:
            st.markdown("### Identified Capital Liabilities")
            if res.financial_obligations:
                for ob in res.financial_obligations:
                    due_text = f" (Due: {ob.due_date})" if ob.due_date else ""
                    st.warning(f"**{ob.amount} {ob.currency}** - {ob.description}{due_text}")
            else:
                st.write("No explicit financial liabilities identified in the document.")

        with tab3:
            st.markdown("### Interactive Document Counsel")
            st.write("Direct queries regarding the uploaded agreement. The AI is constrained strictly to the provided text.")
            
            st.markdown("**Suggested Inquiries:**")
            q_cols = st.columns(3)
            suggestions = suggested_questions.get(contract_category, [])
            
            prompt = None 
            for i, q in enumerate(suggestions):
                if q_cols[i].button(q):
                    prompt = q
                    
            user_input = st.chat_input("Enter your inquiry...")
            if user_input:
                prompt = user_input

            for msg in st.session_state.chat_messages:
                st.chat_message(msg["role"]).write(msg["content"])

            if prompt:
                st.chat_message("user").write(prompt)
                st.session_state.chat_messages.append({"role": "user", "content": prompt})
                
                with st.chat_message("assistant"):
                    with st.spinner("Reviewing documentation..."):
                        chat_response = client.chat.completions.create(
                            model="gpt-4o",
                            messages=[
                                {"role": "system", "content": f"You are a meticulous legal assistant at a high-end corporate firm. Answer questions based strictly on the following contract text. Maintain a professional, objective tone. If the answer is not present, explicitly state that it is omitted from the contract.\n\nCONTRACT TEXT:\n{st.session_state.contract_text}"},
                                *[{"role": m["role"], "content": m["content"]} for m in st.session_state.chat_messages]
                            ]
                        )
                        answer = chat_response.choices[0].message.content
                        st.write(answer)
                        st.session_state.chat_messages.append({"role": "assistant", "content": answer})
