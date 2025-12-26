# Pulse-AI-Agent-Extractor

Pulse-AI-Agent-Extractor is a Python-based tool for crawling, extracting, processing, and visualizing data using AI agents. It’s designed to help automate structured data extraction and analysis workflows from web sources or custom inputs, making it easier to build intelligent pipelines with modular components.

## 🚀 Features

- Web Crawler – Crawl target sources (websites/APIs) and collect raw data.
- Extraction Module – Extract meaningful content using customizable rules.
- Processor Pipeline – Process extracted items for cleaning, normalization, and transformation.
- AI Integration Capability – Connect output with AI agents or models for augmentation.
- Visualization Tools – Generate visual summaries of extracted data.
- Test Suite – Basic tests to ensure extractor correctness.

## 🏗️ Technical Architecture
`````
Input URL
   ↓
URL Crawler
   ↓
HTML Fetcher
   ↓
Content Parser
   ↓
Cleaner & Normalizer
   ↓
Structured Output (JSON / TXT)
`````
## Key Components

- Crawler: Discovers and traverses internal documentation links
- Parser: Extracts meaningful text using HTML structure
- Cleaner: Removes irrelevant content (menus, scripts, boilerplate)
- Extractor: Organizes content into sections & metadata

## 🧠 Approach & Design Rationale
### Why this approach?
- Recursive crawling ensures full coverage of documentation
- Structure-aware parsing captures logical sections instead of raw text
- Lightweight NLP techniques avoid overfitting to a single website
- Fail-safe handling for sparse or malformed pages

### Assumptions
- Documentation pages are HTML-based
- Internal links follow consistent base domains
- JavaScript-heavy pages are minimal (static rendering preferred)

## ⚠️ Edge Case Handling
- Scenario	Handling Strategy
- Deep nesting	Recursive depth-limited crawling
- Sparse content pages	Skipped or marked with low-confidence
- Duplicate pages	URL normalization & visited checks
- Broken links	Graceful failure with logging
- Large docs	Chunked extraction
  
## 🛠️ Setup Instruction
#### 1️⃣ Clone the Repository
````
git clone https://github.com/Aadhi-nety/Pulse-AI-Agent-Extractor.git
cd Pulse-AI-Agent-Extractor
````

#### 2️⃣ Create Virtual Environment
`````
python -m venv venv
source venv/bin/activate # Windows: venv\Scripts\activate
`````
#### 3️⃣ Install Dependencies
````
pip install -r requirements.txt
````
#### ▶️ Usage
````
Run the extractor with a documentation URL:
python main.py --url https://support.neo.space/hc/en-us
````
## Output
- Extracted content saved in /output/
- Structured JSON/Text per documentation page

## 🧪 Testing & Sample Runs
- The code was tested on the following B2B documentation sites:
- URL	Result
- https://support.neo.space/hc/en-us   ✅ Successfully extracted help articles
- https://wordpress.org/documentation/ ✅ Handled deep nesting
- https://help.zluri.com/              ✅ Parsed structured guides
- https://www.chargebee.com/docs/2.0/  ✅ Managed sparse & nested content

## 📋 Sample Outputs

### JSON Output Format

The tool generates structured JSON output in multiple formats:

#### 1. Module Extraction Output
```json
[
  {
    "module": "Application Discovery",
    "Description": "Automatically discover all SaaS applications used across your organization with network scanning and user surveys.",
    "Submodules": {
      "Network Scanning": "Scan your network and cloud services to automatically detect SaaS applications in use",
      "User Surveys": "Send surveys to employees to discover shadow IT and unmanaged applications",
      "Browser Extensions": "Install browser extensions to track application usage in real-time"
    }
  },
  {
    "module": "Spend Management",
    "Description": "Track and optimize SaaS spending across all departments. Identify unused licenses, optimize contracts, and reduce redundant applications.",
    "Submodules": {
      "License Optimization": "Identify unused or underutilized licenses to reduce costs",
      "Contract Management": "Track contract renewals and negotiate better terms",
      "Spend Analytics": "Analyze spending patterns and identify cost-saving opportunities"
    }
  }
]
```

## 🎥 Video Walkthrough

### 📽️ Approach Explanation (≤ 5 mins)
👉 Link to Loom / Google Drive video here

## 🚧 Known Limitations
- JavaScript-rendered pages are not fully supported
- Rate-limited websites may require throttling
- Highly unstructured HTML may reduce extraction quality

## 🔮 Future Improvements
- Headless browser support (Playwright/Selenium)
- Embedding generation for RAG pipelines
- Incremental crawling & caching
- Confidence scoring for extracted content
