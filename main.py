import streamlit as st
import io
from openai import OpenAI
import PyPDF2
from docx import Document
from schemas import ContractAnalysisResult

# ==========================================
# 0. API KEY CONFIGURATION
# ==========================================
# שים פה את המפתח שלך. הוא לא יופיע בשום מקום בממשק.
# ==========================================
# 0. API KEY CONFIGURATION (SECURED)
# ==========================================
# המערכת תמשוך את המפתח בצורה מאובטחת מהכספת של השרת
MY_API_KEY = st.secrets["OPENAI_API_KEY"]
# ==========================================
# 1. Page Config & CORPORATE LAW FIRM CSS
# ==========================================
st.set_page_config(page_title="LexiGuard | Legal Analytics", page_icon="⚖️", layout="wide")

st.markdown("""
    <style>
    /* רקע בהיר ונקי למראה של מסמך רשמי */
    .stApp { 
        background-color: #f8f9fa; 
        color: #1a1a1a; 
        font-family: 'Helvetica Neue', Arial, sans-serif;
    }
    
    /* כותרות בפונט סריפי יוקרתי (מראה של פירמות עריכת דין/ראיית חשבון) */
    h1, h2, h3 { 
        color: #0f2537 !important; 
        font-family: 'Georgia', serif; 
        font-weight: 500;
        letter-spacing: -0.5px;
    }
    
    /* קופסאות נתונים (Metrics) - עיצוב שמרני וסמכותי */
    div[data-testid="metric-container"] {
        background-color: #ffffff;
        border-top: 4px solid #0f2537;
        border-left: 1px solid #e0e0e0;
        border-right: 1px solid #e0e0e0;
        border-bottom: 1px solid #e0e0e0;
        padding: 20px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.02);
    }
    div[data-testid="metric-container"] label {
        color: #666666 !important;
        font-weight: 600;
        text-transform: uppercase;
        font-size: 0.8rem;
        letter-spacing: 1px;
    }
    
    /* כפתור ראשי - אלגנטי, מינימליסטי וברור */
    .stButton>button {
        background-color: #0f2537;
        color: #ffffff !important;
        border-radius: 2px;
        border: 1px solid #0f2537;
        padding: 10px 24px;
        font-weight: 600;
        transition: all 0.2s ease;
        width: 100%;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .stButton>button:hover {
        background-color: #ffffff;
        color: #0f2537 !important;
        border: 1px solid #0f2537;
    }
    
    /* עיצוב הטאבים למראה של קלסר משפטי */
    .stTabs [data-baseweb="tab-list"] { 
        border-bottom: 2px solid #0f2537; 
        gap: 30px;
    }
    .stTabs [data-baseweb="tab"] { 
        height: 50px; 
        background-color: transparent; 
        color: #555555;
        font-family: 'Georgia', serif;
        font-size: 1.15rem; 
    }
    .stTabs [aria-selected="true"] { 
        color: #0f2537 !important; 
        font-weight: bold; 
        border-bottom-color: #0f2537 !important;
    }
    
    /* חלוניות נפתחות (Red Flags) - מראה נקי עם פס אדום בצד לאזהרה */
    div[data-testid="stExpander"] { 
        background: #ffffff; 
        border-radius: 0px; 
        border: 1px solid #e0e0e0; 
        border-left: 4px solid #b30000;
    }
    
    /* סרגל צד (Sidebar) */
    [data-testid="stSidebar"] {
        background-color: #ffffff;
        border-right: 1px solid #e0e0e0;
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
    st.markdown("<h1>⚖️ LexiGuard AI</h1>", unsafe_allow_html=True)
    st.caption("Professional Contract Analysis Engine")
    st.divider()
    
    contract_category = st.selectbox("Select Document Category", 
        ["Rent", "Employment", "NDA", "Service Agreement", "Partnership"])
    
    suggested_questions = {
        "Rent": ["What is the exact monthly rent?", "Who bears the maintenance liability?", "Identify early termination penalties."],
        "Employment": ["State the gross base salary.", "Summarize the non-compete terms.", "What is the required termination notice?"],
        "NDA": ["State the exact duration of confidentiality.", "List permitted disclosures.", "Are there post-termination survival clauses?"],
        "Service Agreement": ["Summarize payment terms.", "Identify termination for convenience rights.", "Define the core scope of work."],
        "Partnership": ["Detail the equity distribution.", "Summarize voting and decision rights.", "Outline the partner exit strategy."]
    }
    
    st.divider()
    if st.button("Clear Session Data"):
        st.session_state.analysis_complete = False
        st.session_state.chat_messages = []
        st.session_state.is_paid = False
        st.rerun()

client = OpenAI(api_key=MY_API_KEY) if "YOUR_ACTUAL_KEY" not in MY_API_KEY else None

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
st.markdown("<h1>AI-Powered Legal & Financial Contract Analytics</h1>", unsafe_allow_html=True)
st.markdown("Upload legal documentation to extract risk assessments, financial obligations, and actionable insights.")

uploaded_file = st.file_uploader("Upload Document (PDF, DOCX, TXT)", type=["pdf", "docx", "txt"])

if uploaded_file and not st.session_state.analysis_complete:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("Execute Contract Analysis"):
        if not client:
            st.error("Authentication Error: Please insert a valid OpenAI API Key in the source code.")
        else:
            with st.spinner("Reviewing clauses and cross-referencing legal frameworks..."):
                try:
                    raw_text = extract_text(uploaded_file)
                    st.session_state.contract_text = raw_text
                    
                    response = client.beta.chat.completions.parse(
                        model="gpt-4o-2024-08-06",
                        messages=[
                            {"role": "system", "content": f"You are a Senior Partner at a top-tier US law and accounting firm. Analyze this {contract_category} contract meticulously."},
                            {"role": "user", "content": raw_text}
                        ],
                        response_format=ContractAnalysisResult
                    )
                    
                    st.session_state.analysis_result = response.choices[0].message.parsed
                    st.session_state.analysis_complete = True
                    st.rerun()

                except Exception as e:
                    st.error(f"Analysis Failed: {e}")

# ==========================================
# 6. Display Results, Paywall & Chat
# ==========================================
if st.session_state.analysis_complete:
    res = st.session_state.analysis_result
    
    # 1. The Teaser (Free to see)
    st.markdown("<br>", unsafe_allow_html=True)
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