import streamlit as st
import json
import pandas as pd
from urllib.parse import urlparse

from crawler import DocumentationCrawler
from processor import ContentProcessor
from extractor import ModuleExtractor
from config import Config

# Initialize session state
if 'crawled_data' not in st.session_state:
    st.session_state.crawled_data = None
if 'modules' not in st.session_state:
    st.session_state.modules = None
if 'processing' not in st.session_state:
    st.session_state.processing = False

# Page configuration
st.set_page_config(
    page_title="Pulse - Module Extraction AI Agent",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS with FIXED text colors
st.markdown("""
    <style>
    .stProgress > div > div > div > div {
        background-color: #1f77b4;
    }
    
    .stButton > button {
        width: 100%;
    }
    
    /* FIXED: Added explicit text colors */
    .module-card {
        background-color: #f0f2f6;
        color: #000000 !important;           /* Explicit black text */
        padding: 20px;
        border-radius: 10px;
        margin-bottom: 20px;
        border-left: 5px solid #1f77b4;
    }
    
    .module-card h3 {
        color: #0b5394 !important;           /* Explicit blue for headings */
        margin-top: 0;
        margin-bottom: 10px;
    }
    
    .module-card p {
        color: #000000 !important;           /* Explicit black for paragraphs */
        margin-bottom: 8px;
    }
    
    .module-card strong {
        color: #000000 !important;           /* Explicit black for strong text */
    }
    
    /* FIXED: Added explicit text colors */
    .submodule-item {
        background-color: white;
        color: #000000 !important;           /* Explicit black text */
        padding: 10px;
        margin: 5px 0;
        border-radius: 5px;
        border-left: 3px solid #ff7f0e;
        border: 1px solid #e0e0e0;
    }
    
    .submodule-item strong {
        color: #0b5394 !important;           /* Explicit blue for strong text */
        font-size: 14px;
    }
    
    .submodule-item small {
        color: #666666 !important;           /* Explicit gray for small text */
        font-size: 12px;
    }
    </style>
""", unsafe_allow_html=True)

# App title and description
st.title("🔍 Pulse - Module Extraction AI Agent")
st.markdown("""
    Extract structured modules and submodules from documentation websites.
    Simply enter one or more help documentation URLs to get started.
""")

# Sidebar
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # URL input
    st.subheader("Documentation URLs")
    url_input = st.text_area(
        "Enter one or more URLs (one per line)",
        height=150,
        placeholder="https://help.instagram.com/\nhttps://support.example.com"
    )
    
    # Crawling settings
    st.subheader("Crawling Settings")
    max_pages = st.slider("Maximum pages to crawl", 10, 200, Config.MAX_PAGES_TO_CRAWL)
    max_depth = st.slider("Maximum crawl depth", 1, 5, Config.MAX_DEPTH)
    
    # Processing settings
    st.subheader("Processing Settings")
    use_ai = st.checkbox("Use AI for extraction", value=Config.USE_AI_FOR_EXTRACTION)
    use_selenium = st.checkbox("Use Selenium (for JS sites)", value=Config.USE_SELENIUM)
    
    # Start button
    start_button = st.button(
        "🚀 Start Extraction",
        type="primary",
        disabled=not url_input
    )

# Main content area
col1, col2 = st.columns([2, 1])

with col1:
    st.header("📊 Results")
    
    if start_button and url_input:
        st.session_state.processing = True
        
        # Parse URLs
        urls = [url.strip() for url in url_input.split('\n') if url.strip()]
        
        with st.status("Processing...", expanded=True) as status:
            all_modules = []
            total_crawled = 0
            
            for i, url in enumerate(urls):
                status.write(f"🔗 Processing URL {i+1}/{len(urls)}: {url}")
                
                # Check if it's a JavaScript-heavy site
                js_sites = ['instagram', 'facebook', 'meta', 'twitter', 'linkedin']
                should_use_selenium = use_selenium or any(site in url.lower() for site in js_sites)
                
                # Create progress bar
                progress_bar = st.progress(0, text=f"Initializing crawler for {url}")
                
                try:
                    # Initialize crawler
                    crawler = DocumentationCrawler(use_selenium=should_use_selenium)
                    
                    # Update Config
                    Config.MAX_PAGES_TO_CRAWL = max_pages
                    Config.MAX_DEPTH = max_depth
                    
                    # Crawl
                    progress_bar.progress(0.2, text=f"Crawling {url}...")
                    crawled_data = crawler.crawl_site(url)
                    total_crawled += len(crawled_data)
                    
                    if not crawled_data:
                        st.warning(f"No content found at {url}")
                        progress_bar.progress(1.0, text=f"No content found at {url}")
                        continue
                    
                    progress_bar.progress(0.5, text=f"Processing {len(crawled_data)} pages...")
                    
                    # Process content
                    processor = ContentProcessor()
                    sections = processor.extract_sections(crawled_data)
                    
                    if not sections:
                        st.warning(f"No sections extracted from {url}")
                        progress_bar.progress(1.0, text=f"No sections extracted")
                        continue
                    
                    grouped_sections = processor.group_similar_sections(sections)
                    
                    # Extract modules
                    progress_bar.progress(0.8, text="Extracting modules...")
                    extractor = ModuleExtractor(use_ai=use_ai)
                    modules = extractor.infer_modules_from_sections(grouped_sections)
                    
                    if modules:
                        all_modules.extend(modules)
                        status.write(f"✅ Extracted {len(modules)} modules from {url}")
                        progress_bar.progress(1.0, text=f"Extracted {len(modules)} modules")
                    else:
                        # Create a fallback module
                        from extractor import Module
                        domain = urlparse(url).netloc
                        fallback_module = Module(
                            name=f"Documentation from {domain}",
                            description=f"Content extracted from {url} help documentation",
                            submodules={"Getting Started": "Basic documentation and guides", 
                                       "Features": "Key features and functionality"},
                            confidence=0.3,
                            sources=[url]
                        )
                        all_modules.append(fallback_module)
                        status.write(f"⚠ Created fallback module for {url}")
                        progress_bar.progress(1.0, text="Created fallback module")
                        
                except Exception as e:
                    st.error(f"Error processing {url}: {str(e)}")
                    progress_bar.progress(1.0, text=f"Error: {str(e)[:50]}...")
                    continue
            
            # Store results
            st.session_state.modules = all_modules
            st.session_state.crawled_data = total_crawled
            
            if all_modules:
                status.update(label=f"Processing complete! Extracted {len(all_modules)} modules from {total_crawled} pages", 
                            state="complete", expanded=False)
            else:
                status.update(label="Processing complete but no modules extracted", 
                            state="error", expanded=False)
        
        st.session_state.processing = False
    
    # Display results
    if st.session_state.modules and not st.session_state.processing:
        st.success(f"✅ Successfully extracted {len(st.session_state.modules)} modules")
        
        # Display modules
        for i, module in enumerate(st.session_state.modules):
            with st.container():
                st.markdown(f"""
                    <div class="module-card">
                        <h3>📦 {module.name}</h3>
                        <p><strong>Description:</strong> {module.description}</p>
                        <p><strong>Confidence:</strong> {module.confidence:.2%}</p>
                        <p><strong>Sources:</strong> {len(module.sources)} pages</p>
                    </div>
                """, unsafe_allow_html=True)
                
                # Display submodules
                if module.submodules:
                    st.subheader("📋 Submodules")
                    for sub_name, sub_desc in module.submodules.items():
                        st.markdown(f"""
                            <div class="submodule-item">
                                <strong>{sub_name}</strong><br>
                                <small>{sub_desc}</small>
                            </div>
                        """, unsafe_allow_html=True)
                
                st.divider()

with col2:
    st.header("📋 Statistics")
    
    if st.session_state.modules:
        # Calculate statistics
        total_modules = len(st.session_state.modules)
        total_submodules = sum(len(m.submodules) for m in st.session_state.modules)
        avg_confidence = sum(m.confidence for m in st.session_state.modules) / total_modules if total_modules > 0 else 0
        
        # Display stats
        st.metric("Total Modules", total_modules)
        st.metric("Total Submodules", total_submodules)
        st.metric("Average Confidence", f"{avg_confidence:.1%}")
        if st.session_state.crawled_data:
            st.metric("Pages Crawled", st.session_state.crawled_data)
        
        # Export options
        st.header("💾 Export")
        
        # JSON export
        if st.button("📥 Export as JSON"):
            output_data = [module.to_dict() for module in st.session_state.modules]
            json_str = json.dumps(output_data, indent=2)
            
            st.download_button(
                label="Download JSON",
                data=json_str,
                file_name="modules_export.json",
                mime="application/json"
            )
        
        # CSV export
        if st.button("📊 Export as CSV"):
            # Flatten data for CSV
            rows = []
            for module in st.session_state.modules:
                for sub_name, sub_desc in module.submodules.items():
                    rows.append({
                        'module': module.name,
                        'module_description': module.description,
                        'submodule': sub_name,
                        'submodule_description': sub_desc,
                        'confidence': module.confidence,
                        'sources': ', '.join(module.sources[:3])
                    })
            
            if rows:
                df = pd.DataFrame(rows)
                csv = df.to_csv(index=False)
                
                st.download_button(
                    label="Download CSV",
                    data=csv,
                    file_name="modules_export.csv",
                    mime="text/csv"
                )
        
        # Preview raw data
        with st.expander("🔍 Preview Raw Data"):
            if st.session_state.modules:
                output_data = [module.to_dict() for module in st.session_state.modules[:2]]
                st.json(output_data)
    else:
        st.info("No modules extracted yet. Enter URLs and click 'Start Extraction'.")

# Footer
st.markdown("---")
st.markdown("""
    <div style='text-align: center; color: #666666;'>
        <p>Pulse Module Extraction AI Agent • Extracting structure from documentation</p>
    </div>
""", unsafe_allow_html=True) 