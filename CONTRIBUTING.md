# Q03ZW · Documentation

Edit README.md (简体中文) and EN.md (English) together. Keep the heading order, stable section IDs and example bytes aligned. Keep user credentials and device-specific traces out of examples.

Use Python 3.10+ with markdown-it-py==4.0.0 and run `python -B tools/build.py` from the repository. The HTML reader runs without a CDN. Check section links, field search, narrow screens and printing in both languages.

Maintain INTEGRATION.md and INTEGRATION-EN.md as one guide. Preserve a1–a7 and b1–b6. Link to the matching manual with README.md#id or EN.md#id. Distinguish documented features from client conventions and hardware checks. Do not include internal planning notes.

Commit index.html, en.html, integration.html and integration-en.html. Keep the legacy redirect pages and .nojekyll. GitHub Pages serves the root of main.
