"""
Earnings Call Transcript Cleaner — Structured Fact Extraction
=============================================================
Converts raw earnings call transcripts (~8000 words each) into structured
JSON format suitable for the valuation pipeline.

Input:  cache/{TICKER}/earnings_call_transcripts.json (raw from roic.ai)
Output: cache/{TICKER}/earnings_call_cleaned.json (structured per-quarter)

Structure per quarter:
  - header: fiscal year, quarter, date, word count
  - segments: prepared_remarks vs q_and_a (split by speaker)
  - key_numbers: extracted financial metrics mentioned (revenue, EPS, margins, guidance)
  - management_guidance: forward-looking statements with specifics
  - analyst_concerns: key topics from Q&A (what analysts pressed on)
  - speaker_map: who said what (CEO vs CFO vs analysts)

Design: Python does structural parsing (deterministic). LLM does semantic extraction later.
This script handles ONLY the mechanical splitting — no AI judgment.

Usage:
  python clean_transcripts.py AAPL
  python clean_transcripts.py AAPL --quarters 8
"""

import json
import sys
import os
import re

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(SCRIPT_DIR, "cache")

# Common speaker role patterns
CEO_TITLES = ["CEO", "Chief Executive", "chief executive"]
CFO_TITLES = ["CFO", "Chief Financial", "chief financial"]
IR_TITLES = ["Investor Relations", "investor relations", "Director of IR"]
OPERATOR_PATTERNS = ["Operator:", "operator:"]

# Financial number patterns
REVENUE_PATTERNS = [
    r'\$[\d,.]+\s*(?:billion|B\b)',
    r'revenue\s+(?:of|was|reached|grew to)\s+\$[\d,.]+',
]
EPS_PATTERNS = [
    r'(?:earnings per share|EPS)\s+(?:of|was|reached)\s+\$[\d.]+',
    r'\$[\d.]+\s+(?:per diluted share|earnings per share)',
]
MARGIN_PATTERNS = [
    r'(?:gross margin|operating margin|net margin)\s+(?:of|was|reached|at)\s+[\d.]+(?:\s*%|percent)',
]
GUIDANCE_KEYWORDS = [
    "we expect", "we anticipate", "our guidance", "we are guiding",
    "looking ahead", "for the next quarter", "for the fiscal year",
    "we believe", "we project", "our outlook",
]


def split_into_segments(content):
    """
    Split transcript into prepared remarks and Q&A sections.
    Returns dict with 'prepared_remarks' and 'q_and_a' text blocks.
    """
    # Q&A transition markers — must appear after at least 20% of content
    # to avoid false positives in intro paragraphs
    qa_markers = [
        "may we have the first question",
        "we'll take our first question",
        "let's go to the first question",
        "first question, please",
        "open the call to questions",
        "open it up for questions",
        "open the line for questions",
        "take your questions",
        "begin the Q&A",
        "question-and-answer session",
        "Q&A session",
        "[operator instructions]",
    ]

    content_lower = content.lower()
    min_position = len(content) // 5  # Q&A can't start in first 20%
    qa_start = len(content)  # default: no Q&A found

    for marker in qa_markers:
        # Search for all occurrences, take the first one past min_position
        start = 0
        while True:
            idx = content_lower.find(marker, start)
            if idx == -1:
                break
            if idx >= min_position and idx < qa_start:
                qa_start = idx
                break
            start = idx + 1

    # Find the start of the line containing the marker (go back to newline)
    if qa_start < len(content):
        line_start = content.rfind("\n", 0, qa_start)
        if line_start != -1:
            qa_start = line_start + 1

    prepared = content[:qa_start].strip()
    qa = content[qa_start:].strip()

    return {
        "prepared_remarks": prepared,
        "q_and_a": qa,
        "prepared_word_count": len(prepared.split()),
        "qa_word_count": len(qa.split()),
    }


def build_role_map_from_intro(content):
    """
    Parse the IR intro paragraph to map speaker names to roles.
    E.g. "Apple's CEO, Tim Cook" → {"Timothy Cook": "CEO"}
    The intro typically names the CEO, CFO, and IR contact.
    """
    # Use first ~1500 chars (the intro paragraph)
    intro = content[:1500]
    role_map = {}

    # Pattern: "CEO, FirstName LastName" or "FirstName LastName, CEO"
    # Name part allows middle initials like "Timothy D. Cook"
    _NAME = r"[A-Z][a-z]+(?:\s[A-Z]\.?\s?)?(?:\s[A-Z][a-z]+)+"
    ceo_patterns = [
        rf"CEO[,\s]+({_NAME})",
        rf"({_NAME})[,\s]+CEO",
        rf"Chief Executive[^,]*,\s*({_NAME})",
    ]
    cfo_patterns = [
        rf"CFO[,\s]+({_NAME})",
        rf"({_NAME})[,\s]+CFO",
        rf"Chief Financial[^,]*,\s*({_NAME})",
    ]
    ir_patterns = [
        rf"Investor Relations[^.]*?({_NAME})",
        rf"({_NAME})[,\s]+(?:Director of )?Investor Relations",
    ]

    for patterns, role in [(ceo_patterns, "CEO"), (cfo_patterns, "CFO"), (ir_patterns, "IR")]:
        for pat in patterns:
            m = re.search(pat, intro)
            if m:
                role_map[m.group(1).strip()] = role
                break

    return role_map


def identify_speakers(content, role_map=None):
    """
    Extract speaker turns from transcript.
    Returns list of {speaker, role, text} dicts.
    role_map: optional dict from build_role_map_from_intro() for name→role lookup.
    """
    if role_map is None:
        role_map = {}

    # Pattern: "Speaker Name:" at start of line or after newline
    # roic.ai format uses "Name:" directly
    speaker_pattern = re.compile(
        r'(?:^|\n)([A-Z][a-zA-Z\s\.\-\']+?):\s',
        re.MULTILINE
    )

    speakers = []
    matches = list(speaker_pattern.finditer(content))

    # Build set of management names (from role_map) for analyst detection
    management_names = {name for name, role in role_map.items()}

    for i, match in enumerate(matches):
        name = match.group(1).strip()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(content)
        text = content[start:end].strip()

        # 1. Check role_map first (most reliable — parsed from intro)
        role = "unknown"
        for map_name, map_role in role_map.items():
            # Match full name, last name, or first+last ignoring middle initials
            map_parts = map_name.split()
            name_parts = name.split()
            map_last = map_parts[-1]
            name_last = name_parts[-1]
            # Last name match (most reliable)
            last_match = name_last == map_last
            # First name prefix match (Tim→Timothy, Timothy D.→Timothy)
            first_match = (name_parts[0].startswith(map_parts[0][:3]) or
                           map_parts[0].startswith(name_parts[0][:3]))
            if name == map_name or (last_match and first_match):
                role = map_role
                management_names.add(name)
                break

        # 2. Fallback: check title keywords in name or text
        if role == "unknown":
            if any(t in name or t in text[:150] for t in CEO_TITLES):
                role = "CEO"
                management_names.add(name)
            elif any(t in name or t in text[:150] for t in CFO_TITLES):
                role = "CFO"
                management_names.add(name)
            elif any(t in name or t in text[:150] for t in IR_TITLES):
                role = "IR"
                management_names.add(name)
            elif name.lower().startswith("operator") or name.lower() == "operator":
                role = "operator"

        # 3. If still unknown and not a known management name → analyst
        if role == "unknown" and name not in management_names:
            role = "analyst"

        speakers.append({
            "speaker": name,
            "role": role,
            "text": text,
            "word_count": len(text.split()),
        })

    return speakers


def extract_financial_numbers(text):
    """
    Extract mentioned financial metrics from text.
    Returns list of {metric, value, context} dicts.
    """
    numbers = []

    # Dollar amounts with billion
    for match in re.finditer(r'\$\s*([\d,.]+)\s*(billion|million|B\b|M\b)', text, re.IGNORECASE):
        value = match.group(1).replace(",", "")
        unit = match.group(2).lower()
        context_start = max(0, match.start() - 80)
        context_end = min(len(text), match.end() + 40)
        context = text[context_start:context_end].strip()

        numbers.append({
            "raw_value": f"${value} {unit}",
            "context": context,
        })

    # Percentage values in context
    for match in re.finditer(r'([\d.]+)\s*(?:%|percent|basis points|bps)', text, re.IGNORECASE):
        context_start = max(0, match.start() - 80)
        context_end = min(len(text), match.end() + 40)
        context = text[context_start:context_end].strip()

        numbers.append({
            "raw_value": f"{match.group(1)}{'%' if 'bps' not in match.group(0).lower() else 'bps'}",
            "context": context,
        })

    # EPS mentions
    for match in re.finditer(r'\$\s*([\d.]+)\s*(?:per\s+(?:diluted\s+)?share|EPS)', text, re.IGNORECASE):
        context_start = max(0, match.start() - 60)
        context_end = min(len(text), match.end() + 40)
        numbers.append({
            "raw_value": f"${match.group(1)} EPS",
            "context": text[context_start:context_end].strip(),
        })

    return numbers


def extract_guidance_sentences(text):
    """
    Extract forward-looking guidance sentences.
    Returns list of sentences containing guidance keywords.
    """
    sentences = re.split(r'(?<=[.!?])\s+', text)
    guidance = []

    for sentence in sentences:
        sentence_lower = sentence.lower()
        if any(kw in sentence_lower for kw in GUIDANCE_KEYWORDS):
            # Must also contain a number or percentage to be actionable
            has_number = bool(re.search(r'\$[\d,.]+|[\d.]+\s*%|[\d.]+\s*billion', sentence, re.IGNORECASE))
            guidance.append({
                "sentence": sentence.strip(),
                "has_specific_number": has_number,
                "word_count": len(sentence.split()),
            })

    return guidance


def extract_qa_topics(qa_speakers):
    """
    From Q&A speaker turns, extract analyst question topics.
    Groups by analyst and summarizes what they asked about.
    """
    qa_exchanges = []
    current_analyst = None
    current_question = ""

    for turn in qa_speakers:
        if turn["role"] == "analyst":
            if current_analyst == turn["speaker"]:
                # Same analyst follow-up question — concatenate
                current_question += " " + turn["text"]
            else:
                # New analyst — save previous and start new
                if current_analyst and current_question:
                    qa_exchanges.append({
                        "analyst": current_analyst,
                        "question_preview": current_question[:300],
                        "word_count": len(current_question.split()),
                    })
                current_analyst = turn["speaker"]
                current_question = turn["text"]
        elif turn["role"] in ["CEO", "CFO", "IR", "operator"]:
            # Skip non-analyst turns
            pass

    # Don't forget last one
    if current_analyst and current_question:
        qa_exchanges.append({
            "analyst": current_analyst,
            "question_preview": current_question[:300],
            "word_count": len(current_question.split()),
        })

    return qa_exchanges


def clean_single_transcript(transcript):
    """
    Process one raw transcript into structured format.
    """
    content = transcript.get("content", "")
    if not content:
        return None

    year = transcript["year"]
    quarter = transcript["quarter"]
    date = transcript["date"]

    # 1. Split prepared remarks vs Q&A
    segments = split_into_segments(content)

    # 2. Build role map from intro, then identify speakers
    role_map = build_role_map_from_intro(content)
    all_speakers = identify_speakers(content, role_map)

    # Build speaker map (unique speakers with roles)
    speaker_map = {}
    for s in all_speakers:
        name = s["speaker"]
        if name not in speaker_map:
            speaker_map[name] = {
                "role": s["role"],
                "total_words": 0,
                "turns": 0,
            }
        speaker_map[name]["total_words"] += s["word_count"]
        speaker_map[name]["turns"] += 1

    # 3. Extract financial numbers from prepared remarks (primary) + Q&A (secondary)
    key_numbers = extract_financial_numbers(segments["prepared_remarks"])
    qa_numbers = extract_financial_numbers(segments["q_and_a"])
    # Prepared remarks numbers first, then Q&A numbers
    key_numbers = key_numbers + qa_numbers

    # 4. Extract guidance sentences from both sections
    guidance = extract_guidance_sentences(segments["prepared_remarks"])
    guidance += extract_guidance_sentences(segments["q_and_a"])

    # 5. Extract Q&A topics
    qa_speakers = [s for s in all_speakers
                   if s["text"] in segments["q_and_a"] or
                   segments["q_and_a"].find(s["text"][:50]) != -1]
    # Simpler: split Q&A speakers by position
    qa_text = segments["q_and_a"]
    qa_all_speakers = identify_speakers(qa_text, role_map)
    qa_topics = extract_qa_topics(qa_all_speakers)

    return {
        "header": {
            "ticker": transcript.get("symbol", ""),
            "fiscal_year": year,
            "quarter": quarter,
            "date": date[:10] if date else "",
            "total_word_count": transcript.get("_word_count", len(content.split())),
            "source": transcript.get("_source", "unknown"),
        },
        "segment_split": {
            "prepared_remarks_words": segments["prepared_word_count"],
            "qa_words": segments["qa_word_count"],
            "prepared_pct": round(segments["prepared_word_count"] /
                                  max(1, segments["prepared_word_count"] + segments["qa_word_count"]) * 100),
        },
        "speaker_map": speaker_map,
        "key_numbers_mentioned": key_numbers[:30],  # cap at 30 most relevant
        "management_guidance": guidance[:15],  # cap at 15
        "qa_topics": qa_topics[:12],  # cap at 12 analyst questions
        "prepared_remarks_text": segments["prepared_remarks"],
        "qa_text": segments["q_and_a"],
    }


def main():
    if len(sys.argv) < 2:
        print("Usage: python clean_transcripts.py <TICKER> [--quarters N]")
        sys.exit(1)

    ticker = sys.argv[1].upper()
    max_quarters = 8
    if "--quarters" in sys.argv:
        idx = sys.argv.index("--quarters")
        max_quarters = int(sys.argv[idx + 1])

    # Read raw transcripts
    raw_path = os.path.join(CACHE_DIR, ticker, "earnings_call_transcripts.json")
    if not os.path.exists(raw_path):
        print(f"Error: {raw_path} not found. Run fetch_transcript_roic.py first.")
        sys.exit(1)

    with open(raw_path, "r", encoding="utf-8") as f:
        raw_transcripts = json.load(f)

    print(f"\nCleaning {len(raw_transcripts)} transcripts for {ticker}...")

    cleaned = []
    for t in raw_transcripts[:max_quarters]:
        year, quarter = t["year"], t["quarter"]
        print(f"  Processing FY{year} Q{quarter} ({t.get('_word_count', '?')} words)...")
        result = clean_single_transcript(t)
        if result:
            n_numbers = len(result["key_numbers_mentioned"])
            n_guidance = len(result["management_guidance"])
            n_qa = len(result["qa_topics"])
            print(f"    Numbers: {n_numbers}, Guidance: {n_guidance}, Q&A topics: {n_qa}")
            print(f"    Speakers: {len(result['speaker_map'])} identified")
            print(f"    Split: {result['segment_split']['prepared_pct']}% prepared / "
                  f"{100 - result['segment_split']['prepared_pct']}% Q&A")
            cleaned.append(result)
        else:
            print(f"    SKIPPED — no content")

    if not cleaned:
        print("No transcripts cleaned.")
        sys.exit(1)

    # Save cleaned output
    output_path = os.path.join(CACHE_DIR, ticker, "earnings_call_cleaned.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(cleaned, f, indent=2, ensure_ascii=False)
    print(f"\nSaved: {output_path}")

    # Also save a summary-only version (no full text, for quick LLM ingestion)
    summary = []
    for c in cleaned:
        summary.append({
            "header": c["header"],
            "segment_split": c["segment_split"],
            "speaker_map": c["speaker_map"],
            "key_numbers_count": len(c["key_numbers_mentioned"]),
            "guidance_count": len(c["management_guidance"]),
            "guidance_with_numbers": sum(1 for g in c["management_guidance"] if g["has_specific_number"]),
            "qa_topics_count": len(c["qa_topics"]),
            "key_numbers_mentioned": c["key_numbers_mentioned"][:10],  # top 10 only
            "management_guidance": [g for g in c["management_guidance"] if g["has_specific_number"]][:8],
            "qa_analyst_names": [q["analyst"] for q in c["qa_topics"]],
        })

    summary_path = os.path.join(CACHE_DIR, ticker, "earnings_call_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(f"Saved: {summary_path}")

    # Print final summary
    print(f"\n{'='*60}")
    print(f"TRANSCRIPT CLEANING SUMMARY — {ticker}")
    print(f"{'='*60}")
    for c in cleaned:
        h = c["header"]
        print(f"  FY{h['fiscal_year']} Q{h['quarter']} ({h['date']}): "
              f"{h['total_word_count']:,} words → "
              f"{len(c['key_numbers_mentioned'])} numbers, "
              f"{len(c['management_guidance'])} guidance, "
              f"{len(c['qa_topics'])} Q&A")
    print(f"\nTotal quarters: {len(cleaned)}")
    print(f"Output files:")
    print(f"  Full:    {output_path}")
    print(f"  Summary: {summary_path}")


if __name__ == "__main__":
    main()
