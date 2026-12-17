# Blog maintenance protocol / Drop-to-Publish v1.0

- `content/journal`, `content/notes`, `content/workshop` are the only three publishing categories. Do not add categories without owner approval. No manual home or index edits for content updates.
- HTML is the publishable source. A direct `.html` file or direct child directory with `index.html` is one entry. Preserve arbitrary HTML, CSS, JS and relative assets; never inject external code into independent pages. Only historical entries get canonical metadata at build time.
- Slugs are globally unique and stable. New URLs are `/p/{slug}/`; migrated articles keep `/essays/{slug}/`. Folder moves do not change the URL. Preserve `blog:slug` if renaming. `/notes/` is old short notes; the new Notes landing is `/knowledge/`.
- Preserve historical article bodies, source attribution, types, explicit dates and tags. Do not bulk rewrite dates or invent original creation times. All historical public entries are in Journal. Legacy Markdown, private drafts and source archive remain outside the public repo.
- `dist/` is generated only; never commit generated output. `python scripts/build.py` uses Python 3.10+ standard library only. Build before commit, check expected entry counts, check links and manually test interactive pages where relevant.
- Public repo and its history are visible. Never commit private drafts, API keys, credentials or sensitive material, even inside a skipped folder or HTML with draft metadata. Review all third-party JS. Do not mirror a private Obsidian vault.
- Keep main branch and both deployment workflows, retain repository settings/Secrets. Do not add deployments for unrelated sites, especially MyReview. Keep production host config unless the owner approves.
- Never move or rename SideNote-associated Markdown or parent directories outside Obsidian. Work with a separate copy.
