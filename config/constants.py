APP_NAME = "INTERVISION Intelligence"
APP_VERSION = "1.1.0"
TAGLINE = "Assess. Understand. Improve. Excel."
TARGET_SCORE = 85          # default performance target shown on charts
MASTERY_SCORE = 80         # a skill counts as "mastered" at/above this average...
MASTERY_MIN_EVALUATIONS = 2  # ...across at least this many evaluations

# (page key, label, icon). Order = sidebar order. Pages in SECONDARY_NAV render below a divider.
NAVIGATION = [
    ("home", "Overview", "🏠"), ("universal", "Universal Evaluator", "🧩"),
    ("assessments", "Assessments", "📋"), ("coding_lab", "Coding Lab", "💻"),
    ("interview_studio", "Interview Studio", "🎙️"), ("profile", "Mock Interview", "🎤"),
    ("analytics", "Performance Intelligence", "📊"), ("learning_center", "Learning Center", "🎓"),
    ("history", "Evaluation History", "🕘"), ("reports", "Reports", "📄"),
    ("organization", "Organization", "👥"), ("security", "Security & Audit", "🛡️"),
    ("integrations", "API & Integrations", "🔌"),
    ("database_backup", "Database Backup", "💾"),
    ("account", "Settings", "⚙️"),
]
SECONDARY_NAV_START = "organization"
# Interview flow sub-pages highlight the "Mock Interview" nav item.
PAGE_ALIASES = {"setup": "profile", "interview": "profile", "results": "profile"}
