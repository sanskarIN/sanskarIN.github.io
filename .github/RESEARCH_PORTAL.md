# Research portal maintenance

The public catalog is _data/research_portal.json. All records in this public repository must be explicitly approved for publication; **never commit private drafts**, even if a template would hide them. A record is not peer reviewed just because it is displayed here.

Add a unique slug, kind, title, description, categories, keywords, status, sections (heading/text pairs), projects, references and public visibility. Run python .github/scripts/generate_research_routes.py to generate route stubs from the catalog. The shared layout is selected automatically. The generator refuses to overwrite authored pages or silently delete orphan routes. Dates are optional and must be real ISO calendar dates; undated records are not timeline events.

Use public evidence and an artifact URL for strong claims; for formally verified records also supply the toolchain, verification command and assumptions. These are metadata gates, not proof checks. Existing research posts retain their URLs, citation controls and submission workflow. Catalog publications accept authors, date, publication_type and an optional legitimate DOI. The template provides plain text, APA-style, IEEE-style and BibTeX citations. Dataset and result records have additional provenance requirements. Original research proofs require separate approved artifacts; publication version histories are supported; do not invent missing fields or records.

The browser demonstrations are illustrative computations, not published research results. The prime sieve is capped at 100,000 and entropy accepts probabilities in [0,1]. Both run locally without third-party resources. MathML examples use native browser rendering; structured authoring is available, while full TeX compatibility remains future work.

Validation:
- python .github/scripts/check_research_portal.py
- python .github/scripts/generate_research_routes.py --check
- python -m unittest discover -s .github/scripts/tests -p 'test_research_portal.py' -v
- node --test .github/scripts/tests/research-portal.test.cjs
- python .github/scripts/generate_site_content.py --check (requires existing project dependencies)
- bundle exec jekyll build (requires the GitHub Pages Gemfile dependencies)
- python .github/scripts/check_research_build.py (checks the rendered output)

Regenerate the existing global search index via python .github/scripts/generate_site_content.py after adding a route. Check nested routes and feeds in _site, keyboard navigation, mobile MathML overflow and screen-reader output before merging. The research Atom feed includes dated public catalog records and research-tagged posts. Scoped feeds exist for publications, notes, disciplines and projects. No publication, dataset or proof is invented to fill an empty catalog.

The laboratory now includes a primorial wheel explorer (first 1–6 primes, exact integer arithmetic, wrap-around gaps, totient and sum invariants) and a logistic recurrence explorer (1–250 iterations, floating-point arithmetic). Computed tables can be downloaded as CSV; the export contains displayed values, not a published dataset. Research search supports project filters and URL query parameters; category and archive views also have interactive controls. The research workflow runs on feature/research-* branches before a pull request is opened.

## Mathematical publishing and project phases

Records may declare structured equations with unique IDs, accessible labels and expression trees. Run `python .github/scripts/research_math.py` to compile safe, numbered static MathML; CI checks the committed generated data. The supported syntax includes fractions, roots, scripts, limits, operators, aligned tables, cases and matrices. It is intentionally a structured authoring format, not a complete TeX parser. Equations render without JavaScript or third-party services and are linkable by #eq-ID.

Projects may declare phases with explicit status and evidence links. Completed phases require evidence; planned phases and pending public documentation are not results. Publication revision histories require version, actual revision date and summary; related record identifiers must resolve. Keep private drafts outside this public repository.

## Research discovery and feeds

Use explicit `research_categories` and `research_projects` arrays on existing research posts to associate them with catalog disciplines or projects; unclassified posts remain visible in the overall archive. Research search supports publication type and includes associated bibliography text. Only dated records enter Atom feeds; a feed may legitimately be empty. Category and project feeds do not infer associations from prose. All feed URLs are checked in the production build. Publication citation meta tags are emitted only for public publication records with authors and a date, and DOI metadata appears only when explicitly supplied.

## Executable verification and browser testing

Run `python .github/scripts/research_feeds.py` whenever adding a discipline or public project; it generates scoped feed endpoints and rejects collisions. The research CI verifies the generated files.

The public Lean file at research/formal-verification/examples/Basic.lean contains only established elementary facts. `python .github/scripts/check_research_lean.py` checks it using the official Lean 4.19.0 toolchain, rejects placeholders and unexpected axioms, and prints a reproducible report. It is not a verification claim about PrimeDynamics or ComplexityDynamics.

The Chromium browser smoke suite exercises 375, 768 and 1440 px viewports, all four laboratory computations and CSV downloads, project search, URL state, and non-JavaScript readability. It reports local navigation timing and transfer size; these are CI measurements, not real-user or Lighthouse scores. Screen-reader testing and a full WCAG audit remain separate manual activities.

Bibliography entries are external literature, not publications authored by the site owner. Initial entries cite the original Shannon information theory papers, May's logistic-map-related survey, and the official Lean source repository. Browser CI uses Ubuntu 24.04 rather than ubuntu-latest because Playwright 1.56.1 does not support the Ubuntu 26.04 runner image.
