import re
import json
from typing import List, Dict, Set, Tuple
from collections import defaultdict
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

from config import Config

class ContentProcessor:
    def __init__(self):
        self.stop_words = set(stopwords.words('english'))
        self.vectorizer = TfidfVectorizer(stop_words='english', max_features=1000)
    
    def clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s.,!?;:-]', ' ', text)
        return text.strip()
    
    def extract_sections(self, content_data: Dict[str, Dict]) -> List[Dict]:
        """Extract logical sections from crawled content."""
        all_sections = []
        
        for url, data in content_data.items():
            title = data.get("title", "")
            content = data.get("content", "")
            headings = data.get("headings", [])
            
            if not content or len(content) < Config.MIN_CONTENT_LENGTH:
                continue
            
            # Create section from page
            section = {
                "id": len(all_sections),
                "title": title,
                "content": content,
                "url": url,
                "headings": headings,
                "tokens": word_tokenize(content.lower()),
                "sentences": sent_tokenize(content)
            }
            all_sections.append(section)
        
        return all_sections
    
    def group_similar_sections(self, sections: List[Dict]) -> List[List[Dict]]:
        """Group similar sections together using TF-IDF and cosine similarity."""
        if not sections:
            return []
        
        # Prepare text for vectorization
        texts = [f"{sec['title']} {sec['content'][:500]}" for sec in sections]
        
        # Calculate similarity matrix
        try:
            tfidf_matrix = self.vectorizer.fit_transform(texts)
            similarity_matrix = cosine_similarity(tfidf_matrix)
            
            # Group sections with similarity above threshold
            groups = []
            used_indices = set()
            
            for i in range(len(sections)):
                if i in used_indices:
                    continue
                
                # Find similar sections
                similar_indices = [i]
                for j in range(i + 1, len(sections)):
                    if (j not in used_indices and 
                        similarity_matrix[i][j] > Config.SIMILARITY_THRESHOLD):
                        similar_indices.append(j)
                
                # Add to groups
                group = [sections[idx] for idx in similar_indices]
                groups.append(group)
                used_indices.update(similar_indices)
            
            return groups
        except:
            # Fallback: group by title similarity
            groups = []
            for section in sections:
                added = False
                for group in groups:
                    # Simple title-based grouping
                    title1 = group[0]['title'].lower()
                    title2 = section['title'].lower()
                    common_words = set(title1.split()) & set(title2.split())
                    if len(common_words) > 1:
                        group.append(section)
                        added = True
                        break
                if not added:
                    groups.append([section])
            
            return groups
    
    def extract_key_concepts(self, sections: List[Dict], top_n: int = 10) -> List[str]:
        """Extract key concepts from grouped sections."""
        all_text = " ".join([sec['content'] for group in sections for sec in group])
        
        # Simple keyword extraction (can be enhanced)
        words = word_tokenize(all_text.lower())
        words = [w for w in words if w.isalpha() and w not in self.stop_words]
        
        # Frequency-based extraction
        freq_dist = nltk.FreqDist(words)
        return [word for word, _ in freq_dist.most_common(top_n)]
