from dotenv import load_dotenv
import os

load_dotenv(".env")


import requests
import xml.etree.ElementTree as ET
from urllib.parse import quote
import re
from openai import OpenAI

def clean_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text or "")
    return re.sub(r"\s+", " ", text).strip()

def fetch_google_news_rss(topic: str, limit: int = 8):
    url = f"https://news.google.com/rss/search?q={quote(topic)}&hl=en-US&gl=US&ceid=US:en"
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()

    root = ET.fromstring(resp.text)
    channel = root.find("channel")
    items = channel.findall("item") if channel is not None else []

    results = []
    for item in items[:limit]:
        title = item.findtext("title", default="(no title)")
        link = item.findtext("link", default="")
        pub_date = item.findtext("pubDate", default="")
        desc = item.findtext("description", default="")
        results.append({
            "title": clean_html(title),
            "link": link,
            "pub_date": pub_date,
            "description": clean_html(desc),
        })

    return results

def generate_briefing(topic: str, articles: list[dict]) -> str:
    client = OpenAI()

    evidence_lines = []
    for i, a in enumerate(articles, start=1):
        evidence_lines.append(
            f"{i}) {a['title']} ({a['pub_date']})\n"
            f"Snippet: {a.get('description','')}\n"
            f"Source: {a['link']}"
        )

    evidence = "\n\n".join(evidence_lines)

    prompt = f"""
You are a concise, high-signal intelligence analyst.
Prioritize what moved markets, what changed expectations, and what investors are reacting to.
Avoid repeating similar headlines.
Synthesize themes rather than listing duplicates.
Be analytical, not just descriptive. Use ONLY the provided evidence. If multiple articles report the same development, summarize it once.
Focus on shifts in expectations, guidance, or sentiment.. Create a concise intelligence briefing on: "{topic}"

Use ONLY the provided evidence.
Constraints:
- Be concise.
- No more than 5 bullets in Recent Developments.
- No more than 3 bullets in Emerging Trends.
- No more than 4 bullets in What To Watch.
- Start with "Key Takeaways" (exactly 3 bullets).
- If you cite a source in text, it must appear in Sources.

Market Sentiment:
...

Output format:

Topic: {topic}

Overview (5-7 sentences):
...

Recent Developments: max 5 bullet 
- ...

Emerging Trends: max 3 bullets
- ...

Why This Matters:
- ...

Narrative Shift:
- What changed from prior expectations?

What To Watch (next 1-2 weeks):max 4 bullets
- Key events
- Guidance updates
- Regulatory decisions
- Earnings follow-ups

Numbers & Facts:
- ...

Sources:
- Title — Link

EVIDENCE:
{evidence}
"""

    response = client.responses.create(
        model="gpt-5-mini",
        input=prompt
    )

    return response.output_text

def main():
    topic = input("Enter a topic you’re curious about: ").strip()
    if not topic:
        print("Please enter a topic.")
        return

    print(f"\nFetching articles for: {topic}...\n")

    try:
        articles = fetch_google_news_rss(topic, limit=8)

        if not articles:
            print("No results found.")
            return

        print("Generating AI briefing...\n")
        print("=" * 60)

        briefing = generate_briefing(topic, articles)
        print(briefing)

    except Exception as e:
        print("Error:", e)

if __name__ == "__main__":
    main()
  