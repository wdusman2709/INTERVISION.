# 1.1.0 — audit fixes and reference-design rebuild
Fixed: duplicate/blank sidebar entries (`pages/` → `views/`); collapsed-by-default sidebar and unused nav config; stacked light+dark
themes causing unreadable text (single dark theme in `assets/styles`); Coding Lab crash (`st.page_link("#")`); audit log leaking all
users' events (now scoped); unwired audit logging (login, evaluations, exports, organizations); duplicate database path (single
`config/settings.py`); unapplied migrations (runner added); unenforced roles (`modules/permissions.py`); stub pages (Assessments, Coding Lab,
Interview Studio, Learning Center, Reports now use the shared evaluation service).
Added: reference-style dashboard on real data, top bar (search, notifications, user menu), mobile page selector, footer status,
REST API routes, analytics/permission/migration/structure tests, Streamlit AppTest smoke tests.
Security follow-up for the repository owner: the previous repo committed `data/intervision.db` (contains a user's password hash) and nested zips —
remove them from Git history and change that password.
