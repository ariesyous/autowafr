"""
Repository pattern for data access in autowafr

Provides clean interfaces for database operations on users,
transcripts, and analysis results.
"""

from typing import Optional
from datetime import datetime
from sqlalchemy.orm import Session, joinedload, selectinload

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from models import (
    User, Transcript, TranscriptSegment,
    AnalysisResult, CoverageReport, PillarAnalysis,
    QuestionAnswer, Evidence, WATWorkload,
)
from waf_analyzer import AnalysisResult as AnalysisResultDC
from transcript_processor import ProcessedTranscript


class UserRepository:
    """Repository for User operations"""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        return self.session.query(User).filter(User.id == user_id).first()

    def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email address"""
        return self.session.query(User).filter(User.email == email.lower()).first()

    def create(self, email: str, password_hash: str, full_name: Optional[str] = None) -> User:
        """Create a new user"""
        user = User(
            email=email.lower(),
            password_hash=password_hash,
            full_name=full_name,
        )
        self.session.add(user)
        self.session.flush()  # Get ID without committing
        return user

    def update(self, user: User) -> User:
        """Update an existing user"""
        self.session.add(user)
        self.session.flush()
        return user

    def deactivate(self, user_id: int) -> bool:
        """Deactivate a user account"""
        user = self.get_by_id(user_id)
        if user:
            user.is_active = False
            self.session.flush()
            return True
        return False


class TranscriptRepository:
    """Repository for Transcript operations"""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, transcript_id: int) -> Optional[Transcript]:
        """Get transcript by ID with eager loading"""
        return (
            self.session.query(Transcript)
            .options(selectinload(Transcript.segments))
            .filter(Transcript.id == transcript_id)
            .first()
        )

    def get_by_user(self, user_id: int, limit: int = 20) -> list[Transcript]:
        """Get transcripts for a user, most recent first, with eager loading"""
        return (
            self.session.query(Transcript)
            .options(selectinload(Transcript.segments))
            .filter(Transcript.user_id == user_id)
            .order_by(Transcript.created_at.desc())
            .limit(limit)
            .all()
        )

    def create(self, processed: ProcessedTranscript, user_id: int) -> Transcript:
        """Create a transcript from ProcessedTranscript dataclass"""
        transcript = Transcript.from_dataclass(processed, user_id)
        self.session.add(transcript)
        self.session.flush()

        # Add segments
        for i, segment in enumerate(processed.segments):
            seg = TranscriptSegment.from_dataclass(segment, transcript.id, i)
            self.session.add(seg)

        self.session.flush()
        return transcript

    def delete(self, transcript_id: int) -> bool:
        """Delete a transcript"""
        transcript = self.get_by_id(transcript_id)
        if transcript:
            self.session.delete(transcript)
            self.session.flush()
            return True
        return False


class AnalysisRepository:
    """Repository for AnalysisResult operations"""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, analysis_id: int) -> Optional[AnalysisResult]:
        """Get analysis result by ID with eager loading"""
        return (
            self.session.query(AnalysisResult)
            .options(
                joinedload(AnalysisResult.coverage_report),
                selectinload(AnalysisResult.pillar_analyses)
                .selectinload(PillarAnalysis.answers)
                .selectinload(QuestionAnswer.evidence),
            )
            .filter(AnalysisResult.id == analysis_id)
            .first()
        )

    def get_by_user(self, user_id: int, limit: int = 20) -> list[AnalysisResult]:
        """Get analysis results for a user, most recent first, with eager loading"""
        return (
            self.session.query(AnalysisResult)
            .options(
                joinedload(AnalysisResult.coverage_report),
                selectinload(AnalysisResult.pillar_analyses)
                .selectinload(PillarAnalysis.answers)
                .selectinload(QuestionAnswer.evidence),
            )
            .filter(AnalysisResult.user_id == user_id)
            .order_by(AnalysisResult.created_at.desc())
            .limit(limit)
            .all()
        )

    def get_by_transcript(self, transcript_id: int) -> list[AnalysisResult]:
        """Get analysis results for a transcript with eager loading"""
        return (
            self.session.query(AnalysisResult)
            .options(
                joinedload(AnalysisResult.coverage_report),
                selectinload(AnalysisResult.pillar_analyses)
                .selectinload(PillarAnalysis.answers)
                .selectinload(QuestionAnswer.evidence),
            )
            .filter(AnalysisResult.transcript_id == transcript_id)
            .order_by(AnalysisResult.created_at.desc())
            .all()
        )

    def create(
        self,
        result: AnalysisResultDC,
        user_id: int,
        transcript_id: Optional[int] = None,
    ) -> AnalysisResult:
        """Create an analysis result from dataclass"""
        # Create main analysis result
        analysis = AnalysisResult.from_dataclass(result, user_id, transcript_id)
        self.session.add(analysis)
        self.session.flush()

        # Create coverage report
        coverage = CoverageReport.from_dataclass(result.coverage_report, analysis.id)
        self.session.add(coverage)

        # Create pillar analyses with nested question answers and evidence
        for pillar_dc in result.pillar_analyses:
            pillar = PillarAnalysis.from_dataclass(pillar_dc, analysis.id)
            self.session.add(pillar)
            self.session.flush()

            for qa_dc in pillar_dc.answers:
                qa = QuestionAnswer.from_dataclass(qa_dc, pillar.id)
                self.session.add(qa)
                self.session.flush()

                for ev_dc in qa_dc.evidence:
                    ev = Evidence.from_dataclass(ev_dc, qa.id)
                    self.session.add(ev)

        self.session.flush()
        return analysis

    def delete(self, analysis_id: int) -> bool:
        """Delete an analysis result"""
        analysis = self.get_by_id(analysis_id)
        if analysis:
            self.session.delete(analysis)
            self.session.flush()
            return True
        return False

    def get_summary_stats(self, user_id: int) -> dict:
        """Get summary statistics for a user"""
        results = self.get_by_user(user_id, limit=100)

        if not results:
            return {
                "total_analyses": 0,
                "total_high_risk": 0,
                "total_medium_risk": 0,
                "avg_coverage": 0.0,
            }

        total_high = 0
        total_medium = 0
        total_coverage = 0.0

        for result in results:
            if result.coverage_report:
                total_coverage += result.coverage_report.overall_coverage_score
            # Count high/medium risk from pillar analyses
            for pillar in result.pillar_analyses:
                total_high += pillar.high_risk_count
                total_medium += pillar.medium_risk_count

        return {
            "total_analyses": len(results),
            "total_high_risk": total_high,
            "total_medium_risk": total_medium,
            "avg_coverage": total_coverage / len(results) if results else 0.0,
        }


class WATRepository:
    """Repository for WAT workload operations"""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, wat_id: int) -> Optional[WATWorkload]:
        """Get WAT workload by ID"""
        return self.session.query(WATWorkload).filter(WATWorkload.id == wat_id).first()

    def get_by_user(self, user_id: int, limit: int = 20) -> list[WATWorkload]:
        """Get all WAT workloads for a user, most recent first"""
        return (
            self.session.query(WATWorkload)
            .filter(WATWorkload.user_id == user_id)
            .order_by(WATWorkload.created_at.desc())
            .limit(limit)
            .all()
        )

    def get_by_analysis(self, analysis_id: int) -> Optional[WATWorkload]:
        """Get WAT workload linked to an analysis"""
        return (
            self.session.query(WATWorkload)
            .filter(WATWorkload.analysis_result_id == analysis_id)
            .first()
        )

    def get_by_workload_id(self, workload_id: str) -> Optional[WATWorkload]:
        """Get WAT workload by AWS workload ID"""
        return (
            self.session.query(WATWorkload)
            .filter(WATWorkload.workload_id == workload_id)
            .first()
        )

    def create(
        self,
        user_id: int,
        workload_id: str,
        workload_arn: str,
        workload_name: str,
        aws_region: str,
        analysis_id: Optional[int] = None,
    ) -> WATWorkload:
        """Create a new WAT workload record"""
        wat = WATWorkload(
            user_id=user_id,
            workload_id=workload_id,
            workload_arn=workload_arn,
            workload_name=workload_name,
            aws_region=aws_region,
            analysis_result_id=analysis_id,
        )
        self.session.add(wat)
        self.session.flush()
        return wat

    def update_push_time(self, wat_id: int) -> bool:
        """Update last_pushed_at timestamp"""
        wat = self.get_by_id(wat_id)
        if wat:
            wat.last_pushed_at = datetime.utcnow()
            self.session.flush()
            return True
        return False

    def link_analysis(self, wat_id: int, analysis_id: int) -> bool:
        """Link a WAT workload to an analysis result"""
        wat = self.get_by_id(wat_id)
        if wat:
            wat.analysis_result_id = analysis_id
            self.session.flush()
            return True
        return False

    def delete(self, wat_id: int) -> bool:
        """Delete a WAT workload record"""
        wat = self.get_by_id(wat_id)
        if wat:
            self.session.delete(wat)
            self.session.flush()
            return True
        return False
