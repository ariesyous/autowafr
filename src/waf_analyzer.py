"""
Well-Architected Framework Analyzer

Core analysis engine that:
1. Maps transcript content to WAF pillars and questions
2. Analyzes coverage gaps
3. Generates answers with justifications
4. Produces confidence scores and supporting evidence
"""

import json
import re
from dataclasses import dataclass, field, asdict
from typing import Optional
from pathlib import Path
from enum import Enum


class AnswerValue(Enum):
    NONE = "none"
    SOME = "some"
    MOST = "most"
    ALL = "all"
    NOT_APPLICABLE = "not_applicable"
    INSUFFICIENT_INFO = "insufficient_info"


class RiskLevel(Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NOT_APPLICABLE = "not_applicable"
    UNKNOWN = "unknown"


@dataclass
class Evidence:
    """Supporting evidence from transcript"""
    quote: str
    speaker: Optional[str] = None
    relevance: str = ""  # Why this quote is relevant


@dataclass
class QuestionAnswer:
    """Answer to a single WAF question"""
    question_id: str
    question_text: str
    pillar: str
    answer: AnswerValue
    risk_level: RiskLevel
    confidence: float  # 0.0 to 1.0
    justification: str
    notes: str  # For WAT notes field
    best_practices_met: list[str] = field(default_factory=list)
    best_practices_gaps: list[str] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)
    
    def to_dict(self):
        result = asdict(self)
        result['answer'] = self.answer.value
        result['risk_level'] = self.risk_level.value
        result['evidence'] = [asdict(e) for e in self.evidence]
        return result


@dataclass 
class PillarAnalysis:
    """Analysis results for a single pillar"""
    pillar_id: str
    pillar_name: str
    pillar_code: str
    coverage_score: float  # 0.0 to 1.0 - how much info we have
    questions_answered: int
    questions_total: int
    questions_insufficient: int
    questions_not_applicable: int
    high_risk_count: int
    medium_risk_count: int
    answers: list[QuestionAnswer] = field(default_factory=list)
    coverage_gaps: list[str] = field(default_factory=list)  # Topics we need more info on
    
    def to_dict(self):
        result = asdict(self)
        result['answers'] = [a.to_dict() for a in self.answers]
        return result


@dataclass
class CoverageReport:
    """Overall coverage analysis before proceeding"""
    has_sufficient_coverage: bool
    overall_coverage_score: float
    pillars_with_coverage: list[str]
    pillars_without_coverage: list[str]
    missing_topics: list[str]
    recommendation: str  # Proceed, partial review, or stop
    
    def to_dict(self):
        return asdict(self)


@dataclass
class AnalysisResult:
    """Complete analysis result"""
    workload_name: str
    coverage_report: CoverageReport
    pillar_analyses: list[PillarAnalysis]
    total_questions: int
    questions_answered: int
    high_risk_items: list[QuestionAnswer]
    medium_risk_items: list[QuestionAnswer]
    executive_summary: str
    
    def to_dict(self):
        return {
            "workload_name": self.workload_name,
            "coverage_report": self.coverage_report.to_dict(),
            "pillar_analyses": [p.to_dict() for p in self.pillar_analyses],
            "total_questions": self.total_questions,
            "questions_answered": self.questions_answered,
            "high_risk_items": [h.to_dict() for h in self.high_risk_items],
            "medium_risk_items": [m.to_dict() for m in self.medium_risk_items],
            "executive_summary": self.executive_summary
        }


class WAFAnalyzer:
    """
    Analyzes transcript content against the Well-Architected Framework
    
    This class handles the mapping and coverage analysis.
    The actual LLM inference is handled separately.
    """
    
    def __init__(self, question_bank_path: str = None):
        if question_bank_path is None:
            question_bank_path = Path(__file__).parent.parent / "data" / "waf_question_bank.json"
        
        with open(question_bank_path, 'r') as f:
            self.question_bank = json.load(f)
        
        self.pillars = {p['id']: p for p in self.question_bank['pillars']}
        
        # Build keyword index for quick matching
        self._build_keyword_index()
    
    def _build_keyword_index(self):
        """Build an index of keywords to questions for quick matching"""
        self.keyword_index = {}
        
        for pillar in self.question_bank['pillars']:
            for question in pillar['questions']:
                for keyword in question.get('keywords', []):
                    keyword_lower = keyword.lower()
                    if keyword_lower not in self.keyword_index:
                        self.keyword_index[keyword_lower] = []
                    self.keyword_index[keyword_lower].append({
                        'pillar_id': pillar['id'],
                        'pillar_name': pillar['name'],
                        'question_id': question['id'],
                        'question': question['question']
                    })
    
    def analyze_coverage(self, transcript_text: str) -> CoverageReport:
        """
        Analyze transcript to determine coverage before full analysis
        
        Returns a report on what pillars have sufficient information
        """
        transcript_lower = transcript_text.lower()
        
        # Track keyword matches per pillar
        pillar_matches = {p['id']: set() for p in self.question_bank['pillars']}
        pillar_keyword_counts = {p['id']: 0 for p in self.question_bank['pillars']}
        
        # Check each keyword
        for keyword, questions in self.keyword_index.items():
            # Use word boundary matching for better accuracy
            pattern = r'\b' + re.escape(keyword) + r'\b'
            matches = re.findall(pattern, transcript_lower)
            
            if matches:
                for q in questions:
                    pillar_matches[q['pillar_id']].add(q['question_id'])
                    pillar_keyword_counts[q['pillar_id']] += len(matches)
        
        # Determine coverage per pillar
        pillars_with_coverage = []
        pillars_without_coverage = []
        missing_topics = []
        
        for pillar in self.question_bank['pillars']:
            pillar_id = pillar['id']
            total_questions = len(pillar['questions'])
            matched_questions = len(pillar_matches[pillar_id])
            coverage_ratio = matched_questions / total_questions if total_questions > 0 else 0
            
            # Consider a pillar "covered" if we have matches for at least 30% of questions
            # and have a decent number of keyword mentions
            if coverage_ratio >= 0.3 and pillar_keyword_counts[pillar_id] >= 5:
                pillars_with_coverage.append(pillar['name'])
            else:
                pillars_without_coverage.append(pillar['name'])
                # Identify what topics are missing
                for q in pillar['questions']:
                    if q['id'] not in pillar_matches[pillar_id]:
                        missing_topics.append(f"{pillar['code']}: {q['question'][:50]}...")
        
        # Calculate overall coverage
        total_pillars = len(self.question_bank['pillars'])
        covered_pillars = len(pillars_with_coverage)
        overall_coverage = covered_pillars / total_pillars
        
        # Determine recommendation
        if overall_coverage >= 0.5:
            recommendation = "PROCEED - Sufficient coverage for meaningful review"
            has_sufficient = True
        elif overall_coverage >= 0.3:
            recommendation = "PARTIAL - Can proceed with covered pillars only"
            has_sufficient = True
        else:
            recommendation = "INSUFFICIENT - Need more information to proceed"
            has_sufficient = False
        
        return CoverageReport(
            has_sufficient_coverage=has_sufficient,
            overall_coverage_score=overall_coverage,
            pillars_with_coverage=pillars_with_coverage,
            pillars_without_coverage=pillars_without_coverage,
            missing_topics=missing_topics[:20],  # Limit to top 20
            recommendation=recommendation
        )
    
    def extract_relevant_content(self, transcript_text: str, question: dict) -> list[str]:
        """
        Extract content from transcript that's relevant to a specific question
        
        Returns list of relevant excerpts
        """
        relevant_excerpts = []
        keywords = question.get('keywords', [])
        
        # Split transcript into paragraphs/segments
        segments = re.split(r'\n\n+', transcript_text)
        
        for segment in segments:
            segment_lower = segment.lower()
            
            # Check if segment contains any relevant keywords
            keyword_matches = 0
            for keyword in keywords:
                if keyword.lower() in segment_lower:
                    keyword_matches += 1
            
            # Also check best practices
            for bp in question.get('best_practices', []):
                bp_words = bp.lower().split()
                # Check if multiple words from best practice appear
                matches = sum(1 for w in bp_words if w in segment_lower)
                if matches >= len(bp_words) * 0.5:
                    keyword_matches += 1
            
            if keyword_matches >= 1:
                # Clean up the segment
                cleaned = segment.strip()
                if len(cleaned) > 50:  # Minimum length to be useful
                    relevant_excerpts.append(cleaned)
        
        return relevant_excerpts[:5]  # Limit to top 5 excerpts
    
    def get_analysis_prompt(self, question: dict, pillar: dict, relevant_content: list[str]) -> str:
        """
        Generate a prompt for LLM analysis of a single question
        
        This will be used by the LLM integration module
        """
        content_str = "\n---\n".join(relevant_content) if relevant_content else "No directly relevant content found."
        
        prompt = f"""Analyze the following transcript excerpts against a Well-Architected Framework question.

## Pillar: {pillar['name']}

## Question: {question['question']}

## Best Practices to evaluate:
{chr(10).join(f"- {bp}" for bp in question.get('best_practices', []))}

## Relevant transcript excerpts:
{content_str}

## Instructions:
Based on the transcript content, provide:

1. **Answer**: One of: "all", "most", "some", "none", "not_applicable", "insufficient_info"
   - "all" = All best practices appear to be followed
   - "most" = Most best practices are followed with minor gaps
   - "some" = Some practices followed but significant gaps
   - "none" = No evidence of following these practices
   - "not_applicable" = Question doesn't apply to this workload
   - "insufficient_info" = Cannot determine from transcript

2. **Risk Level**: "high", "medium", "low", or "not_applicable"

3. **Confidence**: 0.0 to 1.0 (how confident based on available information)

4. **Justification**: 2-3 sentences explaining the answer based on evidence

5. **Notes**: Brief note suitable for the Well-Architected Tool (1-2 sentences)

6. **Best Practices Met**: List which best practices have evidence of being followed

7. **Best Practices Gaps**: List which best practices appear to have gaps

8. **Key Evidence**: Quote 1-2 specific relevant statements from the transcript

Respond in JSON format:
{{
  "answer": "...",
  "risk_level": "...",
  "confidence": 0.X,
  "justification": "...",
  "notes": "...",
  "best_practices_met": ["...", "..."],
  "best_practices_gaps": ["...", "..."],
  "evidence": [
    {{"quote": "...", "relevance": "..."}}
  ]
}}
"""
        return prompt
    
    def get_questions_for_pillar(self, pillar_id: str) -> list[dict]:
        """Get all questions for a specific pillar"""
        if pillar_id not in self.pillars:
            raise ValueError(f"Unknown pillar: {pillar_id}")
        return self.pillars[pillar_id]['questions']
    
    def get_all_pillars(self) -> list[dict]:
        """Get all pillar metadata"""
        return [
            {
                'id': p['id'],
                'name': p['name'],
                'code': p['code'],
                'description': p['description'],
                'question_count': len(p['questions'])
            }
            for p in self.question_bank['pillars']
        ]
    
    def create_answer_from_llm_response(
        self, 
        question: dict, 
        pillar: dict, 
        llm_response: dict
    ) -> QuestionAnswer:
        """Convert LLM response into a QuestionAnswer object"""
        
        # Parse answer value
        answer_str = llm_response.get('answer', 'insufficient_info').lower()
        try:
            answer = AnswerValue(answer_str)
        except ValueError:
            answer = AnswerValue.INSUFFICIENT_INFO
        
        # Parse risk level
        risk_str = llm_response.get('risk_level', 'unknown').lower()
        try:
            risk = RiskLevel(risk_str)
        except ValueError:
            risk = RiskLevel.UNKNOWN
        
        # Parse evidence
        evidence = []
        for e in llm_response.get('evidence', []):
            evidence.append(Evidence(
                quote=e.get('quote', ''),
                relevance=e.get('relevance', '')
            ))
        
        return QuestionAnswer(
            question_id=question['id'],
            question_text=question['question'],
            pillar=pillar['name'],
            answer=answer,
            risk_level=risk,
            confidence=float(llm_response.get('confidence', 0.5)),
            justification=llm_response.get('justification', ''),
            notes=llm_response.get('notes', ''),
            best_practices_met=llm_response.get('best_practices_met', []),
            best_practices_gaps=llm_response.get('best_practices_gaps', []),
            evidence=evidence
        )


def main():
    """Test the analyzer with sample data"""
    analyzer = WAFAnalyzer()
    
    # Print pillar summary
    print("\nWell-Architected Framework Question Bank Loaded")
    print("=" * 60)
    for pillar in analyzer.get_all_pillars():
        print(f"{pillar['code']}: {pillar['name']} ({pillar['question_count']} questions)")
    
    total = sum(p['question_count'] for p in analyzer.get_all_pillars())
    print(f"\nTotal questions: {total}")
    print("=" * 60)


if __name__ == '__main__':
    main()
