# Gio Cerutti portfolio

Static site for [https://giordcer.github.io/](https://giordcer.github.io/). Pages are markdown files in folders. There is no Jekyll build and no front matter.

## Add a page

1. Create a markdown file under `content/`.
2. Put it in the folder where it should appear in the sidebar. Nested folders become sidebar sections.
3. Start the file with a `#` heading if you want a custom page title. Otherwise the title is the filename with the numeric prefix removed.
4. Commit and push to `main`. GitHub Actions builds and deploys the site.

Example:

```text
content/10_portfolio/25_new-project.md
```

That page is published at `/portfolio/new-project`.

Obsidian markdown is fine: standard markdown, `![[image]]` embeds from `assets/` (spaces in filenames allowed), and `[[wikilinks]]` or `[[#heading]]` when the target exists. If a wikilink target is missing, the site shows the link text. If an image is missing, the site shows a missing-image note.

## Ordering

The sidebar is built from the `content/` tree. Siblings are ordered by alphabetical filename. Name files and folders with prefixes such as `10_`, `20_`, `30_`, then insert a new page between them with a prefix like `15_`. The numeric prefix is stripped from the published URL and from fallback titles.

`content/index.md` is the home page.

## Published files

The build copies images from `assets/`. Among PDFs, only `assets/GCResume-0626.pdf` and `assets/cerutti-ai-final.pdf` are published. Other PDFs can stay in git and stay unpublished. `.obsidian` stays in the repo and is not published.

Old live URLs redirect to the current addresses:

- `/portfolio/coffee-grinder`
- `/portfolio/whoop-frame`
- `/portfolio/Checkers-Engine`
- `/portfolio/Tailsitter-VTOL`
- `/posts/Correlating-Filament-Dryer-Settings-to-Numerical-Values`
- `/posts/Krakwing-Build-Notes`
- `/posts/Sync-Obsidian-Data-Between-Platforms`
- `/posts/SRAM-Gx-T-Type-Pogo-Pin-Repair`

## Local preview

```bash
pip install -r requirements.txt
python build.py
python serve.py
```

Open `http://127.0.0.1:8000/`.

## GitHub Pages setting

This repository currently publishes with the built-in Jekyll Pages build from `main`. After this rewrite lands, switch Pages to GitHub Actions:

1. Open the repository on GitHub.
2. Go to **Settings → Pages**.
3. Under **Build and deployment**, set **Source** to **GitHub Actions**.

Until that setting is changed, GitHub will keep trying the old branch build instead of the Actions workflow in `.github/workflows/pages.yml`.
