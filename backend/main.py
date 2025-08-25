import os
import csv
import json
from fastapi import FastAPI, HTTPException, Depends, Request, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from jose import JWTError, jwt
import secrets
from datetime import datetime, timedelta
import google.generativeai as genai
from dotenv import load_dotenv
import PyPDF2
import docx
import pdfplumber
import markdown
import io

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '.env'))

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")

# Store per-user secret keys in memory
user_secret_keys = {}

# Global configuration
USERS_CSV_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), 'users.csv'))  # Single source of truth for all users

# JWT token creation and user extraction
def create_access_token(data: dict, username: str, expires_delta: timedelta = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    # Generate a random secret key for this user if not already present
    if username not in user_secret_keys:
        user_secret_keys[username] = secrets.token_urlsafe(32)
    secret_key = user_secret_keys[username]
    return jwt.encode(to_encode, secret_key, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # Decode token without verifying to get username
        unverified_payload = jwt.get_unverified_claims(token)
        username: str = unverified_payload.get("sub")
        if username is None or username not in user_secret_keys:
            raise credentials_exception
        secret_key = user_secret_keys[username]
        payload = jwt.decode(token, secret_key, algorithms=[ALGORITHM])
    except JWTError:
        raise credentials_exception
    # Token is valid, return user info
    return {"username": username}
def authenticate_user(username: str, password: str):
    print(f"Authenticating user: {username} with password: {password}")
    print(f"Looking for CSV at: {USERS_CSV_PATH}")
    print(f"CSV exists: {os.path.exists(USERS_CSV_PATH)}")
    
    if not os.path.exists(USERS_CSV_PATH):
        print("CSV file does not exist!")
        return False
    
    with open(USERS_CSV_PATH, newline='', encoding='utf-8') as f:
        reader = csv.reader(f)
        for row in reader:
            print(f"Checking row: {row}")
            if len(row) >= 2 and row[0] == username and row[1] == password:
                print(f"Match found for user: {username}")
                return {"username": username}
    
    print(f"No match found for user: {username}")
    return False

# --- Gemini Setup ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(GEMINI_MODEL)


# --- Gemini Setup ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(GEMINI_MODEL)

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

sessions = {}
AVAILABLE_DOMAINS = ["python", "data_science", "java", "web_development"]

# Create data directory for persistent storage
DATA_DIR = os.getenv('DATA_DIR', './data')
os.makedirs(DATA_DIR, exist_ok=True)

# Update file paths to use data directory
HISTORY_FILE = os.path.join(DATA_DIR, "chat_history.csv")
TEST_HISTORY_CSV = os.path.join(DATA_DIR, "test_history.csv")
PERFORMANCE_CSV = os.path.join(DATA_DIR, "performance.csv")
CODE_PROBLEMS_FILE = os.path.join(DATA_DIR, "code_problems.json")

PROGRAMMING_LANGUAGES = ["python", "java", "javascript", "cpp", "c"]

class DomainRequest(BaseModel):
    domain: str
    difficulty: str  # beginner, intermediate, advanced

class AnswerRequest(BaseModel):
    session_id: str
    answer: str

class SignupRequest(BaseModel):
    username: str
    password: str

@app.post("/token")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    access_token = create_access_token(
        data={"sub": user["username"]},
        username=user["username"],
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/signup")
def signup(signup_data: SignupRequest):
    # Check if user already exists
    users = []
    if os.path.exists(USERS_CSV_PATH):
        with open(USERS_CSV_PATH, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            users = list(reader)
    
    # Check if username already exists
    for user in users:
        if user['username'] == signup_data.username:
            raise HTTPException(status_code=400, detail="Username already exists")
    
    # Add new user to CSV
    with open(USERS_CSV_PATH, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        # If file is empty, write header
        if not users:
            writer.writerow(['username', 'password'])
        writer.writerow([signup_data.username, signup_data.password])
    
    return {"message": "User created successfully"}

@app.post("/logout")
def logout(current_user: dict = Depends(get_current_user)):
    # Remove the user's secret key to invalidate all tokens for this user
    username = current_user["username"]
    if username in user_secret_keys:
        del user_secret_keys[username]
    return {"message": "Logged out"}

def initialize_csv_files():
    # Initialize test history CSV
    if not os.path.exists(TEST_HISTORY_CSV):
        with open(TEST_HISTORY_CSV, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['test_id', 'username', 'domain', 'difficulty', 'start_time', 'end_time', 'total_questions', 'score'])
    
    # Initialize performance CSV
    if not os.path.exists(PERFORMANCE_CSV):
        with open(PERFORMANCE_CSV, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['username', 'domain', 'difficulty', 'question', 'answer', 'feedback', 'score', 'timestamp'])

def save_test_history(test_id, username, domain, difficulty, start_time, end_time, total_questions, score):
    try:
        print(f"DEBUG: Saving test history - {test_id}, {username}, {domain}, {difficulty}, {score}")
        with open(TEST_HISTORY_CSV, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([test_id, username, domain, difficulty, start_time, end_time, total_questions, score])
        print(f"DEBUG: Successfully saved test history for {username}")
    except Exception as e:
        print(f"ERROR: Failed to save test history: {e}")

def save_performance_data(username, domain, difficulty, question, answer, feedback, score, timestamp):
    with open(PERFORMANCE_CSV, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([username, domain, difficulty, question, answer, feedback, score, timestamp])

def calculate_score_from_feedback(feedback):
    # Simple scoring based on feedback content
    if "Good:" in feedback and "Missing Key Points:" not in feedback:
        return 10
    elif "Good:" in feedback and "Missing Key Points:" in feedback:
        return 7
    elif "Missing Key Points:" in feedback or "Need to Add:" in feedback:
        return 4
    else:
        return 1

def generate_code_problems():
    """Generate comprehensive programming problems for all languages and difficulties"""
    if os.path.exists(CODE_PROBLEMS_FILE):
        print("Code problems file already exists, skipping generation")
        return
    
    problems = {}
    
    for language in PROGRAMMING_LANGUAGES:
        problems[language] = {}
        
        for difficulty in ["easy", "medium", "advanced"]:
            print(f"Generating {difficulty} problems for {language}...")
            
            if difficulty == "easy":
                prompt = f"""Generate 15 basic programming problems for {language}. Include:
                - Basic syntax and operations
                - Variables, data types, operators
                - Simple loops and conditions
                - Basic input/output
                - Simple functions
                
                Return as JSON array with this structure:
                [{{"title": "Problem Title", "description": "Problem description", "example": "Example with input/output", "solution": "Complete solution with explanation", "concepts": ["concept1", "concept2"]}}]
                """
            elif difficulty == "medium":
                prompt = f"""Generate 15 intermediate programming problems for {language}. Include:
                - String manipulation and parsing
                - Arrays and lists operations
                - Basic algorithms (sorting, searching)
                - File handling
                - Error handling
                - Object-oriented concepts (if applicable)
                
                Return as JSON array with this structure:
                [{{"title": "Problem Title", "description": "Problem description", "example": "Example with input/output", "solution": "Complete solution with explanation", "concepts": ["concept1", "concept2"]}}]
                """
            else:  # advanced
                prompt = f"""Generate 25 advanced Data Structures and Algorithms problems for {language}. Cover:
                
                EXHAUSTIVE DSA COVERAGE:
                1. Arrays & Strings: Two pointers, sliding window, prefix sums
                2. Linked Lists: Reversal, cycle detection, merging
                3. Stacks & Queues: Monotonic stack, deque operations
                4. Trees: Binary tree traversals, BST operations, tree construction
                5. Graphs: DFS, BFS, shortest paths, topological sort
                6. Dynamic Programming: 1D, 2D DP, memoization
                7. Greedy Algorithms: Activity selection, huffman coding
                8. Backtracking: N-Queens, sudoku solver, permutations
                9. Sorting & Searching: Quick sort, merge sort, binary search variants
                10. Heap/Priority Queue: Min/max heap operations
                
                Each problem should have:
                - Clear problem statement
                - Time/space complexity analysis
                - Step-by-step solution approach
                - Complete working code
                - Edge cases explanation
                
                Return as JSON array with this structure:
                [{{"title": "Problem Title", "description": "Detailed problem description", "approach": "Step-by-step approach", "solution": "Complete optimized solution", "time_complexity": "O(n)", "space_complexity": "O(1)", "concepts": ["DSA topics"], "difficulty_reason": "Why this is advanced"}}]
                """
            
            try:
                response = model.generate_content(prompt)
                # Clean and parse the response
                response_text = response.text.strip()
                if response_text.startswith('```json'):
                    response_text = response_text[7:]
                if response_text.endswith('```'):
                    response_text = response_text[:-3]
                
                problems_data = json.loads(response_text)
                problems[language][difficulty] = problems_data
                
            except Exception as e:
                print(f"Error generating {difficulty} problems for {language}: {e}")
                # Fallback with basic structure
                problems[language][difficulty] = [
                    {
                        "title": f"Sample {difficulty.title()} Problem",
                        "description": f"A sample {difficulty} level problem for {language}",
                        "solution": f"// Sample solution for {language}",
                        "concepts": [f"{difficulty}_programming"]
                    }
                ]
    
    # Save to file
    with open(CODE_PROBLEMS_FILE, 'w', encoding='utf-8') as f:
        json.dump(problems, f, indent=2, ensure_ascii=False)
    
    print(f"Generated code problems saved to {CODE_PROBLEMS_FILE}")

def load_code_problems():
    """Load code problems from file"""
    try:
        with open(CODE_PROBLEMS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

# Initialize CSV files on startup
initialize_csv_files()

# Generate code problems if not exists
generate_code_problems()

@app.get("/domains")
def get_domains(current_user: dict = Depends(get_current_user)):
    return {"domains": AVAILABLE_DOMAINS}

@app.post("/start")
def start_interview(req: DomainRequest, current_user: dict = Depends(get_current_user)):
    domain = req.domain.lower()
    difficulty = req.difficulty.lower()
    if domain not in AVAILABLE_DOMAINS:
        raise HTTPException(status_code=400, detail="Invalid domain")
    if difficulty not in ["beginner", "intermediate", "advanced"]:
        raise HTTPException(status_code=400, detail="Invalid difficulty level")
    try:
        prompt = f"""Generate 10 interview questions for the domain: {domain} at {difficulty} difficulty level. 
        
        Difficulty guidelines:
        - Beginner: Basic concepts, definitions, simple implementations
        - Intermediate: Practical applications, problem-solving, some advanced concepts
        - Advanced: Complex scenarios, optimization, architecture decisions, deep technical knowledge
        
        Return only the questions as a numbered list."""
        
        response = model.generate_content(prompt)
        questions = [q.strip() for q in response.text.split('\n') if q.strip() and q[0].isdigit()]
        questions = [q[q.find('.')+1:].strip() if '.' in q else q for q in questions]
        if not questions:
            raise Exception("No questions generated")
    except Exception:
        questions = [f"Default {difficulty} question for {domain}."]
    session_id = os.urandom(8).hex()
    start_time = datetime.now().isoformat()
    sessions[session_id] = {
        "domain": domain, 
        "difficulty": difficulty, 
        "q_idx": 0, 
        "questions": questions,
        "username": current_user["username"],
        "start_time": start_time,
        "scores": []
    }
    return {"session_id": session_id, "question": questions[0]}

@app.post("/next")
def next_question(req: AnswerRequest, current_user: dict = Depends(get_current_user)):
    session = sessions.get(req.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    domain = session["domain"]
    q_idx = session["q_idx"]
    questions = session["questions"]
    question = questions[q_idx]
    try:
        prompt = f"""
        Domain: {domain}
        Question: {question}
        User's answer: {req.answer}
        
        Analyze the question type and provide appropriate feedback:

        **QUESTION:** {question}

        **YOUR ANSWER ANALYSIS:**
        ✅ Good: [what they got right - be brief]
        ❌ Missing Key Points: [specific concepts/details they missed - be precise]
        💡 Need to Add: [what they should include to complete the answer]

        **COMPLETE ANSWER:**
        [Provide a direct, comprehensive answer that covers all key points for this question type. If it's a conceptual question, give a clear explanation. If it's a scenario-based question, provide an example. Match the answer style to what the question is asking for.]

        Keep feedback focused on the actual question asked. Don't force scenario examples for conceptual questions.
        """
        response = model.generate_content(prompt)
        suggestion = response.text.strip()
    except Exception:
        suggestion = "Could not fetch suggestions at this time."
    
    # Calculate score and save performance data
    score = calculate_score_from_feedback(suggestion)
    session["scores"].append(score)
    timestamp = datetime.now().isoformat()
    
    save_performance_data(
        session["username"], 
        domain, 
        session["difficulty"], 
        question, 
        req.answer, 
        suggestion, 
        score, 
        timestamp
    )
    
    with open(HISTORY_FILE, "a", newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([req.session_id, current_user["username"], domain, question, req.answer, suggestion])
    
    q_idx += 1
    session["q_idx"] = q_idx
    
    if q_idx < len(questions):
        next_q = questions[q_idx]
        done = False
    else:
        # Test completed - save test history
        print(f"DEBUG: Test completed for session {req.session_id}")
        end_time = datetime.now().isoformat()
        total_score = sum(session["scores"])
        average_score = total_score / len(session["scores"]) if session["scores"] else 0
        print(f"DEBUG: Total score: {total_score}, Average: {average_score}, Scores: {session['scores']}")
        
        save_test_history(
            req.session_id,
            session["username"],
            domain,
            session["difficulty"],
            session["start_time"],
            end_time,
            len(questions),
            round(average_score, 2)
        )
        
        next_q = None
        done = True
    return {"suggestion": suggestion, "next_question": next_q, "done": done}

@app.get("/dashboard")
def get_dashboard(current_user: dict = Depends(get_current_user)):
    username = current_user["username"]
    
    # Read test history
    test_stats = {"total_tests": 0, "average_score": 0, "tests_by_domain": {}, "tests_by_difficulty": {}}
    try:
        with open(TEST_HISTORY_CSV, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            user_tests = [row for row in reader if row['username'] == username]
            
            if user_tests:
                test_stats["total_tests"] = len(user_tests)
                scores = [float(row['score']) for row in user_tests if row['score']]
                test_stats["average_score"] = round(sum(scores) / len(scores), 2) if scores else 0
                
                # Group by domain
                for test in user_tests:
                    domain = test['domain']
                    if domain not in test_stats["tests_by_domain"]:
                        test_stats["tests_by_domain"][domain] = {"count": 0, "avg_score": 0, "scores": []}
                    test_stats["tests_by_domain"][domain]["count"] += 1
                    if test['score']:
                        test_stats["tests_by_domain"][domain]["scores"].append(float(test['score']))
                
                # Calculate average scores by domain
                for domain in test_stats["tests_by_domain"]:
                    scores = test_stats["tests_by_domain"][domain]["scores"]
                    test_stats["tests_by_domain"][domain]["avg_score"] = round(sum(scores) / len(scores), 2) if scores else 0
                    del test_stats["tests_by_domain"][domain]["scores"]  # Remove raw scores from response
                
                # Group by difficulty
                for test in user_tests:
                    difficulty = test['difficulty']
                    if difficulty not in test_stats["tests_by_difficulty"]:
                        test_stats["tests_by_difficulty"][difficulty] = {"count": 0, "avg_score": 0, "scores": []}
                    test_stats["tests_by_difficulty"][difficulty]["count"] += 1
                    if test['score']:
                        test_stats["tests_by_difficulty"][difficulty]["scores"].append(float(test['score']))
                
                # Calculate average scores by difficulty
                for difficulty in test_stats["tests_by_difficulty"]:
                    scores = test_stats["tests_by_difficulty"][difficulty]["scores"]
                    test_stats["tests_by_difficulty"][difficulty]["avg_score"] = round(sum(scores) / len(scores), 2) if scores else 0
                    del test_stats["tests_by_difficulty"][difficulty]["scores"]  # Remove raw scores from response
    except FileNotFoundError:
        pass
    
    # Read performance data for topic analysis
    topic_performance = {"strong_topics": [], "weak_topics": []}
    try:
        with open(PERFORMANCE_CSV, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            user_performance = [row for row in reader if row['username'] == username and row['score']]
            
            if user_performance:
                # Group by domain for topic analysis
                domain_scores = {}
                for row in user_performance:
                    domain = row['domain']
                    score = float(row['score'])
                    if domain not in domain_scores:
                        domain_scores[domain] = []
                    domain_scores[domain].append(score)
                
                # Calculate average scores and classify
                for domain, scores in domain_scores.items():
                    avg_score = sum(scores) / len(scores)
                    if avg_score >= 7:
                        topic_performance["strong_topics"].append({"topic": domain, "avg_score": round(avg_score, 2)})
                    elif avg_score < 5:
                        topic_performance["weak_topics"].append({"topic": domain, "avg_score": round(avg_score, 2)})
                
                # Sort by score
                topic_performance["strong_topics"].sort(key=lambda x: x["avg_score"], reverse=True)
                topic_performance["weak_topics"].sort(key=lambda x: x["avg_score"])
    except FileNotFoundError:
        pass
    
    return {
        "test_statistics": test_stats,
        "topic_performance": topic_performance
    }

@app.post("/resume-analysis")
async def analyze_resume(file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")
    
    # Extract text from different file types
    text_content = ""
    try:
        if file.filename.endswith('.pdf'):
            # Read PDF
            content = await file.read()
            with io.BytesIO(content) as pdf_file:
                with pdfplumber.open(pdf_file) as pdf:
                    text_content = ""
                    for page in pdf.pages:
                        text_content += page.extract_text() or ""
        
        elif file.filename.endswith('.docx'):
            # Read DOCX
            content = await file.read()
            doc = docx.Document(io.BytesIO(content))
            text_content = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        
        elif file.filename.endswith('.txt'):
            # Read TXT
            content = await file.read()
            text_content = content.decode('utf-8')
        
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Please upload PDF, DOCX, or TXT files.")
        
        if not text_content.strip():
            raise HTTPException(status_code=400, detail="Could not extract text from the file")
        
        # Analyze resume using AI
        analysis_prompt = f"""
        Analyze this resume and provide detailed feedback:

        RESUME CONTENT:
        {text_content}

        Please provide analysis in the following format:

        **OVERALL SCORE: X/10**

        **STRENGTHS:**
        • [List specific strengths found in the resume]

        **AREAS FOR IMPROVEMENT:**
        • [List specific areas that need improvement]

        **TECHNICAL SKILLS ASSESSMENT:**
        • [Evaluate technical skills mentioned]

        **EXPERIENCE ANALYSIS:**
        • [Analyze work experience and projects]

        **FORMATTING & STRUCTURE:**
        • [Comment on resume structure and formatting]

        **RECOMMENDATIONS:**
        • [Specific actionable recommendations]

        **KEYWORDS & ATS OPTIMIZATION:**
        • [Suggest relevant keywords for ATS systems]
        """
        
        response = model.generate_content(analysis_prompt)
        analysis = response.text.strip()
        
        return {
            "filename": file.filename,
            "analysis": analysis,
            "text_length": len(text_content)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@app.get("/code-refresher/languages")
def get_programming_languages(current_user: dict = Depends(get_current_user)):
    """Get available programming languages"""
    return {"languages": PROGRAMMING_LANGUAGES}

@app.get("/code-refresher/{language}/{difficulty}")
def get_code_problems(language: str, difficulty: str, current_user: dict = Depends(get_current_user)):
    """Get code problems for specific language and difficulty"""
    if language not in PROGRAMMING_LANGUAGES:
        raise HTTPException(status_code=400, detail="Invalid programming language")
    
    if difficulty not in ["easy", "medium", "advanced"]:
        raise HTTPException(status_code=400, detail="Invalid difficulty level")
    
    problems = load_code_problems()
    
    if language not in problems or difficulty not in problems[language]:
        raise HTTPException(status_code=404, detail="Problems not found for this language and difficulty")
    
    return {
        "language": language,
        "difficulty": difficulty,
        "problems": problems[language][difficulty],
        "total_problems": len(problems[language][difficulty])
    }
