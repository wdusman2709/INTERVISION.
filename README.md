INTERVISION
An AI-Powered Evaluation and Learning Platform
About
INTERVISION is a web-based application that uses Google Gemini AI to evaluate answers and provide useful feedback. It helps users understand their performance, identify areas for improvement, practise interview questions, and track their progress.
The aim of INTERVISION is to make evaluation easier, more informative, and useful for continuous learning.
Features
Dashboard: View an overview of evaluation activity and progress.
Universal Evaluator: Evaluate answers and written submissions using structured assessment criteria.
Mock Interview: Practise interview questions and review feedback.
Coding Lab: Review Python code and identify selected issues.
Learning Center: Get suggestions for improving weaker areas.
Evaluation History: View previously completed evaluations.
Performance Analytics: Understand scores and progress through charts and summaries.
Reports: Review and export evaluation results.
Technologies Used
Python
Streamlit
Google Gemini AI
SQLite
Pandas
Plotly
Getting Started
Requirements
Python 3.11 or later
A Google Gemini API key
Installation
Download or clone the project.
Open a terminal in the project folder.
Install the required packages:
pip install -r requirements.txt
Configure your Gemini API key in .streamlit/secrets.toml:
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
Initialize the database:
python database/seed.py
Start the application:
streamlit run app.py
Open the local URL displayed in the terminal.
Running Tests
To run the automated tests:
python -m pytest -q
Note
AI-generated evaluation and feedback are intended to support learning and should be reviewed with appropriate judgement. The Coding Lab currently reviews Python code; it does not execute submitted programs.
Project Goal
INTERVISION brings evaluation, feedback, interview practice, and performance tracking together in one platform to support continuous improvement.
Assess. Understand. Improve. Excel.
