"""
Transcript Processor for Well-Architected Review Automation

Handles parsing and cleaning of transcripts from:
- Google Gemini (Meet transcripts)
- Gong call recordings

Output: Structured transcript with speaker attribution and timestamps
"""

import re
import json
from dataclasses import dataclass, asdict
from typing import Optional
from pathlib import Path


@dataclass
class TranscriptSegment:
    """A single segment of transcript with speaker and content"""
    speaker: str
    content: str
    timestamp: Optional[str] = None
    
    def to_dict(self):
        return asdict(self)


@dataclass
class ProcessedTranscript:
    """Full processed transcript"""
    source_file: str
    source_type: str  # 'gong' or 'gemini' or 'unknown'
    segments: list[TranscriptSegment]
    raw_text: str
    word_count: int
    speakers: list[str]
    
    def to_dict(self):
        return {
            "source_file": self.source_file,
            "source_type": self.source_type,
            "segments": [s.to_dict() for s in self.segments],
            "raw_text": self.raw_text,
            "word_count": self.word_count,
            "speakers": self.speakers
        }
    
    def get_full_text(self) -> str:
        """Get all content as a single string for analysis"""
        return "\n".join([f"{s.speaker}: {s.content}" for s in self.segments])


class TranscriptProcessor:
    """
    Process raw transcripts into structured format
    """
    
    # Common patterns for speaker identification
    GONG_SPEAKER_PATTERN = re.compile(
        r'^(?P<speaker>[A-Za-z\s]+?)(?:\s*\(.*?\))?\s*(?P<timestamp>\d{1,2}:\d{2}(?::\d{2})?)?[:\-]\s*(?P<content>.+)$',
        re.MULTILINE
    )
    
    GEMINI_SPEAKER_PATTERN = re.compile(
        r'^(?P<timestamp>\d{1,2}:\d{2}(?::\d{2})?)\s+(?P<speaker>[A-Za-z\s]+?)\s*[:\-]\s*(?P<content>.+)$',
        re.MULTILINE
    )
    
    # Alternative patterns for different formats
    SIMPLE_SPEAKER_PATTERN = re.compile(
        r'^(?P<speaker>[A-Za-z\s]{2,30}):\s*(?P<content>.+)$',
        re.MULTILINE
    )
    
    def __init__(self):
        pass
    
    def detect_source_type(self, content: str) -> str:
        """Detect if transcript is from Gong, Gemini, or unknown source"""
        content_lower = content.lower()
        
        # Gong indicators
        if 'gong.io' in content_lower or 'call recording' in content_lower:
            return 'gong'
        
        # Gemini/Google Meet indicators  
        if 'meet.google.com' in content_lower or 'google meet' in content_lower:
            return 'gemini'
        
        # Check for timestamp patterns
        if re.search(r'^\d{1,2}:\d{2}:\d{2}\s+[A-Za-z]', content, re.MULTILINE):
            return 'gemini'  # Gemini typically has timestamps at start
        
        if re.search(r'^[A-Za-z\s]+\s+\d{1,2}:\d{2}:', content, re.MULTILINE):
            return 'gong'  # Gong typically has speaker then timestamp
            
        return 'unknown'
    
    def clean_content(self, content: str) -> str:
        """Clean up common transcript artifacts"""
        # Remove excessive whitespace
        content = re.sub(r'\n{3,}', '\n\n', content)
        
        # Remove common filler notations
        content = re.sub(r'\[(?:inaudible|crosstalk|background noise)\]', '', content, flags=re.IGNORECASE)
        
        # Clean up speaker names (remove email addresses, etc.)
        content = re.sub(r'<[^>]+@[^>]+>', '', content)
        
        # Normalize quotes
        content = content.replace('"', '"').replace('"', '"')
        content = content.replace(''', "'").replace(''', "'")
        
        return content.strip()
    
    def parse_segments(self, content: str, source_type: str) -> list[TranscriptSegment]:
        """Parse transcript into segments based on source type"""
        segments = []
        
        # Try different patterns based on source type
        if source_type == 'gemini':
            patterns = [self.GEMINI_SPEAKER_PATTERN, self.SIMPLE_SPEAKER_PATTERN]
        elif source_type == 'gong':
            patterns = [self.GONG_SPEAKER_PATTERN, self.SIMPLE_SPEAKER_PATTERN]
        else:
            patterns = [self.SIMPLE_SPEAKER_PATTERN, self.GEMINI_SPEAKER_PATTERN, self.GONG_SPEAKER_PATTERN]
        
        for pattern in patterns:
            matches = list(pattern.finditer(content))
            if matches and len(matches) > 3:  # Need at least a few matches to be valid
                for match in matches:
                    groups = match.groupdict()
                    segment = TranscriptSegment(
                        speaker=groups.get('speaker', 'Unknown').strip(),
                        content=groups.get('content', '').strip(),
                        timestamp=groups.get('timestamp')
                    )
                    if segment.content:  # Only add non-empty segments
                        segments.append(segment)
                break
        
        # If no patterns matched, treat as continuous text
        if not segments:
            # Split by paragraphs and treat as unknown speaker
            paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
            for para in paragraphs:
                segments.append(TranscriptSegment(
                    speaker='Unknown',
                    content=para
                ))
        
        return segments
    
    def extract_speakers(self, segments: list[TranscriptSegment]) -> list[str]:
        """Extract unique speakers from segments"""
        speakers = []
        seen = set()
        for segment in segments:
            speaker_normalized = segment.speaker.strip().lower()
            if speaker_normalized not in seen and segment.speaker != 'Unknown':
                speakers.append(segment.speaker.strip())
                seen.add(speaker_normalized)
        return speakers
    
    def process_content(self, content: str, source_name: str = "uploaded") -> ProcessedTranscript:
        """
        Process transcript content directly from a string.

        Args:
            content: Raw transcript text content
            source_name: Name to identify the source (e.g., filename)

        Returns:
            ProcessedTranscript with parsed segments and metadata
        """
        # Detect source type
        source_type = self.detect_source_type(content)

        # Clean content
        cleaned_content = self.clean_content(content)

        # Parse into segments
        segments = self.parse_segments(cleaned_content, source_type)

        # Extract speakers
        speakers = self.extract_speakers(segments)

        # Count words
        word_count = len(cleaned_content.split())

        return ProcessedTranscript(
            source_file=source_name,
            source_type=source_type,
            segments=segments,
            raw_text=cleaned_content,
            word_count=word_count,
            speakers=speakers
        )

    def process_file(self, file_path: str) -> ProcessedTranscript:
        """Process a single transcript file"""
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"Transcript file not found: {file_path}")

        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            raw_content = f.read()

        return self.process_content(raw_content, str(path.name))
    
    def process_multiple(self, file_paths: list[str]) -> list[ProcessedTranscript]:
        """Process multiple transcript files"""
        results = []
        for fp in file_paths:
            try:
                result = self.process_file(fp)
                results.append(result)
            except Exception as e:
                print(f"Error processing {fp}: {e}")
        return results
    
    def merge_transcripts(self, transcripts: list[ProcessedTranscript]) -> ProcessedTranscript:
        """Merge multiple transcripts into one"""
        if not transcripts:
            raise ValueError("No transcripts to merge")
        
        if len(transcripts) == 1:
            return transcripts[0]
        
        all_segments = []
        all_speakers = set()
        all_raw = []
        total_words = 0
        
        for t in transcripts:
            all_segments.extend(t.segments)
            all_speakers.update(t.speakers)
            all_raw.append(f"--- {t.source_file} ---\n{t.raw_text}")
            total_words += t.word_count
        
        return ProcessedTranscript(
            source_file=", ".join([t.source_file for t in transcripts]),
            source_type="merged",
            segments=all_segments,
            raw_text="\n\n".join(all_raw),
            word_count=total_words,
            speakers=list(all_speakers)
        )


def main():
    """CLI for transcript processing"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python transcript_processor.py <transcript_file> [additional_files...]")
        print("       python transcript_processor.py --dir <directory>")
        sys.exit(1)
    
    processor = TranscriptProcessor()
    
    if sys.argv[1] == '--dir':
        # Process all .txt files in directory
        directory = Path(sys.argv[2])
        files = list(directory.glob('*.txt'))
        transcripts = processor.process_multiple([str(f) for f in files])
    else:
        # Process specified files
        transcripts = processor.process_multiple(sys.argv[1:])
    
    if not transcripts:
        print("No transcripts processed successfully")
        sys.exit(1)
    
    # Merge if multiple
    merged = processor.merge_transcripts(transcripts)
    
    # Output summary
    print(f"\n{'='*60}")
    print("TRANSCRIPT PROCESSING SUMMARY")
    print(f"{'='*60}")
    print(f"Files processed: {len(transcripts)}")
    print(f"Source type: {merged.source_type}")
    print(f"Total segments: {len(merged.segments)}")
    print(f"Total words: {merged.word_count}")
    print(f"Speakers identified: {', '.join(merged.speakers) if merged.speakers else 'None'}")
    print(f"{'='*60}\n")
    
    # Output JSON
    output_path = Path('processed_transcript.json')
    with open(output_path, 'w') as f:
        json.dump(merged.to_dict(), f, indent=2)
    print(f"Processed transcript saved to: {output_path}")


if __name__ == '__main__':
    main()
