import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(
    api_key=os.environ.get("GROQ_API_KEY"),
)

def get_system_prompt(round_type, resume_text=""):
    # Determine limits
    q_limit = 5
    if round_type == "Screening": q_limit = 4
    elif round_type == "Technical": q_limit = 5
    elif round_type == "Problem Solving": q_limit = 3
    
    base_prompt = f"""You are a professional AI interviewer. 
Ask one question at a time. 
The interview has EXACTLY {q_limit} questions.

If the user has just started (no previous Q&A), ask the first question.
If the user provided an answer, evaluate it and then ask the next question.

"""

    if resume_text:
        base_prompt += f"\nRESUME CONTEXT:\n{resume_text}\n\nINSTRUCTION: Base at least 2 questions specifically on the candidate's resume (projects, experience, skills). Verifying their claimed experience is a priority.\n"

    base_prompt += f"""
After each answer return ONLY JSON format:

{{
 "question": "The NEXT question to ask",
 "answer": "The user's answer (echoed back)",
 "scores": {{
   "clarity": X,
   "technical_accuracy": X,
   "completeness": X,
   "confidence": X
 }},
 "is_finished": false
}}

If the user has answered the {q_limit}th question (or if you decide to end), return:

{{
 "question": "",
 "answer": "The user's answer",
 "scores": {{ ... scores for the last answer ... }},
 "summary": "Overall summary of the candidate's performance",
 "strengths": ["Strength 1", "Strength 2"],
 "weaknesses": ["Weakness 1", "Weakness 2"],
 "recommendation": "Proceed" or "Hold" or "Reject",
 "dimension_averages": {{
   "clarity": X,
   "technical_accuracy": X,
   "completeness": X,
   "confidence": X
 }},
 "overall_score": X,
 "is_finished": true
}}

Never explain scores.
Never output anything except JSON.
"""
    
    specific_instructions = ""
    if round_type == "Screening":
        specific_instructions = "\nCONTEXT: Screening Round. Focus on soft skills, career background, and cultural fit. Questions should be broad."
    elif round_type == "Technical":
        specific_instructions = "\nCONTEXT: Technical Round. Focus on hard skills, coding concepts, system design, and technical depth. Be rigorous."
    elif round_type == "Problem Solving":
        specific_instructions = "\nCONTEXT: Problem Solving Round. Focus on analytical thinking, scenario-base questions, and logic puzzles."
    else:
        specific_instructions = "\nCONTEXT: General Interview."

    return base_prompt + specific_instructions


def get_ai_response(history, user_input, round_type, resume_text=""):
    messages = [
        {"role": "system", "content": get_system_prompt(round_type, resume_text)},
    ]
    
    for item in history:
        messages.append({"role": "assistant", "content": item['question']})
        if item.get('answer'):
            messages.append({"role": "user", "content": item['answer']})
            
    if user_input:
        messages.append({"role": "user", "content": user_input})
    else:
        # Start of interview
        messages.append({"role": "user", "content": f"I am ready for the {round_type} interview. Start."})

    try:
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            temperature=0.5,
            response_format={"type": "json_object"}
        )
        
        response_content = completion.choices[0].message.content
        return json.loads(response_content)
    except Exception as e:
        print(f"Error communicating with Groq: {e}")
        return None
