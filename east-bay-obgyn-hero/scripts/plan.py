# shot list: key, file prefix, source start (s), source length used (s), crop centre y (0-1 of the vertical frame)
U = "./footage"   # folder holding the original .mov clips
SPEED = 0.8          # gentle slow motion from 60fps source
SHOW = 3.4           # seconds each shot is on screen (incl. transition)
XF = 0.8             # crossfade length
SHOTS = [
  # name,           file,       ss,   cy
  ("logo_wall",    "b3e152c9", 0.20, 0.27),
  ("coat_logo",    "5959388b", 0.75, 0.42),
  ("exam_door",    "f26009ec", 0.10, 0.33),
  ("greeting",     "e7c0b6e6", 3.70, 0.40),
  ("consult",      "dfdaa2e4", 2.00, 0.38),
  ("desk_front",   "a09e7770", 4.00, 0.56),
  ("desk_window",  "4b2e58be", 1.40, 0.42),
  ("consult_smile","dfdaa2e4", 13.6, 0.36),
  ("hallway",      "7e338148", 0.70, 0.40),
]
