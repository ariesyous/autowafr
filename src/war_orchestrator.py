"""
Well-Architected Review Automation - Main Orchestrator

This is the main entry point that:
1. Processes transcripts
2. Analyzes coverage
3. Runs LLM inference for each question
4. Generates outputs (report + WAT answers)
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional, Callable

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from transcript_processor import TranscriptProcessor, ProcessedTranscript
from waf_analyzer import (
    WAFAnalyzer,
    AnalysisResult,
    PillarAnalysis,
    QuestionAnswer,
    CoverageReport,
    AnswerValue,
    RiskLevel
)
from llm_inference import (
    LLMConfig,
    create_llm_client,
    get_mock_client
)


class WARAutomation:
    """
    Main orchestrator for Well-Architected Review Automation
    """
    
    def __init__(
        self, 
        question_bank_path: Optional[str] = None,
        output_dir: str = "./outputs"
    ):
        self.transcript_processor = TranscriptProcessor()
        self.analyzer = WAFAnalyzer(question_bank_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # LLM client will be set up when needed
        self.llm_client = None
    
    def process_transcripts(self, transcript_paths: list[str]) -> ProcessedTranscript:
        """Process and merge transcript files"""
        print(f"\n📄 Processing {len(transcript_paths)} transcript file(s)...")
        
        transcripts = self.transcript_processor.process_multiple(transcript_paths)
        
        if not transcripts:
            raise ValueError("No transcripts could be processed")
        
        merged = self.transcript_processor.merge_transcripts(transcripts)
        
        print(f"   ✓ Processed {merged.word_count} words")
        print(f"   ✓ Identified {len(merged.speakers)} speakers: {', '.join(merged.speakers) if merged.speakers else 'Unknown'}")
        
        return merged
    
    def check_coverage(self, transcript: ProcessedTranscript) -> CoverageReport:
        """Check if transcript has sufficient coverage for review"""
        print("\n🔍 Analyzing coverage...")
        
        coverage = self.analyzer.analyze_coverage(transcript.get_full_text())
        
        print(f"   Overall coverage: {coverage.overall_coverage_score:.0%}")
        print(f"   Pillars with coverage: {', '.join(coverage.pillars_with_coverage) or 'None'}")
        print(f"   Pillars needing more info: {', '.join(coverage.pillars_without_coverage) or 'None'}")
        print(f"\n   📋 Recommendation: {coverage.recommendation}")
        
        return coverage
    
    def analyze_question(
        self, 
        question: dict, 
        pillar: dict, 
        transcript_text: str,
        llm_inference_func
    ) -> QuestionAnswer:
        """Analyze a single question using LLM"""
        
        # Extract relevant content
        relevant_content = self.analyzer.extract_relevant_content(transcript_text, question)
        
        # Generate prompt
        prompt = self.analyzer.get_analysis_prompt(question, pillar, relevant_content)
        
        # Call LLM
        llm_response = llm_inference_func(prompt)
        
        # Parse response into QuestionAnswer
        answer = self.analyzer.create_answer_from_llm_response(question, pillar, llm_response)
        
        return answer
    
    def run_analysis(
        self,
        transcript: ProcessedTranscript,
        coverage: CoverageReport,
        llm_inference_func,
        workload_name: str = "Workload",
        pillars_to_analyze: Optional[list[str]] = None,
        progress_callback: Optional[Callable[[int, int, str], None]] = None
    ) -> AnalysisResult:
        """
        Run full analysis on transcript

        Args:
            transcript: Processed transcript
            coverage: Coverage report
            llm_inference_func: Function that takes a prompt and returns LLM response dict
            workload_name: Name of the workload being reviewed
            pillars_to_analyze: Optional list of pillar IDs to analyze (default: all covered)
            progress_callback: Optional callback(current, total, message) for progress updates
        """
        print(f"\n🔬 Running Well-Architected Analysis for: {workload_name}")
        
        # Determine which pillars to analyze
        if pillars_to_analyze is None:
            # Default to pillars with coverage
            pillar_ids = [
                p['id'] for p in self.analyzer.get_all_pillars()
                if p['name'] in coverage.pillars_with_coverage
            ]
        else:
            pillar_ids = pillars_to_analyze
        
        if not pillar_ids:
            # If no coverage, still analyze all but with lower expectations
            print("   ⚠️  Limited coverage detected - will mark questions as insufficient info where needed")
            pillar_ids = [p['id'] for p in self.analyzer.get_all_pillars()]
        
        transcript_text = transcript.get_full_text()
        pillar_analyses = []
        all_high_risk = []
        all_medium_risk = []
        total_questions = 0
        total_answered = 0

        # Pre-calculate total questions for progress tracking
        total_questions_all = sum(
            len(self.analyzer.get_questions_for_pillar(pid)) for pid in pillar_ids
        )
        questions_processed = 0

        for pillar_id in pillar_ids:
            pillar = self.analyzer.pillars[pillar_id]
            questions = self.analyzer.get_questions_for_pillar(pillar_id)

            print(f"\n   Analyzing {pillar['name']} ({len(questions)} questions)...")

            answers = []
            high_risk = 0
            medium_risk = 0
            insufficient = 0
            not_applicable = 0

            for i, question in enumerate(questions):
                print(f"      [{i+1}/{len(questions)}] {question['id']}: {question['question'][:50]}...")

                # Report progress via callback
                if progress_callback:
                    progress_callback(
                        questions_processed,
                        total_questions_all,
                        f"{pillar['name']}: {question['question'][:40]}..."
                    )

                answer = self.analyze_question(question, pillar, transcript_text, llm_inference_func)
                answers.append(answer)
                questions_processed += 1
                
                # Track stats
                if answer.answer == AnswerValue.INSUFFICIENT_INFO:
                    insufficient += 1
                elif answer.answer == AnswerValue.NOT_APPLICABLE:
                    not_applicable += 1
                else:
                    total_answered += 1
                
                if answer.risk_level == RiskLevel.HIGH:
                    high_risk += 1
                    all_high_risk.append(answer)
                elif answer.risk_level == RiskLevel.MEDIUM:
                    medium_risk += 1
                    all_medium_risk.append(answer)
                
                total_questions += 1
            
            # Calculate pillar coverage score
            answered_in_pillar = len(questions) - insufficient - not_applicable
            pillar_coverage = answered_in_pillar / len(questions) if questions else 0
            
            pillar_analysis = PillarAnalysis(
                pillar_id=pillar_id,
                pillar_name=pillar['name'],
                pillar_code=pillar['code'],
                coverage_score=pillar_coverage,
                questions_answered=answered_in_pillar,
                questions_total=len(questions),
                questions_insufficient=insufficient,
                questions_not_applicable=not_applicable,
                high_risk_count=high_risk,
                medium_risk_count=medium_risk,
                answers=answers
            )
            
            pillar_analyses.append(pillar_analysis)
            print(f"      ✓ Completed: {high_risk} high risk, {medium_risk} medium risk, {insufficient} insufficient info")
        
        # Generate executive summary
        executive_summary = self._generate_executive_summary(
            workload_name, pillar_analyses, all_high_risk, all_medium_risk
        )
        
        return AnalysisResult(
            workload_name=workload_name,
            coverage_report=coverage,
            pillar_analyses=pillar_analyses,
            total_questions=total_questions,
            questions_answered=total_answered,
            high_risk_items=all_high_risk,
            medium_risk_items=all_medium_risk,
            executive_summary=executive_summary
        )
    
    def _generate_executive_summary(
        self,
        workload_name: str,
        pillar_analyses: list[PillarAnalysis],
        high_risk: list[QuestionAnswer],
        medium_risk: list[QuestionAnswer]
    ) -> str:
        """Generate executive summary of findings"""
        
        total_high = len(high_risk)
        total_medium = len(medium_risk)
        
        # Group high risks by pillar
        risk_by_pillar = {}
        for item in high_risk:
            if item.pillar not in risk_by_pillar:
                risk_by_pillar[item.pillar] = []
            risk_by_pillar[item.pillar].append(item)
        
        summary_parts = [
            f"Well-Architected Review for {workload_name}",
            f"\nReview Date: {datetime.now().strftime('%Y-%m-%d')}",
            f"\nOverall Findings:",
            f"- {total_high} High Risk items identified",
            f"- {total_medium} Medium Risk items identified",
        ]
        
        if total_high > 0:
            summary_parts.append(f"\nHigh Risk Areas by Pillar:")
            for pillar, items in risk_by_pillar.items():
                summary_parts.append(f"- {pillar}: {len(items)} items")
        
        summary_parts.append(f"\nPillar Summary:")
        for pa in pillar_analyses:
            summary_parts.append(
                f"- {pa.pillar_name}: {pa.questions_answered}/{pa.questions_total} questions answered, "
                f"{pa.high_risk_count} high risk, {pa.medium_risk_count} medium risk"
            )
        
        return "\n".join(summary_parts)
    
    def export_wat_answers(self, result: AnalysisResult, output_path: Optional[str] = None) -> str:
        """
        Export answers in a format suitable for Well-Architected Tool
        """
        if output_path is None:
            output_path = self.output_dir / f"wat_answers_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        
        lines = [
            "=" * 80,
            "WELL-ARCHITECTED TOOL - ANSWER EXPORT",
            f"Workload: {result.workload_name}",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "=" * 80,
            "",
            "Instructions: Use these answers to fill out the Well-Architected Tool.",
            "Copy the answer and notes for each question.",
            "",
        ]
        
        for pa in result.pillar_analyses:
            lines.append("=" * 80)
            lines.append(f"PILLAR: {pa.pillar_name} ({pa.pillar_code})")
            lines.append("=" * 80)
            lines.append("")
            
            for answer in pa.answers:
                lines.append("-" * 60)
                lines.append(f"Question ID: {answer.question_id}")
                lines.append(f"Question: {answer.question_text}")
                lines.append("")
                lines.append(f">>> ANSWER: {answer.answer.value.upper()}")
                lines.append(f">>> RISK: {answer.risk_level.value.upper()}")
                lines.append(f">>> CONFIDENCE: {answer.confidence:.0%}")
                lines.append("")
                lines.append("NOTES (copy to WAT):")
                lines.append(answer.notes)
                lines.append("")
                lines.append("JUSTIFICATION:")
                lines.append(answer.justification)
                lines.append("")
                
                if answer.best_practices_met:
                    lines.append("Best Practices Met:")
                    for bp in answer.best_practices_met:
                        lines.append(f"  ✓ {bp}")
                
                if answer.best_practices_gaps:
                    lines.append("Best Practices Gaps:")
                    for bp in answer.best_practices_gaps:
                        lines.append(f"  ✗ {bp}")
                
                lines.append("")
        
        output_text = "\n".join(lines)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(output_text)
        
        print(f"\n✓ WAT answers exported to: {output_path}")
        return str(output_path)
    
    def export_json(self, result: AnalysisResult, output_path: Optional[str] = None) -> str:
        """Export full analysis as JSON"""
        if output_path is None:
            output_path = self.output_dir / f"analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result.to_dict(), f, indent=2)
        
        print(f"✓ Full analysis exported to: {output_path}")
        return str(output_path)


def _detect_provider() -> str:
    """Auto-detect LLM provider based on available environment variables"""
    if os.environ.get('ANTHROPIC_API_KEY'):
        return 'anthropic'
    if os.environ.get('AWS_ACCESS_KEY_ID') or os.environ.get('AWS_PROFILE'):
        return 'bedrock'
    if os.environ.get('OPENAI_API_KEY'):
        return 'openai'
    if os.environ.get('GROQ_API_KEY'):
        return 'groq'
    return 'mock'


def _get_default_model(provider: str) -> str:
    """Get default model for each provider"""
    defaults = {
        'anthropic': 'claude-sonnet-4-20250514',
        'bedrock': 'openai.gpt-oss-120b-1:0',
        'openai': 'gpt-4-turbo-preview',
        'groq': 'openai/gpt-oss-120b',
        'mock': 'mock'
    }
    return defaults.get(provider, 'mock')


def _create_llm_client(provider: str = None, model: str = None, region: str = None):
    """Create LLM client based on provider selection or auto-detection"""
    if provider is None:
        provider = _detect_provider()

    if provider == 'mock':
        print("\n⚠️  Using mock LLM (set ANTHROPIC_API_KEY, AWS credentials, OPENAI_API_KEY, or GROQ_API_KEY for real analysis)")
        return get_mock_client()

    if model is None:
        model = _get_default_model(provider)

    config = LLMConfig(
        provider=provider,
        model=model,
        region=region
    )

    print(f"\n✓ Using {provider.upper()} with model: {model}")
    return create_llm_client(config)


def main():
    """CLI entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Well-Architected Review Automation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Coverage check only
  python war_orchestrator.py transcript.txt --workload "My App" --coverage-only

  # Auto-detect provider from environment variables
  python war_orchestrator.py transcript.txt --workload "My App"

  # Explicit Bedrock usage
  python war_orchestrator.py transcript.txt --workload "My App" --provider bedrock --region us-west-2

  # Explicit Anthropic usage with custom model
  python war_orchestrator.py transcript.txt --workload "My App" --provider anthropic --model claude-opus-4-20250514
        """
    )
    
    parser.add_argument('transcripts', nargs='*', help='Transcript file paths')
    parser.add_argument('--dir', help='Directory containing transcript files')
    parser.add_argument('--workload', default='Workload', help='Workload name')
    parser.add_argument('--coverage-only', action='store_true', help='Only check coverage, don\'t run full analysis')
    parser.add_argument('--output-dir', default='./outputs', help='Output directory')
    parser.add_argument('--pillars', nargs='+', help='Specific pillars to analyze (e.g., security reliability)')
    parser.add_argument('--provider', choices=['anthropic', 'bedrock', 'openai', 'groq', 'mock'],
                        help='LLM provider (auto-detects from env vars if not specified)')
    parser.add_argument('--model', help='Model ID (provider-specific, uses sensible defaults)')
    parser.add_argument('--region', default='us-east-1', help='AWS region for Bedrock (default: us-east-1)')
    
    args = parser.parse_args()
    
    # Gather transcript files
    transcript_paths = []
    
    if args.dir:
        dir_path = Path(args.dir)
        transcript_paths = [str(f) for f in dir_path.glob('*.txt')]
    
    if args.transcripts:
        transcript_paths.extend(args.transcripts)
    
    if not transcript_paths:
        print("Error: No transcript files specified")
        print("Use --help for usage information")
        sys.exit(1)
    
    # Initialize orchestrator
    automation = WARAutomation(output_dir=args.output_dir)
    
    # Process transcripts
    transcript = automation.process_transcripts(transcript_paths)
    
    # Check coverage
    coverage = automation.check_coverage(transcript)
    
    if args.coverage_only:
        print("\n✓ Coverage analysis complete")
        sys.exit(0)
    
    if not coverage.has_sufficient_coverage:
        print("\n⚠️  Insufficient coverage to proceed with analysis")
        print("Missing topics:")
        for topic in coverage.missing_topics[:10]:
            print(f"  - {topic}")
        
        response = input("\nProceed anyway? (y/n): ")
        if response.lower() != 'y':
            sys.exit(0)
    
    # Set up LLM client
    llm_client = _create_llm_client(args.provider, args.model, args.region)

    result = automation.run_analysis(
        transcript=transcript,
        coverage=coverage,
        llm_inference_func=llm_client.infer,
        workload_name=args.workload,
        pillars_to_analyze=args.pillars
    )
    
    # Export outputs
    automation.export_wat_answers(result)
    automation.export_json(result)
    
    print("\n" + "=" * 60)
    print("ANALYSIS COMPLETE")
    print("=" * 60)
    print(result.executive_summary)


if __name__ == '__main__':
    main()
