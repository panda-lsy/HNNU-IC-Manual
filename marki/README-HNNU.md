# HNNU-Wiki Marki candidate

Marki's React and TypeScript shell is independently adapted from Limnov/Marki
commit 526dcbc4b986db8107e16e54d2833ca122e5eb60, with the original README and
MIT license notice retained. The upstream README declares MIT; the adopting HNNU-Wiki maintainer confirmed this license. No third-party
branding asset was copied; the HNNU adaptation uses a simple textual logo.

**Data flow:** the original reviewed Python Pages builder renders and validates
the public manifest. The new composer creates only same-origin rendered article
snapshots, preserving the old static HTML pages and the existing search corpus.
No GitHub token, direct Raw/API dependency, raw Markdown or private history is
included in the artifact. Browser rendering additionally uses DOMPurify.
The root opens Marki; old article .html URLs remain accessible, /classic.html
offers the classic homepage, and manifest-listed historical Chinese/legacy /view/... aliases convert to
shareable hash routes. No admin/editor is exposed.

Local reproduction from committed source:

1. Use a checkout with core.autocrlf=false; asset hashes and committed bytes
   are verified deliberately.
2. python -m pip install -r requirements-pages.txt
3. cd marki; npm ci; npm run build; cd ..
4. python scripts/build_marki_pages.py --output _marki_site
5. python -m http.server 8877 --bind 127.0.0.1 --directory _marki_site
6. Open http://127.0.0.1:8877/ .

Set up or change only the HNNU Pages workflow; do not alter the SVL Wiki site or
Marki upstream. This candidate requires release approval. The old production
revision 9ed15b87c4ea54772488cd94c76a801dadae6d5b is the rollback point.
