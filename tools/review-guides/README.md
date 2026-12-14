Copies of the review-guide build scripts (originals live in /workspace/gould_guides and /workspace/concept_maps, outside this repo).
- build.py: builds both versions of each guide: Gould_ChNN_Review_Guide.pdf (with credited images) and Gould_ChNN_Review_Guide_text.pdf (text-only, no credited images/captions). Original charts come from charts.py.
- publish_site.py: copies the PDFs into files/review-guides and writes the "With images" / "Text-only" links on review-guides/ and downloads/.
- build_concept_maps.py: concept-map pages link both guide versions.
Rebuild: cd /workspace/gould_guides && python3 build.py --all && python3 publish_site.py   (does not rebuild the offline zips)
