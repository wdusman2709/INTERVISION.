# Changelog

## 1.3.2 — Unified navigation and sidebar refresh
- Removed API & Integrations from user-facing navigation and removed its Streamlit page. Internal Gemini/provider services remain intact.
- Removed Assessment Center and Interview Studio from user-facing navigation and routing; Mock Interview remains available.
- Rebuilt the sidebar using the selected Modern Card direction, with grouped workspace/management navigation, Gemini identity card, theme control, and account profile.
- Updated Learning Center practice shortcut to open Mock Interview.
- Legacy bookmarks to removed pages safely redirect to Dashboard.

# 1.2.0 — Titanium & Aurora redesign
Redesigned the shared application interface with Titanium & Aurora colour tokens, coordinated dark/light appearance modes,
a sidebar appearance switch, theme-aware Plotly charts, refined navigation and form surfaces, responsive spacing,
visible keyboard focus, and reduced-motion support. Kept the existing evaluation, authentication, interview, reporting,
integration, and database/migration flows in place. Updated the default Streamlit theme, app version, documentation,
and Git ignore rules for the local `backup.app.py` snapshot.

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
