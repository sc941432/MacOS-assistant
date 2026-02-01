"""Evidence compression and normalization for MacDoctor"""

import re
from collections import Counter, defaultdict
from typing import Any, Dict, List, Tuple


class EvidenceCompressor:
    """Compresses and normalizes evidence for LLM consumption"""
    
    def __init__(self, max_lines: int = 350, max_pattern_samples: int = 3):
        self.max_lines = max_lines
        self.max_pattern_samples = max_pattern_samples
    
    def compress(
        self, raw_logs: str, status_snapshots: Dict[str, str]
    ) -> Dict[str, Any]:
        """
        Compress evidence into LLM-friendly format.
        Returns dict with patterns, sample_lines, and status_snapshots.
        """
        lines = [line.strip() for line in raw_logs.split('\n') if line.strip()]
        
        # Normalize and group patterns
        normalized = [self._normalize_line(line) for line in lines]
        pattern_counts = Counter(normalized)
        
        # Group original lines by normalized pattern
        pattern_to_samples: Dict[str, List[str]] = defaultdict(list)
        for orig, norm in zip(lines, normalized):
            if len(pattern_to_samples[norm]) < self.max_pattern_samples:
                pattern_to_samples[norm].append(orig)
        
        # Build pattern summary
        patterns = []
        for pattern, count in pattern_counts.most_common():
            patterns.append({
                "canonical": pattern,
                "count": count,
                "samples": pattern_to_samples[pattern][:self.max_pattern_samples]
            })
        
        # Get representative lines (tail of unique patterns)
        sample_lines = []
        seen_patterns = set()
        for line in reversed(lines):
            norm = self._normalize_line(line)
            if norm not in seen_patterns:
                sample_lines.append(line)
                seen_patterns.add(norm)
                if len(sample_lines) >= self.max_lines:
                    break
        
        sample_lines.reverse()
        
        return {
            "patterns": patterns[:50],  # Top 50 patterns
            "sample_lines": sample_lines[:self.max_lines],
            "status_snapshots": status_snapshots,
            "total_lines": len(lines),
            "unique_patterns": len(pattern_counts)
        }
    
    def _normalize_line(self, line: str) -> str:
        """Normalize a log line by replacing high-entropy fields"""
        # Replace PIDs
        line = re.sub(r'\b\d{4,6}\b', '<PID>', line)
        
        # Replace MAC addresses
        line = re.sub(
            r'([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})',
            '<MAC>',
            line
        )
        
        # Replace IP addresses
        line = re.sub(
            r'\b(?:\d{1,3}\.){3}\d{1,3}\b',
            '<IP>',
            line
        )
        
        # Replace UUIDs
        line = re.sub(
            r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',
            '<UUID>',
            line,
            flags=re.IGNORECASE
        )
        
        # Replace timestamps in message bodies (keep log timestamps)
        # This is a simple heuristic - timestamps at start of line are kept
        line = re.sub(
            r'\b\d{4}-\d{2}-\d{2}[\sT]\d{2}:\d{2}:\d{2}',
            '<TIMESTAMP>',
            line
        )
        
        # Replace file paths (optional, can be too aggressive)
        # line = re.sub(r'/[^\s]+', '<PATH>', line)
        
        return line.strip()

