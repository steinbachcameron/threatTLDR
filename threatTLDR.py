from flask import Flask, render_template, request
import feedparser
from datetime import datetime

app = Flask(__name__)

# --- Configuration ---
# Using RSS/Atom feeds is the most reliable way to ingest structured, repetitive news data.
# NOTE: If these feeds break or change URLs, they must be updated here.
NEWS_FEEDS = {
    "Bleeping Computer": "https://www.bleepingcomputer.com/feed/",
    "Cybernews": "https://cybernews.com/feed/news/",
}

def fetch_and_parse_feed(feed_url, source_name):
    """Fetches content from an RSS feed and returns a list of structured articles."""
    try:
        # Use feedparser to handle the parsing logic
        feed = feedparser.parse(feed_url)
        articles = []
        
        # We limit to the top N entries to ensure quick execution and relevance.
        # A real tool might paginate through all entries.
        for entry in feed.entries[:5]: 
            title = entry.get('title', 'No Title')
            # Summary can come from summary or description field, prioritizing summary
            summary = entry.get('summary', entry.get('description', 'No summary provided.')[:300] + '...')
            link = entry.get('link', '#')
            # Use the publication/update date; take the first 10 characters for uniform display.
            published = entry.get('published', entry.get('updated', datetime.now().strftime('%Y-%m-%d')))
            
            articles.append({
                "source": source_name,
                "title": title,
                "summary": summary,
                "url": link,
                "date": published[:10]
            })
        return articles, None

    except Exception as e:
        return None, f"Error fetching/parsing {source_name} feed: {type(e).__name__}: {e}"

def generate_summary(all_articles):
    """
    Generates the overall 'tl;dr' summary by analyzing top keywords across all articles. 
    (REAL-WORLD NOTE: This function should be replaced by an external LLM API call 
    for accurate, high-quality synthesis.)
    """
    if not all_articles:
        return "All configured news feeds failed to deliver articles. Check the failure reports below for specific feed URL issues.", []
    
    # Simple, deterministic 'tl;dr' logic based on keywords
    theme_counts = {}
    major_theories = set()

    for art in all_articles:
        summary = art['summary'].lower()
        if 'ransomware' in summary or 'breach' in summary:
            theme_counts['Breach/Ransomware'] = theme_counts.get('Breach/Ransomware', 0) + 1
            major_theories.add("High-profile breaches and ransomware campaigns.")
        if 'cve' in summary or 'vulnerability' in summary:
            theme_counts['CVE/Vulnerability'] = theme_counts.get('CVE/Vulnerability', 0) + 1
            major_theories.add("Newly disclosed CVEs and unpatched vulnerabilities.")
        if 'supply chain' in summary and 'software' in summary:
            theme_counts['Supply Chain'] = theme_counts.get('Supply Chain', 0) + 1
            major_theories.add("Supply chain compromises in software dependencies.")

    # Select top 3 themes
    sorted_themes = sorted(theme_counts.items(), key=lambda item: item[1], reverse=True)
    top_themes = [t[0] for t in sorted_themes[:3]] if sorted_themes else []

    final_summary = f"The current threat landscape is dominated by concerns around:\n\n* {', '.join(top_themes) if top_themes else 'various unknown threat vectors.'}\n* Key areas of concern highlighted include: {'; '.join(major_theories) if major_theories else 'no dominant patterns detected today.'}\n* The persistent threat remains third-party dependencies and rapid exploitation of critical CVEs."

    return final_summary, all_articles

@app.route('/', methods=['GET'])
def index():
    print("--- Starting Cybersecurity Feed Scrape ---")
    all_data = []
    failure_messages = []

    for name, url in NEWS_FEEDS.items():
        articles, error = fetch_and_parse_feed(url, name)
        if articles:
            for article in articles:
                all_data.append(article)
            print(f"SUCCESS: Successfully scraped {len(articles)} articles from {name}.")
        else:
            failure_messages.append(error)
            print(f"FAILURE: Failed retrieving data for {name}. Error: {error}")

    tl_dr_summary, processed_articles = generate_summary(all_data)
    
    # Pass failure message to the template for debugging visibility
    return render_template('index_final.html', 
                           summary=tl_dr_summary, 
                           articles=processed_articles,
                           failure_reports=failure_messages)

if __name__ == '__main__':
    print("===========================================================")
    print("Web scraper initialized. Starting feed-based scrape process...")
    print("===========================================================")
    # Running with debug=False makes it slightly more stable for general scripts.
    app.run(host='0.0.0.0', port=5000, debug=False)
