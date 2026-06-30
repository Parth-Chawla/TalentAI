"""
Search service — uses DuckDuckGo (no API key needed).
Fallback: SerpAPI if SERPAPI_KEY is set.
"""
import asyncio
import re
from typing import List, Dict, Any, Optional
import httpx
from bs4 import BeautifulSoup
from app.core.config import settings
from app.schemas.schemas import ParsedRequirements


# ── DuckDuckGo ────────────────────────────────────────────────
async def search_duckduckgo(query: str, max_results: int = 5) -> List[Dict]:
    try:
        from duckduckgo_search import DDGS
        loop = asyncio.get_event_loop()

        def _search():
            with DDGS() as ddgs:
                return list(ddgs.text(query, max_results=max_results))

        results = await loop.run_in_executor(None, _search)
        return [
            {
                "url": r.get("href", ""),
                "title": r.get("title", ""),
                "content": r.get("body", ""),
            }
            for r in results if r.get("href")
        ]
    except Exception as e:
        print(f"DuckDuckGo error for '{query}': {e}")
        return []


# ── SerpAPI / Serper fallback ─────────────────────────────────
async def search_serpapi(query: str) -> List[Dict]:
    if not settings.SERPAPI_KEY:
        return []
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            # Try Serper first
            resp = await client.post(
                "https://google.serper.dev/search",
                headers={"X-API-KEY": settings.SERPAPI_KEY, "Content-Type": "application/json"},
                json={"q": query, "num": 5},
            )
            if resp.status_code == 200:
                data = resp.json()
                return [
                    {"url": r.get("link", ""), "title": r.get("title", ""), "content": r.get("snippet", "")}
                    for r in data.get("organic", [])
                ]
            # Fall back to SerpAPI
            resp2 = await client.get(
                "https://serpapi.com/search",
                params={"api_key": settings.SERPAPI_KEY, "q": query, "num": 5, "engine": "google"},
            )
            data2 = resp2.json()
            return [
                {"url": r.get("link", ""), "title": r.get("title", ""), "content": r.get("snippet", "")}
                for r in data2.get("organic_results", [])
            ]
    except Exception as e:
        print(f"Search API error for '{query}': {e}")
        return []


# ── Scraper ────────────────────────────────────────────────────
async def scrape_page(url: str) -> str:
    headers = {"User-Agent": "Mozilla/5.0 (compatible; TalentAI/1.0)"}
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            resp = await client.get(url, headers=headers)
            soup = BeautifulSoup(resp.text, "lxml")
            for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
                tag.decompose()
            return soup.get_text(separator=" ", strip=True)[:3000]
    except Exception:
        return ""


# ── Skills ─────────────────────────────────────────────────────
COMMON_SKILLS = [
    "Python", "JavaScript", "TypeScript", "Java", "Go", "Rust", "C++", "C#", "PHP", "Ruby",
    "React", "Next.js", "Vue", "Angular", "Node.js", "Express", "FastAPI", "Django", "Flask",
    "LangChain", "RAG", "LLM", "GPT", "Ollama", "Transformers", "Hugging Face",
    "TensorFlow", "PyTorch", "Scikit-learn", "Keras", "OpenCV", "YOLO",
    "PostgreSQL", "MongoDB", "Redis", "Cassandra", "MySQL", "SQLite",
    "Docker", "Kubernetes", "AWS", "GCP", "Azure", "Terraform", "CI/CD", "GitHub Actions",
    "Vector Database", "Pinecone", "Weaviate", "Chroma", "Qdrant", "FAISS",
    "GraphQL", "REST", "gRPC", "Kafka", "Spark", "Airflow",
    "NLP", "Computer Vision", "MLOps", "DataOps", "Data Science",
    "Figma", "Tailwind", "Flutter", "Swift", "Kotlin", "Android",
]


# ── Junk filter ────────────────────────────────────────────────
JUNK_TITLE_PATTERNS = [
    r"^(best|top|free|learn|guide|tutorial|course|training|jobs?|hiring|how to|what is|intro|full guide|advance|entry level)",
    r"(job board|job listing|job posting|online training|online course|certification|bootcamp)",
    r"^\d+\s+(best|top|ways|tips|tools)",
    r"^(topics?|tags?|categories|index|home|about|contact|blog|news|resources?)$",
]

JUNK_DOMAINS = [
    "udemy.com", "coursera.org", "youtube.com", "indeed.com", "glassdoor.com",
    "leetcode.com", "hackerrank.com", "stackoverflow.com/questions",
    "geeksforgeeks.org", "w3schools.com", "tutorialspoint.com",
    "python.org", "wikipedia.org", "reddit.com/r/",
    "amazon.com", "flipkart.com", "naukri.com", "monster.com",
]


def _is_junk(result: Dict) -> bool:
    url = result.get("url", "").lower()
    title = result.get("title", "").lower().strip()
    if any(d in url for d in JUNK_DOMAINS):
        return True
    for pat in JUNK_TITLE_PATTERNS:
        if re.search(pat, title, re.IGNORECASE):
            return True
    is_person_url = any([
        "linkedin.com/in/" in url,
        "linkedin.com/posts/" in url,   # hiring posts
        "github.com/" in url and url.count("/") <= 4,
        "wellfound.com/u/" in url,
        "dev.to/" in url,
    ])
    if not is_person_url:
        words = title.split()
        looks_like_name = (
            2 <= len(words) <= 5
            and all(w[0].isupper() for w in words[:2] if w)
            and not any(c.isdigit() for c in title)
        )
        if not looks_like_name:
            return True
    return False


# ── LinkedIn post commenter extractor ─────────────────────────
def extract_commenters_from_post(result: Dict) -> List[Dict]:
    """
    Extract ALL people who expressed interest in a LinkedIn hiring post.
    Works on both Google snippet and scraped page content.
    Returns a list of candidate dicts.
    """
    url = result.get("url", "")
    title = result.get("title", "")
    snippet = result.get("content", "")
    scraped = result.get("scraped_content", "")  # Level 2: full page text

    # Use scraped content if available, otherwise snippet
    text = scraped if scraped else snippet

    # Extract company posting the job
    company = None
    m = re.match(r"^([A-Z][a-zA-Z\s&]{2,40}?)\s+on LinkedIn", title)
    if m:
        company = m.group(1).strip()

    interest_signals = [
        "interested", "i'm interested", "i am interested",
        "would love to", "please consider me", "looking for opportunities",
        "open to work", "applying for", "love to join", "great opportunity",
        "sounds like me", "this is me", "perfect for me",
    ]

    skills = _extract_skills(text)
    candidates = []
    seen_names = set()

    # Split into sentences and scan each
    sentences = re.split(r"[.!?\n]", text)
    for i, sentence in enumerate(sentences):
        lower = sentence.lower()
        if not any(sig in lower for sig in interest_signals):
            continue

        # Look for "Name: comment" pattern (common in LinkedIn snippets)
        name_colon = re.match(r"^\s*([A-Z][a-z]+(?:\s[A-Z][a-z]+){1,2})\s*:", sentence)
        if name_colon:
            name = name_colon.group(1).strip()
        else:
            # Look for capitalized name anywhere in sentence
            name_match = re.search(r"([A-Z][a-z]+(?:\s[A-Z][a-z]+){1,2})", sentence)
            name = name_match.group(1).strip() if name_match else None

        # Also check previous sentence for name (comment format: Name then interest signal)
        if not name and i > 0:
            prev = sentences[i - 1].strip()
            name_match = re.match(r"^([A-Z][a-z]+(?:\s[A-Z][a-z]+){1,2})$", prev)
            if name_match:
                name = name_match.group(1)

        if not name or name in seen_names or len(name) < 4:
            continue

        seen_names.add(name)
        location = _extract_location(sentence + " " + (sentences[i-1] if i > 0 else ""))
        experience = _extract_experience(sentence)

        candidates.append({
            "name": name,
            "current_role": _extract_role(sentence, text),
            "company": None,
            "location": location,
            "skills": skills,
            "experience_years": experience,
            "sources": ["LinkedIn Post"],
            "profile_links": {"LinkedIn Post": url},
            "summary": f"Expressed interest in {company or 'a'} hiring post for this role.",
            "recent_activity": f"Commented on LinkedIn hiring post by {company or 'a company'}: '{sentence.strip()[:100]}'",
            "domain_expertise": [],
            "is_open_to_work": True,
            "raw_data": result,
        })

    return candidates

# ── Candidate extractor ────────────────────────────────────────
def extract_candidate_from_result(result: Dict) -> Optional[Dict]:
    url = result.get("url", "")
    title = result.get("title", "")
    content = result.get("content", "")
    full = f"{title} {content}"

    # Handle LinkedIn hiring posts differently — return first commenter
    # (discover_candidates handles the full list via extract_all_from_post)
    if "linkedin.com/posts" in url:
        commenters = extract_commenters_from_post(result)
        return commenters[0] if commenters else None

    source = "Web"
    if "linkedin.com/in" in url:
        source = "LinkedIn"
    elif "github.com" in url and "/in/" not in url:
        source = "GitHub"
    elif "wellfound.com" in url or "angel.co" in url:
        source = "Wellfound"
    elif "dev.to" in url:
        source = "Dev.to"
    elif "medium.com" in url:
        source = "Medium"

    name = _extract_name(title, url, source)
    if not name or len(name) < 3:
        return None

    return {
        "name": name,
        "current_role": _extract_role(title, full),
        "company": _extract_company(full),
        "location": _extract_location(full),
        "skills": _extract_skills(full),
        "experience_years": _extract_experience(full),
        "sources": [source],
        "profile_links": {source: url} if url else {},
        "summary": content[:500] if content else None,
        "recent_activity": _extract_activity(full),
        "domain_expertise": [],
        "is_open_to_work": _is_open_to_work(full),
        "raw_data": result,
    }


def _extract_name(title: str, url: str, source: str) -> Optional[str]:
    if source == "LinkedIn":
        parts = re.split(r"\s*[-|]\s*", title)
        if parts:
            candidate = parts[0].strip()
            words = candidate.split()
            if 2 <= len(words) <= 4 and all(w[0].isupper() for w in words if w):
                return candidate
        m = re.search(r"linkedin\.com/in/([^/?]+)", url)
        if m:
            slug = re.sub(r"-[a-z0-9]{6,}$", "", m.group(1))
            name = slug.replace("-", " ").title()
            if len(name.split()) >= 2:
                return name
    elif source == "GitHub":
        m = re.search(r"\(([^)]{3,40})\)", title)
        if m:
            return m.group(1).strip()
        m = re.search(r"github\.com/([^/?]+)", url)
        if m:
            return m.group(1)
    elif source in ("Dev.to", "Medium"):
        parts = re.split(r"\s*[-|–]\s*", title)
        if parts and len(parts[-1].split()) <= 4:
            return parts[-1].strip()
    m = re.match(r"^([A-Z][a-z]+(?:\s[A-Z][a-z]+){1,2})", title)
    if m:
        return m.group(1)
    return None


def _extract_skills(text: str) -> List[str]:
    text_lower = text.lower()
    return list(dict.fromkeys(s for s in COMMON_SKILLS if s.lower() in text_lower))[:12]


def _extract_location(text: str) -> Optional[str]:
    patterns = [
        r"\b(Bangalore|Bengaluru|Mumbai|Delhi|Hyderabad|Chennai|Pune|Kolkata|Noida|Gurgaon)\b",
        r"\b(San Francisco|New York|London|Berlin|Singapore|Toronto|Sydney|Austin|Seattle)\b",
        r"\b(Remote|Work from home|WFH)\b",
        r"(?:based in|located in|living in|from)\s+([A-Z][a-z]+(?:,\s*[A-Z][a-z]+)?)",
        r"([A-Z][a-z]+,\s*(?:India|USA|UK|Germany|Canada|Australia|Singapore))",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            return (m.group(1) if m.lastindex else m.group(0)).strip()
    return None


def _extract_experience(text: str) -> float:
    for pat in [
        r"(\d+)\+?\s*years?\s*(?:of\s*)?experience",
        r"(\d+)\s*yrs?\s*(?:of\s*)?(?:experience|exp)",
        r"experience[:\s]+(\d+)\+?\s*years?",
    ]:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            return float(m.group(1))
    return 0.0


def _extract_role(title: str, text: str) -> Optional[str]:
    role_kws = ["Engineer", "Developer", "Scientist", "Analyst", "Architect",
                "Manager", "Lead", "Director", "Researcher", "Consultant", "Designer"]
    parts = re.split(r"\s*[-|]\s*", title)
    for part in parts[1:]:
        part = part.replace("| LinkedIn", "").replace("| GitHub", "").strip()
        if any(k in part for k in role_kws) and len(part) < 80:
            return part.split(" at ")[0].strip()
    for kw in role_kws:
        m = re.search(rf"(?:Senior|Junior|Lead|Staff|Principal)?\s*\w+\s*{kw}", text)
        if m:
            return m.group(0).strip()
    return None


def _extract_company(text: str) -> Optional[str]:
    m = re.search(r"\bat\s+([A-Z][a-zA-Z0-9\s&]{2,30}?)(?:\s*[|,.\n]|\s+(?:as|since|from)\b)", text)
    return m.group(1).strip() if m else None


def _extract_activity(text: str) -> Optional[str]:
    for pat in [
        r"(open[- ]source contribution[^.]{0,80})",
        r"(recently\s+(?:built|published|released|contributed)[^.]{0,80})",
        r"(contributed to[^.]{20,80})",
    ]:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            return m.group(1).strip()[:150]
    return None


def _is_open_to_work(text: str) -> Optional[bool]:
    lower = text.lower()
    if any(p in lower for p in ["open to work", "open to opportunities", "looking for", "available for", "#opentowork"]):
        return True
    return None


# ── LinkedIn post scraper (Level 2) ───────────────────────────
async def scrape_linkedin_post(url: str) -> str:
    """
    Attempt to fetch a public LinkedIn post page.
    Works ~30% of the time before LinkedIn blocks — best effort.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "lxml")
                for tag in soup(["script", "style", "nav", "footer", "header"]):
                    tag.decompose()
                text = soup.get_text(separator=" ", strip=True)
                # Focus on comments section
                if "comment" in text.lower():
                    idx = text.lower().find("comment")
                    return text[max(0, idx-200):idx+3000]
                return text[:3000]
    except Exception:
        pass
    return ""


# ── Main discovery ─────────────────────────────────────────────
async def discover_candidates(
    queries: List[str],
    requirements: ParsedRequirements,
) -> List[Dict]:
    all_raw = []
    for i, query in enumerate(queries):
        if i > 0:
            await asyncio.sleep(1.5)
        results = await search_duckduckgo(query, max_results=5)
        if not results:
            results = await search_serpapi(query)
        all_raw.extend(results)

    # Deduplicate and filter junk
    seen_urls: set = set()
    unique_raw = []
    for r in all_raw:
        url = r.get("url", "")
        if url and url not in seen_urls and not _is_junk(r):
            seen_urls.add(url)
            unique_raw.append(r)

    # For LinkedIn posts: scrape for more comments (Level 2)
    for r in unique_raw:
        if "linkedin.com/posts" in r.get("url", ""):
            scraped = await scrape_linkedin_post(r["url"])
            if scraped:
                r["scraped_content"] = scraped
                print(f"Scraped LinkedIn post: {r['url'][:60]} ({len(scraped)} chars)")

    # Extract candidates — LinkedIn posts yield multiple commenters
    candidates = []
    for r in unique_raw:
        url = r.get("url", "")
        if "linkedin.com/posts" in url:
            # Extract ALL commenters from this post
            commenters = extract_commenters_from_post(r)
            candidates.extend(commenters)
        else:
            c = extract_candidate_from_result(r)
            if c:
                candidates.append(c)

    # Deduplicate by name
    seen_names: set = set()
    unique_candidates = []
    for c in candidates:
        name = c.get("name", "").lower()
        if name and name not in seen_names:
            seen_names.add(name)
            unique_candidates.append(c)

    return unique_candidates