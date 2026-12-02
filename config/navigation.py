from .constants import NAVIGATION, SECONDARY_NAV_START, PAGE_ALIASES

def get_navigation():
    return NAVIGATION

def page_keys():
    return [k for k, _, _ in NAVIGATION]

def active_nav_key(page):
    return PAGE_ALIASES.get(page, page)

def split_navigation():
    keys = page_keys(); i = keys.index(SECONDARY_NAV_START)
    return NAVIGATION[:i], NAVIGATION[i:]
