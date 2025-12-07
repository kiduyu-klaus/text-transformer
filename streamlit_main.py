import streamlit as st
import tempfile
import os
from pathlib import Path
from docx import Document
import io

# Import your custom modules
from context_aware import change_text_contextual
from sentence_variation import vary_sentence_structure, combined_transformation
from docx_modifier import modify_docx, modify_docx_from_gptzzzs

# Page config
st.set_page_config(
    page_title="Text Transformation Tool",
    page_icon="✍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better UI
st.markdown("""
    <style>
    .main {
        padding: 2rem;
    }
    .stTextArea textarea {
        font-family: 'Courier New', monospace;
    }
    .success-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
        margin: 1rem 0;
    }
    .info-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d1ecf1;
        border: 1px solid #bee5eb;
        color: #0c5460;
        margin: 1rem 0;
    }
    h1 {
        color: #2c3e50;
        font-weight: 700;
    }
    h2 {
        color: #34495e;
        font-weight: 600;
        margin-top: 2rem;
    }
    .stButton > button {
        width: 100%;
        background-color: #4CAF50;
        color: white;
        font-weight: 600;
        padding: 0.5rem 1rem;
        border-radius: 0.5rem;
        border: none;
        transition: all 0.3s;
    }
    .stButton > button:hover {
        background-color: #45a049;
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #4CAF50;
        margin: 0.5rem 0;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
if 'processed_text' not in st.session_state:
    st.session_state.processed_text = None
if 'original_text' not in st.session_state:
    st.session_state.original_text = None
if 'synonyms' not in st.session_state:
    st.session_state.synonyms = {}
if 'adjectives' not in st.session_state:
    st.session_state.adjectives = []

# Load default synonyms and adjectives
@st.cache_data
def load_default_data():
    """Load default synonyms and adjectives"""
    # Basic synonym dictionary
    synonyms = {
        'good': ['excellent', 'great', 'fine', 'nice', 'positive'],
        'bad': ['poor', 'negative', 'unfavorable', 'adverse'],
        'big': ['large', 'huge', 'enormous', 'massive', 'substantial'],
        'small': ['tiny', 'little', 'compact', 'minor', 'petite'],
        'important': ['significant', 'crucial', 'vital', 'essential', 'key'],
        'show': ['demonstrate', 'display', 'exhibit', 'reveal', 'indicate'],
        'make': ['create', 'produce', 'generate', 'construct', 'build'],
        'think': ['believe', 'consider', 'feel', 'suppose', 'reckon'],
        'use': ['utilize', 'employ', 'apply', 'implement', 'leverage'],
        'get': ['obtain', 'acquire', 'receive', 'secure', 'gain'],
        'help': ['assist', 'aid', 'support', 'facilitate', 'enable'],
        'need': ['require', 'necessitate', 'demand', 'call for'],
        'want': ['desire', 'wish', 'crave', 'seek', 'prefer'],
        'know': ['understand', 'comprehend', 'recognize', 'realize', 'grasp'],
        'see': ['observe', 'notice', 'perceive', 'witness', 'view'],
        'find': ['discover', 'locate', 'identify', 'uncover', 'detect'],
        'give': ['provide', 'offer', 'supply', 'deliver', 'grant'],
        'take': ['seize', 'grab', 'capture', 'obtain', 'acquire'],
        'go': ['proceed', 'advance', 'move', 'travel', 'progress'],
        'come': ['arrive', 'approach', 'reach', 'emerge', 'appear'],
    }
    
    adjectives = [
        'good', 'bad', 'big', 'small', 'important', 'necessary', 'possible',
        'clear', 'certain', 'difficult', 'easy', 'strong', 'weak', 'high',
        'low', 'great', 'poor', 'similar', 'different', 'useful', 'simple',
        'complex', 'significant', 'effective', 'efficient', 'relevant',
        'appropriate', 'adequate', 'sufficient', 'critical', 'essential'
    ]
    
    return synonyms, adjectives

# Header
st.title("✍️ Text Transformation Tool")
st.markdown("Transform your text with context-aware synonym replacement and sentence structure variation")

# Sidebar for configuration
with st.sidebar:
    st.header("⚙️ Configuration")
    
    st.subheader("Transformation Settings")
    
    # Synonym settings
    percent_synonyms = st.slider(
        "Synonym Replacement %",
        min_value=0,
        max_value=100,
        value=30,
        help="Percentage of words to replace with synonyms"
    )
    
    # Adjective settings
    percent_adjectives = st.slider(
        "Adjective Emphasis %",
        min_value=0,
        max_value=100,
        value=60,
        help="Percentage of adjectives to emphasize with adverbs"
    )
    
    # Sentence variation settings
    st.subheader("Sentence Structure")
    
    use_sentence_variation = st.checkbox(
        "Enable Sentence Variation",
        value=False,
        help="Apply sentence reordering and voice changes"
    )
    
    if use_sentence_variation:
        percent_reorder = st.slider(
            "Sentence Reorder %",
            min_value=0,
            max_value=100,
            value=40,
            help="Chance to reorder compound sentences"
        )
        
        percent_voice_change = st.slider(
            "Voice Change %",
            min_value=0,
            max_value=100,
            value=20,
            help="Chance to change active/passive voice"
        )
        
        percent_beginning_vary = st.slider(
            "Vary Beginnings %",
            min_value=0,
            max_value=100,
            value=30,
            help="Chance to vary sentence beginnings"
        )
    
    # Additional options
    st.subheader("Advanced Options")
    
    ignore_quotes = st.checkbox(
        "Ignore Quoted Text",
        value=True,
        help="Don't modify text inside quotes"
    )
    
    use_pos_filtering = st.checkbox(
        "Use POS Filtering",
        value=True,
        help="Filter synonyms by part of speech"
    )

# Main content
tab1, tab2, tab3 = st.tabs(["📝 Text Input", "📄 Document Upload", "📊 Custom Dictionary"])

with tab1:
    st.header("Text Input")
    st.markdown("Paste your text below to transform it")
    
    input_text = st.text_area(
        "Input Text",
        height=300,
        placeholder="Enter your text here...",
        key="text_input"
    )
    
    col1, col2 = st.columns([1, 4])
    with col1:
        process_btn = st.button("🔄 Transform Text", key="process_text")
    
    if process_btn and input_text:
        with st.spinner("Transforming text..."):
            # Load default data
            synonyms, adjectives = load_default_data()
            
            # Override with custom if available
            if st.session_state.synonyms:
                synonyms.update(st.session_state.synonyms)
            if st.session_state.adjectives:
                adjectives = st.session_state.adjectives
            
            try:
                if use_sentence_variation:
                    # Use combined transformation
                    processed = combined_transformation(
                        input_text,
                        synonyms=synonyms,
                        adjectives=adjectives,
                        percent_synonyms=percent_synonyms,
                        percent_reorder=percent_reorder,
                        percent_voice_change=percent_voice_change,
                        percent_beginning_vary=percent_beginning_vary,
                        percent_adjectives=percent_adjectives,
                        ignore_quotes=ignore_quotes,
                        use_pos_filtering=use_pos_filtering
                    )
                else:
                    # Use only synonym replacement
                    processed = change_text_contextual(
                        input_text,
                        synonyms=synonyms,
                        adjectives=adjectives,
                        percent_synonyms=percent_synonyms,
                        ignore_quotes=ignore_quotes,
                        percent_adjectives=percent_adjectives,
                        use_pos_filtering=use_pos_filtering
                    )
                
                st.session_state.processed_text = processed
                st.session_state.original_text = input_text
                st.success("✅ Text transformed successfully!")
                
            except Exception as e:
                st.error(f"❌ Error processing text: {str(e)}")
    
    if st.session_state.processed_text:
        st.header("Results")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Original Text")
            st.text_area(
                "Original",
                value=st.session_state.original_text,
                height=300,
                disabled=True,
                key="original_display"
            )
        
        with col2:
            st.subheader("Transformed Text")
            st.text_area(
                "Transformed",
                value=st.session_state.processed_text,
                height=300,
                key="transformed_display"
            )
        
        # Statistics
        st.subheader("📊 Statistics")
        col1, col2, col3, col4 = st.columns(4)
        
        original_words = len(st.session_state.original_text.split())
        transformed_words = len(st.session_state.processed_text.split())
        original_chars = len(st.session_state.original_text)
        transformed_chars = len(st.session_state.processed_text)
        
        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <h4>Original Words</h4>
                <h2>{original_words}</h2>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="metric-card">
                <h4>Transformed Words</h4>
                <h2>{transformed_words}</h2>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown(f"""
            <div class="metric-card">
                <h4>Original Characters</h4>
                <h2>{original_chars}</h2>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            st.markdown(f"""
            <div class="metric-card">
                <h4>Transformed Characters</h4>
                <h2>{transformed_chars}</h2>
            </div>
            """, unsafe_allow_html=True)
        
        # Download button
        st.download_button(
            label="📥 Download Transformed Text",
            data=st.session_state.processed_text,
            file_name="transformed_text.txt",
            mime="text/plain"
        )

with tab2:
    st.header("Document Upload")
    st.markdown("Upload a Word document (.docx) to transform")
    
    uploaded_file = st.file_uploader(
        "Choose a DOCX file",
        type=['docx'],
        help="Upload a Word document to transform"
    )
    
    if uploaded_file:
        st.success(f"✅ Uploaded: {uploaded_file.name}")
        
        # Preview original document
        with st.expander("📄 Preview Original Document"):
            try:
                doc = Document(uploaded_file)
                preview_text = "\n\n".join([para.text for para in doc.paragraphs if para.text.strip()])
                st.text_area("Document Content", preview_text, height=200, disabled=True)
            except Exception as e:
                st.error(f"Error reading document: {str(e)}")
        
        col1, col2 = st.columns([1, 4])
        with col1:
            transform_doc_btn = st.button("🔄 Transform Document", key="transform_doc")
        
        if transform_doc_btn:
            with st.spinner("Transforming document..."):
                try:
                    # Save uploaded file to temp location
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.docx') as tmp_file:
                        tmp_file.write(uploaded_file.getvalue())
                        tmp_path = tmp_file.name
                    
                    # Load default data
                    synonyms, adjectives = load_default_data()
                    
                    # Override with custom if available
                    if st.session_state.synonyms:
                        synonyms.update(st.session_state.synonyms)
                    if st.session_state.adjectives:
                        adjectives = st.session_state.adjectives
                    
                    # Process document
                    output_path = modify_docx(
                        input_path=tmp_path,
                        synonyms=synonyms,
                        adjectives=adjectives,
                        percent_synonyms=percent_synonyms,
                        ignore_quotes=ignore_quotes,
                        percent_adjectives=percent_adjectives,
                        use_pos_filtering=use_pos_filtering
                    )
                    
                    # Read the output file
                    with open(output_path, 'rb') as f:
                        output_data = f.read()
                    
                    st.success("✅ Document transformed successfully!")
                    
                    # Preview transformed document
                    with st.expander("📄 Preview Transformed Document"):
                        try:
                            doc = Document(output_path)
                            preview_text = "\n\n".join([para.text for para in doc.paragraphs if para.text.strip()])
                            st.text_area("Transformed Content", preview_text, height=200, disabled=True)
                        except Exception as e:
                            st.error(f"Error reading transformed document: {str(e)}")
                    
                    # Download button
                    st.download_button(
                        label="📥 Download Transformed Document",
                        data=output_data,
                        file_name=f"transformed_{uploaded_file.name}",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                    )
                    
                    # Cleanup temp files
                    os.unlink(tmp_path)
                    os.unlink(output_path)
                    
                except Exception as e:
                    st.error(f"❌ Error processing document: {str(e)}")
                    import traceback
                    st.code(traceback.format_exc())

with tab3:
    st.header("Custom Dictionary")
    st.markdown("Add your own synonyms and adjectives")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Custom Synonyms")
        st.markdown("Format: `word: synonym1, synonym2, synonym3`")
        
        custom_synonyms_text = st.text_area(
            "Enter custom synonyms (one per line)",
            height=200,
            placeholder="example: happy: joyful, glad, cheerful\nsad: unhappy, sorrowful, melancholy",
            help="Enter one word per line with its synonyms separated by commas"
        )
        
        if st.button("💾 Save Custom Synonyms"):
            try:
                custom_dict = {}
                for line in custom_synonyms_text.split('\n'):
                    if ':' in line:
                        word, synonyms = line.split(':', 1)
                        word = word.strip().lower()
                        synonym_list = [s.strip() for s in synonyms.split(',') if s.strip()]
                        if word and synonym_list:
                            custom_dict[word] = synonym_list
                
                st.session_state.synonyms = custom_dict
                st.success(f"✅ Saved {len(custom_dict)} custom synonym entries!")
                
            except Exception as e:
                st.error(f"❌ Error parsing synonyms: {str(e)}")
    
    with col2:
        st.subheader("Custom Adjectives")
        st.markdown("Enter adjectives to emphasize (one per line)")
        
        custom_adjectives_text = st.text_area(
            "Enter custom adjectives (one per line)",
            height=200,
            placeholder="beautiful\nwonderful\namazing\nterrible",
            help="Enter one adjective per line"
        )
        
        if st.button("💾 Save Custom Adjectives"):
            try:
                adjective_list = [adj.strip().lower() for adj in custom_adjectives_text.split('\n') if adj.strip()]
                st.session_state.adjectives = adjective_list
                st.success(f"✅ Saved {len(adjective_list)} custom adjectives!")
                
            except Exception as e:
                st.error(f"❌ Error parsing adjectives: {str(e)}")
    
    # Display current custom dictionary
    if st.session_state.synonyms or st.session_state.adjectives:
        st.subheader("Current Custom Dictionary")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.session_state.synonyms:
                st.markdown("**Custom Synonyms:**")
                for word, syns in list(st.session_state.synonyms.items())[:10]:
                    st.text(f"• {word}: {', '.join(syns)}")
                if len(st.session_state.synonyms) > 10:
                    st.text(f"... and {len(st.session_state.synonyms) - 10} more")
        
        with col2:
            if st.session_state.adjectives:
                st.markdown("**Custom Adjectives:**")
                for adj in st.session_state.adjectives[:20]:
                    st.text(f"• {adj}")
                if len(st.session_state.adjectives) > 20:
                    st.text(f"... and {len(st.session_state.adjectives) - 20} more")
        
        if st.button("🗑️ Clear Custom Dictionary"):
            st.session_state.synonyms = {}
            st.session_state.adjectives = []
            st.success("✅ Custom dictionary cleared!")
            st.rerun()

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #7f8c8d; padding: 2rem;'>
    <p><strong>Text Transformation Tool</strong></p>
    <p>Powered by NLTK and context-aware NLP processing</p>
</div>
""", unsafe_allow_html=True)