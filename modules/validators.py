import re

def required(value, label="Value"):
    if not str(value or "").strip(): raise ValueError(f"{label} is required.")
    return str(value).strip()

def valid_email(value):
    value=required(value,"Email")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",value): raise ValueError("Enter a valid email address.")
    return value.lower()
