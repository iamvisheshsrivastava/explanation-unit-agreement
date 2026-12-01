---
title: Explanation Unit Agreement
emoji: 🔬
colorFrom: blue
colorTo: gray
sdk: gradio
sdk_version: 4.44.1
app_file: app.py
pinned: false
---

Live inference backend for the [explanation-unit-agreement](https://github.com/iamvisheshsrivastava/explanation-unit-agreement)
study. Lets the frontend run gradient saliency, Integrated Gradients, and
perturbation attribution on any English or German sentence, on demand.

No UI here -- the useful bits are `GET /health` and `POST /analyze`.
