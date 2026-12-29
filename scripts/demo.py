"""Offline demo: ingest 6 short docs I wrote, ask labelled questions, measure hits."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from document_qa_api.api import DocumentQA

DOCS = {
    "fees": "The flagship website package starts at 2800 dollars. The care plan "
            "costs 250 dollars per month and includes hosting updates and support.",
    "timeline": "A typical website project takes four to six weeks from kickoff "
                "to launch depending on how fast content and photos are provided.",
    "warranty": "Every build includes a 90 day warranty covering bug fixes. "
                "New features requested after launch are quoted separately.",
    "hosting": "Sites run on managed cloud hosting with daily backups, SSL "
               "certificates and uptime monitoring included in the care plan.",
    "booking": "The booking system lets customers reserve appointments online, "
               "sends reminder emails, and syncs with the owner calendar.",
    "seo": "Local search optimisation covers Google Business Profile setup, "
           "service area pages, and review requests so nearby customers find you.",
}
QUESTIONS = [
    ("How much does the care plan cost per month?", "fees"),
    ("How long does a website project take to launch?", "timeline"),
    ("What does the warranty cover?", "warranty"),
    ("Are daily backups and SSL included in hosting?", "hosting"),
    ("Can customers book appointments online with reminders?", "booking"),
    ("How do nearby customers find the business on Google?", "seo"),
]

def main():
    qa = DocumentQA()
    for doc_id, text in DOCS.items():
        status, payload = qa.handle("POST", "/documents", {"doc_id": doc_id, "text": text})
        assert status == 201, payload
    print(f"Document Q&A demo: {len(DOCS)} docs ingested, "
          f"{qa.handle('GET', '/health')[1]['chunks']} chunks indexed")
    hits = 0
    for question, expected_doc in QUESTIONS:
        status, payload = qa.handle("POST", "/ask", {"question": question})
        top = payload["passages"][0] if payload["passages"] else None
        ok = bool(top) and top["doc_id"] == expected_doc
        hits += ok
        print(f"  [{'HIT' if ok else 'MISS'}] {question}")
        if top:
            print(f"        {top['citation']} score={top['score']:.3f} {top['text'][:80]}...")
    print(f"\nRetrieval: top-1 hit on {hits}/{len(QUESTIONS)} labelled questions "
          f"({hits / len(QUESTIONS):.1%})")

if __name__ == "__main__":
    main()
