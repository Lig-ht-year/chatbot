import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from openai import OpenAI
from sentence_transformers import SentenceTransformer
import faiss
import re
import io
import random
from urllib.parse import urlparse
import os
from difflib import SequenceMatcher
from PyPDF2 import PdfReader
from autocorrect import Speller
from dotenv import load_dotenv

# ============ SETUP ============
load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

embedder = SentenceTransformer("all-MiniLM-L6-v2")
spell = Speller()


# Conversational memory
conversation_history = []
CUTOFF_DATA_2024_2025 = {
    "KNUST": {
        "Petroleum Engineering": 6,
        "Civil Engineering": 7,
        "Economics": 10,
        "Geomatic Engineering": 9,
        "Aerospace Engineering": 7,
        "BSc Agricultural Engineering": 13,
        "Automobile Engineering": 10,
        "Biomedical Engineering": 6,
        "Chemical Engineering": 7,
        "Computer Engineering": 6,
        "Electrical/Electronic Engineering": 6,
        "Geological Engineering": 8,
        "Industrial Engineering": 10,
        "Marine Engineering": 9,
        "BSc Materials Engineering": 10,
        "Mechanical Engineering": 7,
        "Metallurgical Engineering": 11,
        "Petrochemical Engineering": 7,
        "Telecommunication Engineering": 6,
        "Dental Surgery (BDS) (fee paying only)": 6,
        "Doctor of Veterinary Medicine (DVM)": 10,
        "Disability and Rehabilitation Studies": 13,
        "Herbal Medicine": 14,
        "Human Biology(Medicine)": 6,
        "Midwifery": 8,
        "Physiotherapy and Sports Science": 12,
        "Pharmacy": 6,
        "BA. Akan Language and Culture": 22,
        "BA. Economics": 10,
        "BA. English": 13,
        "BA. French and Francophone Studies": 14,
        "BA. Geography and Rural Development": 10,
        "BA. History": 15,
        "BA. Linguistics": 15,
        "BA. Media and Communication Studies": 9,
        "BA. Political Studies": 9,
        "Bachelor of Public Administration": 11,
        "BA. Religious Studies (BA. Religion and Human Development)": 20,
        "BA. Sociology": 11,
        "BA. Social Work": 11,
        "BSc. Business Administration (Human Resource Mgt./Management)": 7,
        "BSc. Business Administration (Marketing/International Business)": 9,
        "BSc. Business Administration (Accounting/Banking and Finance)": 7,
        "BSc. Business Adm. (Logistics and Supply Chain Mgt/Bus. Info. Tech.)": 8,
        "BSc. Hospitality and Tourism Management": 10,
        "LLB": 6,
        "Biochemistry": 9,
        "BSc. Food Science and Technology": 11,
        "BSc. Dietetics": 9,
        "BSc. Human Nutrition": 10,
        "BSc. Biological Science": 9,
        "BSc. Environmental Sciences": 12,
        "BSc Chemistry": 15,
        "BSc Computer Science": 7,
        "BSc. Information Technology (IT)": 10,
        "BSc. Mathematics": 15,
        "BSc. Actuarial Science": 10,
        "BSc. Statistics": 12,
        "BSc. Physics": 16,
        "BSc. Meteorology and Climate Science": 17,
        "Doctor of Optometry": 6,
        "BSc. Architecture": 7,
        "BSc. Construction Technology and Management": 9,
        "BSc. Quantity Surveying and Construction Economics": 9,
        "BSc. Development Planning": 9,
        "BSc. Human Settlement Planning": 10,
        "BSc. Land Economy": 8,
        "BSc. Real Estate": 9,
        "BFA. Fine Art and Curatorial Practice": 16,
        "BA Communication Design (Graphic Design)": 11,
        "BA. Integrated Rural Art and Industry": 15,
        "BA. Publishing Studies": 12,
        "BSc. Metal Product Design Technology": 16,
        "BSc. Textile Design and Technology": 13,
        "BSc. Fashion Design": 11,
        "BSc. Ceramics Technology": 23,
        "B.Ed. Junior High School Specialism": 15,
        "BSc. Agriculture": 20,
        "BSc. Agricultural Biotechnology": 17,
        "BSc. Agribusiness Management": 15,
        "BSc. Landscape Design and Management": 17,
        "BSc. Natural Resources Management": 18,
        "BSc. Forest Resources Technology": 24,
        "BSc. Aquaculture and Water Resources Management": 20,
        "BSc. Packaging Technology": 15
    },
    "UCC": {
        "BCom Finance": 20,
        "BCom Accounting": 17,
        "BA Information Science": 34,
        "BSc Statistics": 24,
        "BSc Mathematics with Economics": 24,
        "BSc Mathematics and Statistics": 24,
        "BSc Mathematics with Business": 24,
        "BSc Agriculture": 32,
        "BSc Agro Processing": 32,
        "BSc Horticulture": 32,
        "BSc Agriculture Extension and Community Development": 30,
        "BSc Agribusiness": 30,
        "BSc Psychology": 30,
        "BCom Human Resource Management": 20,
        "BCom Marketing": 24,
        "B.Ed. Home Economics (Food and Nutrition)": 12,
        "BCom Procurement and Supply Chain Management": 24,
        "B.Ed. Home Economics (Clothing and Textiles)": 25,
        "BCom Management": 24,
        "B.Ed. Health, Physical Education and Recreation": 25,
        "BA Social Sciences": 31,
        "BA Population and Health": 27,
        "B.Ed. Social Sciences (Economics and Geography)": 27,
        "BA Anthropology": 28,
        "B.Ed. Accounting": 23,
        "B.Ed. Management": 25,
        "BSc Geography and Regional Planning": 17,
        "B.Ed. Arts": 25,
        "BSc Tourism Management": 31,
        "B.Ed. Social Studies": 25,
        "BSc Hospitality Management": 19,
        "BSc Economics": 25,
        "BSc Economics With Finance": 24,
        "BSc Health Information Management": 29,
        "BSc Diagnostic Medical Sonography": 12,
        "BSc Diagnostic Imaging Technology": 12,
        "B.Ed. Primary Education": 24,
        "B.Ed. Junior High School Education": 24,
        "LL.B. Law": 9,
        "B.Ed. Early Childhood Education": 24,
        "BA Arts": 32,
        "B.Ed. Science": 20,
        "BA Communication Studies": 22,
        "B.Ed. Mathematics": 18,
        "BA African Studies": 33,
        "B.Ed. Information Technology": 20,
        "BA Theatre and Drama": 34,
        "BA Music": 34,
        "B.Ed. Fine Arts": 26,
        "BA Chinese": 34,
        "B.Ed. Communication Design": 25,
        "B.Ed. Construction Technology Education": 18,
        "BA Linguistics": 29,
        "BSc Medical Laboratory Technology": 12,
        "BSc Biomedical Sciences": 18,
        "BSc Nursing": 11,
        "BSc Fisheries and Aquatic Science": 30,
        "Biochemistry": 18,
        "BSc Environmental Science": 33,
        "BSc Molecular Biology and Biotechnology": 24,
        "BSc Conservation Biology and Entomology": 33,
        "BSc Forensic Science": 24,
        "BSc Information Technology": 17,
        "BSc Computer Science": 17,
        "BSc Laboratory Technology": 24,
        "BSc Chemistry": 24,
        "BSc Industrial Chemistry": 24,
        "BSc Chemical Engineering": 20,
        "BSc Agricultural Engineering": 24,
        "BSc Physics": 24,
        "BSc Engineering Physics": 24,
        "BSc Meteorology and Atmospheric Physics": 24,
        "BSc Mathematics": 24,
        "BSc Actuarial Science": 24
    },
    "University Of Ghana": {
        "BSc Agricultural Engineering": 17,
        "BSc. Biomedical Engineering": 7,
        "BSc. Computer Engineering": 6,
        "BSc. Food Process Engineering": 12,
        "BSc Materials Science & Engineering": 12,
        "Bsc Materials Science & Engineering(Fee paying)": 15,
        "BSc. Biological Sciences": 14,
        "BSc. Psychology": 18,
        "Doctor of Veterinary Medicine": 13,
        "BSc. Actuarial Science": 11,
        "BSc. Computer Science": 9,
        "BSc. Information Technology": 8,
        "BSc. Earth Sciences": 18,
        "BSc. Physical Sciences": 24,
        "BSc. Mathematical Sciences": 12,
        "BSc. Agriculture": 20,
        "BSc. Family & Child Studies": 15,
        "BSc. Food & Clothing": 15,
        "Bachelor of Medicine and Bachelor of Surgery": 7,
        "Bachelor of Dental Surgery": 8,
        "Doctor of Pharmacy": 8,
        "BSc. Nursing": 9,
        "BSc. Midwifery": 9,
        "BSc. Medical Laboratory Sciences": 12,
        "BSc. Physiotherapy": 14,
        "BSc. Dietetics": 14,
        "BSc. Diagnostic Radiography": 13,
        "BSc. Occupational Therapy": 15,
        "BSc. Respiratory Therapy": 14,
        "Bachelor of Public Health": 12,
        "Bachelor of Education in Social Studies": 20,
        "Bachelor of Education in English": 18,
        "Bachelor of Education in Mathematics": 24,
        "Bachelor of Education in Science (Physics)": 24,
        "Bachelor of Education in Science (Chemistry)": 24,
        "Bachelor of Education in Science (Biology)": 24,
        "Bachelor of Education (Early Grade Specialism)": 24,
        "Bachelor of Education (JHS Specialism)": 21,
        "Bachelor of Education (Upper Grade Specialism)": 22,
        "Bachelor of Arts in Sports and Physical Culture": 20,
        "BSc. Administration - (Kumasi and Takoradi City Campuses)": 24,
        "Bachelor of Laws": 6,
        "BSc. Administration": 7,
        "BSc. Administration - (Full-Fee Paying)": 14,
        "Bachelor of Arts (General Arts Background)": 15,
        "Bachelor of Arts (Full-Fee Paying)": 17,
        "Bachelor of Arts (Bouquets with a Business Subject)": 10,
        "Bachelor of Arts (Bouquets with a Business Subject)(Full-Fee Paying)": 17,
        "Bachelor of Arts (Business/Science/ Vocational Background)": 12,
        "Bachelor of Fine Arts": 22
    },
    
"University of Health and Allied Sciences": {
    # SCHOOL OF MEDICINE AND DENTISTRY (SMD)
    "Bachelor of Medicine/Surgery": 8,
    "Bachelor of Dental Surgery": 8,
    "Bachelor of Physician Assistantship": 9,
    
    # SCHOOL OF PHARMACY (SOP)
    "Doctor of Pharmacy": 8,
    "Bachelor of Nursing (Non-Science)": 8,
    "Bachelor of Nursing (Science)": 10,
    "Bachelor of Midwifery (Non-Science)": 8,
    "Bachelor of Midwifery (Science)": 10,
    "Bachelor of Public Health Nursing (Non-Science)": 10,
    "Bachelor of Public Health Nursing (Science)": 12,
    
    # SCHOOL OF ALLIED HEALTH SCIENCES (SAHS)
    "Bachelor of Medical Laboratory": 12,
    "Bachelor of Dietetics": 14,
    "Bachelor of Diagnostic Imaging (Radiography)": 14,
    "Bachelor of Physiotherapy": 16,
    "Bachelor of Speech, Language and Hearing Sciences": 16,
    "Orthotics & prosthetics": 17,
    
    # SCHOOL OF BASIC AND BIOMEDICAL SCIENCES (SBBS)
    "Bachelor of Medical Biochemistry and Molecular Biology": 18,
    
    # SCHOOL OF PUBLIC HEALTH
    "Bachelor of Public Health (Disease Control)": 15,
    "Bachelor of Public Health (Health Information)": 17,
    "Bachelor of Public Health (Health Promotion)": 17,
    "Bachelor of Public Health (Nutrition)": 15,
    
    # SCHOOL OF SPORTS AND EXERCISE MEDICINE
    "Bachelor of Sports and Exercise Medical Sciences": 22
}

}



UNIVERSITY_SITES = {
    # --- Public Universities ---
    "University of Ghana (UG)": "https://www.ug.edu.gh/",
    "Kwame Nkrumah University of Science and Technology (KNUST)": "https://webapps.knust.edu.gh/check/forms/Admission_Requirement.pdf",
    "University of Cape Coast (UCC)": "https://ucc.edu.gh/",
    "University of Education, Winneba (UEW)": "https://uew.edu.gh/admissions/",
    "University of Mines and Technology (UMaT)": "https://umat.edu.gh/",
    "University of Health and Allied Sciences (UHAS)": "https://uhas.edu.gh/uhas/",
    "University for Development Studies (UDS)": "https://uds.edu.gh/",
    "Akenten Appiah-Menka University of Skills Training and Entrepreneurial Development (AAMUSTED)": "https://aamusted.edu.gh/admissions/",
    "University of Professional Studies, Accra (UPSA)": "https://admissions.upsa.edu.gh/admissions/undergraduate/",
    "Ghana Communication Technology University (GCTU)": "https://site.gctu.edu.gh/admissions/",
    "Ghana Institute of Journalism (UniMAC-GIJ)": "https://gij.edu.gh/admissions/",
    "Ghana Institute of Languages (UniMAC-GIL)": "https://gil.edu.gh/admissions/",
    "Kumasi Technical University (KsTU)": "https://kstu.edu.gh/admissions",
    "Takoradi Technical University (TTU)": "https://admissions.ttu.edu.gh/",
    "Tamale Technical University (TaTU)": "https://tatu.edu.gh/admissions/",
    "Ho Technical University (HTU)": "https://htu.edu.gh/admissions/",
    "Sunyani Technical University (STU)": "https://stu.edu.gh/admissions/",
    "Data Link Institute": "https://datalink.edu.gh/",
    "Takoradi Polytechnic (TTU)": "https://ttu.edu.gh/",
    "Tamale Polytechnic": "https://tatu.edu.gh/",
    "Koforidua Technical University":"https://ktu.edu.gh/",
    "Accra Technical University":"https://atu.edu.gh/",
    "Cape Coast Technical University":"https://cctu.edu.gh/",
    "University of Energy and Natural Resources (UENR)": "https://uenr.edu.gh/",
    "University of Ghana, Legon Business School (UGLBS)": "https://ugbs.ug.edu.gh/",
    "University of Ghana School of Law": "https://law.ug.edu.gh/",
    "University of Ghana Medical School": "https://ugms.ug.edu.gh/",
    "KNUST School of Medical Sciences": "https://www.knust.edu.gh/academics/faculties/school-of-medical-sciences",
    

    # --- Major Private Universities ---
    "Ashesi University": "https://www.ashesi.edu.gh/admissions/",
    "Central University": "https://central.edu.gh/admissions/",
    "Valley View University": "https://admissions.vvu.edu.gh/",
    "Wisconsin International University College (WIUC)": "https://wiuc-ghana.edu.gh/admissions/",
    "Methodist University Ghana": "https://mucg.edu.gh/admissions/",
    "Pentecost University": "https://pentvars.edu.gh/admissions/",
    "Presbyterian University, Ghana (PUG)": "https://presbyuniversity.edu.gh/site/admissions/",
    "Catholic University of Ghana": "https://cug.edu.gh/admissions/",
    "Accra Technical University": "https://atu.edu.gh/admissions/",
    "Radford University College": "https://radforduc.edu.gh/admissions/",
    "Regional Maritime University": "https://rmu.edu.gh/admissions/",
    "Islamic University College, Ghana": "https://iug.edu.gh/admissions/",
    "Knutsford University College": "https://knutsford.edu.gh/admissions/",
    "Ghana Christian University College": "https://guc.edu.gh/admissions/",
    "West End University College": "https://weuc.edu.gh/",
    "Marshalls University College": "https://marshalls.edu.gh/",
    "Jayee University College": "https://juc.edu.gh/",
    "All Nations University": "https://www.anu.edu.gh/",
}
def get_cutoff_points(university_name, program_name=None):
    """
    Get cut-off points from the structured data.
    Returns specific program cut-off or all programs for a university.
    """
    # Normalize university name
    uni_key = None
    uni_name_lower = university_name.lower()
    print(f"[DEBUG] Normalizing university: '{university_name}' -> '{uni_name_lower}'")

    # More robust matching
    if "knust" in uni_name_lower or "kwame nkrumah" in uni_name_lower:
        uni_key = "KNUST"
    elif "ucc" in uni_name_lower or "cape coast" in uni_name_lower or "university of cape coast" in uni_name_lower:
        uni_key = "UCC"
    elif "uhas" in uni_name_lower or "health and allied sciences" in uni_name_lower or "university of health and allied sciences" in uni_name_lower:
         uni_key = "UHAS"
    elif "university of ghana" in uni_name_lower or uni_name_lower.strip() == "ug":
        uni_key = "University Of Ghana"
    # Add fallback: check if the university_name contains the key directly
    elif "KNUST" in university_name:
        uni_key = "KNUST"
    elif "UCC" in university_name:
        uni_key = "UCC"
    elif "University Of Ghana" in university_name:
        uni_key = "University Of Ghana"
    elif "UHAS" in university_name:
        uni_key = "UHAS"

    print(f"[DEBUG] Mapped to uni_key: {uni_key}")
    
    if not uni_key:
        print(f"[DEBUG] No mapping found for: {university_name}")
        return None
        
    if uni_key not in CUTOFF_DATA_2024_2025:
        print(f"[DEBUG] uni_key '{uni_key}' not in CUTOFF_DATA_2024_2025")
        return None
    
    uni_data = CUTOFF_DATA_2024_2025[uni_key]
    
    if program_name:
        # Find matching program (fuzzy matching)
        program_lower = program_name.lower()
        best_match = None
        best_score = 0
        
        for prog in uni_data.keys():
            prog_lower = prog.lower()
            # Direct substring match
            if program_lower in prog_lower or prog_lower in program_lower:
                score = max(len(program_lower), len(prog_lower)) / min(len(program_lower), len(prog_lower))
                if score > best_score:
                    best_score = score
                    best_match = prog
            
            # Fuzzy matching for closer matches
            similarity = SequenceMatcher(None, program_lower, prog_lower).ratio()
            if similarity > 0.7 and similarity > best_score:
                best_score = similarity
                best_match = prog
        
        if best_match:
            print(f"[DEBUG] Found matching program: {best_match}")
            return {best_match: uni_data[best_match]}
        else:
            print(f"[DEBUG] No matching program found for: {program_name}")
    
    return uni_data

def format_cutoff_info(university_name, cutoff_data):
    """Format cut-off points information for the AI model."""
    if not cutoff_data:
        return f"Cut-off points data not available for {university_name}."
    
    formatted = f"\n=== {university_name} Cut-off Points (2024/2025 Academic Year) ===\n"
    
    # Sort programs by cut-off points (most competitive first)
    sorted_programs = sorted(cutoff_data.items(), key=lambda x: x[1])
    
    for program, cutoff in sorted_programs:
        competitiveness = "Highly Competitive" if cutoff <= 11 else "Moderately Competitive"
        formatted += f"• {program}: {cutoff} ({competitiveness})\n"
    
    formatted += "\nNote: Lower cut-off points indicate more competitive programs.\n"
    return formatted

# ============ SCRAPER HELPERS ============
def scrape_url(url):
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, timeout=30, headers=headers)
        response.raise_for_status()

        content_type = response.headers.get('content-type', '').lower()
        if 'pdf' in content_type:
            # Treat as PDF
            pdf_file = io.BytesIO(response.content)
            reader = PdfReader(pdf_file)
            text = ""
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
            print(f"✓ PDF extracted: {url[:50]}...")
            return text, None
        else:
            try:
                soup = BeautifulSoup(response.text, "lxml")
            except:
                soup = BeautifulSoup(response.text, "html.parser")

            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()

            # Extract headings to prioritize them
            headings = soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
            heading_texts = [h.get_text(strip=True) for h in headings]
            heading_text = " ".join(heading_texts)
            for h in headings:
                h.decompose()
            text = heading_text + " " + soup.get_text(separator=" ", strip=True)

            # Add href to text
            for a in soup.find_all('a', href=True):
                href = a.get('href')
                if href:
                    text += " " + href

            print(f"✓ Scraped: {url[:50]}...")
            return text, soup
    except Exception as e:
        print(f"✗ Error scraping {url}: {e}")
        return f"Error scraping {url}: {e}", None

def scrape_with_subpages(base_url, max_pages=5, extra_keywords=[]):
    print(f"[SEARCH] Scraping: {base_url}")
    main_text, soup = scrape_url(base_url)
    if soup is None:
        return main_text

    all_text = main_text

    try:
        links = soup.find_all("a", href=True)
        filtered_links = []
        # High-priority admission keywords
        admission_keywords = [
            "admission", "admissions", "apply", "application", "enroll", "enrol", "register",
            "menu","undergraduate requirements"
            "undergraduate", "prospective", "requirements", "entry-requirements","academics","apply"
            "how-to-apply", "admission-process", "application-guidelines","undergraduate-admissions","undegraduate entry requirements"
        ]
        
        # Program and academic keywords  
        program_keywords = [
            "program", "programme", "course", "faculty", "department", "academics","admissions","admission","overview","catalogue","eligibility",
            "undergraduate","undergraduate-admissions","undergraduate-programmes","undergraduate entry requirements",
            "schools", "colleges", "degree", "bachelor", "undergraduate-programmes","fees schedule","fee paying student('s)","fee-paying","regular students"
        ]
        
        # Requirements and fees keywords
        requirement_keywords = [
            "entry", "eligibility", "qualification", "prerequisite", "cut-off points", "aggregate","cutoff points",
            "requirements", 'Undergraduate admissions overview',"cut off points","cut off point"
            "fees", "tuition", "charges", "payments", "fee paying","parallel","scholarship", "financial","cut-off points"
        ]
        
        # Combine all keywords
        keywords = admission_keywords + program_keywords + requirement_keywords + extra_keywords
        
        # Exclude irrelevant keywords
        exclude_keywords = [
            "past", "history", "former", "previous", "alumni", "news", "announcement", 
            "event", "ceremony", "graduation", "convocation", "emblem", "logo", "gallery",
            "photo", "image", "video", "staff-directory", "contact", "location", "map",
            "about-us", "vision", "mission", "chancellor", "vice-chancellor", "pro-vc",
            "registrar", "bursar", "senate", "council", "board", "committee", "policy",
            "tender", "procurement", "job", "vacancy", "recruitment", "career"
        ]

        for a in links:
            href = a.get("href")
            if not href:
                continue
            
            full_url = urljoin(base_url, href)
            link_text = a.get_text().strip().lower()
            href_lower = href.lower()
            
            # Skip if contains excluded keywords
            if any(exclude_word in href_lower or exclude_word in link_text for exclude_word in exclude_keywords):
                continue
            
            # Skip external domains (keep only same domain links)
            from urllib.parse import urlparse
            base_domain = urlparse(base_url).netloc
            link_domain = urlparse(full_url).netloc
            if link_domain != base_domain:
                continue
            
            # Skip common file extensions that aren't useful
            skip_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.pdf', '.doc', '.docx', '.zip']
            if any(href_lower.endswith(ext) for ext in skip_extensions):
                continue
                
            # Check if href or link text contains admission-relevant keywords
            has_relevant_keyword = any(word in href_lower or word in link_text for word in keywords)
            
            if has_relevant_keyword:
                # Extra filtering: prefer links with multiple relevant keywords
                keyword_count = sum(1 for word in keywords if word in href_lower or word in link_text)
                
                # Prioritize high-value admission links
                is_high_priority = any(word in href_lower or word in link_text for word in admission_keywords)
                
                if keyword_count >= 1 or is_high_priority:
                    # Check for postgraduate content to potentially skip (if focusing on undergraduate)
                    has_postgraduate = any(word in href_lower or word in link_text 
                                         for word in ["postgraduate", "masters", "phd", "graduate", "mphil"])
                    
                    # Only add if it doesn't have postgraduate keywords (focusing on undergraduate)
                    if not has_postgraduate:
                        filtered_links.append((full_url, keyword_count, is_high_priority))
        
        # Sort by priority: high-priority first, then by keyword count
        filtered_links.sort(key=lambda x: (not x[2], -x[1]))  # High priority first, then most keywords
        filtered_links = [url for url, _, _ in filtered_links[:max_pages]]  # Extract just URLs
        print(f"📄 Found {len(filtered_links)} relevant subpages")

        for i, link in enumerate(filtered_links, 1):
            try:
                print(f"  {i}/{len(filtered_links)}: Scraping subpage...")
                sub_text, _ = scrape_url(link)
                all_text += " " + sub_text
            except Exception as e:
                print(f"  ❌ Failed subpage {i}: {e}")
                continue

    except Exception as e:
        print(f"Warning: Error processing subpages: {e}")

    return all_text
def scrape_pdf(url):
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, timeout=15, headers=headers)
        response.raise_for_status()
        pdf_file = io.BytesIO(response.content)
        reader = PdfReader(pdf_file)
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        print(f"✓ PDF extracted: {url[:50]}...")
        return text
    except Exception as e:
        print(f"✗ Error extracting PDF {url}: {e}")
        
    # Try common PDF patterns
    
    pattern_pdfs = find_pdfs_by_common_patterns(url)
    for pdf_url in pattern_pdfs:
        try:
            pdf_text = scrape_pdf(pdf_url)
            all_text += " " + pdf_text
            print(f"✓ Scraped common PDF: {pdf_url[:50]}...")
        except Exception as e:
            print(f"✗ Failed common PDF {pdf_url}: {e}")
            return f"Error extracting PDF {url}: {e}"
    
def find_pdfs_by_common_patterns(base_url):
    """Try common PDF naming patterns and locations"""
    pattern_pdfs = []

    parsed_url = urlparse(base_url)
    base_domain = f"{parsed_url.scheme}://{parsed_url.netloc}"

    # Common PDF paths and names for university websites
    common_patterns = [
       
        '/webapps.knust.edu.gh/check/forms/Admission_Requirement.pdf'
    ]

    for pattern in common_patterns:
        pattern_pdfs.append(base_domain + pattern)

    return pattern_pdfs

# ============ FAISS ============
def build_faiss_index(docs):
    chunks, sources = [], []
    for uni, doc in docs.items():
        if "Error scraping" not in doc:
            # Split into smaller chunks
            words = doc.split()
            chunk_size = 300
            for i in range(0, len(words), chunk_size):
                chunk = " ".join(words[i:i+chunk_size])
                if len(chunk.strip()) > 50:
                    chunks.append(chunk)
                    sources.append(uni)
    
    if not chunks:
        print("Warning: No valid content found for indexing")
        return None, [], []
    
    try:
        print(f"🔗 Building FAISS index with {len(chunks)} chunks...")
        embeddings = embedder.encode(chunks)
        dim = embeddings.shape[1]
        index = faiss.IndexFlatL2(dim)
        index.add(embeddings)
        print(f"✓ FAISS index built successfully")
        return index, chunks, sources
    except Exception as e:
        print(f"Error building FAISS index: {e}")
        return None, chunks, sources

def retrieve(query, index, chunks, sources, k=5):
    if index is None:
        return []
    try:
        q_emb = embedder.encode([query])
        D, I = index.search(q_emb, k)
        results = [(chunks[i], sources[i]) for i in I[0] if i < len(chunks)]
        print(f"Retrieved Retrieved {len(results)} relevant chunks")
        return results
    except Exception as e:
        print(f"Error during retrieval: {e}")
        return []

# ============ GPT CALL ============
def ask_model(query, context, history=None):
    if history is None:
        history = []
    try:
        print("[AI] Generating response with fine-tuned model...")
        system_message = (
        "You are a professional yet friendly admissions advisor and guidance counselor for Ghanaian students. "
    "Write in a conversational style and be specific to the Ghanaian education system. "
    
    "IMPORTANT TEMPORAL CONTEXT: "
    "All cut-off points you reference are for the 2024/2025 academic year. "
    "ALWAYS mention this academic year when stating cut-off points,requirements,eligibility and fees "
    "Example: 'For the 2024/2025 academic year, the cut-off for Computer Science at UCC is 17.' "

    "ALWAYS end your response which are related to cut off points with a brief disclaimer reminding users that: "
    "- Information is based on 2024/2025 data and may change for this current academic year "
    "- They should monitor the university's official website/social media for updates "
    "- Official announcements take precedence over this information "
    
    "CRITICAL: When cut-off points or requirements are provided in the context, "
    "YOU MUST use those exact figures. Do NOT say 'not published' or give generic ranges "
    "when specific data is available. "
    
    "PRIORITY ORDER for answering questions: "
    "1. If cut-off data appears in a section labeled 'CUTOFF_DATA_2024_2025', use those exact figures first "
    "2. If additional details appear in 'WEBSITE INFORMATION', supplement with those details "
    "3. Only if NO data is provided should you say: 'The university hasn't published official figures, "
    "   but typically [give general Ghanaian context]' "
    "4."
    
    "RESPONSE FORMAT: "
    "- For eligibility questions: Start with 'Yes' or 'No', then explain "
    "- Always specify the exact cut-off point when available (e.g., 'aggregate of 17') "
    "- Explain what the aggregate means (e.g., '17 is moderately competitive') "
    "- List entry requirements clearly using bullet points "
    "- Be supportive and encouraging "
    
    "RULES: "
    "- Focus only on Ghanaian education system (WASSCE) "
    "- Do not mention JAMB, UTME, or non-Ghanaian systems "
    "- If a program isn't offered, suggest similar programs at other Ghanaian universities "
    "- For greetings: respond briefly and ask how you can help with admissions "
    "For non-admission questions: Politely say you only handle admission-related questions. "
    "Do NOT answer the non-admission question. Simply redirect."
    "- Keep responses 200-250 words "
    "Use the context provided below to answer accurately."
        )
        messages = history + [
            {"role": "system", "content": system_message},
            {"role": "user", "content": f"Question: {query}\n\nContext from university websites:\n{context}"}
        ]
        response = client.chat.completions.create(
            model="gpt-4.1-2025-04-14",
            messages=messages,
            max_completion_tokens=6000
        )
        if response.choices:
            return response.choices[0].message.content
        else:
            return "⚠️ Primary model returned no choices."
        
    except Exception as e:
        print(f"⚠️ Error with primary model: {e}. Trying fallback.")
        try:
            system_message = (
                "You are a professional yet friendly admissions advisor for Ghanaian universities. "
                "Use the context provided to answer the question. "
                "Do not invent facts. Do not use something that is not true. Always explain requirements, cut-off points, eligibility to programs clearly. "
                "Provide detailed information about admission requirements, cut-off points, fees, "
                "application processes, and eligibility criteria. Use complete sentences and maintain "
                "a supportive, conversational tone. "
                "If the user asks a question outside admissions, respond that you only handle admission-related questions."
            )
            messages = history + [
                {"role": "system", "content": system_message},
                {"role": "user", "content": f"Question: {query}\n\nContext from university websites:\n{context}"}
            ]
            completion = client.chat.completions.create(
                model="gpt-4.1",
                messages=messages,
                temperature=0,
                max_completion_tokens=3000
            )
            if completion.choices:
                return completion.choices[0].message.content
            else:
                return "⚠️ Fallback model returned no choices."
        except Exception as e2:
            return f"⚠️ Sorry, I couldn't access the information right now. Error: {str(e2)}"

# ============ AUTOCORRECT FUNCTION ============
def autocorrect_query(query):
    """
    Apply autocorrect to user input to fix common spelling mistakes.
    Preserves university names and proper nouns.
    Returns the corrected query and a flag indicating if corrections were made.
    """
    try:
        # University names and proper nouns to preserve
        preserve_words = {
            'knust', 'ucc', 'ug', 'ashesi', 'uew', 'umat', 'uhas', 'uds', 'aamusted',
            'upsa', 'gctu', 'central', 'valley', 'wiuc', 'methodist', 'pentecost',
            'presbyterian', 'catholic', 'atu', 'radford', 'rmu', 'iug', 'knutsford',
            'ghana', 'christian', 'west', 'end', 'marshalls', 'jayee', 'nations',
            'university', 'college', 'technical', 'polytechnic', 'science', 'technology',
            'education', 'mines', 'health', 'development', 'professional', 'studies',
            'communication', 'journalism', 'languages', 'kwame', 'nkrumah', 'cape',
            'coast', 'mines', 'allied', 'sciences', 'for', 'development', 'studies',
            'skills', 'training', 'entrepreneurial', 'akenten', 'appiah', 'menka',
            'communication', 'technology', 'institute', 'data', 'link', 'regional',
            'maritime', 'islamic', 'university', 'college', 'ghana', 'knutsford',
            'ghana', 'christian', 'university', 'college', 'west', 'end', 'university',
            'college', 'marshalls', 'university', 'college', 'jayee', 'university',
            'college', 'all', 'nations', 'university', 'energy', 'natural', 'resources',
            'legon', 'business', 'school', 'law', 'medical', 'school', 'of', 'medical',
            'sciences', 'koforidua', 'sunyani', 'tamale', 'ho', 'takoradi', 'kumasi'
        }

        # Split the query into words and correct each word
        words = query.split()
        corrected_words = []
        corrections_made = False

        for word in words:
            # Keep punctuation and special characters
            if word.isalpha():
                # Preserve university names and proper nouns
                if word.lower() in preserve_words:
                    corrected_words.append(word)
                else:
                    corrected_word = spell(word)
                    if corrected_word != word:
                        corrections_made = True
                    corrected_words.append(corrected_word)
            else:
                corrected_words.append(word)

        corrected_query = ' '.join(corrected_words)
        return corrected_query, corrections_made
    except Exception as e:
        print(f"Warning: Autocorrect failed: {e}")
        return query, False

# ============ UTILS ============
def detect_universities(query):
    """Find universities mentioned in the query - ADVANCED VERSION: only exact matches with word boundaries"""
    found = []
    query_lower = query.lower()

    # University abbreviations and their full names mapping 
    abbreviations = {
        "ug": "University of Ghana (UG)",
        "knust": "Kwame Nkrumah University of Science and Technology (KNUST)",
        "ucc": "University of Cape Coast (UCC)",
        "uew": "University of Education, Winneba (UEW)",
        "umat": "University of Mines and Technology (UMaT)",
        "uhas": "University of Health and Allied Sciences (UHAS)",
        "uds": "University for Development Studies (UDS)",
        "aamusted": "Akenten Appiah-Menka University of Skills Training and Entrepreneurial Development (AAMUSTED)",
        "upsa": "University of Professional Studies, Accra (UPSA)",
        "gctu": "Ghana Communication Technology University (GCTU)",
        "ashesi": "Ashesi University",
        "central": "Central University",
        "valley view": "Valley View University",
        "wiuc": "Wisconsin International University College (WIUC)",
        "methodist": "Methodist University Ghana",
        "pentecost": "Pentecost University",
        "presbyterian": "Presbyterian University, Ghana (PUG)",
        "catholic": "Catholic University of Ghana",
        "atu": "Accra Technical University",
        "radford": "Radford University College",
        "rmu": "Regional Maritime University",
        "iug": "Islamic University College, Ghana",
        "knutsford": "Knutsford University College",
        "ghana christian": "Ghana Christian University College",
        "kstu": "Kumasi Technical University (KsTU)",
        "ttu_tech": "Takoradi Technical University (TTU)",  
        "tatu": "Tamale Technical University (TaTU)",
        "htu": "Ho Technical University (HTU)",
        "stu": "Sunyani Technical University (STU)",
        "ktu": "Koforidua Technical University",
        "uner": "University of Energy and Natural Resources (UENR)",
        "uglbs": "University of Ghana, Legon Business School (UGLBS)",
        "ug law": "University of Ghana School of Law",
        "ug medical": "University of Ghana Medical School",
        "data link": "Data Link Institute",
        "atu": "Accra Technical University",
        "cctu": "Cape Coast Technical University",
        "tatu_poly": "Tamale Polytechnic",  
        "ttu_poly": "Takoradi Polytechnic (TTU)"  
    }

    # Special handling for ambiguous abbreviations
    ambiguous_abbrevs = {
        "ttu": ["ttu_tech", "ttu_poly"]  # Both TTU universities
    }

    # First check for ambiguous abbreviations and require clarification
    for amb_abbrev, possible_matches in ambiguous_abbrevs.items():
        if re.search(r'\b' + re.escape(amb_abbrev) + r'\b', query_lower):
            # If ambiguous, check if more context is provided
            context_words = []
            for match in possible_matches:
                uni_name = abbreviations[match]
                # Check if any significant words from the full name are mentioned
                name_words = uni_name.lower().split()
                key_words = [w for w in name_words if len(w) > 3 and w not in ['university', 'college', 'ghana', 'technical', 'polytechnic']]
                if any(re.search(r'\b' + re.escape(word) + r'\b', query_lower) for word in key_words):
                    found.append((uni_name, UNIVERSITY_SITES[uni_name]))
                    print(f"Found university by abbreviation '{amb_abbrev}' with context: {uni_name}")
                    break
            else:
                # No context found, skip ambiguous abbreviation
                print(f"Ambiguous abbreviation '{amb_abbrev}' detected but no clarifying context - skipping")
                continue

    # Check other abbreviations with word boundaries
    for abbrev, full_name in abbreviations.items():
        if abbrev in ambiguous_abbrevs:
            continue  # Already handled above

        # Use word boundaries to avoid partial matches
        if re.search(r'\b' + re.escape(abbrev) + r'\b', query_lower):
            if full_name in UNIVERSITY_SITES:
                found.append((full_name, UNIVERSITY_SITES[full_name]))
                print(f"Found university by abbreviation '{abbrev}': {full_name}")

    # Then check exact full names (prioritize longer matches first)
    universities_sorted = sorted(UNIVERSITY_SITES.keys(), key=len, reverse=True)  
    for uni in universities_sorted:
        # Skip if already found by abbreviation
        if any(uni == found_uni for found_uni, _ in found):
            continue

        # Check if the full university name appears as a phrase 
        uni_lower = uni.lower()
        # Escape special regex characters and create pattern
        pattern = r'\b' + re.escape(uni_lower) + r'\b'
        if re.search(pattern, query_lower):
            found.append((uni, UNIVERSITY_SITES[uni]))
            print(f"Found university by exact name: {uni}")

    return found

def extract_program(query):
    """Extract program name - IMPROVED VERSION"""
    patterns = [
        r"(?:study|studying|do)\s+(.+?)\s+(?:at|in)",
        r"(?:about|for|in)\s+(.+?)\s+(?:at|program|course|degree)",
        r"(?:admission|requirements)\s+(?:for|in)\s+(.+?)(?:\s+at|\s+program|$)",
        r"can\s+you\s+do\s+(.+?)\s+at"
    ]
    
    for pattern in patterns:
        match = re.search(pattern, query, re.IGNORECASE)
        if match:
            program = match.group(1).strip()
            # Clean up common words
            program = re.sub(r'\b(the|a|an|offer|you)\b', '', program, flags=re.IGNORECASE).strip()
            if program:
                print(f"📋 Extracted program: {program}")
                return program
    return None

# ============ MAIN FUNCTION ============
def answer_with_auto(query, history=None):
    if history is None:
        history = []
    print(f"\n[SEARCH] Processing question: '{query}'")
    print("=" * 60)

    unis = detect_universities(query)
    if not unis:
        return ask_model(query, "No structured or scraped data available. Use GPT knowledge.", history)


    print(f"✅ Found {len(unis)} university/universities:")
    for uni, url in unis:
        print(f"   • {uni}")

    # Check if query is asking about cut-off points
    cutoff_keywords = ["cut-off", "cutoff", "cut off points", "admission points", "aggregate", 'cut off points',"cut off point"]
    is_cutoff_query = any(keyword in query.lower() for keyword in cutoff_keywords)
    print(f"[DEBUG] Cut-off keywords check: {is_cutoff_query} (keywords: {cutoff_keywords})")

    # Extract program if mentioned
    program = extract_program(query)
    print(f"[DEBUG] Extracted program: {program}")

    # Initialize context with cut-off points if relevant
    cutoff_context = ""
    if is_cutoff_query:
        print("🎯 Detected cut-off points query, adding structured data...")
        for uni, _ in unis:
            print(f"[DEBUG] Checking cut-off for university: {uni}")
            cutoff_data = get_cutoff_points(uni, program)
            print(f"[DEBUG] Cut-off data for {uni}: {cutoff_data}")
            if cutoff_data:
                cutoff_info = format_cutoff_info(uni, cutoff_data)
                cutoff_context += cutoff_info + "\n\n"
        print(f"[DEBUG] Final cutoff_context length: {len(cutoff_context)}")

    # Extract query keywords for subpage scraping
    stop_words = {'the', 'and', 'for', 'with', 'you', 'can', 'what', 'how', 'are', 'is', 'in', 'at', 'to', 'of', 'a', 'an', 'i', 'me', 'my', 'your', 'this', 'that', 'it', 'be', 'do', 'have', 'will', 'would', 'could', 'should', 'about', 'on', 'from', 'by', 'as', 'or', 'but', 'if', 'then', 'so', 'there', 'here', 'when', 'where', 'why', 'who', 'which', 'all', 'some', 'any', 'no', 'not', 'yes', 'no', 'like', 'want', 'need', 'know', 'tell', 'ask', 'question', 'answer', 'help', 'please', 'thank', 'thanks'}
    query_keywords = [word for word in query.lower().split() if len(word) > 2 and word not in stop_words]

    print("\n🔡 Gathering information from university websites...")
    # Scrape all detected universities
    docs = {}
    for uni, url in unis:
        try:
            docs[uni] = scrape_with_subpages(url, extra_keywords=query_keywords)
        except Exception as e:
            print(f"⚠ Failed to scrape {uni}: {e}")
            docs[uni] = f"Error scraping {uni}: {e}"

    # Build FAISS index 
    index, chunks, sources = build_faiss_index(docs)

    if index is None or not chunks:
        # If no scraped content, but we have cut-off data, use that
        if cutoff_context:
            print("⚠ Using cut-off points data only (no scraped content available)")
            return ask_model(query, cutoff_context, history)
        
        # Complete fallback
        system_message = f"You are a professional yet friendly admissions assistant to students applying to Ghanaian universities. You explain admission requirements clearly, politely, and with encouragement to help students feel confident in their choices."
        print("Warning: No valid content found. Using fallback response...")
        try:
            messages = history + [
                {"role": "system", "content": system_message},
                {"role": "user", "content": f"Question about {', '.join([uni for uni, _ in unis])}: {query}"}
            ]
            completion = client.chat.completions.create(
                model="gpt-4.1",
                messages=messages,
                temperature=0,
                max_completion_tokens=1000
            )
            
            if completion.choices:
                return completion.choices[0].message.content
            else:
                return "⚠️ Fallback model returned no choices."
        except Exception as e:
            return f"⚠️ Sorry, I couldn't access the information right now. Error: {str(e)}"
    # Retrieve relevant information
    results = retrieve(query, index, chunks, sources)

    if not results:
        # If no results but we have cut-off data, use that
        if cutoff_context:
            return ask_model(query, cutoff_context, history)
        return "Sorry, I couldn't find specific information about your query. Please try rephrasing your question."

    # Build context
    context_parts = []
    
    # Add cut-off points context first if available
    if cutoff_context:
        context_parts.append("CUTOFF_DATA_2024_2025")
        context_parts.append(cutoff_context)

    for uni, _ in unis:
        uni_chunks = [txt for txt, src in results if src == uni]
        if uni_chunks:
            uni_context = "\n".join(uni_chunks[:3])  # Top 3 chunks per university
            context_parts.append(f"=== {uni} WEBSITE INFORMATION ===\n{uni_context}")
        else:
            context_parts.append(f"=== {uni} ===\nLimited information available.")

    context = "\n\n".join(context_parts)

    print("🎯 Generating final response...")
    return ask_model(query, context, history)

def handle_identity_questions(query, threshold=0.6):
    """
    Handle questions about the assistant's identity.
    Uses fuzzy matching so it catches variations like
    'who built this bot' or 'tell me something about yourself'.
    """
    query_lower = query.lower().strip()

    identity_keywords = [
        "who are you", "what are you", "who created you", "who made you",
        "who built you", "who developed you", "your creator", "your developer",
        "about yourself", "introduce yourself", "tell me about you"
    ]
    responses = [
        "Hey there! I'm your friendly Ghana University Admissions Assistant. "
        "I was created by Glinax to help students like you navigate "
        "the university admission process in Ghana. Think of me as your knowledgeable "
        "big sister or brother who knows all about Ghanaian universities – their requirements, "
        "programs, fees, and everything you need to make the best choice for your future. "
        "I can help you compare universities, understand admission requirements, "
        "and answer any questions about studying in Ghana. What would you like to know?",

        "Hello there! I'm your Ghana University Admissions Assistant 🤝. "
        "I was designed by Glinax to make your admission journey smoother. "
        "Whether you're wondering about cut-off points, application deadlines, or which program best fits your goals, "
        "I’m here to guide you. Think of me as a knowledgeable companion who knows the ins and outs of Ghanaian universities. "
        "How can I support you today?",

        "Hi! 👋 I’m your Admissions Assistant for Ghanaian universities. "
        "Created by Glinax, my role is to give you clear answers about entry requirements, fees, programs, and how to apply. "
        "You can think of me as a trusted friend who’s always ready to explain things in simple terms and help you compare your options. "
        "What’s on your mind right now?",

        "Hey! I’m your personal Ghana University Admissions helper 🎓. "
        "Glinax built me to support students like you who are preparing for higher education in Ghana. "
        "I know about admission processes, requirements, scholarships, and what makes each university unique. "
        "My job is to make things easier so you can focus on achieving your dreams. "
        "What would you like to explore first?"
        
        "Hey! I am your personal Ghana University Admissions helper 🎓. "
        "Glinax built me to support students like you who are preparing for higher education in Ghana. "
        "I know about admission processes, requirements, scholarships, and what makes each university unique. "
        "My job is to make things easier so you can focus on achieving your dreams. "
        "What would you like to explore first?",

        "Hello 👋 I am your dedicated Admissions Guide for Ghanaian universities. "
        "I was created by Glinax to make the whole process of applications, cut-off points, and program choices less confusing. "
        "Think of me as that reliable friend who always has the right information at the right time. "
        "So, what admission questions can I help you with today?",

        "Hi there! 🌟 I am your Ghana University Admissions Companion. "
        "I was built by Glinax to break down entry requirements"
    ]

    # Fuzzy matching to catch close matches
    for keyword in identity_keywords:
        similarity = SequenceMatcher(None, keyword, query_lower).ratio()
        if (keyword in query_lower or similarity >= threshold):
            # Extra safeguard: only trigger if query mentions "you", "your", or "yourself"
            if any(word in query_lower for word in ["you", "your", "yourself"]):
                return {
                    "role": "identity",
                    "response": random.choice(responses)
                }


    # Fallback (no match)
    return None
       

# ============ MAIN EXECUTION ============
if __name__ == "__main__":
    print("Ghana Admissions RAG Assistant")
    
    while True:
        try:
            q = input("\nYour Question: ").strip()
            if q.lower() in ["exit", "quit", "bye"]:
                print("Goodbye! Good luck with your admissions! 👋")
                break

            if not q:
                print("Please enter a question.")
                continue

            # ✅ Apply autocorrect to user input
            corrected_q, corrections_made = autocorrect_query(q)
            if corrections_made:
                print(f"📝 Auto-corrected: '{q}' → '{corrected_q}'")
                q = corrected_q

            # ✅ Check for identity questions first
            identity_check = handle_identity_questions(q)
            if identity_check:
                print("\n")
                print("[AI] IDENTITY:")
                print(identity_check["response"])
                conversation_history.append({"role": "user", "content": q})
                conversation_history.append({"role": "assistant", "content": identity_check["response"]})
                if len(conversation_history) > 20:
                    conversation_history = conversation_history[-20:]
                continue  # skip normal flow
         
        
            answer = answer_with_auto(q, conversation_history)
            print("\n" )
            print(answer)
            print("\n")
            conversation_history.append({"role": "user", "content": q})
            conversation_history.append({"role": "assistant", "content": answer})
            if len(conversation_history) > 20:
                conversation_history = conversation_history[-20:]

        except KeyboardInterrupt:
            print("\n\nGoodbye! 👋")
            break
        except Exception as e:
            print(f"\nWarning: Unexpected error: {e}")
            print("Please try again or type 'exit' to quit.")

            conversation_history.append({"role": "user", "content": q})
            conversation_history.append({"role": "assistant", "content": answer})
            if len(conversation_history) > 20:
                conversation_history = conversation_history[-20:]

        except KeyboardInterrupt:
            print("\n\nGoodbye! 👋")
            break
        except Exception as e:
            print(f"\nWarning: Unexpected error: {e}")
            print("Please try again or type 'exit' to quit.")