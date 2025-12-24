"""
Memory system for storing and retrieving mistake patterns.
"""

import json
import os
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class MistakeRecord:
    """A single recorded mistake."""
    timestamp: str
    order_type: str
    mistake_type: str  
    description: str
    step_involved: str
    expected_behavior: str
    run_id: int
    
    def to_dict(self):
        return asdict(self)
    
    @classmethod
    def from_dict(cls, d):
        return cls(**d)


@dataclass  
class MistakePattern:
    """A recurring pattern of mistakes."""
    pattern_id: str
    mistake_type: str
    trigger_context: str
    occurrence_count: int
    last_seen: str
    correction_hint: str


class MistakeMemory:    
    def __init__(self, storage_path: str = "mistake_log.json"):
        self.storage_path = storage_path
        self.mistakes: List[MistakeRecord] = []
        self.patterns: Dict[str, MistakePattern] = {}
        self._load()
    
    def _load(self):
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, 'r') as f:
                    data = json.load(f)
                    self.mistakes = [MistakeRecord.from_dict(m) for m in data.get("mistakes", [])]
                    self.patterns = {
                        k: MistakePattern(**v) 
                        for k, v in data.get("patterns", {}).items()
                    }
            except (json.JSONDecodeError, KeyError):
                # Corrupted file, start fresh
                self.mistakes = []
                self.patterns = {}
    
    def _save(self):
        data = {
            "mistakes": [m.to_dict() for m in self.mistakes],
            "patterns": {k: asdict(v) for k, v in self.patterns.items()}
        }
        with open(self.storage_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    def record_mistake(self,
                       order_type: str,
                       mistake_type: str, 
                       description: str,
                       step_involved: str,
                       expected_behavior: str,
                       run_id: int):
        record = MistakeRecord(
            timestamp=datetime.now().isoformat(),
            order_type=order_type,
            mistake_type=mistake_type,
            description=description,
            step_involved=step_involved,
            expected_behavior=expected_behavior,
            run_id=run_id
        )
        self.mistakes.append(record)
        self._update_patterns(record)
        self._save()
        return record
    
    def _update_patterns(self, new_mistake: MistakeRecord):
        pattern_key = f"{new_mistake.mistake_type}_{new_mistake.step_involved}"
        
        if pattern_key in self.patterns:
            self.patterns[pattern_key].occurrence_count += 1
            self.patterns[pattern_key].last_seen = new_mistake.timestamp
        else:
            self.patterns[pattern_key] = MistakePattern(
                pattern_id=pattern_key,
                mistake_type=new_mistake.mistake_type,
                trigger_context=self._infer_context(new_mistake),
                occurrence_count=1,
                last_seen=new_mistake.timestamp,
                correction_hint=new_mistake.expected_behavior
            )
    
    def _infer_context(self, mistake: MistakeRecord) -> str:
        milk_drinks = ["latte", "cappuccino", "flat_white", "mocha"]
        if mistake.order_type in milk_drinks and "milk" in mistake.step_involved:
            return "milk-based drinks"
        elif mistake.step_involved == "warm_espresso_machine":
            return "all espresso drinks"
        else:
            return f"{mistake.order_type} orders"
    
    def get_cautions_for_order(self, order_type: str) -> List[Dict]:
        cautions = []
        relevant_patterns = []
        for pattern in self.patterns.values():
            if self._pattern_applies(pattern, order_type):
                relevant_patterns.append(pattern)
        
        relevant_patterns.sort(key=lambda p: p.occurrence_count, reverse=True)
        
        for pattern in relevant_patterns:
            severity = "HIGH" if pattern.occurrence_count >= 3 else \
                      "MEDIUM" if pattern.occurrence_count >= 2 else "LOW"
            
            cautions.append({
                "severity": severity,
                "mistake_type": pattern.mistake_type,
                "reminder": pattern.correction_hint,
                "occurrences": pattern.occurrence_count,
                "context": pattern.trigger_context
            })
        
        return cautions
    
    def _pattern_applies(self, pattern: MistakePattern, order_type: str) -> bool:
        context = pattern.trigger_context.lower()
        if "all espresso" in context:
            return True
        if order_type.lower() in context:
            return True
        if "milk-based" in context and order_type in ["latte", "cappuccino", "flat_white", "mocha"]:
            return True
        
        return False
    
    def get_mistake_summary(self) -> Dict:
        if not self.mistakes:
            return {"total_mistakes": 0, "patterns": 0}
        
        type_counts = {}
        for m in self.mistakes:
            type_counts[m.mistake_type] = type_counts.get(m.mistake_type, 0) + 1
        
        return {
            "total_mistakes": len(self.mistakes),
            "patterns": len(self.patterns),
            "by_type": type_counts,
            "most_common": max(type_counts.items(), key=lambda x: x[1])[0] if type_counts else None
        }
    
    def clear(self):
        """Clear all memory - useful for fresh demo runs."""
        self.mistakes = []
        self.patterns = {}
        if os.path.exists(self.storage_path):
            os.remove(self.storage_path)
