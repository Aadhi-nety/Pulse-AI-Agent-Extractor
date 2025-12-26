import requests
import logging
from typing import Set, Dict, List, Optional
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import validators
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DocumentationCrawler:
    def __init__(self, use_selenium=False):
        self.visited_urls: Set[str] = set()
        self.content_store: Dict[str, Dict] = {}
        self.session = requests.Session()
        self.session.headers.update(Config.get_headers())
        self.use_selenium = use_selenium
        self.driver = None
        
        if use_selenium:
            self._setup_selenium()
    
    def _setup_selenium(self):
        """Setup Selenium WebDriver."""
        try:
            chrome_options = Options()
            chrome_options.add_argument('--headless')  # Run in background
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument(f'user-agent={Config.USER_AGENT}')
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.set_page_load_timeout(30)
            logger.info("Selenium WebDriver initialized")
        except Exception as e:
            logger.error(f"Failed to setup Selenium: {e}")
            self.use_selenium = False
    
    def is_valid_url(self, url: str, base_domain: str) -> bool:
        """Validate URL and check if it belongs to same domain."""
        if not validators.url(url):
            return False
        
        try:
            parsed_url = urlparse(url)
            parsed_base = urlparse(base_domain)
            
            # Check if same domain or subdomain
            if parsed_url.netloc != parsed_base.netloc and not parsed_url.netloc.endswith('.' + parsed_base.netloc):
                return False
            
            # Check for common non-documentation paths
            exclude_paths = ['/login', '/signup', '/logout', '/api/', '/wp-admin/', '/wp-content/', '/cdn-cgi/']
            if any(exclude in parsed_url.path.lower() for exclude in exclude_paths):
                return False
            
            # Check for file extensions we don't want
            exclude_ext = ['.pdf', '.jpg', '.png', '.gif', '.zip', '.exe', '.mp4', '.mp3']
            if any(parsed_url.path.lower().endswith(ext) for ext in exclude_ext):
                return False
            
            return True
        except:
            return False
    
    def extract_content(self, soup: BeautifulSoup) -> Dict:
        """Extract meaningful content from HTML."""
        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe']):
            element.decompose()
        
        # Try to find main content
        main_content = None
        selectors = ['main', 'article', '[role="main"]', '.main-content', '.content', '#content', '.documentation']
        
        for selector in selectors:
            main_content = soup.select_one(selector)
            if main_content:
                break
        
        if not main_content:
            main_content = soup.body
        
        if not main_content:
            return {"title": "", "content": "", "hierarchy": []}
        
        # Extract title
        title = ""
        title_tag = soup.find('h1') or soup.title
        if title_tag:
            title = title_tag.get_text(strip=True)
        
        # Extract headings hierarchy
        headings = []
        for h in main_content.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
            level = int(h.name[1]) if h.name.startswith('h') else 1
            text = h.get_text(strip=True)
            if text and len(text) > 3:
                headings.append({"level": level, "text": text})
        
        # Extract main text content
        paragraphs = []
        for p in main_content.find_all(['p', 'li', 'td', 'div']):
            text = p.get_text(strip=True)
            if len(text) > Config.MIN_CONTENT_LENGTH:
                paragraphs.append(text)
        
        content_text = " ".join(paragraphs)
        
        return {
            "title": title,
            "content": content_text,
            "headings": headings,
            "url": "",
            "links": []
        }
    
    def fetch_with_selenium(self, url: str) -> Optional[str]:
        """Fetch page content using Selenium for JavaScript sites."""
        if not self.driver:
            return None
        
        try:
            logger.info(f"Fetching with Selenium: {url}")
            self.driver.get(url)
            
            # Wait for content to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Get page source after JavaScript execution
            page_source = self.driver.page_source
            return page_source
        except Exception as e:
            logger.error(f"Selenium error fetching {url}: {e}")
            return None
    
    def fetch_with_requests(self, url: str) -> Optional[str]:
        """Fetch page content using requests."""
        try:
            response = self.session.get(url, timeout=Config.REQUEST_TIMEOUT)
            response.raise_for_status()
            return response.text
        except Exception as e:
            logger.error(f"Requests error fetching {url}: {e}")
            return None
    
    def crawl_page(self, url: str, depth: int = 0, max_depth: int = Config.MAX_DEPTH) -> Optional[Dict]:
        """Crawl a single page."""
        if depth > max_depth:
            return None
        
        if url in self.visited_urls:
            return None
        
        self.visited_urls.add(url)
        
        try:
            # Choose fetch method
            if self.use_selenium and ('instagram' in url or 'facebook' in url):
                html_content = self.fetch_with_selenium(url)
            else:
                html_content = self.fetch_with_requests(url)
            
            if not html_content:
                return None
            
            soup = BeautifulSoup(html_content, 'lxml')
            page_data = self.extract_content(soup)
            page_data["url"] = url
            
            # Extract links for further crawling
            if depth < max_depth:
                links = []
                for link in soup.find_all('a', href=True):
                    absolute_url = urljoin(url, link['href'])
                    if self.is_valid_url(absolute_url, url):
                        links.append(absolute_url)
                page_data["links"] = links
            
            self.content_store[url] = page_data
            logger.info(f"Crawled: {url} (Depth: {depth}, Content length: {len(page_data['content'])})")
            
            return page_data
            
        except Exception as e:
            logger.error(f"Error crawling {url}: {str(e)}")
            return None
    
    def crawl_site(self, start_url: str) -> Dict[str, Dict]:
        """Crawl entire site starting from given URL."""
        self.visited_urls.clear()
        self.content_store.clear()
        
        to_crawl = [(start_url, 0)]
        pages_crawled = 0
        
        while to_crawl and pages_crawled < Config.MAX_PAGES_TO_CRAWL:
            current_url, depth = to_crawl.pop(0)
            
            result = self.crawl_page(current_url, depth)
            if result:
                pages_crawled += 1
                
                # Add new links to crawl queue
                if depth < Config.MAX_DEPTH:
                    for link in result.get("links", []):
                        if (link not in self.visited_urls and 
                            link not in [u for u, _ in to_crawl]):
                            to_crawled_url = urlparse(link)
                            base_url = urlparse(start_url)
                            if to_crawled_url.netloc == base_url.netloc:
                                to_crawl.append((link, depth + 1))
            
            # Small delay to be polite
            time.sleep(1)
        
        if self.driver:
            self.driver.quit()
        
        logger.info(f"Crawling complete. Pages crawled: {pages_crawled}")
        return self.content_store
