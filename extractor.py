import json
import re
from typing import List, Dict, Any, Optional
import logging
from dataclasses import dataclass
from enum import Enum
from processor import ContentProcessor

from config import Config
from processor import ContentProcessor

logger = logging.getLogger(__name__)

class ModuleType(Enum):
    MODULE = "module"
    SUBMODULE = "submodule"

@dataclass
class Module:
    name: str
    description: str
    submodules: Dict[str, str]
    confidence: float
    sources: List[str]
    
    def to_dict(self) -> Dict:
        return {
            "module": self.name,
            "Description": self.description,
            "Submodules": self.submodules
        }

class ModuleExtractor:
    def __init__(self, use_ai: bool = Config.USE_AI_FOR_EXTRACTION):
        self.use_ai = use_ai
        self.processor = ContentProcessor()
        
    def infer_modules_from_sections(self, grouped_sections: List[List[Dict]]) -> List[Module]:
        """Infer modules from grouped sections."""
        modules = []
        
        for group_idx, group in enumerate(grouped_sections):
            if not group:
                continue
            
            # Extract module name from group
            module_name = self._extract_module_name(group)
            module_desc = self._generate_module_description(group)
            
            # Extract submodules
            submodules = self._extract_submodules(group)
            
            # Create module object
            module = Module(
                name=module_name,
                description=module_desc,
                submodules=submodules,
                confidence=self._calculate_confidence(group),
                sources=[sec['url'] for sec in group[:3]]
            )
            
            modules.append(module)
        
        return modules
    
    def _extract_module_name(self, sections: List[Dict]) -> str:
        """Extract module name from sections."""
        # Try to find common patterns in titles
        titles = [sec['title'] for sec in sections if sec['title']]
        
        if titles:
            # Find most common words in titles
            all_words = []
            for title in titles:
                words = re.findall(r'\b[A-Z][a-z]+\b', title)
                all_words.extend(words)
            
            # Count word frequency
            from collections import Counter
            word_counts = Counter(all_words)
            
            # Find most common non-generic word
            generic_words = {'Get', 'How', 'To', 'Using', 'Guide', 'Manual', 
                           'Documentation', 'Help', 'Support', 'User'}
            
            for word, count in word_counts.most_common():
                if word not in generic_words and len(word) > 3:
                    return word
        
        # Fallback to first significant word from content
        for section in sections:
            content = section['content'][:200]
            # Look for capitalized phrases that might be module names
            matches = re.findall(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b', content)
            for match in matches:
                if len(match.split()) <= 4 and len(match) > 5:
                    return match
        
        # Final fallback
        return f"Module_{len(sections)}"
    
    def _generate_module_description(self, sections: List[Dict]) -> str:
        """Generate module description from section content."""
        if not sections:
            return "No description available."
        
        # Combine content from all sections
        combined_content = " ".join([sec['content'][:500] for sec in sections[:3]])
        
        # Extract first few sentences as description
        import nltk
        sentences = nltk.sent_tokenize(combined_content)
        
        if sentences:
            # Take first 2-3 sentences
            desc_sentences = sentences[:min(3, len(sentences))]
            description = " ".join(desc_sentences)
            
            # Clean up description
            description = re.sub(r'\s+', ' ', description).strip()
            if len(description) > 200:
                description = description[:197] + "..."
            
            return description
        
        return "Provides functionality related to this module."
    
    def _extract_submodules(self, sections: List[Dict]) -> Dict[str, str]:
        """Extract submodules from sections."""
        submodules = {}
        
        for section in sections:
            # Extract potential submodule names from headings
            headings = section.get('headings', [])
            
            for heading in headings:
                if heading['level'] >= 2:  # h2, h3, h4, etc.
                    submodule_name = heading['text'].strip()
                    
                    # Clean submodule name
                    submodule_name = re.sub(r'^[0-9\.]+', '', submodule_name).strip()
                    
                    if (len(submodule_name) > 3 and 
                        len(submodule_name) < 100 and
                        submodule_name.lower() not in ['table of contents', 'references', 'see also']):
                        
                        # Generate submodule description
                        description = self._generate_submodule_description(
                            submodule_name, 
                            section['content']
                        )
                        
                        if description and len(description) > 10:
                            submodules[submodule_name] = description
            
            # Limit number of submodules
            if len(submodules) >= Config.MAX_SUBMODULES_PER_MODULE:
                break
        
        return submodules
    
    def _generate_submodule_description(self, submodule_name: str, content: str) -> str:
        """Generate description for a submodule."""
        # Find sentences related to submodule name
        import nltk
        
        sentences = nltk.sent_tokenize(content)
        relevant_sentences = []
        
        # Look for sentences containing words from submodule name
        name_words = set(submodule_name.lower().split())
        
        for sentence in sentences:
            sentence_lower = sentence.lower()
            # Check if sentence contains any word from submodule name
            if any(word in sentence_lower for word in name_words if len(word) > 3):
                relevant_sentences.append(sentence)
                if len(relevant_sentences) >= 2:
                    break
        
        if relevant_sentences:
            description = " ".join(relevant_sentences)
            description = re.sub(r'\s+', ' ', description).strip()
            if len(description) > 150:
                description = description[:147] + "..."
            return description
        
        # Fallback description
        return f"Functionality related to {submodule_name}."
    
    def _calculate_confidence(self, sections: List[Dict]) -> float:
        """Calculate confidence score for module extraction."""
        if not sections:
            return 0.0
        
        # Factors affecting confidence
        factors = []
        
        # 1. Number of sections
        section_count = len(sections)
        factors.append(min(section_count / 5.0, 1.0))
        
        # 2. Content length
        total_content = sum(len(sec.get('content', '')) for sec in sections)
        factors.append(min(total_content / 5000.0, 1.0))
        
        # 3. Has headings
        has_headings = any(sec.get('headings') for sec in sections)
        factors.append(1.0 if has_headings else 0.5)
        
        # 4. Title quality
        has_good_titles = any(
            sec.get('title') and len(sec['title']) > 10 
            for sec in sections
        )
        factors.append(1.0 if has_good_titles else 0.5)
        
        # Average confidence
        return sum(factors) / len(factors)
    
    def format_output(self, modules: List[Module]) -> List[Dict]:
        """Format modules into required output format."""
        output = []
        
        # Sort modules by confidence (descending)
        modules.sort(key=lambda x: x.confidence, reverse=True)
        
        for module in modules:
            output.append(module.to_dict())
        
        return output
