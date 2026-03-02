"""generate_brief.py — Use Claude to turn raw article data into an HTML email brief."""

import anthropic
from datetime import datetime


def generate_html_brief(articles_by_topic: dict[str, list[dict]], subject: str) -> str:
    """
    Pass the fetched articles to Claude and get back a clean HTML email.

    Args:
        articles_by_topic: Mapping of topic -> list of article dicts
        subject: The email subject line (used as the H1 heading)

    Returns:
        A complete HTML string ready to send as an email body.
    """
    client = anthropic.Anthropic()

    now = datetime.now()
    date_str = now.strftime("%A, %B %-d")        # e.g. "Sunday, March 1"
    time_str = now.strftime("%-I:%M %p")          # e.g. "7:04 AM"
    datetime_str = f"{date_str} · {time_str}"    # e.g. "Sunday, March 1 · 7:04 AM"

    # Build a plain-text representation of the articles for Claude to work with
    articles_text = _format_articles_for_prompt(articles_by_topic)

    system_prompt = (
        "You are an expert newsletter writer. Your job is to turn a list of news "
        "articles into a clean, readable HTML email digest. Follow the instructions "
        "precisely and output ONLY valid HTML — no markdown fences, no explanation."
    )

    user_prompt = f"""Create an HTML email digest with the subject "{subject}".

Structure requirements:
- A top-level <h1> with the subject line, followed by a date/time subtitle showing
  exactly this string (do not reformat it): {datetime_str}
- One section per topic, each introduced by a small all-caps topic eyebrow label
- Each article rendered as a self-contained card containing:
    1. Headline — plain text, bold, not a link
    2. One-sentence summary of the article
    3. A source line — THIS IS MANDATORY FOR EVERY SINGLE ARTICLE, NO EXCEPTIONS:
       the word "SOURCE" in tiny tracked caps, then the publication name as a
       hyperlink to the article URL, opening in a new tab. Never omit this line.
- A short footer noting this digest was AI-generated

CSS and font requirements:
- Use a <style> block inside <head> for all rules, with class-based selectors
- ALSO duplicate the most critical layout rules as inline styles on the same elements,
  as a fallback for email clients that strip <style> blocks
- Primary font stack: 'Avenir Next', 'Avenir', -apple-system, BlinkMacSystemFont,
  'Segoe UI', sans-serif — apply to the entire document via body and the wrapper
- Accent colour: #1A1A2E (deep navy) for eyebrow labels; #4A90D9 (calm blue) for
  the SOURCE label and source link hover state; default link colour #4A90D9
- Do NOT use warm oranges or browns — palette is white, near-black, navy, and calm blue only

Layout and visual design:
- Background: #F8F8F8 outer, #FFFFFF email body
- Max width 600 px, centered, 40 px horizontal padding, 48 px top/bottom padding
- Article cards: NO border-left, NO box shadows — just generous vertical spacing
  (28 px gap between cards) and a ultra-thin 1 px #EEEEEE bottom border on each card
- Section label: 18 px, font-weight 700, color #4A90D9 (calm blue), NOT all-caps, no
  letter-spacing — styled like a strong subheading, not a tiny eyebrow; margin-bottom
  20 px; each section (except the first) preceded by a 1 px #E8E8E8 full-width rule
- Headline: 18 px, font-weight 700, color #111111, line-height 1.4, margin-bottom 8 px
- Summary: 15 px, font-weight 400, color #444444, line-height 1.7, margin-bottom 10 px
- Source line: 11 px, "SOURCE" in letter-spacing 1.5 px color #999999, publication
  name as a plain underline link in #4A90D9
- Footer: 12 px, centered, color #BBBBBB, padding-top 32 px, border-top 1 px #EEEEEE

Here are the articles, grouped by topic:

{articles_text}

Output the complete HTML document now. Start with <!DOCTYPE html>."""

    # Use streaming + get_final_message to avoid timeouts on long outputs
    with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=16000,
        thinking={"type": "adaptive"},
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    ) as stream:
        response = stream.get_final_message()

    # Extract the text block (adaptive thinking may also return a thinking block)
    for block in response.content:
        if block.type == "text":
            return block.text.strip()

    raise RuntimeError("Claude returned no text content.")


def _format_articles_for_prompt(articles_by_topic: dict[str, list[dict]]) -> str:
    """Convert the articles dict into a readable plain-text block for the prompt."""
    lines: list[str] = []
    for topic, articles in articles_by_topic.items():
        lines.append(f"## {topic.upper()}")
        if not articles:
            lines.append("  (no articles found)")
        for i, article in enumerate(articles, start=1):
            lines.append(f"  {i}. Title: {article['title']}")
            lines.append(f"     Source: {article['source']}")
            lines.append(f"     URL: {article['url']}")
            if article["description"]:
                lines.append(f"     Description: {article['description']}")
        lines.append("")
    return "\n".join(lines)
