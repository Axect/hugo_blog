# Blog with Hugo

## First steps after clone

1. Execute `init.sh` to install theme

## Publishing on the blog

Both languages share one chronological Blog. Use matching filenames ending in `.en.md` and `.kr.md` for translations. A single language works too. Keep drafts private until ready.

### Choose the simplest format

- **Writing**: `hugo new content posts/010_my_note.en.md`. Write ordinary Markdown as before. No extra fields or assets needed.
- **Interactive**: `hugo new content --kind interactive posts/010_my_question.en.md`. Replace the working coin example. Run the same command with `.kr.md` for Korean. Set a common `slug` if you want a shorter URL.
- **Custom experiments**: start with the same `layout: interactive`, then set `experience: my-lab` and supply `static/my-lab/essay.js`. This replaces the Markdown scene adapter, not the shared reader. Keep readable prose in the Markdown body for RSS and no-script readers.

Interactive metadata is optional except for `layout`. For example:

```yaml
layout: interactive
arxiv: "2612.40083"
version: v1
images: ["/neural/share-en.png"]
topic: "Physics notes · Neural samplers"
```

The quoted arXiv ID matches `data/publications.yaml`. The home and research cards automatically link to the published interactive article in the reader's language. Blog cards show the paper and the publication's `code` URL when present. Set `code` in frontmatter to override it. Use `images[0]` for the preview and share image, or add `preview: my-lab` and `layouts/partials/previews/my-lab.html` for a lightweight inline experiment. That partial receives a boolean for Korean. Don't load the full simulation on the index.

### Write a short interactive essay

Use one `scene` per step. `action` labels the button **leading into** the step. Keep IDs stable across languages; lowercase letters, digits and hyphens only, excluding `cover` and `paper`. The following example becomes `#compare/1`:

```markdown
{{< scene id="compare" title="What changes?" prompt="Make a prediction first." action="Compare" >}}
<details><summary>Reveal the result</summary>
Two fair coin flips have four equally likely outcomes. Three include a head.
</details>
{{< /scene >}}
```

The reader supplies the cover, progress, next/back, fullscreen, touch and keyboard controls, URL history and an optional paper slide. Keep paragraphs short enough to read without scrolling.

### Build a custom research article

1. Start with a question. Give the reader an experiment before stating the general result. Separate illustrative calculations from measurements and theorems. Return to the opening question before the open problem.
2. Keep content and lab state in `static/my-lab/`. Use `reader({chapters, cover, render, ko})` from `../interactive/reader.js`. See its API comment and `static/neural/{guide,deck,pages}.js` for the working adapter. `render` mounts a panel and returns its root. Start or restore it on `lessonstep`, cancel animation on `lessonleave`. The reader, not the animation, advances the text.
3. Put CSS and JS at the top level of the experience directory. Hugo fingerprints them and creates an import map. Declare only the data the article needs, e.g. `datasets: {math-data: my_math, paper-data: my_paper}` for `data/my_math.json` and `data/my_paper.json`. Do not reuse another paper's sample data or citation coordinates.
4. For TeX, pass the formula dictionary, `static/my-lab/equations` path and JSON manifest path to `interactive_equations.build`. Import `tex` from `../interactive/equations.js`. For source excerpts, pass the exact PDF, cue dictionary, `static/my-lab/paper` path and JSON manifest path to `interactive_paper.build`. Use `evidence` from `../interactive/evidence.js` with bilingual notes, labels and optional figure focus rectangles. Pin the PDF version in frontmatter. Pass dedicated `pathlib.Path` output paths to both builders.
5. The Neural Sampler recipes are `python3 scripts/neural_equations.py` and `python3 scripts/neural_paper.py path/to/2612.40083v1.pdf`. Their generated assets and manifests are checked in. Normal Hugo builds need neither Python nor the PDF. Rebuilding assets requires TeX, dvisvgm, Poppler and Pillow. `python3 scripts/interactive_fonts.py` refreshes the shared OFL font subsets from local font sources.

### Preview and release

- Preview drafts with `hugo server -D`. Check both languages, narrow screens, keyboard and touch, direct links, paper highlights, browser back, and the plain text without JS.
- Set `draft: false` when ready, build with `hugo -t hello-friend-ng` and verify the blog and publication links in the production output.
- `public/` is generated, not the deployment repository. The publishing target is the sibling `../axect.github.io` checkout. `build_local.sh` also refreshes stats and CV and replaces that checkout's site files; use it only for a full rebuild. Publish source and site separately after approval.

## Tips

### Mathjax font size

Fix scale of `themes/hello-friend-ng/layouts/partials/mathjax_support.html`

### Font family

Change font in `themes/hello-friend-ng/assets/scss/_main.scss`

### Write short code

Add `SOME_CODE.html` to `layouts/shortcodes/`
