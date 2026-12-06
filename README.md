
# INTERVISION

### An AI-Powered Evaluation and Learning Platform

**Assess. Understand. Improve. Excel.**

---

## About the Project

INTERVISION is an AI-powered web application designed to make evaluation and learning easier, smarter, and more effective.

Using Google Gemini AI, the platform evaluates answers and written submissions, provides meaningful feedback, identifies areas for improvement, and helps users understand their performance.

INTERVISION brings evaluation, interview practice, coding assessment, learning support, and performance tracking together in one platform.

## Features

### 1. Dashboard
Provides an overview of user activities, evaluation results, and performance progress.

### 2. Universal Evaluator
Evaluates answers and written submissions using structured assessment criteria and provides detailed feedback.

### 3. Mock Interview
Helps users practise interview questions and improve their answering skills through AI-based evaluation.

### 4. Coding Lab
Allows users to review Python code and identify selected coding issues.

### 5. Learning Center
Provides learning suggestions and recommendations based on areas that need improvement.

### 6. Evaluation History
Maintains records of previous evaluations so users can review their results.

### 7. Performance Analytics
Displays evaluation scores, performance trends, and progress through charts and summaries.

### 8. Reports
Allows users to review and export their evaluation results.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Application development |
| Streamlit | Web application interface |
| Google Gemini AI | AI-powered evaluation |
| SQLite | Database management |
| Pandas | Data processing |
| Plotly | Data visualization |

## Installation and Setup

### Prerequisites

- Python 3.11 or later
- Google Gemini API key
- Internet connection

### Step 1: Clone or Download the Project

Download the project repository and open its folder in your terminal.

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 3: Configure Gemini API Key

Create a file named `secrets.toml` inside the `.streamlit` folder.

Add the following:

```toml
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
```

Replace the placeholder with your actual Gemini API key.

### Step 4: Initialize the Database

```bash
python database/seed.py
```

### Step 5: Run the Application

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal to access INTERVISION.

## Running Tests

To execute the automated test suite, run:

```bash
python -m pytest -q
```

## Project Goal

The main goal of INTERVISION is to transform traditional evaluation into an intelligent and improvement-oriented process.

By combining AI-based assessment, structured feedback, learning support, and performance tracking, INTERVISION helps users identify their strengths, understand their weaknesses, and work towards continuous improvement.

## Future Scope

- Advanced AI-based evaluation capabilities.
- Voice-based mock interview practice.
- Enhanced coding assessment features.
- Personalized learning recommendations.
- Improved performance analytics.

---

<p align="center">

**INTERVISION**

*Assess. Understand. Improve. Excel.*

</p>
