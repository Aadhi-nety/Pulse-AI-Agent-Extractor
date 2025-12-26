import json
import pickle
import hashlib
import logging
from pathlib import Path
from typing import Any, Dict, Optional
from datetime import datetime, timedelta
import os

logger = logging.getLogger(__name__)

class CacheManager:
    """Simple cache manager for storing crawled content and processed results."""
    
    def __init__(self, cache_dir: str = "./cache", expiry_hours: int = 24):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.expiry_hours = expiry_hours
    
    def _get_cache_key(self, url: str) -> str:
        """Generate cache key from URL."""
        url_hash = hashlib.md5(url.encode()).hexdigest()
        return f"cache_{url_hash}.pkl"
    
    def _get_metadata_key(self, url: str) -> str:
        """Generate metadata cache key."""
        url_hash = hashlib.md5(url.encode()).hexdigest()
        return f"meta_{url_hash}.json"
    
    def is_cached(self, url: str) -> bool:
        """Check if URL content is cached and not expired."""
        cache_file = self.cache_dir / self._get_cache_key(url)
        meta_file = self.cache_dir / self._get_metadata_key(url)
        
        if not cache_file.exists() or not meta_file.exists():
            return False
        
        try:
            with open(meta_file, 'r') as f:
                metadata = json.load(f)
            
            cache_time = datetime.fromisoformat(metadata['timestamp'])
            expiry_time = cache_time + timedelta(hours=self.expiry_hours)
            
            return datetime.now() < expiry_time
        except:
            return False
    
    def get_cached_content(self, url: str) -> Optional[Dict]:
        """Retrieve cached content for URL."""
        if not self.is_cached(url):
            return None
        
        cache_file = self.cache_dir / self._get_cache_key(url)
        
        try:
            with open(cache_file, 'rb') as f:
                return pickle.load(f)
        except Exception as e:
            logger.error(f"Error loading cache for {url}: {str(e)}")
            return None
    
    def cache_content(self, url: str, content: Dict) -> bool:
        """Cache content for URL."""
        try:
            # Save content
            cache_file = self.cache_dir / self._get_cache_key(url)
            with open(cache_file, 'wb') as f:
                pickle.dump(content, f)
            
            # Save metadata
            meta_file = self.cache_dir / self._get_metadata_key(url)
            metadata = {
                'url': url,
                'timestamp': datetime.now().isoformat(),
                'size': len(str(content))
            }
            
            with open(meta_file, 'w') as f:
                json.dump(metadata, f)
            
            logger.info(f"Cached content for {url}")
            return True
        except Exception as e:
            logger.error(f"Error caching content for {url}: {str(e)}")
            return False
    
    def clear_cache(self) -> bool:
        """Clear all cached content."""
        try:
            for file in self.cache_dir.glob("*.pkl"):
                file.unlink()
            for file in self.cache_dir.glob("*.json"):
                file.unlink()
            logger.info("Cache cleared successfully")
            return True
        except Exception as e:
            logger.error(f"Error clearing cache: {str(e)}")
            return False
    
    def get_cache_stats(self) -> Dict:
        """Get cache statistics."""
        stats = {
            'total_files': 0,
            'cache_size_kb': 0,
            'expired_files': 0,
            'valid_files': 0
        }
        
        try:
            for cache_file in self.cache_dir.glob("cache_*.pkl"):
                stats['total_files'] += 1
                stats['cache_size_kb'] += cache_file.stat().st_size / 1024
                
                # Check if expired
                url_hash = cache_file.name.replace("cache_", "").replace(".pkl", "")
                meta_file = self.cache_dir / f"meta_{url_hash}.json"
                
                if meta_file.exists():
                    with open(meta_file, 'r') as f:
                        metadata = json.load(f)
                    
                    cache_time = datetime.fromisoformat(metadata['timestamp'])
                    expiry_time = cache_time + timedelta(hours=self.expiry_hours)
                    
                    if datetime.now() < expiry_time:
                        stats['valid_files'] += 1
                    else:
                        stats['expired_files'] += 1
        except Exception as e:
            logger.error(f"Error getting cache stats: {str(e)}")
        
        return stats


class URLValidator:
    """URL validation utilities."""
    
    @staticmethod
    def normalize_url(url: str) -> str:
        """Normalize URL by adding protocol if missing."""
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        return url.rstrip('/')
    
    @staticmethod
    def is_valid_documentation_url(url: str) -> bool:
        """Check if URL is likely a documentation page."""
        url_lower = url.lower()
        
        # Common documentation URL patterns
        doc_patterns = [
            '/help/', '/support/', '/docs/', '/documentation/',
            '/guide/', '/manual/', '/tutorial/', '/faq/',
            'help.', 'support.', 'docs.'
        ]
        
        return any(pattern in url_lower for pattern in doc_patterns)
    
    @staticmethod
    def extract_domain(url: str) -> str:
        """Extract domain from URL."""
        from urllib.parse import urlparse
        parsed = urlparse(url)
        return parsed.netloc


class ContentFormatter:
    """Content formatting utilities."""
    
    @staticmethod
    def format_json_output(data: Any, indent: int = 2) -> str:
        """Format data as JSON string."""
        try:
            return json.dumps(data, indent=indent, ensure_ascii=False)
        except:
            # Fallback for non-serializable data
            return str(data)
    
    @staticmethod
    def truncate_text(text: str, max_length: int = 500, suffix: str = "...") -> str:
        """Truncate text to specified length."""
        if len(text) <= max_length:
            return text
        return text[:max_length - len(suffix)] + suffix
    
    @staticmethod
    def clean_html_text(text: str) -> str:
        """Clean HTML text by removing extra whitespace and special characters."""
        import re
        
        # Replace multiple whitespace with single space
        text = re.sub(r'\s+', ' ', text)
        # Remove control characters
        text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)
        # Trim
        text = text.strip()
        
        return text


class PerformanceTimer:
    """Context manager for timing code execution."""
    
    def __init__(self, name: str = "Operation"):
        self.name = name
        self.start_time = None
        self.end_time = None
    
    def __enter__(self):
        self.start_time = datetime.now()
        logger.info(f"Starting {self.name}...")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = datetime.now()
        elapsed = (self.end_time - self.start_time).total_seconds()
        logger.info(f"Completed {self.name} in {elapsed:.2f} seconds")
    
    def get_elapsed(self) -> float:
        """Get elapsed time in seconds."""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return 0.0


def setup_logging(log_level: str = "INFO", log_file: str = "pulse_extractor.log") -> None:
    """Setup logging configuration."""
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Create handlers
    handlers = []
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(logging.Formatter(log_format))
    handlers.append(console_handler)
    
    # File handler
    try:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(log_level)
        file_handler.setFormatter(logging.Formatter(log_format))
        handlers.append(file_handler)
    except Exception as e:
        print(f"Could not setup file logging: {e}")
    
    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format=log_format,
        handlers=handlers
    )
    
    # Set specific log levels for noisy libraries
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('selenium').setLevel(logging.WARNING)


def load_config(config_file: str = "config.json") -> Dict:
    """Load configuration from JSON file."""
    default_config = {
        "crawler": {
            "max_pages": 50,
            "max_depth": 3,
            "timeout": 10,
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        },
        "processing": {
            "min_content_length": 50,
            "similarity_threshold": 0.7,
            "max_submodules": 10
        },
        "output": {
            "format": "json",
            "pretty_print": True
        }
    }
    
    config_path = Path(config_file)
    
    if config_path.exists():
        try:
            with open(config_path, 'r') as f:
                user_config = json.load(f)
            
            # Merge with defaults
            def merge_dicts(default, user):
                for key, value in user.items():
                    if key in default and isinstance(default[key], dict) and isinstance(value, dict):
                        merge_dicts(default[key], value)
                    else:
                        default[key] = value
                return default
            
            return merge_dicts(default_config.copy(), user_config)
        except Exception as e:
            logger.error(f"Error loading config file: {e}")
            return default_config
    else:
        # Create default config file
        try:
            with open(config_path, 'w') as f:
                json.dump(default_config, f, indent=2)
            logger.info(f"Created default config file: {config_file}")
        except Exception as e:
            logger.error(f"Error creating config file: {e}")
        
        return default_config


def save_results(results: Any, output_file: str = "output.json", format: str = "json") -> bool:
    """Save results to file in specified format."""
    try:
        output_path = Path(output_file)
        output_path.parent.mkdir(exist_ok=True)
        
        if format.lower() == "json":
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
        elif format.lower() == "txt":
            with open(output_path, 'w', encoding='utf-8') as f:
                if isinstance(results, list):
                    for item in results:
                        if isinstance(item, dict):
                            f.write(f"Module: {item.get('module', 'Unknown')}\n")
                            f.write(f"Description: {item.get('Description', '')}\n")
                            f.write("Submodules:\n")
                            for sub_name, sub_desc in item.get('Submodules', {}).items():
                                f.write(f"  - {sub_name}: {sub_desc}\n")
                            f.write("\n" + "="*50 + "\n\n")
        else:
            logger.error(f"Unsupported format: {format}")
            return False
        
        logger.info(f"Results saved to: {output_file}")
        return True
    
    except Exception as e:
        logger.error(f"Error saving results: {e}")
        return False


def validate_urls(urls: list) -> tuple[list, list]:
    """Validate list of URLs and return valid and invalid URLs."""
    import validators
    
    valid_urls = []
    invalid_urls = []
    
    for url in urls:
        url = url.strip()
        if not url:
            continue
        
        # Normalize URL
        url = URLValidator.normalize_url(url)
        
        if validators.url(url):
            valid_urls.append(url)
        else:
            invalid_urls.append(url)
    
    return valid_urls, invalid_urls


def get_system_info() -> Dict:
    """Get system information for debugging."""
    import platform
    import sys
    
    return {
        "python_version": sys.version,
        "platform": platform.platform(),
        "processor": platform.processor(),
        "system": platform.system(),
        "machine": platform.machine(),
        "cwd": os.getcwd(),
        "timestamp": datetime.now().isoformat()
    }