from dotenv import load_dotenv
import os
import requests
import xml.etree.ElementTree as ET
from urllib.parse import quote
from openai import OpenAI

load_dotenv(".env")


def fetch_google_news_rss(query: str, limit: int = 8):
    encoded_query = quote(query)
    url = f"https://news.google.com/rss/search?q={encoded_query}"
    response = requests.get(url, timeout=20)
    response.raise_for_status()

    root = ET.fromstring(response.content)

    articles = []
    for item in root.findall(".//item")[:limit]:
        articles.append({
            "title": item.findtext("title") or "",
            "link": item.findtext("link") or "",
            "pub_date": item.findtext("pubDate") or "",
            "description": item.findtext("description") or "",
        })

    return articles


def _style_instructions(style: str) -> str:
    style = (style or "Concise").lower()
    if style == "deep dive":
        return (
            "Write a deeper briefing with more nuance, but stay high-signal. "
            "Still avoid repeating similar points."
        )
    if style == "analytical":
        return (
            "Be analytical and inference-driven, but do not invent facts. "
            "Call out uncertainty when evidence is thin."
        )
    # default: concise
    return "Be very concise and high-signal. Avoid repetition."


def _prompt_for_mode(mode: str, topic: str, evidence: str, style: str) -> str:
    mode = (mode or "markets").lower()
    style_rules = _style_instructions(style)

    if mode == "sports":
        return f"""
You are a sports desk editor writing a fast, high-signal sports briefing.
{style_rules}

Use ONLY the provided evidence (headlines/snippets/links). Do NOT invent scores, injuries, or stats unless present in evidence.

Output format (use markdown headings exactly):

## Topic
{topic}

## Quick Recap (3-5 sentences)
...

## Key Takeaways (3 bullets)
- ...
- ...
- ...

## What To Watch (next 1-2 weeks) (3-5 bullets)
- ...

## Sources (top 5)
- Title — Link

EVIDENCE:
{evidence}
"""

    if mode == "curiosity":
        return f"""
You are a clear, curious explainer.
{style_rules}

Use ONLY the provided evidence for claims about "what's happening now."
You MAY add a short background explanation, but label it explicitly as "Background (general context)" and keep it timeless (no recent claims).

Output format (use markdown headings exactly):

## Topic
{topic}

## What’s New (based on sources)
(3-6 bullets)
- ...
- ...

## Background (general context)
(4-6 sentences, timeless explanation)
...

## Key Questions to Explore Next (3-5 bullets)
- ...

## Sources (top 5)
- Title — Link

EVIDENCE:
{evidence}
"""

    # default: markets
    return f"""
You are a concise, high-signal markets intelligence analyst.
{style_rules}

Use ONLY the provided evidence. Avoid repeating similar headlines. Synthesize.

Output format (use markdown headings exactly):

## Topic
{topic}

## Overview (3-5 sentences)
...

## Key Takeaways (3 bullets)
- ...
- ...
- ...

## Narrative Shift
- Prior expectation:
- What changed:

## What To Watch (next 1-2 weeks) (3-5 bullets)
- ...

## Numbers & Facts (only if in evidence)
- ...

## Sources (top 5)
- Title — Link

EVIDENCE:
{evidence}
"""


def generate_briefing(topic: str, articles: list[dict], mode: str, style: str) -> str:
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    evidence_lines = []
    for i, a in enumerate(articles, start=1):
        evidence_lines.append(
            f"{i}) {a['title']} ({a['pub_date']})\n"
            f"Snippet: {a.get('description','')}\n"
            f"Source: {a['link']}"
        )
    evidence = "\n\n".join(evidence_lines)

    prompt = _prompt_for_mode(mode=mode, topic=topic, evidence=evidence, style=style)

    response = client.responses.create(
        model="gpt-5-mini",
        input=prompt,
    )
    return response.output_text


def run_topic(topic: str, mode: str = "markets", max_articles: int = 8, style: str = "Concise") -> str:
    articles = fetch_google_news_rss(topic, limit=max_articles)
    if not articles:
        return "No results found."

    briefing = generate_briefing(topic=topic, articles=articles, mode=mode, style=style)
    return briefing