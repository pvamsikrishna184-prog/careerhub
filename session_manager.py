import uuid

from database import save_interview, get_session_from_db

class SessionManager:
    def __init__(self):
        self.sessions = {}
        
        # 1-5 Scale for weights
        self.WEIGHTS = {
            "Screening": {"clarity": 4, "confidence": 4, "technical_accuracy": 2, "completeness": 2},
            "Technical": {"technical_accuracy": 5, "completeness": 4, "clarity": 3, "confidence": 2},
            "Problem Solving": {"completeness": 5, "clarity": 4, "technical_accuracy": 3, "confidence": 3},
            "General": {"clarity": 1, "confidence": 1, "technical_accuracy": 1, "completeness": 1}
        }
        
        self.THRESHOLDS = {
            "Screening": 6.0,
            "Technical": 6.5,
            "Problem Solving": 7.0,
            "General": 5.0
        }

    def create_session(self, round_type="General", candidate_name="Unknown", candidate_role="Candidate", user_id=None):
        session_id = str(uuid.uuid4())
        self.sessions[session_id] = {
            "session_id": session_id,
            "user_id": user_id,
            "round_type": round_type,
            "candidate_name": candidate_name,
            "candidate_role": candidate_role,
            "transcript": [],
            "scores": [],
            "current_q_index": 0,
            "dimension_averages": {},
            "overall_score": 0,
            "summary": "",
            "strengths": [],
            "weaknesses": [],
            "recommendation": "",
            "pass_fail": "Pending",
            "status": "active"
        }
        return session_id

    def get_session(self, session_id):
        if session_id in self.sessions:
            return self.sessions[session_id]
        return get_session_from_db(session_id)

    def update_session(self, session_id, data):
        if session_id in self.sessions:
            self.sessions[session_id].update(data)
            
            # Recalculate averages if scores changed
            # We need to look at the transcript to get all scores
            self._recalculate_scores(session_id)
            return True
        return False
        
    def _recalculate_scores(self, session_id):
        session = self.sessions[session_id]
        transcript = session.get('transcript', [])
        round_type = session.get('round_type', 'General')
        weights = self.WEIGHTS.get(round_type, self.WEIGHTS['General'])
        
        total_dim_scores = {"clarity": 0, "confidence": 0, "technical_accuracy": 0, "completeness": 0}
        counts = {"clarity": 0, "confidence": 0, "technical_accuracy": 0, "completeness": 0}
        
        weighted_sum_total = 0
        total_weight_used = 0
        
        valid_answers = 0
        
        for item in transcript:
            s = item.get('scores')
            if s and isinstance(s, dict) and 'clarity' in s: # Check if scored
                valid_answers += 1
                
                # Turn Score Calculation
                turn_weighted_sum = 0
                turn_weight_total = 0
                
                for dim in total_dim_scores.keys():
                    val = s.get(dim, 0)
                    w = weights.get(dim, 1)
                    
                    total_dim_scores[dim] += val
                    counts[dim] += 1
                    
                    turn_weighted_sum += val * w
                    turn_weight_total += w
                
                if turn_weight_total > 0:
                    weighted_sum_total += (turn_weighted_sum / turn_weight_total) # Avg of this turn
        
        # Averages per dimension
        avgs = {}
        for dim in total_dim_scores:
            if counts[dim] > 0:
                avgs[dim] = round(total_dim_scores[dim] / counts[dim], 1)
            else:
                avgs[dim] = 0
        
        session['dimension_averages'] = avgs
        
        # Overall Weighted Score
        if valid_answers > 0:
            session['overall_score'] = round(weighted_sum_total / valid_answers, 1)
        else:
            session['overall_score'] = 0

    def complete_session(self, session_id):
        if session_id in self.sessions:
            self._recalculate_scores(session_id) # Ensure final calc
            session = self.sessions[session_id]
            
            threshold = self.THRESHOLDS.get(session.get('round_type', 'General'), 5.0)
            score = session['overall_score']
            
            # Strict Pass/Fail
            if score >= threshold:
                pass_fail = "Pass"
            else:
                pass_fail = "Fail"
            
            session['pass_fail'] = pass_fail
            
            # Determine Recommendation if AI didn't provide strict one, or override
            if pass_fail == "Fail":
                session['recommendation'] = "Reject (Below Threshold)"
            elif pass_fail == "Pass" and not session.get('recommendation'):
                 session['recommendation'] = "Proceed to Next Round"

            # Save to DB
            save_interview(session)
            return session
        return None
        
session_manager = SessionManager()
