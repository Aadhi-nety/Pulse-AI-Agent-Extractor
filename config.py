import os
from typing import Dict, List

class Config:
    # Crawler settings
    MAX_PAGES_TO_CRAWL = 50
    MAX_DEPTH = 3
    REQUEST_TIMEOUT = 10
    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    
    # Content processing
    MIN_CONTENT_LENGTH = 50
    MAX_SUBMODULES_PER_MODULE = 10
    SIMILARITY_THRESHOLD = 0.7
    
    # AI/ML settings
    USE_AI_FOR_EXTRACTION = True
    USE_SELENIUM = True  # Add this line
    
    # Cache settings
    CACHE_EXPIRY = 3600  # 1 hour
    CACHE_DIR = "./cache"
    
    # Output settings
    OUTPUT_FORMAT = "json"
    
    @classmethod
    def get_headers(cls) -> Dict[str, str]:
        return {
            'User-Agent': cls.USER_AGENT,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
