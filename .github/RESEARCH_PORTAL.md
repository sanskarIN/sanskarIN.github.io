# Research portal maintenance

The public catalog is _data/research_portal.json. All records in this public repository must be explicitly approved for publication; **never commit private drafts**, even if a template would hide them. A record is not peer reviewed just because it is displayed here.

Add a unique slug, kind, title, description, categories, keywords, status, sections (heading/text pairs), projects, references and public visibility. Add an index.html at the matching nested URL using layout research-portal and research_view: record, research_key: the slug. For category routes use research_view: category. The directory layout is shared. Keep route metadata in sync with the catalog. Dates are optional and must be real ISO calendar dates; undated records are not timeline events.

Use public evidence and an artifact URL for strong claims; for formally verified records also supply the toolchain, verification command and assumptions. These are metadata gates, not proof checks. Existing research posts retain their URLs, citation controls and submission workflow. Catalog publication-specific citation formats, version histories, dataset-specific metadata and formal proof execution are future extensions; do not invent missing fields or records.

The browser demonstrations are illustrative computations, not published research results. The prime sieve is capped at 100,000 and entropy accepts probabilities in [0,1]. Both run locally without third-party resources. MathML examples use native browser rendering; a general TeX authoring pipeline remains future work.

Validation:
- python .github/scripts/check_research_portal.py
- node --test .github/scripts/tests/research-portal.test.cjs
- python .github/scripts/generate_site_content.py --check (requires existing project dependencies)
- bundle exec jekyll build (requires the GitHub Pages Gemfile dependencies)

Regenerate the existing global search index via python .github/scripts/generate_site_content.py after adding a route. Check nested routes and feeds in _site, keyboard navigation, mobile MathML overflow and screen-reader output before merging. The research Atom feed currently follows existing research-tagged posts only. No publication, dataset or proof is invented to fill an empty catalog.
