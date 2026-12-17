"""Lilac meadow landing section shown above the login form."""
import base64
import random

import streamlit as st

FLOWERS = ["#C9B6EA", "#A68BD8", "#B9A3E3", "#8E72C4", "#E6DCF8"]


@st.cache_data
def meadow_uri():
    rnd = random.Random(7)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 420" preserveAspectRatio="xMidYMax slice">'
             '<rect width="1200" height="420" fill="#EEE8FB"/>']
    for x, y, r in ((150, 300, 70), (1050, 285, 90)):
        parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#D9D6E4" stroke="#fff" stroke-width="7"/>'
                     f'<text x="{x}" y="{y + r * .3:.0f}" font-size="{r}" text-anchor="middle" fill="#8E86A8">₹</text>')
    for _ in range(170):
        x, y = rnd.uniform(0, 1200), rnd.uniform(345, 420)
        parts.append(f'<path d="M{x:.0f} {y:.0f}q{rnd.uniform(-14, 14):.0f} -25 {rnd.uniform(-20, 20):.0f} -48" stroke="#B7A678" fill="none"/>')
    for _ in range(1500):
        x = rnd.uniform(0, 1200)
        edge = abs(x - 600) / 600  # taller bushes toward the sides
        y = rnd.uniform(375 - 100 * edge ** 2, 425)
        parts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.uniform(2.5, 6):.1f}" fill="{rnd.choice(FLOWERS)}"/>')
    parts.append("</svg>")
    return "data:image/svg+xml;base64," + base64.b64encode("".join(parts).encode()).decode()


def show_landing():
    cards = "".join(
        f'<div class="lm-card"><b>{title}</b><span>{body}</span></div>'
        for title, body in (
            ("Log every expense", "Add, edit and search your spending by category and date."),
            ("Stay within budget", "Set a monthly limit and see how much is left."),
            ("Read your reports", "Charts, CSV import and export, and PDF downloads."),
        )
    )
    st.markdown(
        "<style>"
        ".lm-hero{height:380px;border-radius:28px;background-size:cover;background-position:bottom;text-align:center;padding:44px 16px 0}"
        ".lm-title{font-family:'Playfair Display',Georgia,serif;font-size:clamp(34px,6vw,62px);line-height:1.1;color:#4B3278}"
        ".lm-sub{color:#4B4263;margin-top:14px}"
        ".lm-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin:18px 0 26px}"
        ".lm-card{background:#fff;color:#211B30;border:1px solid #DDD3F0;border-radius:18px;padding:18px}"
        ".lm-card b{display:block;color:#4B3278;margin-bottom:6px}"
        "</style>"
        f'<div class="lm-hero" style="background-image:url({meadow_uri()})">'
        '<div class="lm-title">Know where<br>your money goes</div>'
        '<div class="lm-sub">Log in or create an account below to start tracking.</div></div>'
        f'<div class="lm-cards">{cards}</div>',
        unsafe_allow_html=True,
    )
