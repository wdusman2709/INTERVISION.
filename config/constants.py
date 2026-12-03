APP_NAME = "INTERVISION Intelligence"
APP_VERSION = "1.4.2"
TAGLINE = "Assess. Understand. Improve. Excel."
TARGET_SCORE = 85          # default performance target shown on charts
MASTERY_SCORE = 80         # a skill counts as "mastered" at/above this average...
MASTERY_MIN_EVALUATIONS = 2  # ...across at least this many evaluations

# (page key, label, icon). Order = sidebar order. Pages in SECONDARY_NAV render below a divider.
NAVIGATION = [
    ("home", "Dashboard", "🏠"),
    ("universal", "Universal Evaluator", "🧠"),
    ("history", "Evaluation History", "🕘"),
    ("profile", "Mock Interview", "💬"),
    ("coding_lab", "Coding Lab", "💻"),
    ("learning_center", "Learning Center", "🎓"),
    ("analytics", "Performance Intelligence", "📊"),
    ("reports", "Reports", "📄"),
    ("organization", "Organizations", "🏢"),
    ("security", "Administration & Security", "🛡️"),
    ("account", "Settings", "⚙️"),
]
SECONDARY_NAV_START = "organization"
# Interview flow sub-pages highlight the "Mock Interview" nav item.
PAGE_ALIASES = {"setup": "profile", "interview": "profile", "results": "profile"}
