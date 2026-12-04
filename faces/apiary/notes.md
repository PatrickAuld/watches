# Apiary

- At **10:09**, ten cells are full, cell eleven is fifteen percent full by
  height, and cell twelve is dry. Full cells run clockwise from the top.
- At 12:00, the comb starts a new cycle. From 12:01 to 12:59 the first
  cell shows the minutes, with no full cells. :00 has no partial cell.
- The bright marks in the inset seconds track are five-second divisions.
  The bee flies clockwise, starting at the top.
- Always-on mode keeps the wax cell outlines. Full cells have brighter
  outlines; a short horizontal line in the next cell still shows the
  minute level. No textures or bee in ambient.
- Rebuild source art with `python faces/apiary/make_art.py` (NumPy, SciPy,
  Pillow and Inkscape), then run `python faces/apiary/generate_xml.py`.
  The PNGs and canonical WFF XML are checked in. The bee's vector master
  is kept alongside the generators, not in the packaged assets.
