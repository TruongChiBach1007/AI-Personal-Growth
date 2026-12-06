"""Shared visual system and navigation for AI Personal OS (Cosmic / Deep Space Theme)."""
from datetime import date, timedelta
from html import escape
from typing import Any, Dict, List, Optional

import streamlit as st


def inject_styles() -> None:
    """Apply the deep-space / cosmic nebula / starlight glass design system."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

        :root {
            --app-bg: #070b1a;
            --app-bg-deep: #040712;
            --surface: #10172f;
            --surface-pure: #151e3d;
            --surface-soft: #182246;
            --surface-sand: #141a3a;
            --surface-sand-deep: #0f1430;
            --ink: #f1f5ff;
            --ink-soft: #c8d2f0;
            --muted: #8d9bc2;
            --line: rgba(148, 163, 224, 0.22);
            --line-strong: rgba(167, 139, 250, 0.42);
            --accent: #8b5cf6;
            --accent-dark: #7c3aed;
            --accent-soft: rgba(139, 92, 246, 0.18);
            --cyan: #38bdf8;
            --coral: #f472b6;
            --coral-soft: rgba(244, 114, 182, 0.18);
            --mint: #34d399;
            --mint-soft: rgba(52, 211, 153, 0.16);
            --warning: #fbbf24;
            --danger: #fb7185;
            --shadow-card: 0 10px 28px rgba(3, 7, 24, 0.55), 0 0 0 1px rgba(148, 163, 224, 0.08);
            --shadow-soft: 0 4px 16px rgba(3, 7, 24, 0.4);
        }

        html, body, [class*="css"] {
            font-family: 'Be Vietnam Pro', sans-serif;
            color: var(--ink);
        }

        [data-testid="stAppViewContainer"] {
            background-color: var(--app-bg);
            background-image:
                radial-gradient(circle at 12% 14%, rgba(139, 92, 246, 0.22), transparent 34rem),
                radial-gradient(circle at 86% 10%, rgba(56, 189, 248, 0.16), transparent 30rem),
                radial-gradient(circle at 52% 88%, rgba(244, 114, 182, 0.11), transparent 32rem),
                radial-gradient(rgba(255, 255, 255, 0.32) 1px, transparent 1px),
                radial-gradient(rgba(167, 139, 250, 0.24) 1px, transparent 1px);
            background-size: 100% 100%, 100% 100%, 100% 100%, 42px 42px, 78px 78px;
            background-position: 0 0, 0 0, 0 0, 0 0, 21px 21px;
            color: var(--ink);
        }

        [data-testid="stHeader"] {
            background: rgba(7, 11, 26, 0.78);
            backdrop-filter: blur(10px);
        }
        [data-testid="stToolbar"] { right: 1.4rem; }

        /* ---------------- Sidebar: Space Station Navigation ---------------- */
        [data-testid="stSidebar"] {
            min-width: 248px;
            max-width: 248px;
            background: transparent !important;
        }
        [data-testid="stSidebar"] > div:first-child {
            background: linear-gradient(180deg, #0c1228 0%, #090e20 100%);
            border-right: 1px solid var(--line);
            box-shadow: 6px 0 28px rgba(2, 6, 23, 0.55);
            padding-top: 0.4rem;
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] small {
            color: var(--ink-soft);
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { font-size: .85rem; }
        [data-testid="stSidebarNav"] { display: none; }

        .binder-holes {
            display: flex;
            justify-content: space-between;
            padding: 0.35rem 0.9rem 0.65rem;
        }
        .binder-hole {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background: radial-gradient(circle, #38bdf8 0%, #8b5cf6 70%, transparent 100%);
            box-shadow: 0 0 8px rgba(56, 189, 248, 0.65);
        }

        .brand-lockup {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 0.15rem 0.35rem 1.05rem;
        }
        .brand-wordmark {
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-weight: 800;
            font-size: 1.42rem;
            letter-spacing: -0.04em;
            background: linear-gradient(90deg, #38bdf8 0%, #a78bfa 52%, #f472b6 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            line-height: 1;
        }
        .brand-divider {
            width: 1.5px;
            height: 18px;
            background: var(--line-strong);
        }
        .brand-sub {
            color: var(--muted);
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.14em;
            text-transform: uppercase;
        }

        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
            border-radius: 13px;
            padding: 0.5rem 0.72rem;
            margin: 0.12rem 0;
            color: var(--ink-soft) !important;
            border: 1px solid transparent;
            transition: background 0.16s ease, border-color 0.16s ease, transform 0.14s ease;
        }
        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
            background: rgba(139, 92, 246, 0.14);
            border-color: rgba(167, 139, 250, 0.32);
            transform: translateX(2px);
        }
        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] {
            background: linear-gradient(90deg, rgba(139, 92, 246, 0.28), rgba(56, 189, 248, 0.14));
            border: 1px solid rgba(167, 139, 250, 0.55);
            color: var(--ink) !important;
            box-shadow: 0 0 14px rgba(139, 92, 246, 0.22);
        }
        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p {
            color: inherit !important;
            font-weight: 600 !important;
            font-size: 0.86rem !important;
        }
        [data-testid="stSidebar"] .stButton > button {
            background: var(--surface-soft);
            border: 1px solid var(--line);
            color: var(--ink);
            border-radius: 11px;
            font-size: 0.82rem;
            min-height: 2.25rem;
        }
        [data-testid="stSidebar"] .stButton > button:hover {
            background: var(--accent-soft);
            border-color: var(--line-strong);
            color: var(--ink);
        }
        [data-testid="stSidebar"] [data-testid="stToggle"] label {
            color: var(--ink-soft);
            font-size: 0.82rem;
        }

        .side-label {
            color: var(--muted);
            text-transform: uppercase;
            letter-spacing: 0.11em;
            font-size: 0.65rem;
            font-weight: 800;
            margin: 0.9rem 0.25rem 0.35rem;
        }
        .side-divider {
            height: 1px;
            background: var(--line);
            margin: 0.75rem 0.2rem;
        }
        .side-user-card {
            background: rgba(21, 30, 61, 0.85);
            border: 1px solid var(--line);
            border-radius: 16px;
            padding: 0.8rem;
            margin: 0.45rem 0 0.65rem;
        }
        .side-user-top {
            display: flex;
            align-items: center;
            gap: 10px;
            padding-bottom: 0.65rem;
            border-bottom: 1px dashed var(--line-strong);
        }
        .avatar {
            width: 36px;
            height: 36px;
            flex-shrink: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 50%;
            background: linear-gradient(135deg, rgba(56, 189, 248, 0.25), rgba(139, 92, 246, 0.35));
            border: 2px solid #38bdf8;
            color: #e0f2fe;
            font-weight: 800;
            font-size: 0.9rem;
            box-shadow: 0 0 12px rgba(56, 189, 248, 0.35);
        }
        .side-user-name {
            color: var(--ink);
            font-weight: 750;
            font-size: 0.84rem;
            line-height: 1.25;
        }
        .side-user-role {
            color: var(--muted);
            font-size: 0.71rem;
            margin-top: 1px;
        }
        .side-user-stats {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 0.45rem;
            margin-top: 0.6rem;
        }
        .side-mini-stat {
            background: rgba(11, 17, 38, 0.85);
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 0.38rem 0.48rem;
        }
        .side-mini-val {
            font-weight: 800;
            font-size: 0.82rem;
            color: var(--coral);
            line-height: 1.2;
        }
        .side-mini-lbl {
            font-size: 0.65rem;
            color: var(--muted);
            font-weight: 600;
        }
        .side-footnote {
            color: var(--muted);
            font-size: 0.7rem;
            line-height: 1.5;
            margin-top: 0.45rem;
        }

        /* ---------------- Main Container & Typography ---------------- */
        .block-container {
            max-width: 1380px;
            padding-top: 1.45rem;
            padding-bottom: 3rem;
            padding-left: 2rem;
            padding-right: 2rem;
        }
        h1, h2, h3, h4 {
            color: var(--ink) !important;
            font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif !important;
            letter-spacing: -0.03em;
        }
        h1 { font-size: clamp(1.65rem, 2.7vw, 2.2rem) !important; font-weight: 800 !important; }
        h2 { font-size: 1.35rem !important; font-weight: 800 !important; }
        h3 { font-size: 1.05rem !important; font-weight: 750 !important; }
        p, li, label { color: var(--ink-soft); }
        [data-testid="stCaptionContainer"] p { color: var(--muted); }

        /* ---------------- Streamlit Core Widgets ---------------- */
        [data-testid="stMetric"] {
            background: var(--surface);
            border: 1px solid var(--line);
            padding: 0.95rem 1.05rem;
            border-radius: 16px;
            box-shadow: var(--shadow-soft);
        }
        [data-testid="stMetricLabel"] p { color: var(--muted) !important; font-size: 0.8rem; font-weight: 600; }
        [data-testid="stMetricValue"] { color: var(--ink) !important; font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 800; }

        [data-testid="stVerticalBlockBorderWrapper"] {
            border: 1px solid var(--line) !important;
            border-radius: 20px !important;
            background: rgba(16, 23, 47, 0.88);
            backdrop-filter: blur(8px);
            box-shadow: var(--shadow-card);
        }

        [data-testid="stProgressBar"] > div > div > div > div {
            background: linear-gradient(90deg, #38bdf8, #8b5cf6, #f472b6);
            border-radius: 999px;
        }
        [data-testid="stProgressBar"] > div {
            background: rgba(148, 163, 224, 0.18);
            border-radius: 999px;
        }

        .stButton > button, .stFormSubmitButton > button {
            border-radius: 999px;
            font-weight: 700;
            min-height: 2.5rem;
            border: 1px solid var(--line-strong);
            background: var(--surface-pure);
            color: var(--ink);
            transition: transform 0.15s ease, box-shadow 0.15s ease, background 0.15s ease;
        }
        .stButton > button:hover, .stFormSubmitButton > button:hover {
            background: var(--accent-soft);
            border-color: var(--cyan);
            color: var(--ink);
            transform: translateY(-1px);
            box-shadow: 0 0 14px rgba(56, 189, 248, 0.25);
        }
        .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
            background: linear-gradient(135deg, #7c3aed 0%, #4f46e5 100%);
            border: 1px solid rgba(167, 139, 250, 0.65);
            color: #ffffff;
            box-shadow: 0 4px 16px rgba(124, 58, 237, 0.38);
        }
        .stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover {
            background: linear-gradient(135deg, #8b5cf6 0%, #6366f1 100%);
            border-color: #c4b5fd;
            color: #ffffff;
            transform: translateY(-1px);
            box-shadow: 0 7px 20px rgba(139, 92, 246, 0.48);
        }

        .stTextInput input, .stTextArea textarea, .stNumberInput input {
            border-radius: 12px !important;
            border-color: var(--line) !important;
            background: var(--surface-pure) !important;
            color: var(--ink) !important;
        }
        .stTextInput input:focus, .stTextArea textarea:focus {
            border-color: var(--cyan) !important;
            box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.22) !important;
        }
        [data-baseweb="tab-list"] { gap: 0.45rem; border-bottom: 1px solid var(--line); }
        [data-baseweb="tab"] { border-radius: 10px 10px 0 0; font-weight: 700; color: var(--muted); }
        [aria-selected="true"] { color: #c4b5fd !important; }
        div[data-testid="stExpander"] {
            border: 1px solid var(--line);
            border-radius: 16px;
            background: var(--surface);
        }
        hr { border-color: var(--line) !important; }

        /* ---------------- Cosmic Greeting & Streak Header ---------------- */
        .nb-header-card {
            position: relative;
            overflow: hidden;
            background: linear-gradient(135deg, rgba(16, 23, 47, 0.96) 0%, rgba(27, 22, 62, 0.94) 100%);
            border: 1px solid var(--line-strong);
            border-radius: 22px;
            padding: 1.25rem 1.45rem 1.1rem;
            box-shadow: var(--shadow-card);
            margin-bottom: 1.35rem;
        }
        .nb-header-blob {
            position: absolute;
            top: -40px;
            left: 36%;
            width: 260px;
            height: 130px;
            background: radial-gradient(circle, rgba(139, 92, 246, 0.42) 0%, rgba(56, 189, 248, 0.14) 55%, transparent 75%);
            border-radius: 50%;
            opacity: 0.85;
            pointer-events: none;
        }
        .nb-header-top {
            position: relative;
            z-index: 1;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            margin-bottom: 0.85rem;
        }
        .nb-greeting {
            font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
            font-size: clamp(1.35rem, 2.3vw, 1.85rem);
            font-weight: 800;
            color: var(--ink);
            letter-spacing: -0.03em;
            margin: 0;
        }
        .nb-mascot-wrap {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            flex-shrink: 0;
        }
        .nb-sparkle {
            color: #38bdf8;
            font-size: 1.35rem;
            line-height: 1;
            text-shadow: 0 0 10px rgba(56, 189, 248, 0.7);
        }
        .nb-mascot-badge {
            width: 44px;
            height: 44px;
            border-radius: 14px;
            background: linear-gradient(135deg, rgba(139, 92, 246, 0.28), rgba(56, 189, 248, 0.22));
            border: 1px solid var(--line-strong);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.45rem;
            box-shadow: 0 0 16px rgba(139, 92, 246, 0.3);
        }

        .nb-streak-bar {
            position: relative;
            z-index: 1;
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 0.9rem;
            background: rgba(10, 15, 34, 0.72);
            border: 1px solid var(--line);
            border-radius: 16px;
            padding: 0.55rem 0.95rem;
        }
        .nb-date-box {
            display: flex;
            align-items: center;
            gap: 0.65rem;
        }
        .nb-cal-mini {
            width: 78px;
            border-radius: 10px;
            overflow: hidden;
            border: 1px solid var(--line-strong);
            background: var(--surface-pure);
            text-align: center;
            flex-shrink: 0;
        }
        .nb-cal-month {
            background: linear-gradient(90deg, #8b5cf6, #ec4899);
            color: #fff;
            font-size: 0.62rem;
            font-weight: 700;
            padding: 2px 4px;
            letter-spacing: 0.02em;
        }
        .nb-cal-body {
            padding: 3px 5px;
            display: flex;
            align-items: baseline;
            justify-content: center;
            gap: 4px;
        }
        .nb-cal-day {
            font-weight: 800;
            font-size: 0.95rem;
            color: var(--ink);
        }
        .nb-cal-wd {
            font-size: 0.68rem;
            font-weight: 600;
            color: var(--muted);
        }
        .nb-streak-stat {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            padding-left: 0.55rem;
            border-left: 1px solid var(--line);
        }
        .nb-flame {
            width: 32px;
            height: 32px;
            border-radius: 50%;
            background: var(--coral-soft);
            border: 1px solid rgba(244, 114, 182, 0.45);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.95rem;
        }
        .nb-streak-num {
            font-weight: 800;
            font-size: 0.92rem;
            color: var(--ink);
            line-height: 1.15;
        }
        .nb-streak-sub {
            font-size: 0.68rem;
            color: var(--muted);
        }
        .nb-week-dots {
            display: flex;
            align-items: center;
            gap: 0.55rem;
        }
        .nb-day-col {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 3px;
            padding: 3px 6px;
            border-radius: 10px;
        }
        .nb-day-col.today {
            background: var(--coral-soft);
            border: 1px solid rgba(244, 114, 182, 0.35);
        }
        .nb-day-lbl {
            font-size: 0.66rem;
            font-weight: 700;
            color: var(--muted);
        }
        .nb-day-col.today .nb-day-lbl {
            color: #f9a8d4;
        }
        .nb-day-dot {
            width: 17px;
            height: 17px;
            border-radius: 50%;
            border: 1.5px solid rgba(148, 163, 224, 0.4);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.62rem;
            font-weight: 800;
            color: transparent;
            background: transparent;
        }
        .nb-day-dot.done {
            background: linear-gradient(135deg, #f472b6, #8b5cf6);
            border-color: #f472b6;
            color: #fff;
            box-shadow: 0 0 8px rgba(244, 114, 182, 0.5);
        }
        .nb-day-dot.future {
            width: 6px;
            height: 6px;
            margin: 5.5px 0;
            border: none;
            background: rgba(148, 163, 224, 0.35);
        }
        .nb-week-summary {
            padding-left: 0.6rem;
            border-left: 1px solid var(--line);
        }
        .nb-week-summary-lbl { font-size: 0.68rem; color: var(--muted); }
        .nb-week-summary-val { font-size: 0.85rem; font-weight: 800; color: var(--ink); }
        .nb-checkin-pill {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 0.34rem 0.78rem;
            border-radius: 999px;
            background: var(--surface-soft);
            border: 1px solid var(--line);
            font-size: 0.76rem;
            font-weight: 700;
            color: var(--ink-soft);
        }
        .nb-checkin-pill.checked {
            color: #6ee7b7;
            background: var(--mint-soft);
            border-color: rgba(52, 211, 153, 0.45);
        }

        /* ---------------- Section Titles ---------------- */
        .nb-section-row {
            display: flex;
            align-items: baseline;
            flex-wrap: wrap;
            gap: 0.65rem;
            margin: 0.35rem 0 0.9rem;
        }
        .nb-section-title {
            font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
            font-size: 1.2rem;
            font-weight: 800;
            color: var(--ink);
            margin: 0;
        }
        .nb-section-sub {
            font-size: 0.85rem;
            color: var(--muted);
            font-weight: 500;
        }

        /* ---------------- Cosmic Planet / Nebula Cards ---------------- */
        .washi-card {
            position: relative;
            border-radius: 18px;
            padding: 1.05rem 0.85rem 0.85rem;
            min-height: 204px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            border: 1px solid rgba(167, 139, 250, 0.25);
            box-shadow: var(--shadow-soft);
            transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
            margin-top: 8px;
        }
        .washi-card:hover {
            transform: translateY(-4px);
            border-color: rgba(56, 189, 248, 0.55);
            box-shadow: 0 12px 26px rgba(3, 7, 24, 0.65), 0 0 18px rgba(139, 92, 246, 0.22);
        }
        .washi-tape {
            position: absolute;
            top: -5px;
            left: 50%;
            transform: translateX(-50%);
            width: 56px;
            height: 8px;
            border-radius: 999px;
            opacity: 0.95;
            box-shadow: 0 0 12px currentColor;
        }
        .washi-pill {
            display: inline-block;
            align-self: flex-start;
            background: rgba(7, 11, 26, 0.62);
            border: 1px solid rgba(255, 255, 255, 0.12);
            color: #e2e8ff;
            font-size: 0.63rem;
            font-weight: 800;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            padding: 0.2rem 0.52rem;
            border-radius: 999px;
            margin-bottom: 0.5rem;
        }
        .washi-title {
            font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
            font-size: 0.98rem;
            font-weight: 800;
            color: var(--ink);
            line-height: 1.25;
            margin-bottom: 0.25rem;
        }
        .washi-desc {
            font-size: 0.74rem;
            color: var(--ink-soft);
            line-height: 1.42;
            opacity: 0.9;
        }
        .washi-art {
            margin-top: 0.75rem;
            display: flex;
            align-items: center;
            justify-content: center;
            height: 62px;
        }

        .washi-blue   { background: linear-gradient(180deg, #12234d 0%, #0c1736 100%); }
        .washi-purple { background: linear-gradient(180deg, #24174c 0%, #150f34 100%); }
        .washi-peach  { background: linear-gradient(180deg, #311a3e 0%, #1d112b 100%); }
        .washi-mint   { background: linear-gradient(180deg, #0f2c3a 0%, #0b1e2c 100%); }
        .washi-pink   { background: linear-gradient(180deg, #331642 0%, #1e0f2e 100%); }
        .washi-cream  { background: linear-gradient(180deg, #292145 0%, #181430 100%); }
        .washi-sky    { background: linear-gradient(180deg, #10284c 0%, #0c1b36 100%); }

        /* ---------------- Mission Control Panel ("Kế hoạch hôm nay.") ---------------- */
        [data-testid="stVerticalBlockBorderWrapper"]:has(.sand-panel-marker) {
            background: linear-gradient(155deg, rgba(18, 25, 56, 0.94) 0%, rgba(28, 22, 66, 0.94) 100%) !important;
            border: 1px solid var(--line-strong) !important;
            border-radius: 22px !important;
            box-shadow: var(--shadow-card) !important;
            position: relative;
            padding: 0.55rem 0.85rem 0.9rem !important;
        }
        .sand-panel-marker { display: none; }
        .sand-tape {
            width: 84px;
            height: 8px;
            margin-top: -0.95rem;
            margin-bottom: 0.65rem;
            border-radius: 999px;
            background: linear-gradient(90deg, #38bdf8 0%, #8b5cf6 55%, #f472b6 100%);
            box-shadow: 0 0 14px rgba(139, 92, 246, 0.6);
        }
        .sand-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.85rem;
        }
        .sand-title {
            display: flex;
            align-items: center;
            gap: 0.55rem;
            font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
            font-size: 1.18rem;
            font-weight: 800;
            color: var(--ink);
        }
        .sand-ring {
            width: 48px;
            height: 48px;
            border-radius: 50%;
            background: rgba(11, 17, 38, 0.9);
            border: 2px solid var(--cyan);
            box-shadow: 0 0 12px rgba(56, 189, 248, 0.35);
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            line-height: 1.05;
        }
        .sand-ring-val { font-size: 0.78rem; font-weight: 800; color: var(--ink); }
        .sand-ring-lbl { font-size: 0.6rem; color: var(--muted); font-weight: 600; }

        .plan-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.85rem;
            background: rgba(15, 22, 48, 0.88);
            border: 1px solid var(--line);
            border-radius: 15px;
            padding: 0.78rem 1rem;
            margin-bottom: 0.6rem;
            transition: transform 0.14s ease, border-color 0.14s ease, box-shadow 0.14s ease;
        }
        .plan-row.active {
            border: 1.8px solid var(--cyan);
            box-shadow: 0 0 18px rgba(56, 189, 248, 0.22);
        }
        .plan-row-left {
            display: flex;
            align-items: center;
            gap: 0.78rem;
            min-width: 0;
        }
        .plan-icon {
            width: 36px;
            height: 36px;
            border-radius: 11px;
            background: rgba(139, 92, 246, 0.16);
            border: 1px solid var(--line-strong);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1rem;
            flex-shrink: 0;
        }
        .plan-cat {
            font-size: 0.72rem;
            font-weight: 700;
            color: var(--muted);
            line-height: 1.2;
        }
        .plan-name {
            font-size: 0.92rem;
            font-weight: 750;
            color: var(--ink);
            line-height: 1.35;
            margin-top: 2px;
        }
        .plan-name.done {
            color: var(--muted);
        }
        .plan-badge-done {
            display: inline-flex;
            align-items: center;
            padding: 0.28rem 0.72rem;
            border-radius: 8px;
            border: 1.3px solid rgba(52, 211, 153, 0.55);
            color: #6ee7b7;
            background: var(--mint-soft);
            font-size: 0.7rem;
            font-weight: 800;
            letter-spacing: 0.04em;
            white-space: nowrap;
        }
        .plan-cta-pill {
            display: inline-flex;
            align-items: center;
            padding: 0.34rem 0.9rem;
            border-radius: 999px;
            background: linear-gradient(135deg, #8b5cf6, #38bdf8);
            color: #ffffff !important;
            font-size: 0.76rem;
            font-weight: 750;
            white-space: nowrap;
            box-shadow: 0 0 12px rgba(139, 92, 246, 0.35);
        }
        .plan-time {
            font-size: 0.76rem;
            color: var(--muted);
            font-weight: 650;
            white-space: nowrap;
        }

        /* ---------------- Galactic Roadmap Panel ("Lộ trình.") ---------------- */
        .roadmap-card {
            background: linear-gradient(160deg, rgba(16, 23, 47, 0.95) 0%, rgba(19, 28, 58, 0.92) 100%);
            border: 1px solid var(--line);
            border-radius: 22px;
            padding: 1.15rem 1.2rem;
            box-shadow: var(--shadow-card);
        }
        .roadmap-top {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.45rem;
        }
        .roadmap-title {
            display: flex;
            align-items: center;
            gap: 0.45rem;
            font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
            font-size: 1.15rem;
            font-weight: 800;
            color: var(--ink);
        }
        .roadmap-pct {
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 2.35rem;
            font-weight: 800;
            background: linear-gradient(90deg, #38bdf8 0%, #c4b5fd 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            line-height: 1.05;
            margin-top: 0.15rem;
        }
        .roadmap-sub {
            font-size: 0.83rem;
            font-weight: 700;
            color: var(--ink-soft);
            margin-top: 0.2rem;
            margin-bottom: 0.75rem;
        }
        .roadmap-track {
            position: relative;
            height: 8px;
            border-radius: 999px;
            background: rgba(148, 163, 224, 0.2);
            margin-bottom: 0.35rem;
        }
        .roadmap-fill {
            height: 100%;
            border-radius: 999px;
            background: linear-gradient(90deg, #38bdf8, #8b5cf6, #f472b6);
            min-width: 10px;
            box-shadow: 0 0 10px rgba(139, 92, 246, 0.55);
        }
        .roadmap-pin {
            position: absolute;
            top: -5px;
            right: 16%;
            width: 3px;
            height: 18px;
            border-radius: 2px;
            background: #e0f2fe;
            box-shadow: 0 0 8px rgba(56, 189, 248, 0.8);
        }
        .roadmap-pin-lbl {
            text-align: right;
            font-size: 0.68rem;
            font-weight: 700;
            color: var(--muted);
            margin-bottom: 0.75rem;
        }
        .roadmap-stats {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 0.55rem;
            margin-bottom: 0.85rem;
        }
        .roadmap-stat-box {
            background: var(--surface-soft);
            border: 1px solid var(--line);
            border-radius: 13px;
            padding: 0.55rem 0.7rem;
        }
        .roadmap-stat-lbl { font-size: 0.68rem; color: var(--muted); font-weight: 600; }
        .roadmap-stat-val { font-size: 0.92rem; font-weight: 800; color: var(--ink); margin-top: 2px; }
        .roadmap-chapter {
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 0.6rem;
            border-radius: 14px;
            padding: 0.65rem 0.82rem;
            margin-bottom: 0.5rem;
            background: var(--surface-pure);
            border: 1px solid var(--line);
        }
        .roadmap-chapter.active {
            background: linear-gradient(135deg, #6d28d9 0%, #4338ca 100%);
            border-color: rgba(196, 181, 253, 0.6);
            color: #ffffff;
            box-shadow: 0 6px 18px rgba(109, 40, 217, 0.38);
        }
        .roadmap-ch-kicker {
            font-size: 0.68rem;
            font-weight: 700;
            color: var(--muted);
        }
        .roadmap-chapter.active .roadmap-ch-kicker { color: #ddd6fe; }
        .roadmap-ch-name {
            font-size: 0.83rem;
            font-weight: 750;
            color: var(--ink);
            margin-top: 2px;
            line-height: 1.3;
        }
        .roadmap-chapter.active .roadmap-ch-name { color: #ffffff; }
        .roadmap-ch-ratio {
            font-size: 0.72rem;
            font-weight: 800;
            color: var(--muted);
            white-space: nowrap;
        }
        .roadmap-chapter.active .roadmap-ch-ratio { color: #bae6fd; }

        /* ---------------- Legacy Shared Classes (Adapted to Cosmic Theme) ---------------- */
        .eyebrow {
            color: var(--cyan);
            font-size: 0.72rem;
            font-weight: 800;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            margin-bottom: 0.35rem;
        }
        .page-description {
            color: var(--muted);
            font-size: 0.92rem;
            margin-top: -0.55rem;
            margin-bottom: 1.35rem;
        }
        .hero-panel {
            position: relative;
            overflow: hidden;
            padding: 1.45rem 1.65rem;
            border-radius: 22px;
            color: var(--ink);
            background: linear-gradient(120deg, #10172f 0%, #1e1848 100%);
            border: 1px solid var(--line-strong);
            box-shadow: var(--shadow-card);
            margin: 0.25rem 0 1.2rem;
        }
        .hero-kicker { color: var(--cyan); text-transform: uppercase; letter-spacing: 0.12em; font-size: 0.68rem; font-weight: 800; }
        .hero-title { color: var(--ink); font: 800 clamp(1.35rem, 2.3vw, 1.9rem) 'Plus Jakarta Sans', sans-serif; letter-spacing: -0.035em; margin: 0.35rem 0 0.25rem; }
        .hero-copy { color: var(--ink-soft); max-width: 760px; font-size: 0.9rem; line-height: 1.58; }
        .hero-chip {
            display: inline-flex; margin-top: 0.85rem; padding: 0.34rem 0.72rem;
            border: 1px solid var(--line-strong); border-radius: 999px;
            color: #c4b5fd; font-size: 0.74rem; font-weight: 750;
            background: var(--surface-pure);
        }
        .section-heading { display: flex; align-items: center; gap: 0.6rem; margin: 0.3rem 0 0.2rem; }
        .section-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--cyan); box-shadow: 0 0 0 5px rgba(56, 189, 248, 0.18); }
        .task-title { color: var(--ink); font-weight: 750; font-size: 0.96rem; line-height: 1.4; }
        .task-meta { color: var(--muted); font-size: 0.77rem; line-height: 1.5; margin-top: 0.2rem; }
        .status-pill { display: inline-flex; align-items: center; gap: 6px; border-radius: 999px; padding: 0.32rem 0.64rem; font-size: 0.71rem; font-weight: 800; white-space: nowrap; }
        .status-done { color: #6ee7b7; background: var(--mint-soft); border: 1px solid rgba(52, 211, 153, 0.45); }
        .status-active { color: #fde68a; background: rgba(251, 191, 36, 0.16); border: 1px solid rgba(251, 191, 36, 0.45); }
        .status-pending { color: var(--muted); background: var(--surface-soft); border: 1px solid var(--line); }
        .info-banner {
            padding: 0.85rem 1rem;
            border: 1px solid var(--line-strong);
            border-radius: 14px;
            background: var(--accent-soft);
            color: var(--ink-soft);
            font-size: 0.84rem;
            line-height: 1.55;
        }
        .feature-card {
            padding: 1.1rem; height: 100%; border-radius: 18px;
            background: var(--surface); border: 1px solid var(--line);
            box-shadow: var(--shadow-soft);
        }
        .feature-icon {
            width: 38px; height: 38px; display: flex; align-items: center; justify-content: center;
            border-radius: 12px; background: var(--accent-soft); color: #c4b5fd;
            font-size: 1.1rem; margin-bottom: 0.7rem;
        }
        .feature-title { color: var(--ink); font-weight: 800; font-size: 0.95rem; margin-bottom: 0.3rem; }
        .feature-copy { color: var(--muted); font-size: 0.8rem; line-height: 1.5; }
        .goal-level { padding: 0.95rem; border-radius: 16px; border: 1px solid var(--line); background: var(--surface); box-shadow: var(--shadow-soft); }
        .goal-level-kicker { color: var(--muted); font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.1em; font-weight: 800; }
        .goal-level-value { color: var(--ink); font: 800 1.55rem 'Plus Jakarta Sans', sans-serif; margin: 0.25rem 0; }
        .calendar-day { min-height: 88px; padding: 0.65rem 0.5rem; border-radius: 14px; text-align: center; border: 1px solid var(--line); margin-bottom: 0.55rem; }
        .calendar-day-number { font-size: 0.72rem; opacity: 0.85; font-weight: 700; }
        .calendar-day-rate { font: 800 1.12rem 'Plus Jakarta Sans', sans-serif; margin-top: 0.25rem; }
        .legend-item { display: flex; align-items: center; gap: 7px; color: var(--muted); font-size: 0.76rem; }
        .legend-swatch { width: 10px; height: 10px; border-radius: 3px; }
        .auth-panel { padding: 0.9rem 0 0.2rem; }
        .muted-small { color: var(--muted); font-size: 0.77rem; }
        .profile-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0.8rem; margin-top: 0.4rem; }
        .profile-item { padding: 0.9rem 1rem; border-radius: 15px; border: 1px solid var(--line); background: var(--surface-soft); }
        .profile-wide { grid-column: span 2; }
        .profile-label { color: var(--muted); font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.1em; font-weight: 800; }
        .profile-value { color: var(--ink); font-weight: 650; font-size: 0.92rem; line-height: 1.5; margin-top: 0.3rem; }
        .interest-row { display: flex; flex-wrap: wrap; gap: 0.45rem; margin-top: 0.4rem; }
        .interest-chip { padding: 0.28rem 0.66rem; border-radius: 999px; background: var(--accent-soft); color: #ddd6fe; font-size: 0.75rem; font-weight: 700; border: 1px solid var(--line-strong); }
        .survey-step { color: var(--cyan); font-size: 0.72rem; font-weight: 800; letter-spacing: 0.1em; text-transform: uppercase; }

        /* --- AI Expert & NotebookLM Components (Cosmic Theme) --- */
        .expert-banner {
            display: flex; align-items: flex-start; justify-content: space-between; gap: 1.1rem;
            padding: 1.2rem 1.4rem; border-radius: 18px;
            background: linear-gradient(135deg, #10172f 0%, #20194b 100%);
            border: 1px solid var(--line-strong); box-shadow: var(--shadow-soft); margin: 0.45rem 0 1.15rem;
        }
        .expert-avatar {
            width: 52px; height: 52px; flex-shrink: 0; display: flex; align-items: center; justify-content: center;
            border-radius: 16px; font-size: 1.65rem; background: var(--accent-soft); border: 1px solid var(--line-strong);
        }
        .expert-badge {
            display: inline-block; padding: 0.22rem 0.6rem; border-radius: 999px; font-size: 0.69rem;
            font-weight: 800; letter-spacing: 0.05em; text-transform: uppercase;
            background: var(--accent-soft); color: #c4b5fd; margin-bottom: 0.28rem;
        }
        .expert-title { color: var(--ink); font: 800 1.12rem 'Plus Jakarta Sans', sans-serif; margin: 0; }
        .expert-tagline { color: var(--muted); font-size: 0.85rem; line-height: 1.5; margin-top: 0.22rem; }
        .ctx-chip-row { display: flex; flex-wrap: wrap; gap: 0.42rem; margin-top: 0.65rem; }
        .ctx-chip {
            display: inline-flex; align-items: center; gap: 5px; padding: 0.26rem 0.62rem; border-radius: 999px;
            background: var(--surface-pure); border: 1px solid var(--line); color: var(--ink-soft); font-size: 0.74rem; font-weight: 650;
        }
        .source-card {
            padding: 0.75rem 0.9rem; border-radius: 13px; border: 1px solid var(--line);
            background: var(--surface-soft); margin-bottom: 0.45rem;
        }
        .source-type-pill {
            display: inline-block; padding: 0.14rem 0.48rem; border-radius: 6px; font-size: 0.65rem; font-weight: 800;
            text-transform: uppercase; letter-spacing: 0.05em; background: var(--accent-soft); color: #c4b5fd; margin-right: 0.4rem;
        }
        .citation-box {
            margin-top: 0.55rem; padding: 0.55rem 0.78rem; border-radius: 11px; background: var(--surface-soft);
            border-left: 3px solid var(--cyan); font-size: 0.78rem; color: var(--ink-soft); line-height: 1.45;
        }
        .fact-item {
            padding: 0.48rem 0.7rem; border-radius: 10px; background: var(--surface-soft);
            border: 1px solid var(--line); margin-bottom: 0.38rem; font-size: 0.8rem;
        }
        .fact-key { color: var(--muted); font-size: 0.68rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em; }
        .fact-val { color: var(--ink); font-weight: 650; margin-top: 0.12rem; }

        @media (max-width: 700px) {
            .profile-grid { grid-template-columns: 1fr; }
            .profile-wide { grid-column: auto; }
        }
        @media (max-width: 900px) {
            .block-container { padding-left: 1rem; padding-right: 1rem; }
            [data-testid="stSidebar"] { min-width: 230px; max-width: 230px; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_app_state() -> None:
    """Initialize shared session state once per browser session."""
    from api_client import APIClient

    if "api_client" not in st.session_state:
        st.session_state.api_client = APIClient(use_mock=False)
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False
    if "user" not in st.session_state:
        st.session_state.user = None
    if "mock_mode" not in st.session_state:
        st.session_state.mock_mode = bool(st.session_state.api_client.use_mock)
    _consume_google_token()


def _consume_google_token() -> None:
    """Nếu backend vừa redirect về kèm ?google_token=..., gắn token và đăng nhập người dùng."""
    token = st.query_params.get("google_token")
    if not token:
        return
    api = st.session_state.api_client
    api.use_mock = False
    api.set_token(token)
    try:
        profile = api.get_profile()
        st.session_state.logged_in = True
        st.session_state.user = {
            **profile,
            "username": profile.get("full_name") or profile.get("email") or "User",
        }
    except Exception:
        api.set_token(None)
        st.session_state.logged_in = False
        st.session_state.user = None
    finally:
        st.query_params.clear()


def _compute_streak_stats(
    tasks: Optional[List[Dict[str, Any]]] = None,
    tracker_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Tính chuỗi ngày điểm danh & trạng thái 7 ngày trong tuần từ dữ liệu thực."""
    today = date.today()
    weekday_idx = today.weekday()  # 0 = T2 ... 6 = CN
    days_list = (tracker_data or {}).get("days") or []
    rate_by_day = {int(d.get("day", 0)): float(d.get("completion_rate", 0)) for d in days_list}

    done_today = any(t.get("status") == "completed" for t in (tasks or [])) or rate_by_day.get(today.day, 0) > 0

    streak = 1 if done_today else 0
    for offset in range(1, 31):
        d = today - timedelta(days=offset)
        if d.month == today.month and rate_by_day.get(d.day, 0) >= 50:
            streak += 1
        else:
            break

    week_labels = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
    week_days = []
    active_week_count = 0
    for i, lbl in enumerate(week_labels):
        d = today - timedelta(days=(weekday_idx - i))
        if i > weekday_idx:
            state = "future"
        elif i == weekday_idx:
            state = "done" if done_today else "empty"
        else:
            state = "done" if (d.month == today.month and rate_by_day.get(d.day, 0) >= 50) else "empty"
        if state == "done":
            active_week_count += 1
        week_days.append({"label": lbl, "is_today": i == weekday_idx, "state": state})

    return {
        "today": today,
        "streak": streak,
        "done_today": done_today,
        "week_days": week_days,
        "active_week_count": active_week_count,
    }


def render_greeting_streak_header(
    user: Optional[Dict[str, Any]],
    tasks: Optional[List[Dict[str, Any]]] = None,
    tracker_data: Optional[Dict[str, Any]] = None,
) -> None:
    """Header lời chào + thẻ lịch/chuỗi điểm danh 7 ngày giống phong cách sổ tay."""
    stats = _compute_streak_stats(tasks, tracker_data)
    today = stats["today"]
    vn_weekdays = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
    wd_label = vn_weekdays[today.weekday()]

    full_name = str((user or {}).get("full_name") or (user or {}).get("username") or "").strip()
    if full_name:
        greeting = f"Chào {escape(full_name)}, tiếp tục nhé."
    else:
        greeting = "Chào bạn, hôm nay cùng tiến bộ nhé."

    dots_html = []
    for wd in stats["week_days"]:
        col_cls = "nb-day-col today" if wd["is_today"] else "nb-day-col"
        if wd["state"] == "done":
            dot_html = '<div class="nb-day-dot done">✓</div>'
        elif wd["state"] == "future":
            dot_html = '<div class="nb-day-dot future"></div>'
        else:
            dot_html = '<div class="nb-day-dot"></div>'
        dots_html.append(
            f'<div class="{col_cls}">'
            f'<div class="nb-day-lbl">{wd["label"]}</div>'
            f'{dot_html}'
            f'</div>'
        )

    if stats["done_today"]:
        checkin_html = '<div class="nb-checkin-pill checked">✓ Đã điểm danh</div>'
    else:
        checkin_html = '<div class="nb-checkin-pill">○ Chưa điểm danh</div>'

    st.markdown(
        f"""
        <div class="nb-header-card">
            <div class="nb-header-blob"></div>
            <div class="nb-header-top">
                <h1 class="nb-greeting">{greeting}</h1>
                <div class="nb-mascot-wrap">
                    <span class="nb-sparkle">✦</span>
                    <div class="nb-mascot-badge" title="AI Personal OS">👨‍🚀</div>
                </div>
            </div>
            <div class="nb-streak-bar">
                <div class="nb-date-box">
                    <div class="nb-cal-mini">
                        <div class="nb-cal-month">Tháng {today.month}</div>
                        <div class="nb-cal-body">
                            <span class="nb-cal-day">{today.day}</span>
                            <span class="nb-cal-wd">{wd_label}</span>
                        </div>
                    </div>
                    <div class="nb-streak-stat">
                        <div class="nb-flame">☄️</div>
                        <div>
                            <div class="nb-streak-num">{stats["streak"]} ngày</div>
                            <div class="nb-streak-sub">Chuỗi điểm danh</div>
                        </div>
                    </div>
                </div>
                <div class="nb-week-dots">{"".join(dots_html)}</div>
                <div class="nb-week-summary">
                    <div class="nb-week-summary-lbl">Tuần này</div>
                    <div class="nb-week-summary-val">{stats["active_week_count"]}/7 ngày</div>
                </div>
                {checkin_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_roadmap_card(
    goals_data: Optional[Dict[str, Any]],
    tasks: Optional[List[Dict[str, Any]]] = None,
    main_goal_text: str = "",
) -> None:
    """Thẻ 'Lộ trình.' bên phải: tiến độ tổng, 2 chỉ số nhỏ và danh sách mục tiêu/chương."""
    goals_data = goals_data or {}
    tasks = tasks or []

    year_goals = goals_data.get("year_goals") or []
    month_goals = goals_data.get("month_tasks") or []
    week_goals = goals_data.get("week_tasks") or []
    chapters = year_goals or month_goals or week_goals

    if chapters:
        avg_pct = int(round(sum(float(g.get("progress", 0)) for g in chapters) / len(chapters) * 100))
    else:
        done_cnt = sum(1 for t in tasks if t.get("status") == "completed")
        avg_pct = int(round(done_cnt / len(tasks) * 100)) if tasks else 0

    done_tasks = sum(1 for t in tasks if t.get("status") == "completed")
    total_tasks = len(tasks)
    active_goals_cnt = len(year_goals) + len(month_goals)

    target_label = main_goal_text.strip() if main_goal_text else "Mục tiêu trọng tâm"
    if len(target_label) > 42:
        target_label = target_label[:39].rstrip() + "..."

    chapter_rows = []
    if chapters:
        for idx, g in enumerate(chapters[:4]):
            cls = "roadmap-chapter active" if idx == 0 else "roadmap-chapter"
            pct = int(round(float(g.get("progress", 0)) * 100))
            title = escape(str(g.get("title", f"Mục tiêu {idx + 1}")))
            chapter_rows.append(
                f'<div class="{cls}">'
                f'<div><div class="roadmap-ch-kicker">Chặng {idx + 1}</div>'
                f'<div class="roadmap-ch-name">{title}</div></div>'
                f'<div class="roadmap-ch-ratio">{pct}%</div>'
                f'</div>'
            )
    else:
        chapter_rows.append(
            '<div class="roadmap-chapter active">'
            '<div><div class="roadmap-ch-kicker">Chặng 1</div>'
            '<div class="roadmap-ch-name">Thiết lập mục tiêu đầu tiên trong Mục tiêu 4 cấp</div></div>'
            '<div class="roadmap-ch-ratio">0%</div>'
            '</div>'
        )

    st.markdown(
        f"""
        <div class="roadmap-card">
            <div class="roadmap-top">
                <div class="roadmap-title">🌌 Lộ trình.</div>
                <span class="muted-small" style="font-weight:700">Mục tiêu 4 cấp →</span>
            </div>
            <div class="roadmap-pct">{avg_pct}%</div>
            <div class="roadmap-sub">chặng đường tới {escape(target_label)}</div>
            <div class="roadmap-track">
                <div class="roadmap-fill" style="width:{max(avg_pct, 4)}%"></div>
                <div class="roadmap-pin"></div>
            </div>
            <div class="roadmap-pin-lbl">Kiểm tra tuần</div>
            <div class="roadmap-stats">
                <div class="roadmap-stat-box">
                    <div class="roadmap-stat-lbl">Việc hôm nay</div>
                    <div class="roadmap-stat-val">{done_tasks}/{total_tasks}</div>
                </div>
                <div class="roadmap-stat-box">
                    <div class="roadmap-stat-lbl">Mục tiêu đang chạy</div>
                    <div class="roadmap-stat-val">{active_goals_cnt}</div>
                </div>
            </div>
            {"".join(chapter_rows)}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> None:
    """Render notebook-styled navigation sidebar and bottom user card."""
    init_app_state()
    api = st.session_state.api_client

    with st.sidebar:
        st.markdown(
            """
            <div class="binder-holes">
                <span class="binder-hole"></span>
                <span class="binder-hole"></span>
                <span class="binder-hole"></span>
                <span class="binder-hole"></span>
            </div>
            <div class="brand-lockup">
                <span class="brand-wordmark">AIO</span>
                <span class="brand-divider"></span>
                <span class="brand-sub">PERSONAL OS</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.page_link("streamlit_app.py", label="Trang chủ", icon="🪐")
        st.page_link("pages/Dashboard.py", label="Nhiệm vụ hôm nay", icon="🚀")
        st.page_link("pages/Goal_Hierarchy.py", label="Mục tiêu 4 cấp", icon="🌌")
        st.page_link("pages/AI_Planner.py", label="AI Chuyên gia & Planner", icon="🛸")
        st.page_link("pages/Month_Tracker.py", label="Theo dõi 30 ngày", icon="🌙")
        st.page_link("pages/Life_Audit.py", label="Life Audit", icon="🔭")

        st.markdown('<div class="side-divider"></div>', unsafe_allow_html=True)
        st.page_link("pages/Profile.py", label="Hồ sơ & Telegram", icon="👨‍🚀")

        if st.session_state.logged_in and st.session_state.user:
            user = st.session_state.user
            username = escape(str(user.get("full_name") or user.get("username") or "User"))
            initial = escape(username[:1].upper())
            occ = escape(str(user.get("occupation") or "Personal workspace"))
            if len(occ) > 22:
                occ = occ[:20].rstrip() + "…"
            free_h = user.get("free_hours_per_day", 3.0)
            st.markdown(
                f"""
                <div class="side-user-card">
                    <div class="side-user-top">
                        <div class="avatar">{initial}</div>
                        <div>
                            <div class="side-user-name">{username}</div>
                            <div class="side-user-role">{occ}</div>
                        </div>
                    </div>
                    <div class="side-user-stats">
                        <div class="side-mini-stat">
                            <div class="side-mini-val">☄️ Đều đặn</div>
                            <div class="side-mini-lbl">Mỗi ngày 1 chút</div>
                        </div>
                        <div class="side-mini-stat">
                            <div class="side-mini-val" style="color:#38bdf8">⏳ {free_h}h</div>
                            <div class="side-mini-lbl">Quỹ giờ/ngày</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Đăng xuất", use_container_width=True, key="sidebar_logout"):
                st.session_state.logged_in = False
                st.session_state.user = None
                api.set_token(None)
                st.rerun()
        else:
            st.markdown(
                '<div class="side-user-card"><div class="side-user-name">Khách tham quan</div>'
                '<div class="side-user-role" style="margin-top:4px">Đăng nhập để lưu lộ trình và điểm danh hàng ngày.</div></div>',
                unsafe_allow_html=True,
            )
            st.page_link("pages/Auth.py", label="Đăng nhập / Đăng ký", icon="🛰️")

        st.markdown('<div class="side-label">Kết nối dữ liệu</div>', unsafe_allow_html=True)
        new_mode = st.toggle(
            "Chế độ dữ liệu mẫu",
            value=bool(api.use_mock),
            key="mock_mode_toggle",
            help="Bật để sử dụng dữ liệu minh họa; tắt để gọi REST API thật.",
        )
        if new_mode != api.use_mock:
            api.use_mock = new_mode
            st.session_state.mock_mode = new_mode
            st.rerun()
        if api.use_mock:
            st.markdown('<div class="side-footnote">● Mock API · Dữ liệu minh họa</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="side-footnote">● REST API · localhost:8000</div>', unsafe_allow_html=True)


ONBOARDING_PAGE = "pages/Onboarding.py"


def needs_onboarding() -> bool:
    """Tài khoản mới (onboarding_completed == False) cần làm khảo sát trước khi dùng app."""
    user = st.session_state.get("user") or {}
    return bool(st.session_state.get("logged_in", False)) and user.get("onboarding_completed") is False


def setup_page(enforce_onboarding: bool = True) -> None:
    """Shared setup called at the top of every page."""
    import os, sys
    caller_file = os.path.basename(sys._getframe(1).f_globals.get("__file__", ""))
    if caller_file and caller_file != "AI_Planner.py":
        st.session_state["_last_page"] = caller_file
    init_app_state()
    if enforce_onboarding and needs_onboarding():
        st.switch_page(ONBOARDING_PAGE)
    inject_styles()
    render_sidebar()


# --- Dữ liệu khảo sát dùng chung giữa trang khảo sát và Tổng quan ---
INTEREST_OPTIONS = [
    "Đọc sách", "Thể thao / Chạy bộ", "Âm nhạc", "Nấu ăn", "Du lịch",
    "Công nghệ", "Nghệ thuật / Thiết kế", "Viết lách", "Thiền / Yoga", "Chơi game",
]

HEALTH_OPTIONS = {
    "healthy": "Khỏe mạnh, không có vấn đề đáng lo",
    "low_activity": "Ít vận động, thường xuyên mệt mỏi",
    "chronic": "Có bệnh mạn tính đang theo dõi",
    "recovering": "Đang hồi phục sau bệnh hoặc chấn thương",
    "prefer_not_say": "Tôi không muốn chia sẻ",
}

OCCUPATION_CHOICES = [
    "🎓 Sinh viên đại học / Cao đẳng",
    "💻 Kỹ sư / Nhân viên văn phòng",
    "🚀 Freelancer / Tự kinh doanh",
    "📚 Học sinh / Đang ôn thi",
    "🎨 Thiết kế / Sáng tạo nội dung",
    "✍️ Khác (tự nhập bên dưới)",
]

FREE_HOURS_CHOICES = {
    1.5: "1.5 giờ/ngày · Lịch bận rộn, ưu tiên chia việc ngắn gọn",
    2.5: "2.5 giờ/ngày · Cân bằng tốt giữa học tập/làm việc và bản thân",
    3.5: "3.5 giờ/ngày · Dư dả năng lượng để bứt phá mục tiêu lớn",
    5.0: "5.0 giờ/ngày · Giai đoạn nước rút hoặc kỳ nghỉ nhiều thời gian",
}

PRIORITY_GROUP_LABELS = {
    "focus": "☄️ Trọng tâm ưu tiên #1",
    "develop": "🌟 Phát triển đều đặn",
    "maintain": "🛰️ Duy trì nhẹ nhàng",
}

PILLAR_QUIZ_BANK = {
    "finance": {
        "icon": "🪐",
        "states": [
            ("Đang đi học / tích lũy nền tảng, chưa có nguồn thu nhập ổn định", 5),
            ("Đã có công việc / thu nhập cơ bản nhưng chưa rõ lộ trình thăng tiến", 6),
            ("Chi tiêu chưa kỷ luật, cần quản lý tài chính & tiết kiệm tốt hơn", 4),
            ("Công việc và quản lý tài chính đang ổn định, đi đúng hướng", 8),
        ],
        "gaps": [
            "Hoàn thiện dự án thực tế & nâng cấp CV để xin thực tập / việc làm tốt",
            "Xây dựng thói quen tiết kiệm hàng tháng & lập quỹ dự phòng",
            "Tăng thu nhập chính hoặc phát triển thêm kỹ năng kiếm tiền phụ",
            "Giữ nhịp công việc hiện tại ổn định để ưu tiên trụ cột khác",
        ],
    },
    "intellect": {
        "icon": "🔭",
        "states": [
            ("Đang bị ngợp kiến thức trên trường/chỗ làm, học trước quên sau", 4),
            ("Vẫn học đều nhưng dễ mất tập trung, muốn bứt phá GPA / Học bổng", 6),
            ("Có nền tảng ổn, muốn chinh phục ngoại ngữ hoặc kỹ năng chuyên sâu mới", 7),
            ("Duy trì kỷ luật tự học sâu và đọc sách rất tốt mỗi ngày", 9),
        ],
        "gaps": [
            "Đạt Học bổng KKHT / nâng cao điểm GPA trong học kỳ tới",
            "Chinh phục chứng chỉ ngoại ngữ (IELTS / TOEIC / Giao tiếp tự tin)",
            "Làm chủ mảng kiến thức chuyên ngành / công nghệ mới có chiều sâu",
            "Duy trì thói quen đọc sách 20-30 phút mỗi ngày",
        ],
    },
    "health": {
        "icon": "⚡",
        "states": [
            ("Ít vận động, ngồi máy tính nhiều, hay thức khuya và mệt mỏi", 4),
            ("Sức khỏe bình thường nhưng tập luyện ngắt quãng, chưa thành thói quen", 6),
            ("Đang vận động cơ bản, muốn cải thiện hình thể (giảm mỡ / săn chắc cơ)", 7),
            ("Đang duy trì lịch tập luyện, ăn uống và giấc ngủ khá kỷ luật", 9),
        ],
        "gaps": [
            "Giảm mỡ, tăng cơ săn chắc & cải thiện vóc dáng rõ rệt",
            "Ngủ sớm đúng giờ, khắc phục đau mỏi lưng/vai gáy và tăng năng lượng",
            "Rèn sức bền tim mạch (chạy bộ, bơi lội hoặc thể thao hàng tuần)",
            "Duy trì vận động nhẹ nhàng 15-20 phút mỗi ngày",
        ],
    },
    "family": {
        "icon": "🌙",
        "states": [
            ("Lịch bận chạy deadline nên ít trò chuyện sâu cùng gia đình/người thân", 4),
            ("Vẫn giữ liên lạc cơ bản nhưng muốn có thêm thời gian chất lượng thực sự", 6),
            ("Gia đình êm ấm, muốn mở rộng thêm bạn bè tốt và mối quan hệ tích cực", 7),
            ("Các mối quan hệ gia đình và bạn bè đều gắn kết, ấm áp", 9),
        ],
        "gaps": [
            "Dành thời gian chất lượng không điện thoại bên gia đình mỗi tuần",
            "Duy trì thói quen gọi điện hỏi thăm bố mẹ / người thân đều đặn",
            "Rèn kỹ năng giao tiếp tinh tế, lắng nghe sâu & kết nối bạn đồng hành",
            "Giữ cân bằng cảm xúc, không mang áp lực công việc về nhà",
        ],
    },
    "default": {
        "icon": "✨",
        "states": [
            ("Mới bắt đầu quan tâm, chưa có thói quen hay kế hoạch rõ ràng", 4),
            ("Đang thực hiện ở mức cơ bản nhưng chưa đều đặn hàng tuần", 6),
            ("Đang tiến bộ khá tốt, muốn nâng cao chất lượng đầu ra", 8),
        ],
        "gaps": [
            "Xây dựng lộ trình bài bản từ cơ bản đến nâng cao",
            "Duy trì thói quen kỷ luật đều đặn mỗi tuần",
            "Giữ mức duy trì nhẹ nhàng, vừa sức",
        ],
    },
}


def resolve_quiz_key(pillar: dict) -> str:
    code = str(pillar.get("code") or "").lower()
    name = str(pillar.get("name") or "").lower()
    if code in PILLAR_QUIZ_BANK:
        return code
    if any(k in name for k in ["sức khỏe", "thể chất", "health"]):
        return "health"
    if any(k in name for k in ["tài chính", "sự nghiệp", "finance"]):
        return "finance"
    if any(k in name for k in ["gia đình", "quan hệ", "family"]):
        return "family"
    if any(k in name for k in ["trí tuệ", "tri thức", "phát triển", "học"]):
        return "intellect"
    return "default"


def first_name(user: dict) -> str:
    """Lấy tên gọi (từ cuối của họ và tên, theo cách xưng hô tiếng Việt)."""
    full = str((user or {}).get("full_name") or "").strip()
    if full:
        return full.split()[-1]
    return str((user or {}).get("username") or "bạn")


def render_personal_summary(user: dict) -> None:
    """Thẻ thông tin cá nhân & thứ tự ưu tiên 4 trụ cột lấy từ khảo sát."""
    occupation = escape(str(user.get("occupation") or "Chưa cập nhật"))
    main_goal = escape(str(user.get("main_goal") or "Chưa cập nhật"))
    health_label = HEALTH_OPTIONS.get(user.get("health_status") or "", "Chưa cập nhật")
    health_note = (user.get("health_note") or "").strip()
    interests = user.get("interests") or []
    chips = "".join(f'<span class="interest-chip">{escape(str(i))}</span>' for i in interests) or \
        '<span class="muted-small">Chưa chọn sở thích</span>'
    health_html = escape(health_label) + (f'<div class="muted-small">{escape(health_note)}</div>' if health_note else "")

    priorities = user.get("pillar_priorities") or []
    prio_html = ""
    if priorities:
        badge_map = {
            "focus": ("☄️ Trọng tâm", "rgba(244, 114, 182, 0.18)", "#f9a8d4"),
            "develop": ("🌟 Phát triển", "rgba(52, 211, 153, 0.16)", "#6ee7b7"),
            "maintain": ("🛰️ Duy trì", "rgba(139, 92, 246, 0.18)", "#c4b5fd"),
        }
        p_badges = []
        for p in priorities:
            lbl, bg, fg = badge_map.get(p.get("priority_group", "develop"), ("🌟 Phát triển", "rgba(52, 211, 153, 0.16)", "#6ee7b7"))
            p_badges.append(
                f'<span style="display:inline-flex;align-items:center;gap:5px;padding:.3rem .68rem;'
                f'border-radius:999px;background:{bg};color:{fg};font-size:.76rem;font-weight:750">'
                f'{escape(str(p.get("pillar_name", "")))}: {lbl} ({p.get("score", 6)}/10)</span>'
            )
        prio_html = (
            f'<div class="profile-item profile-wide"><div class="profile-label">Thứ tự ưu tiên 4 trụ cột (Life Audit)</div>'
            f'<div class="interest-row">{"".join(p_badges)}</div></div>'
        )

    st.markdown(
        f'<div class="profile-grid">'
        f'<div class="profile-item"><div class="profile-label">Nghề nghiệp & Quỹ giờ rảnh</div>'
        f'<div class="profile-value">{occupation} · {user.get("free_hours_per_day", 3.0)}h/ngày</div></div>'
        f'<div class="profile-item"><div class="profile-label">Sức khỏe</div><div class="profile-value">{health_html}</div></div>'
        f'{prio_html}'
        f'<div class="profile-item profile-wide"><div class="profile-label">Định hướng trọng tâm</div><div class="profile-value">{main_goal}</div></div>'
        f'<div class="profile-item profile-wide"><div class="profile-label">Sở thích</div><div class="interest-row">{chips}</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def flatten_goal_tree(nodes, depth: int = 0):
    """Duỗi cây mục tiêu thành danh sách (độ sâu, nút) theo thứ tự hiển thị."""
    rows = []
    for node in nodes or []:
        rows.append((depth, node))
        rows.extend(flatten_goal_tree(node.get("children", []), depth + 1))
    return rows


def page_heading(eyebrow: str, title: str, description: str) -> None:
    st.markdown(
        f'<div class="eyebrow">{escape(eyebrow)}</div>'
        f'<h1 style="margin:0 0 .8rem">{escape(title)}</h1>'
        f'<div class="page-description">{escape(description)}</div>',
        unsafe_allow_html=True,
    )


def status_pill(status: str) -> str:
    labels = {
        "completed": ("ĐÃ XONG", "status-done", "✓"),
        "in_progress": ("Đang thực hiện", "status-active", "◷"),
    }
    label, css_class, icon = labels.get(status, ("Chưa bắt đầu", "status-pending", "○"))
    return f'<span class="status-pill {css_class}">{icon} {label}</span>'


def require_login() -> bool:
    if not st.session_state.get("logged_in", False):
        st.markdown(
            '<div class="info-banner">🛰️ Khu vực này cần đăng nhập. Hãy đăng nhập để mở không gian làm việc cá nhân.</div>',
            unsafe_allow_html=True,
        )
        st.page_link("pages/Auth.py", label="Đi đến đăng nhập", icon="🛰️")
        return False
    return True


def _calendar_store_path() -> "Path":
    from pathlib import Path
    return Path(__file__).resolve().parent / ".calendar_tasks.json"


def _calendar_user_key(user: Optional[Dict[str, Any]] = None) -> str:
    u = user or st.session_state.get("user") or {}
    return str(u.get("id") or u.get("email") or u.get("username") or "guest")


def load_calendar_tasks(user: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Đọc danh sách nhiệm vụ lịch đã lưu từ file JSON cục bộ (giữ nguyên khi F5/reload)."""
    import json
    p = _calendar_store_path()
    if not p.exists():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return list(data.get(_calendar_user_key(user), []))
    except Exception:
        pass
    return []


def save_calendar_tasks(tasks: List[Dict[str, Any]], user: Optional[Dict[str, Any]] = None) -> None:
    """Lưu danh sách nhiệm vụ lịch xuống file JSON cục bộ để không bị mất khi tải lại trang."""
    import json
    p = _calendar_store_path()
    data: Dict[str, Any] = {}
    if p.exists():
        try:
            loaded = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except Exception:
            data = {}
    data[_calendar_user_key(user)] = tasks
    try:
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass