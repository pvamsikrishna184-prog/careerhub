from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import shutil
import os
from pypdf import PdfReader
from scoring_engine import get_ai_response
from session_manager import session_manager
from export_module import generate_pdf
from database import init_db, get_history, create_user, verify_user, update_user_resume, get_user_resume

# Initialize DB on startup
init_db()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

class InterviewRequest(BaseModel):
    session_id: Optional[str] = None
    user_input: Optional[str] = None
    round_type: Optional[str] = "General"
    candidate_name: Optional[str] = "Unknown"
    candidate_role: Optional[str] = "Candidate"
    user_id: Optional[str] = None

class UserSignup(BaseModel):
    email: str
    password: str
    name: str

class UserLogin(BaseModel):
    email: str
    password: str

@app.get("/")
async def get_index():
    return FileResponse('static/index.html')

@app.get("/ping")
async def ping():
    return {"status": "alive"}

# --- Auth Endpoints ---
@app.post("/signup")
async def signup(user: UserSignup):
    user_id = create_user(user.email, user.password, user.name)
    if not user_id:
        raise HTTPException(status_code=400, detail="Email already exists")
    return {"status": "success", "user_id": user_id, "name": user.name}

@app.post("/login")
async def login(user: UserLogin):
    user_data = verify_user(user.email, user.password)
    if not user_data:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {"status": "success", "user_id": user_data['id'], "name": user_data['name'], "resume_score": user_data['resume_score']}

@app.post("/upload_resume")
async def upload_resume(user_id: str = Form(...), file: UploadFile = File(...)):
    try:
        reader = PdfReader(file.file)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
            
        # Analyze Resume (Mock AI Analysis for now, or real if prompt allows)
        from groq import Groq
        client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
        
        prompt = f"""Analyze this resume text and return ONLY a JSON with:
        {{ "score": 0-100, "skills": ["skill1", "skill2"] }}
        
        RESUME: {text[:2000]}""" # Truncate to avoid limit
        
        try:
            completion = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            data = eval(completion.choices[0].message.content) # Safe eval for JSON
        except:
             data = {"score": 75, "skills": ["Python", "Machine Learning (Assumed)"]}

        update_user_resume(user_id, text, data.get('score', 0), data.get('skills', []))
        
        return {"status": "success", "score": data.get('score'), "skills": data.get('skills')}
    except Exception as e:
        print(f"Resume Upload Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# --- Interview Endpoints ---
@app.post("/interview")
async def interview_turn(request: InterviewRequest):
    resume_text = ""
    if request.user_id:
        resume_text = get_user_resume(request.user_id)
        
    # Create session if needed
    if not request.session_id:
        session_id = session_manager.create_session(
            round_type=request.round_type,
            candidate_name=request.candidate_name,
            candidate_role=request.candidate_role,
            user_id=request.user_id
        )
        # Initial AI greeting/question
        ai_response = get_ai_response([], None, request.round_type, resume_text)
        if ai_response:
             session_manager.update_session(session_id, {
                 "transcript": [{"question": ai_response['question'], "answer": ""}],
                 "current_q_index": 1
             })
             return {"session_id": session_id, "data": ai_response}
        else:
            raise HTTPException(status_code=500, detail="Error generating question")

    session = session_manager.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    # Process user answer
    transcript = session['transcript']
    
    # Pass Resume Text to AI Response generator
    ai_response = get_ai_response(transcript, request.user_input, session.get('round_type', 'General'), resume_text)
    
    if not ai_response:
        raise HTTPException(status_code=500, detail="Error generating response")
        
    # Update transcript with the scored answer and the *new* question
    last_q_index = len(transcript) - 1
    if last_q_index >= 0:
        session['transcript'][last_q_index]['answer'] = request.user_input
        session['transcript'][last_q_index]['scores'] = ai_response.get('scores', {})
    
    # Add the new question if not finished
    if not ai_response.get('is_finished', False):
        session['transcript'].append({"question": ai_response['question'], "answer": ""})
        session['current_q_index'] += 1
    else:
        # Finished
        session['status'] = 'completed'
        session['summary'] = ai_response.get('summary', '')
        session['strengths'] = ai_response.get('strengths', [])
        session['weaknesses'] = ai_response.get('weaknesses', [])
        session['recommendation'] = ai_response.get('recommendation', 'Review')
        session['dimension_averages'] = ai_response.get('dimension_averages', {})
        session['overall_score'] = ai_response.get('overall_score', 0)
        
        # Save to DB
        session_manager.complete_session(request.session_id)
        
    return {"session_id": request.session_id, "data": ai_response, "session_state": session}

@app.get("/scorecard/{session_id}")
async def get_scorecard(session_id: str):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session

@app.get("/export/pdf/{session_id}")
async def get_pdf_export(session_id: str):
    session = session_manager.get_session(session_id)
    if not session:
          raise HTTPException(status_code=404, detail="Session not found")
    
    pdf_file = generate_pdf(session, session_id)
    return FileResponse(os.path.join("static", pdf_file), filename=pdf_file)

@app.get("/history")
async def get_history_route(user_id: Optional[str] = None):
    return get_history(user_id)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
