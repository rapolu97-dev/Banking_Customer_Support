
import requests
import pandas as pd
import time
import re

from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

START_URL = "https://www.icici.bank.in/personal-banking/help"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; FAQResearchBot/1.0)"
}

session = requests.Session()
session.headers.update(HEADERS)

visited = set()
faq_data = []

def get_page(url):
    try:
        response = session.get(url, timeout=20)
        response.raise_for_status()
        return BeautifulSoup(response.text, "html.parser")
    except requests.RequestException as e:
        print("Error:", url, e)
        return None

def clean_text(text):
    return re.sub(r"\s+", " ", text).strip()

def discover_faq_links(soup, base_url):
    links = set()

    for a in soup.find_all("a", href=True):
        href = a["href"]
        text = a.get_text(" ", strip=True)

        full_url = urljoin(base_url, href)
        parsed = urlparse(full_url)

        if parsed.netloc not in {
            "www.icici.bank.in",
            "icici.bank.in"
        }:
            continue

        if "faq" in (href + " " + text).lower():
            links.add(full_url.split("#")[0])

    return links

def extract_faqs(soup, url):
    headings = soup.find_all(["h2", "h3", "h4"])

    for heading in headings:
        question = clean_text(heading.get_text(" ", strip=True))

        # Ignore headings that are not questions
        if not question or "?" not in question:
            continue

        answer_parts = []

        for element in heading.find_all_next(
            ["h2", "h3", "h4", "p", "ul", "ol"],
            limit=30
        ):
            if element.name in ["h2", "h3", "h4"]:
                break

            text = clean_text(element.get_text(" ", strip=True))

            if text:
                answer_parts.append(text)

        answer = clean_text(" ".join(answer_parts))

        if answer:
            faq_data.append({
                "question": question,
                "answer": answer
            })

def scrape():
    home = get_page(START_URL)

    if not home:
        return

    faq_links = discover_faq_links(home, START_URL)

    print("FAQ pages discovered:", len(faq_links))

    for url in sorted(faq_links):
        if url in visited:
            continue

        visited.add(url)
        print("Scraping:", url)

        soup = get_page(url)

        if soup:
            extract_faqs(soup, url)

        time.sleep(2)

    # Remove duplicate question-answer pairs
    df = pd.DataFrame(faq_data)

    if not df.empty:
        df["question_key"] = (
            df["question"].str.lower().str.strip()
        )

        df = df.drop_duplicates(
            subset=["question_key", "answer"]
        )

        df = df[["question", "answer"]]

        df.to_csv(
            "icici_bank_faqs.csv",
            index=False,
            encoding="utf-8-sig"
        )

        print("Total FAQs:", len(df))
        print("Saved: icici_bank_faqs.csv")

    else:
        print("No FAQs extracted. Check page structure.")

if __name__ == "__main__":
    scrape()
