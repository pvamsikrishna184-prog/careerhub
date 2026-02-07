from fpdf import FPDF
import os
import datetime

class PDFScorecard(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 16)
        self.cell(0, 10, 'Candidate Interview Scorecard', 0, 1, 'C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

    def chapter_title(self, title):
        self.set_font('Arial', 'B', 12)
        self.set_fill_color(200, 220, 255)
        self.cell(0, 10, title, 0, 1, 'L', 1)
        self.ln(4)

    def chapter_body(self, body):
        self.set_font('Arial', '', 11)
        self.multi_cell(0, 10, body)
        self.ln()

def generate_pdf(session_data, session_id):
    pdf = PDFScorecard()
    pdf.add_page()
    
    # --- Candidate Information ---
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(40, 10, 'Candidate Name:', 0, 0)
    pdf.set_font('Arial', '', 12)
    pdf.cell(60, 10, session_data.get('candidate_name', 'Unknown'), 0, 0)
    
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(30, 10, 'Role:', 0, 0)
    pdf.set_font('Arial', '', 12)
    pdf.cell(0, 10, session_data.get('candidate_role', 'N/A'), 0, 1)

    pdf.set_font('Arial', 'B', 12)
    pdf.cell(40, 10, 'Date:', 0, 0)
    pdf.set_font('Arial', '', 12)
    pdf.cell(60, 10, datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), 0, 0)

    pdf.set_font('Arial', 'B', 12)
    pdf.cell(30, 10, 'Round:', 0, 0)
    pdf.set_font('Arial', '', 12)
    pdf.cell(0, 10, session_data.get('round_type', 'General'), 0, 1)
    pdf.ln(5)

    # --- Executive Summary ---
    pdf.chapter_title("Executive Summary")
    
    overall = session_data.get('overall_score', 0.0)
    pass_fail = session_data.get('pass_fail', 'Pending')
    rec = session_data.get('recommendation', 'Review')
    
    pdf.set_font('Arial', 'B', 14)
    # Color logic
    if pass_fail == "Pass":
        pdf.set_text_color(0, 128, 0)
    elif pass_fail == "Fail":
        pdf.set_text_color(192, 0, 0)
    
    pdf.cell(0, 10, f"Overall Score: {overall}/10  |  Result: {pass_fail}", 0, 1, 'L')
    pdf.cell(0, 10, f"Recommendation: {rec}", 0, 1, 'L')
    pdf.set_text_color(0, 0, 0)
    pdf.ln(2)
    
    pdf.set_font('Arial', '', 11)
    pdf.multi_cell(0, 6, session_data.get('summary', 'No summary available.'))
    pdf.ln(5)

    # --- Dimension Analysis ---
    pdf.chapter_title("Dimension Analysis")
    pdf.set_font('Arial', '', 11)
    avgs = session_data.get('dimension_averages', {})
    
    # Simple Bar Visualization (Text based)
    for dim, score in avgs.items():
        bar_len = int(score * 5) # Scale to ~50 chars max
        bar = '█' * bar_len
        pdf.cell(50, 8, f"{dim.replace('_', ' ').title()}", 0, 0)
        pdf.cell(15, 8, f"{score}", 0, 0)
        pdf.set_text_color(100, 100, 255)
        pdf.cell(0, 8, bar, 0, 1)
        pdf.set_text_color(0, 0, 0)
    pdf.ln(5)

    # --- Key Observations ---
    pdf.chapter_title("Key Observations")
    
    strengths = session_data.get('strengths', [])
    weaknesses = session_data.get('weaknesses', [])
    
    pdf.set_font('Arial', 'B', 11)
    pdf.cell(0, 8, "Strengths:", 0, 1)
    pdf.set_font('Arial', '', 11)
    if strengths:
        for s in strengths:
            pdf.cell(10, 6, "- ", 0, 0)
            pdf.multi_cell(0, 6, s)
            pdf.ln()
    else:
        pdf.cell(0, 6, "None noted.", 0, 1)
    pdf.ln(2)

    pdf.set_font('Arial', 'B', 11)
    pdf.cell(0, 8, "Areas for Improvement:", 0, 1)
    pdf.set_font('Arial', '', 11)
    if weaknesses:
        for w in weaknesses:
            pdf.cell(10, 6, "- ", 0, 0)
            pdf.multi_cell(0, 6, w)
            pdf.ln()
    else:
         pdf.cell(0, 6, "None noted.", 0, 1)
    pdf.ln(5)

    # --- Q&A Transcript ---
    pdf.add_page()
    pdf.chapter_title("Interview Transcript & Detailed Scoring")
    
    # Table Header
    pdf.set_font('Arial', 'B', 10)
    pdf.set_fill_color(240, 240, 240)
    pdf.cell(10, 8, '#', 1, 0, 'C', 1)
    pdf.cell(70, 8, 'Question', 1, 0, 'C', 1)
    pdf.cell(70, 8, 'Answer (Excerpt)', 1, 0, 'C', 1)
    pdf.cell(10, 8, 'Cl', 1, 0, 'C', 1)
    pdf.cell(10, 8, 'Tc', 1, 0, 'C', 1)
    pdf.cell(10, 8, 'Cm', 1, 0, 'C', 1)
    pdf.cell(10, 8, 'Cf', 1, 1, 'C', 1) # Line break
    
    pdf.set_font('Arial', '', 9)
    transcript = session_data.get('transcript', [])
    for idx, item in enumerate(transcript):
        if not item.get('answer'): continue
        
        q = item.get('question', '')[:60] + "..."
        a = item.get('answer', '')[:60] + "..."
        s = item.get('scores', {})
        
        pdf.cell(10, 8, str(idx+1), 1, 0, 'C')
        pdf.cell(70, 8, q, 1, 0, 'L')
        pdf.cell(70, 8, a, 1, 0, 'L')
        pdf.cell(10, 8, str(s.get('clarity', '-')), 1, 0, 'C')
        pdf.cell(10, 8, str(s.get('technical_accuracy', '-')), 1, 0, 'C')
        pdf.cell(10, 8, str(s.get('completeness', '-')), 1, 0, 'C')
        pdf.cell(10, 8, str(s.get('confidence', '-')), 1, 1, 'C')

    output_path = f"scorecard_{session_id}.pdf"
    pdf.output(os.path.join("static", output_path))
    return output_path
