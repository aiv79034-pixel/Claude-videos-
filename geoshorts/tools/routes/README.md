Route maths for the "one line" map puzzles (run from geoshorts/, needs shapely, scipy, ortools).
- multi.py / m2.py: neighbours from Natural Earth + exact number of lines that visit every region once (checked: South America = 69).
- eu.py, eu2.py, eu3.py: Europe: neighbours, longest possible line (CP-SAT, proven optimal: 37 of 41), number of ways (3,532).
- geo.py, geo2.py, geo4.py: draw a route that stays inside each country and only crosses real shared borders -> projects/oneeurope/data.json.
