# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check that no feature has moved into the area reserved for the version mark.

Builds a Subby without the mark and compares what is in the keep-out zone
(version_mark.keepout_zone) with the bare hull in the same zone. Any difference
means a feature, a cut or an addition, has entered it, and the mark would land on
or beside it. Exits 1 if so.

    python check_keepout.py full|lite
"""
import sys

import subby_cq
from version_mark import keepout_zone

TOLERANCE = 0.01  # mm3

for version in sys.argv[1:] or ["full", "lite"]:
    part, end_x = subby_cq.build(version)
    zone = keepout_zone()
    in_part = part.intersect(zone).Volume()
    in_hull = subby_cq.hull(end_x).intersect(zone).Volume()
    print(f"{version}: keep-out zone holds {in_part:.3f} mm3 of the part, "
          f"{in_hull:.3f} mm3 of bare hull")
    if abs(in_part - in_hull) > TOLERANCE:
        sys.exit(f"{version}: a feature intrudes on the version mark's keep-out zone "
                 f"(difference {in_part - in_hull:+.3f} mm3)")
print("keep-out clear")
