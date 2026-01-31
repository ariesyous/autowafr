"""
SQLAlchemy ORM models for autowafr

Maps database tables to Python classes with conversion methods
for the existing dataclasses in waf_analyzer.py and transcript_processor.py
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Text, Float, Boolean,
    DateTime, ForeignKey, ARRAY
)
from sqlalchemy.orm import relationship, declarative_base

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from waf_analyzer import (
    AnalysisResult as AnalysisResultDC,
    CoverageReport as CoverageReportDC,
    PillarAnalysis as PillarAnalysisDC,
    QuestionAnswer as QuestionAnswerDC,
    Evidence as EvidenceDC,
    AnswerValue,
    RiskLevel,
)
from transcript_processor import (
    ProcessedTranscript,
    TranscriptSegment as TranscriptSegmentDC,
)

Base = declarative_base()


class User(Base):
    """User account model"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255))
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    # Relationships
    transcripts = relationship("Transcript", back_populates="user", cascade="all, delete-orphan")
    analysis_results = relationship("AnalysisResult", back_populates="user", cascade="all, delete-orphan")


class Transcript(Base):
    """Uploaded transcript model"""
    __tablename__ = "transcripts"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    source_file = Column(String(255), nullable=False)
    source_type = Column(String(50), nullable=False)
    raw_text = Column(Text, nullable=False)
    word_count = Column(Integer, nullable=False)
    speakers = Column(ARRAY(Text))
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="transcripts")
    segments = relationship("TranscriptSegment", back_populates="transcript", cascade="all, delete-orphan")
    analysis_results = relationship("AnalysisResult", back_populates="transcript")

    @classmethod
    def from_dataclass(cls, processed: ProcessedTranscript, user_id: int) -> "Transcript":
        """Create Transcript from ProcessedTranscript dataclass"""
        return cls(
            user_id=user_id,
            source_file=processed.source_file,
            source_type=processed.source_type,
            raw_text=processed.raw_text,
            word_count=processed.word_count,
            speakers=processed.speakers,
        )

    def to_dataclass(self) -> ProcessedTranscript:
        """Convert to ProcessedTranscript dataclass"""
        segments = [seg.to_dataclass() for seg in self.segments]
        return ProcessedTranscript(
            source_file=self.source_file,
            source_type=self.source_type,
            segments=segments,
            raw_text=self.raw_text,
            word_count=self.word_count,
            speakers=self.speakers or [],
        )


class TranscriptSegment(Base):
    """Transcript segment model"""
    __tablename__ = "transcript_segments"

    id = Column(Integer, primary_key=True)
    transcript_id = Column(Integer, ForeignKey("transcripts.id", ondelete="CASCADE"), nullable=False)
    speaker = Column(String(255))
    content = Column(Text, nullable=False)
    timestamp = Column(String(50))
    segment_order = Column(Integer, nullable=False)

    # Relationships
    transcript = relationship("Transcript", back_populates="segments")

    @classmethod
    def from_dataclass(cls, segment: TranscriptSegmentDC, transcript_id: int, order: int) -> "TranscriptSegment":
        """Create TranscriptSegment from dataclass"""
        return cls(
            transcript_id=transcript_id,
            speaker=segment.speaker,
            content=segment.content,
            timestamp=segment.timestamp,
            segment_order=order,
        )

    def to_dataclass(self) -> TranscriptSegmentDC:
        """Convert to TranscriptSegment dataclass"""
        return TranscriptSegmentDC(
            speaker=self.speaker or "Unknown",
            content=self.content,
            timestamp=self.timestamp,
        )


class AnalysisResult(Base):
    """Analysis result model"""
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    transcript_id = Column(Integer, ForeignKey("transcripts.id", ondelete="SET NULL"))
    workload_name = Column(String(255), nullable=False)
    total_questions = Column(Integer, nullable=False)
    questions_answered = Column(Integer, nullable=False)
    executive_summary = Column(Text)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="analysis_results")
    transcript = relationship("Transcript", back_populates="analysis_results")
    coverage_report = relationship("CoverageReport", back_populates="analysis_result", uselist=False, cascade="all, delete-orphan")
    pillar_analyses = relationship("PillarAnalysis", back_populates="analysis_result", cascade="all, delete-orphan")

    @classmethod
    def from_dataclass(cls, result: AnalysisResultDC, user_id: int, transcript_id: Optional[int] = None) -> "AnalysisResult":
        """Create AnalysisResult from dataclass"""
        return cls(
            user_id=user_id,
            transcript_id=transcript_id,
            workload_name=result.workload_name,
            total_questions=result.total_questions,
            questions_answered=result.questions_answered,
            executive_summary=result.executive_summary,
        )

    def to_dataclass(self) -> AnalysisResultDC:
        """Convert to AnalysisResult dataclass"""
        coverage = self.coverage_report.to_dataclass() if self.coverage_report else CoverageReportDC(
            has_sufficient_coverage=False,
            overall_coverage_score=0.0,
            pillars_with_coverage=[],
            pillars_without_coverage=[],
            missing_topics=[],
            recommendation="No coverage report",
        )

        pillar_analyses = [pa.to_dataclass() for pa in self.pillar_analyses]

        # Reconstruct high/medium risk items from pillar analyses
        high_risk_items = []
        medium_risk_items = []
        for pa in pillar_analyses:
            for answer in pa.answers:
                if answer.risk_level == RiskLevel.HIGH:
                    high_risk_items.append(answer)
                elif answer.risk_level == RiskLevel.MEDIUM:
                    medium_risk_items.append(answer)

        return AnalysisResultDC(
            workload_name=self.workload_name,
            coverage_report=coverage,
            pillar_analyses=pillar_analyses,
            total_questions=self.total_questions,
            questions_answered=self.questions_answered,
            high_risk_items=high_risk_items,
            medium_risk_items=medium_risk_items,
            executive_summary=self.executive_summary or "",
        )


class CoverageReport(Base):
    """Coverage report model"""
    __tablename__ = "coverage_reports"

    id = Column(Integer, primary_key=True)
    analysis_result_id = Column(Integer, ForeignKey("analysis_results.id", ondelete="CASCADE"), nullable=False)
    has_sufficient_coverage = Column(Boolean, nullable=False)
    overall_coverage_score = Column(Float, nullable=False)
    pillars_with_coverage = Column(ARRAY(Text))
    pillars_without_coverage = Column(ARRAY(Text))
    missing_topics = Column(ARRAY(Text))
    recommendation = Column(String(255))

    # Relationships
    analysis_result = relationship("AnalysisResult", back_populates="coverage_report")

    @classmethod
    def from_dataclass(cls, report: CoverageReportDC, analysis_result_id: int) -> "CoverageReport":
        """Create CoverageReport from dataclass"""
        return cls(
            analysis_result_id=analysis_result_id,
            has_sufficient_coverage=report.has_sufficient_coverage,
            overall_coverage_score=report.overall_coverage_score,
            pillars_with_coverage=report.pillars_with_coverage,
            pillars_without_coverage=report.pillars_without_coverage,
            missing_topics=report.missing_topics,
            recommendation=report.recommendation,
        )

    def to_dataclass(self) -> CoverageReportDC:
        """Convert to CoverageReport dataclass"""
        return CoverageReportDC(
            has_sufficient_coverage=self.has_sufficient_coverage,
            overall_coverage_score=self.overall_coverage_score,
            pillars_with_coverage=self.pillars_with_coverage or [],
            pillars_without_coverage=self.pillars_without_coverage or [],
            missing_topics=self.missing_topics or [],
            recommendation=self.recommendation or "",
        )


class PillarAnalysis(Base):
    """Pillar analysis model"""
    __tablename__ = "pillar_analyses"

    id = Column(Integer, primary_key=True)
    analysis_result_id = Column(Integer, ForeignKey("analysis_results.id", ondelete="CASCADE"), nullable=False)
    pillar_id = Column(String(50), nullable=False)
    pillar_name = Column(String(255), nullable=False)
    pillar_code = Column(String(10), nullable=False)
    coverage_score = Column(Float, nullable=False)
    questions_answered = Column(Integer, nullable=False)
    questions_total = Column(Integer, nullable=False)
    questions_insufficient = Column(Integer, default=0)
    questions_not_applicable = Column(Integer, default=0)
    high_risk_count = Column(Integer, default=0)
    medium_risk_count = Column(Integer, default=0)
    coverage_gaps = Column(ARRAY(Text))

    # Relationships
    analysis_result = relationship("AnalysisResult", back_populates="pillar_analyses")
    answers = relationship("QuestionAnswer", back_populates="pillar_analysis", cascade="all, delete-orphan")

    @classmethod
    def from_dataclass(cls, pillar: PillarAnalysisDC, analysis_result_id: int) -> "PillarAnalysis":
        """Create PillarAnalysis from dataclass"""
        return cls(
            analysis_result_id=analysis_result_id,
            pillar_id=pillar.pillar_id,
            pillar_name=pillar.pillar_name,
            pillar_code=pillar.pillar_code,
            coverage_score=pillar.coverage_score,
            questions_answered=pillar.questions_answered,
            questions_total=pillar.questions_total,
            questions_insufficient=pillar.questions_insufficient,
            questions_not_applicable=pillar.questions_not_applicable,
            high_risk_count=pillar.high_risk_count,
            medium_risk_count=pillar.medium_risk_count,
            coverage_gaps=pillar.coverage_gaps,
        )

    def to_dataclass(self) -> PillarAnalysisDC:
        """Convert to PillarAnalysis dataclass"""
        answers = [qa.to_dataclass() for qa in self.answers]
        return PillarAnalysisDC(
            pillar_id=self.pillar_id,
            pillar_name=self.pillar_name,
            pillar_code=self.pillar_code,
            coverage_score=self.coverage_score,
            questions_answered=self.questions_answered,
            questions_total=self.questions_total,
            questions_insufficient=self.questions_insufficient,
            questions_not_applicable=self.questions_not_applicable,
            high_risk_count=self.high_risk_count,
            medium_risk_count=self.medium_risk_count,
            answers=answers,
            coverage_gaps=self.coverage_gaps or [],
        )


class QuestionAnswer(Base):
    """Question answer model"""
    __tablename__ = "question_answers"

    id = Column(Integer, primary_key=True)
    pillar_analysis_id = Column(Integer, ForeignKey("pillar_analyses.id", ondelete="CASCADE"), nullable=False)
    question_id = Column(String(50), nullable=False)
    question_text = Column(Text, nullable=False)
    pillar = Column(String(255), nullable=False)
    answer = Column(String(50), nullable=False)
    risk_level = Column(String(50), nullable=False)
    confidence = Column(Float, nullable=False)
    justification = Column(Text)
    notes = Column(Text)
    best_practices_met = Column(ARRAY(Text))
    best_practices_gaps = Column(ARRAY(Text))

    # Relationships
    pillar_analysis = relationship("PillarAnalysis", back_populates="answers")
    evidence = relationship("Evidence", back_populates="question_answer", cascade="all, delete-orphan")

    @classmethod
    def from_dataclass(cls, qa: QuestionAnswerDC, pillar_analysis_id: int) -> "QuestionAnswer":
        """Create QuestionAnswer from dataclass"""
        return cls(
            pillar_analysis_id=pillar_analysis_id,
            question_id=qa.question_id,
            question_text=qa.question_text,
            pillar=qa.pillar,
            answer=qa.answer.value,
            risk_level=qa.risk_level.value,
            confidence=qa.confidence,
            justification=qa.justification,
            notes=qa.notes,
            best_practices_met=qa.best_practices_met,
            best_practices_gaps=qa.best_practices_gaps,
        )

    def to_dataclass(self) -> QuestionAnswerDC:
        """Convert to QuestionAnswer dataclass"""
        evidence = [e.to_dataclass() for e in self.evidence]

        # Parse enums
        try:
            answer_val = AnswerValue(self.answer)
        except ValueError:
            answer_val = AnswerValue.INSUFFICIENT_INFO

        try:
            risk_val = RiskLevel(self.risk_level)
        except ValueError:
            risk_val = RiskLevel.UNKNOWN

        return QuestionAnswerDC(
            question_id=self.question_id,
            question_text=self.question_text,
            pillar=self.pillar,
            answer=answer_val,
            risk_level=risk_val,
            confidence=self.confidence,
            justification=self.justification or "",
            notes=self.notes or "",
            best_practices_met=self.best_practices_met or [],
            best_practices_gaps=self.best_practices_gaps or [],
            evidence=evidence,
        )


class Evidence(Base):
    """Evidence model"""
    __tablename__ = "evidence"

    id = Column(Integer, primary_key=True)
    question_answer_id = Column(Integer, ForeignKey("question_answers.id", ondelete="CASCADE"), nullable=False)
    quote = Column(Text, nullable=False)
    speaker = Column(String(255))
    relevance = Column(Text)

    # Relationships
    question_answer = relationship("QuestionAnswer", back_populates="evidence")

    @classmethod
    def from_dataclass(cls, ev: EvidenceDC, question_answer_id: int) -> "Evidence":
        """Create Evidence from dataclass"""
        return cls(
            question_answer_id=question_answer_id,
            quote=ev.quote,
            speaker=ev.speaker,
            relevance=ev.relevance,
        )

    def to_dataclass(self) -> EvidenceDC:
        """Convert to Evidence dataclass"""
        return EvidenceDC(
            quote=self.quote,
            speaker=self.speaker,
            relevance=self.relevance or "",
        )


class WATWorkload(Base):
    """AWS Well-Architected Tool workload reference"""
    __tablename__ = "wat_workloads"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    analysis_result_id = Column(Integer, ForeignKey("analysis_results.id", ondelete="SET NULL"))
    workload_id = Column(String(64), nullable=False)
    workload_arn = Column(Text, nullable=False)
    workload_name = Column(String(255), nullable=False)
    aws_region = Column(String(50), nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    last_pushed_at = Column(DateTime(timezone=True))

    # Relationships
    user = relationship("User")
    analysis_result = relationship("AnalysisResult")
